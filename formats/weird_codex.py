"""Three deterministic ASCII encodings of the benchmark's Python contracts."""

import json
from collections.abc import Callable

_CATS = ("algo", "bugfix", "refactor", "agent")
_GATES = (("V", "invariants"), ("E", "edge_cases"), ("F", "forbidden"))
_EXEC = (
    "Implement the decoded contract. Preserve the signature, fix or adapt any starter, "
    "obey all constraints and examples. Emit ONLY complete runnable Python 3 code."
)


def _j(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _rules(c):
    return [[r["id"], r["cond"], r["act"]] for r in c["rules"]]


def _examples(c):
    return [[e["in"], e["out"]] for e in c["examples"]]


_U64 = (
    "U64 hex W + flat JSON vector. Unsigned shifts, i starts at 0. "
    "W&3=category(0 algo,1 bugfix,2 refactor,3 agent). "
    "(W>>s)&15 for s=2,6,10,14,21 gives counts R,V,E,X,F respectively. "
    "(W>>s)&1 for s=18,19,20 flags starter,forbidden,complexity respectively. "
    "(W>>(25+i))&1=rule i required, (W>>(40+i))&1=its condition nonempty. "
    "Read signature,goal,inputs,outputs,R triples(id,if,then),V invariants,E edge cases,"
    "X pairs(input,expected),F forbidden items,then complexity and starter if flagged. "
    + _EXEC
)


def render_f10_bitpack_u64(task):
    c = task["canonical"]
    rules, examples = _rules(c), _examples(c)
    inv, edges, forbid = (c[key] for _, key in _GATES)
    starter, bound = task["starter_code"], c["complexity"]
    word = _CATS.index(task["category"])
    for shift, seq in zip((2, 6, 10, 14, 21), (rules, inv, edges, examples, forbid)):
        if len(seq) > 15:
            raise ValueError(f"U64 count at shift {shift} exceeds four bits")
        word |= len(seq) << shift
    for shift, field in enumerate((starter, forbid, bound), 18):
        word |= bool(field) << shift
    for i, (_, cond, _) in enumerate(rules):
        word |= 1 << (25 + i)
        word |= bool(cond) << (40 + i)
    data = [task["signature"], c["goal"], c["inputs"], c["outputs"]]
    for triple in rules:
        data.extend(triple)
    data.extend(inv)
    data.extend(edges)
    for pair in examples:
        data.extend(pair)
    data.extend(forbid)
    if bound:
        data.append(bound)
    if starter:
        data.append(starter)
    return _U64, f"0x{word:016X}\n{_j(data)}"


_COO = (
    "COO, zero-based. SHAPE declares tensors. B[i]=JSON scalar/object, absent means empty string. "
    "T_BASE B slots 0..6: category,signature,goal,inputs,outputs,complexity,starter. "
    "R/G/X[i,:]=JSON row of T_RULE(id,if,then), T_GATE(kind,text), T_EX(input,expected) "
    "respectively. V=invariant,E=edge case,F=forbidden. Read in index order. " + _EXEC
)


def render_f11_tensor_coo(task):
    c = task["canonical"]
    base = [task["category"], task["signature"], c["goal"], c["inputs"],
            c["outputs"], c["complexity"], task["starter_code"]]
    rules, examples = _rules(c), _examples(c)
    gates = [[tag, value] for tag, key in _GATES for value in c[key]]
    lines = [f"SHAPE T_BASE[7] T_RULE[{len(rules)},3] "
             f"T_GATE[{len(gates)},2] T_EX[{len(examples)},2]"]
    lines.extend(f"B[{i}]={_j(x)}" for i, x in enumerate(base) if x != "")
    for name, rows in (("R", rules), ("G", gates), ("X", examples)):
        lines.extend(f"{name}[{i},:]={_j(row)}" for i, row in enumerate(rows))
    return _COO, "\n".join(lines)


_STACK = (
    "Postfix VM. JSON strings/objects push literals. Each opcode pops its arguments "
    "in original left-to-right order and records a clause. Opcode(argument types): "
    "!(category,signature) :(goal,inputs,outputs) ?(rule_id,if,then) &(invariant) "
    "~(edge_case) /(forbidden) =(example_input,expected_output) ^(complexity) "
    "@(starter) .(compile). " + _EXEC
)


def render_f12_codex_wild(task):
    c = task["canonical"]
    tape = []

    def emit(op, *args):
        tape.append("".join(map(_j, args)) + op)

    emit("!", task["category"], task["signature"])
    emit(":", c["goal"], c["inputs"], c["outputs"])
    for rule in _rules(c):
        emit("?", *rule)
    for op, (_, key) in zip("&~/", _GATES):
        for value in c[key]:
            emit(op, value)
    for example in _examples(c):
        emit("=", *example)
    emit("^", c["complexity"])
    emit("@", task["starter_code"])
    return _STACK, "".join(tape) + "."


WEIRD_CODEX_REGISTRY: dict[str, Callable[[dict], tuple[str, str]]] = {
    "F10_BITPACK_U64": render_f10_bitpack_u64,
    "F11_TENSOR_COO": render_f11_tensor_coo,
    "F12_CODEX_WILD": render_f12_codex_wild,
}
