"""Unified 8-language polyglot evaluation & reference-verification runner.

Supported langs:
  - cpp        (g++ -std=c++20 -O1 -fsanitize=address,undefined)
  - go         (go test -race -count=1)
  - typescript (tsc --strict --noEmit + esbuild + node)
  - react      (tsc --strict --jsx react-jsx --noEmit + esbuild + node + jsdom)
  - threejs    (node ESM with symlinked polyglot_env/node_modules)
  - java       (javac --release 21 + java -ea)
  - bash       (bash test.sh solution.sh)
  - postgres   (ephemeral PostgreSQL 16 cluster via Unix socket, transactional JSON grading)
"""
from __future__ import annotations

import argparse
import atexit
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from formats.renderers import FORMAT_REGISTRY
from formats.f27_f30_frontier import _LANG
from runner.rust_eval_runner import TEMPLATES, build_lang_prompt, call_completion_raw

POLY_ENV = Path(os.environ.get("POLY_ENV", str(REPO_ROOT / "polyglot_env")))

# Language -> (display_name, fence_tag, extra_instruction)
LANG_META: Dict[str, Tuple[str, str, str]] = {
    k: v for k, v in _LANG.items()
}


def adapt_sys_for_lang(sys_prompt: str, lang: str) -> str:
    name, _fence, extra = LANG_META.get(lang, (lang, lang, ""))
    if name in sys_prompt:
        return sys_prompt
    out = (
        sys_prompt
        .replace("Python 3", name)
        .replace("Python3", name)
        .replace("Python", name)
    )
    if extra and extra.strip() not in out:
        out = out.rstrip() + " " + extra.strip()
    return out


def extract_code(raw: str, lang: str) -> str:
    if not raw:
        return ""
    text = raw.strip()
    fence_tags = {
        "cpp": r"(?:cpp|c\+\+|cxx|cc)",
        "go": r"(?:go|golang)",
        "typescript": r"(?:typescript|ts)",
        "react": r"(?:tsx|typescript|jsx|ts|js)",
        "threejs": r"(?:javascript|js|mjs|ts)",
        "java": r"(?:java)",
        "bash": r"(?:bash|sh|shell)",
        "postgres": r"(?:sql|postgres|postgresql)",
        "tauri": r"(?:rust|rs)",
    }.get(lang, r"[a-zA-Z0-9_+-]*")
    # Closed fenced blocks first
    blocks = re.findall(rf"```(?:{fence_tags})?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        return max(blocks, key=len).strip()
    # Strip dangling opening fence if response hit max_tokens before closing ```
    text = re.sub(rf"^```(?:{fence_tags})?\s*\n?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\n?```\s*$", "", text)
    return text.strip()


def _trim(s: str, limit: int = 800) -> str:
    s = (s or "").strip()
    return s if len(s) <= limit else s[:limit] + "\n...[truncated]"


# ---------------------------------------------------------------------------
# Ephemeral PostgreSQL 16 cluster manager (Unix socket, zero root needed)
# ---------------------------------------------------------------------------
class EphemeralPostgres:
    def __init__(self) -> None:
        self.pg_bin = self._find_pg_bin()
        self.tmpdir = Path(tempfile.mkdtemp(prefix="pg_poly8_"))
        self.data_dir = self.tmpdir / "data"
        self.sock_dir = self.tmpdir / "sock"
        self.sock_dir.mkdir(parents=True, exist_ok=True)
        self.started = False
        self.db_name = "poly8db"

    @staticmethod
    def _find_pg_bin() -> Path:
        for cand in sorted(Path("/usr/lib/postgresql").glob("*/bin"), reverse=True):
            if (cand / "initdb").exists() and (cand / "pg_ctl").exists():
                return cand
        p = shutil.which("initdb")
        if p:
            return Path(p).parent
        raise RuntimeError("PostgreSQL initdb/pg_ctl not found")

    def start(self) -> None:
        if self.started:
            return
        env = os.environ.copy()
        env["LC_ALL"] = "C.UTF-8"
        subprocess.run(
            [str(self.pg_bin / "initdb"), "-D", str(self.data_dir), "-A", "trust", "--encoding=UTF8", "--no-locale"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        )
        logf = self.tmpdir / "pg.log"
        opts = (
            f"-k {self.sock_dir} -c listen_addresses='' -c fsync=off "
            f"-c synchronous_commit=off -c full_page_writes=off "
            f"-c statement_timeout=5000 -c temp_file_limit=65536"
        )
        subprocess.run(
            [str(self.pg_bin / "pg_ctl"), "-D", str(self.data_dir), "-l", str(logf), "-o", opts, "start"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        )
        subprocess.run(
            [str(self.pg_bin / "createdb"), "-h", str(self.sock_dir), self.db_name],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        )
        self.started = True
        atexit.register(self.stop)

    def reset(self) -> None:
        self.stop()
        self.tmpdir = Path(tempfile.mkdtemp(prefix="pg_poly8_"))
        self.data_dir = self.tmpdir / "data"
        self.sock_dir = self.tmpdir / "sock"
        self.sock_dir.mkdir(parents=True, exist_ok=True)
        self.start()

    def stop(self) -> None:
        if self.started:
            try:
                subprocess.run(
                    [str(self.pg_bin / "pg_ctl"), "-D", str(self.data_dir), "-m", "immediate", "stop"],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
                )
            except Exception:
                pass
            self.started = False
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def run_sql_case(self, setup_sql: str, fixture_sql: str, candidate_sql: str, timeout_s: int = 10) -> Tuple[bool, Any, str]:
        self.start()
        q = candidate_sql.strip().rstrip(";").strip()
        if not q:
            return False, None, "Empty SQL query"
        script = (
            "\\set ON_ERROR_STOP on\n"
            "BEGIN;\n"
            "SET LOCAL statement_timeout = '5s';\n"
            "SET LOCAL temp_file_limit = '64MB';\n"
            f"{setup_sql}\n"
            f"{fixture_sql}\n"
            "SELECT COALESCE(json_agg(row_to_json(_poly8_res)), '[]'::json)::text\n"
            f"FROM ({q}) AS _poly8_res;\n"
            "ROLLBACK;\n"
        )
        try:
            proc = subprocess.run(
                [str(self.pg_bin / "psql"), "-h", str(self.sock_dir), "-d", self.db_name, "-X", "-q", "-t", "-A"],
                input=script, text=True, errors="replace", capture_output=True, timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            self.reset()
            return False, None, "TimeoutExpired"
        if proc.returncode != 0:
            err = _trim(proc.stderr or proc.stdout)
            low_e = err.lower()
            if any(tok in low_e for tok in ("statement timeout", "temp_file_limit", "disk quota", "could not extend", "no space left", "server closed the connection")):
                self.reset()
            return False, None, err
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        if not lines:
            return False, None, "No JSON output from psql"
        # The SELECT output is the last JSON line
        json_line = None
        for ln in reversed(lines):
            if ln.startswith("["):
                json_line = ln
                break
        if json_line is None:
            return False, None, f"Unparseable psql output: {_trim(proc.stdout)}"
        try:
            objs = json.loads(json_line)
            rows = [list(obj.values()) for obj in objs]
            return True, rows, ""
        except Exception as exc:
            return False, None, f"JSON decode error: {exc} | {json_line[:200]}"


_PG_SINGLETON: Optional[EphemeralPostgres] = None


def _get_pg() -> EphemeralPostgres:
    global _PG_SINGLETON
    if _PG_SINGLETON is None:
        _PG_SINGLETON = EphemeralPostgres()
    return _PG_SINGLETON


def _norm_val(v: Any) -> Any:
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return [_norm_val(x) for x in v]
    if isinstance(v, dict):
        return {k: _norm_val(val) for k, val in sorted(v.items())}
    return v


def _rows_equal(actual: List[List[Any]], expected: List[List[Any]]) -> bool:
    if len(actual) != len(expected):
        return False
    for ra, re_ in zip(actual, expected):
        if len(ra) != len(re_):
            return False
        for va, ve in zip(ra, re_):
            if type(va) is bool and type(ve) is bool:
                if va != ve:
                    return False
            elif isinstance(va, (int, float)) and not isinstance(va, bool) and isinstance(ve, (int, float)) and not isinstance(ve, bool):
                if abs(float(va) - float(ve)) > 1e-4:
                    return False
            else:
                if _norm_val(va) != _norm_val(ve):
                    return False
    return True


# ---------------------------------------------------------------------------
# Per-language verifiers
# ---------------------------------------------------------------------------
def verify_cpp(code: str, task: dict, timeout_s: int = 15) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty C++ code"}
    with tempfile.TemporaryDirectory(prefix="poly8_cpp_") as td:
        src = Path(td) / "main.cpp"
        exe = Path(td) / "prog"
        src.write_text(code + "\n\n" + task["test_code"] + "\n", encoding="utf-8")
        try:
            comp = subprocess.run(
                ["g++", "-std=c++20", "-O1", "-fsanitize=undefined", "-fno-sanitize-recover=all",
                 "-D_GLIBCXX_DEBUG", "-fno-omit-frame-pointer", str(src), "-o", str(exe)],
                capture_output=True, text=True, errors="replace", timeout=30,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "CompileTimeout", "stderr": "g++ timed out"}
        if comp.returncode != 0:
            return {"passed": False, "error_type": "CompileError", "stderr": _trim(comp.stderr)}
        env = os.environ.copy()
        env.pop("LD_PRELOAD", None)
        env["ASAN_OPTIONS"] = "verify_asan_link_order=0:detect_leaks=0:halt_on_error=1"
        try:
            run = subprocess.run([str(exe)], capture_output=True, text=True, errors="replace", timeout=timeout_s, env=env)
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "C++ binary timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        err = run.stderr or run.stdout
        etype = "SanitizerError" if ("Sanitizer" in err or "runtime error:" in err) else "TestFail"
        return {"passed": False, "error_type": etype, "stderr": _trim(err)}


def verify_go(code: str, task: dict, timeout_s: int = 20) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty Go code"}
    with tempfile.TemporaryDirectory(prefix="poly8_go_") as td:
        p = Path(td)
        (p / "go.mod").write_text("module task\n\ngo 1.22\n", encoding="utf-8")
        sol = code if re.match(r"^\s*package\s+\w+", code) else ("package task\n\n" + code)
        (p / "task.go").write_text(sol + "\n", encoding="utf-8")
        (p / "task_test.go").write_text(task["test_code"] + "\n", encoding="utf-8")
        try:
            run = subprocess.run(
                ["go", "test", "-race", "-count=1", "-timeout", f"{timeout_s}s", "./..."],
                cwd=td, capture_output=True, text=True, errors="replace", timeout=timeout_s + 20,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "go test timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        out = (run.stdout + "\n" + run.stderr).strip()
        if "DATA RACE" in out:
            etype = "DataRace"
        elif "[build failed]" in out or "syntax error" in out or "undefined:" in out:
            etype = "CompileError"
        else:
            etype = "TestFail"
        return {"passed": False, "error_type": etype, "stderr": _trim(out)}


def verify_typescript(code: str, task: dict, timeout_s: int = 15) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty TS code"}
    tsc = POLY_ENV / "node_modules/.bin/tsc"
    esbuild = POLY_ENV / "node_modules/.bin/esbuild"
    with tempfile.TemporaryDirectory(prefix="poly8_ts_") as td:
        p = Path(td)
        os.symlink(POLY_ENV / "node_modules", p / "node_modules")
        (p / "solution.ts").write_text(code + "\n", encoding="utf-8")
        (p / "test.ts").write_text(task["test_code"] + "\n", encoding="utf-8")
        try:
            tc = subprocess.run(
                [str(tsc), "--strict", "--noEmit", "--target", "es2022", "--module", "esnext",
                 "--moduleResolution", "bundler", "--types", "node", "--esModuleInterop", "--skipLibCheck",
                 "solution.ts", "test.ts"],
                cwd=td, capture_output=True, text=True, errors="replace", timeout=25,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TypecheckTimeout", "stderr": "tsc timed out"}
        if tc.returncode != 0:
            return {"passed": False, "error_type": "TypeError_TS", "stderr": _trim(tc.stdout + "\n" + tc.stderr)}
        bd = subprocess.run(
            [str(esbuild), "test.ts", "--bundle", "--platform=node", "--format=cjs", "--outfile=run.cjs"],
            cwd=td, capture_output=True, text=True, errors="replace", timeout=15,
        )
        if bd.returncode != 0:
            return {"passed": False, "error_type": "BuildError", "stderr": _trim(bd.stderr)}
        try:
            run = subprocess.run(["node", "run.cjs"], cwd=td, capture_output=True, text=True, errors="replace", timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "node timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        return {"passed": False, "error_type": "TestFail", "stderr": _trim(run.stderr or run.stdout)}


def verify_react(code: str, task: dict, timeout_s: int = 15) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty TSX code"}
    tsc = POLY_ENV / "node_modules/.bin/tsc"
    esbuild = POLY_ENV / "node_modules/.bin/esbuild"
    with tempfile.TemporaryDirectory(prefix="poly8_react_") as td:
        p = Path(td)
        os.symlink(POLY_ENV / "node_modules", p / "node_modules")
        (p / "solution.tsx").write_text(code + "\n", encoding="utf-8")
        (p / "test.tsx").write_text(task["test_code"] + "\n", encoding="utf-8")
        try:
            tc = subprocess.run(
                [str(tsc), "--strict", "--noEmit", "--jsx", "react-jsx", "--target", "es2022", "--module", "esnext",
                 "--moduleResolution", "bundler", "--types", "node", "--esModuleInterop", "--skipLibCheck", "solution.tsx", "test.tsx"],
                cwd=td, capture_output=True, text=True, errors="replace", timeout=25,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TypecheckTimeout", "stderr": "tsc timed out"}
        if tc.returncode != 0:
            return {"passed": False, "error_type": "TypeError_TSX", "stderr": _trim(tc.stdout + "\n" + tc.stderr)}
        bd = subprocess.run(
            [str(esbuild), "test.tsx", "--bundle", "--platform=node", "--format=cjs", "--jsx=automatic",
             "--packages=external", "--outfile=run.cjs"],
            cwd=td, capture_output=True, text=True, errors="replace", timeout=15,
        )
        if bd.returncode != 0:
            return {"passed": False, "error_type": "BuildError", "stderr": _trim(bd.stderr)}
        env = os.environ.copy()
        env["NODE_PATH"] = str(POLY_ENV / "node_modules")
        try:
            run = subprocess.run(
                ["node", "-e", "if (!globalThis.navigator) Object.defineProperty(globalThis, 'navigator', { value: { userAgent: 'node.js' }, configurable: true }); require('./run.cjs');"],
                cwd=td, capture_output=True, text=True, errors="replace", timeout=timeout_s, env=env,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "node timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        return {"passed": False, "error_type": "TestFail", "stderr": _trim(run.stderr or run.stdout)}


def verify_threejs(code: str, task: dict, timeout_s: int = 15) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty Three.js code"}
    with tempfile.TemporaryDirectory(prefix="poly8_three_") as td:
        p = Path(td)
        os.symlink(POLY_ENV / "node_modules", p / "node_modules")
        (p / "solution.mjs").write_text(code + "\n", encoding="utf-8")
        (p / "test.mjs").write_text(task["test_code"] + "\n", encoding="utf-8")
        try:
            run = subprocess.run(["node", "test.mjs"], cwd=td, capture_output=True, text=True, errors="replace", timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "node timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        err = run.stderr or run.stdout
        etype = "SyntaxError" if "SyntaxError" in err else "TestFail"
        return {"passed": False, "error_type": etype, "stderr": _trim(err)}


def verify_java(code: str, task: dict, timeout_s: int = 15) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty Java code"}
    with tempfile.TemporaryDirectory(prefix="poly8_java_") as td:
        p = Path(td)
        # Strip accidental package declarations
        clean = re.sub(r"^\s*package\s+[\w.]+\s*;\s*\n", "", code, flags=re.MULTILINE)
        (p / "Solution.java").write_text(clean + "\n", encoding="utf-8")
        (p / "TestRunner.java").write_text(task["test_code"] + "\n", encoding="utf-8")
        try:
            comp = subprocess.run(
                ["javac", "--release", "21", "Solution.java", "TestRunner.java"],
                cwd=td, capture_output=True, text=True, errors="replace", timeout=25,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "CompileTimeout", "stderr": "javac timed out"}
        if comp.returncode != 0:
            return {"passed": False, "error_type": "CompileError", "stderr": _trim(comp.stderr)}
        try:
            run = subprocess.run(["java", "-ea", "TestRunner"], cwd=td, capture_output=True, text=True, errors="replace", timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "java timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        return {"passed": False, "error_type": "TestFail", "stderr": _trim(run.stderr or run.stdout)}


def verify_bash(code: str, task: dict, timeout_s: int = 15) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty Bash code"}
    with tempfile.TemporaryDirectory(prefix="poly8_bash_") as td:
        p = Path(td)
        sol = p / "solution.sh"
        tst = p / "test.sh"
        body = code if code.startswith("#!") else ("#!/usr/bin/env bash\n" + code)
        sol.write_text(body.replace("\r\n", "\n") + "\n", encoding="utf-8")
        sol.chmod(0o755)
        tst.write_text(task["test_code"].replace("\r\n", "\n") + "\n", encoding="utf-8")
        tst.chmod(0o755)
        # Quick syntax check
        chk = subprocess.run(["bash", "-n", str(sol)], capture_output=True, text=True, errors="replace", timeout=5)
        if chk.returncode != 0:
            return {"passed": False, "error_type": "SyntaxError", "stderr": _trim(chk.stderr)}
        try:
            run = subprocess.run(["bash", str(tst), str(sol)], cwd=td, capture_output=True, text=True, errors="replace", timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "bash test timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        return {"passed": False, "error_type": "TestFail", "stderr": _trim(run.stderr or run.stdout)}


def verify_postgres(code: str, task: dict, timeout_s: int = 10) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty SQL code"}
    pg = _get_pg()
    setup_sql = task.get("setup_sql", "")
    for case in task["test_code"]:
        ok, rows, err = pg.run_sql_case(setup_sql, case["fixture_sql"], code, timeout_s=timeout_s)
        if not ok:
            etype = "TimeoutExpired" if "Timeout" in err else "SQLError"
            return {"passed": False, "error_type": etype, "stderr": f"case={case['name']}: {err}"}
        if not _rows_equal(rows, case["expected"]):
            return {
                "passed": False,
                "error_type": "TestFail",
                "stderr": _trim(f"case={case['name']}: expected={case['expected']!r} got={rows!r}"),
            }
    return {"passed": True, "error_type": None, "stderr": ""}


def verify_tauri(code: str, task: dict, timeout_s: int = 25) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "Empty Tauri Rust code"}
    tauri_env = REPO_ROOT / "tauri_env"
    shim_src = REPO_ROOT / "bench" / "tauri_v2_shim.rs"
    if not tauri_env.exists() or not shim_src.exists():
        return {"passed": False, "error_type": "EnvError", "stderr": "tauri_env or bench/tauri_v2_shim.rs missing"}
    # Copy per-PID CARGO_TARGET_DIR via CoW/deep copy (NOT hardlinks: cp -al shares
    # compiled crate artifact inodes across parallel workers and causes test-binary races).
    pid_target = Path(tempfile.gettempdir()) / f"poly9_tauri_target_p{os.getpid()}"
    if not pid_target.exists():
        subprocess.run(["cp", "-a", "--reflink=auto", str(tauri_env / "target"), str(pid_target)], check=True)
    with tempfile.TemporaryDirectory(prefix="poly9_tauri_") as td:
        p = Path(td)
        shutil.copy2(tauri_env / "Cargo.toml", p / "Cargo.toml")
        if (tauri_env / "Cargo.lock").exists():
            shutil.copy2(tauri_env / "Cargo.lock", p / "Cargo.lock")
        (p / "src").mkdir()
        shutil.copy2(shim_src, p / "src" / "tauri_v2.rs")
        lib_rs = "pub mod tauri_v2;\n\n" + code + "\n\n" + task["test_code"] + "\n"
        (p / "src" / "lib.rs").write_text(lib_rs, encoding="utf-8")
        env = os.environ.copy()
        env["CARGO_TARGET_DIR"] = str(pid_target)
        try:
            run = subprocess.run(
                ["cargo", "test", "--offline", "--", "--test-threads=1"],
                cwd=td, capture_output=True, text=True, errors="replace", timeout=timeout_s + 20, env=env,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": "cargo test timed out"}
        if run.returncode == 0:
            return {"passed": True, "error_type": None, "stderr": ""}
        out = (run.stdout + "\n" + run.stderr).strip()
        etype = "CompileError" if ("could not compile" in out or "error[E" in out) else "TestFail"
        return {"passed": False, "error_type": etype, "stderr": _trim(out)}


VERIFIERS = {
    "cpp": verify_cpp,
    "go": verify_go,
    "typescript": verify_typescript,
    "react": verify_react,
    "threejs": verify_threejs,
    "java": verify_java,
    "bash": verify_bash,
    "postgres": verify_postgres,
    "tauri": verify_tauri,
}


def verify_task(code: str, task: dict) -> Dict[str, Any]:
    lang = task["lang"]
    return VERIFIERS[lang](code, task)


def load_tasks(paths: List[str], langs: Optional[List[str]] = None) -> List[dict]:
    tasks: List[dict] = []
    for p in paths:
        data = json.loads(Path(p).read_text(encoding="utf-8"))
        for t in data:
            if langs and t.get("lang") not in langs:
                continue
            # Ensure english_prompt alias exists for F0_EN / F0_EN_PROSE
            if "english_prompt" not in t and "english_prose" in t:
                t["english_prompt"] = t["english_prose"]
            if "english_prose" not in t and "english_prompt" in t:
                t["english_prose"] = t["english_prompt"]
            tasks.append(t)
    return tasks


def run_verify_refs(tasks: List[dict]) -> int:
    passed = 0
    failed = 0
    starter_warn = 0
    for t in tasks:
        res = verify_task(t["reference_solution"], t)
        mark = "PASS" if res["passed"] else f"FAIL({res['error_type']})"
        print(f"  [REF] {t['lang']:10s} {t['id']:18s} {mark:18s} {res['stderr'][:120] if not res['passed'] else ''}", flush=True)
        if res["passed"]:
            passed += 1
        else:
            failed += 1
        if t.get("category") in ("bugfix", "refactor") and (t.get("starter_code") or "").strip():
            sres = verify_task(t["starter_code"], t)
            if sres["passed"]:
                starter_warn += 1
                print(f"  [WARN] {t['id']} starter_code unexpectedly PASSED!", flush=True)
    print(f"\nREF SUMMARY: {passed}/{len(tasks)} PASS, {failed} FAIL, {starter_warn} starter-already-passing warnings")
    return 0 if failed == 0 else 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", nargs="+", required=True)
    ap.add_argument("--langs", nargs="*", default=None)
    ap.add_argument("--verify-refs", action="store_true")
    ap.add_argument("--model-tag", default="")
    ap.add_argument("--template", choices=TEMPLATES, default="qwen4_nothink")
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    ap.add_argument("--formats", nargs="+", default=[
        "F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER",
        "F28_LANG_NATIVE_SPEC", "F34_PROLOG_HORN_CLAUSES", "F36_MATHEMATICAL_PIECEWISE",
    ])
    ap.add_argument("--seeds", type=int, nargs="+", default=[101, 202, 303])
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    tasks = load_tasks(args.tasks, args.langs)
    if args.verify_refs:
        sys.exit(run_verify_refs(tasks))

    if not args.model_tag or not args.out:
        ap.error("--model-tag and --out are required when not using --verify-refs")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_path.exists():
        for ln in out_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("finish_reason") != "error":
                done.add((r["model_tag"], r["format"], r["task_id"], r["seed"]))

    for seed in args.seeds:
        for fmt in args.formats:
            renderer = FORMAT_REGISTRY[fmt]
            passed = total = 0
            print(f"\n=== POLY8 {args.model_tag} | {fmt} | seed={seed} ({len(tasks)} tasks) ===", flush=True)
            for t in tasks:
                key = (args.model_tag, fmt, t["id"], seed)
                if key in done:
                    continue
                lang = t["lang"]
                _name, fence, _extra = LANG_META.get(lang, (lang, lang, ""))
                sys_p, usr_p = renderer(t)
                sys_p = adapt_sys_for_lang(sys_p, lang)
                prompt, stops = build_lang_prompt(args.template, sys_p, usr_p, fence)
                try:
                    res = call_completion_raw(args.url, prompt, stops, args.temperature, args.max_tokens, seed)
                except Exception as exc:
                    print(f"  [{fmt:24s}] {t['id']:18s} INFRA_ERR({type(exc).__name__}: {exc})", flush=True)
                    time.sleep(5)
                    continue
                code = extract_code(res["raw"], lang)
                tres = verify_task(code, t)
                rec = {
                    "model_tag": args.model_tag,
                    "suite": f"poly8_{lang}",
                    "lang": lang,
                    "format": fmt,
                    "task_id": t["id"],
                    "category": t["category"],
                    "temperature": args.temperature,
                    "seed": seed,
                    "passed": tres["passed"],
                    "error_type": tres["error_type"],
                    "stderr": tres["stderr"],
                    "prompt_tokens": res["prompt_tokens"],
                    "completion_tokens": res["completion_tokens"],
                    "finish_reason": res["finish_reason"],
                    "elapsed_s": res["elapsed_s"],
                    "gen_tps": res["gen_tps"],
                    "extracted_code": code,
                }
                with out_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                done.add(key)
                total += 1
                passed += int(tres["passed"])
                mark = "PASS" if tres["passed"] else f"FAIL({tres['error_type']})"
                print(
                    f"  [{fmt:24s}] {t['id']:18s} {mark:20s} ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} {res['elapsed_s']:5.1f}s ({res['gen_tps']:5.1f} t/s)",
                    flush=True,
                )
            if total:
                print(f"--> POLY8 {args.model_tag} {fmt} seed={seed}: {passed}/{total} ({100*passed/total:.1f}%)", flush=True)


if __name__ == "__main__":
    main()
