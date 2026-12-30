"""Independent draws from three fixed command libraries."""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT.parent), str(ROOT.parent / "grok_pilot")]
from formats.d2_hybrids import render_f26_trs_semantic_router
from formats.f31_f36_experimental import render_f34_prolog_horn_clauses
from run import grade


# All transformations return a new value or preserve the existing one.
def swap_pairs(s):
    out = list(s)
    for i in range(1, len(out), 2):
        out[i - 1], out[i] = out[i], out[i - 1]
    return "".join(out) if isinstance(s, str) else out


def rotate(s, k):
    i = k % len(s) if s else 0
    return s[i:] + s[:i]


LIST = [
    ("append k", lambda s, k: s + [k]),
    (
        "insert k immediately before index floor(length/2)",
        lambda s, k: s[: len(s) // 2] + [k] + s[len(s) // 2 :],
    ),
    (
        "remove the last occurrence of k if present",
        lambda s, k: list(reversed(remove_first(s[::-1], k))),
    ),
    ("rotate left by k positions cyclically", rotate),
    (
        "sort by distance to k with stable ties",
        lambda s, k: sorted(s, key=lambda x: abs(x - k)),
    ),
    (
        "keep the first copy of each distinct value in order",
        lambda s, k: list(dict.fromkeys(s)),
    ),
    (
        "keep the last copy of each distinct value in order of its last index",
        lambda s, k: list(dict.fromkeys(s[::-1]))[::-1],
    ),
    (
        "keep only the values strictly greater than k",
        lambda s, k: [x for x in s if x > k],
    ),
    (
        "keep values with the same parity as k",
        lambda s, k: [x for x in s if (x - k) % 2 == 0],
    ),
    (
        "subtract k from each value at an odd index",
        lambda s, k: [x - k * (i % 2) for i, x in enumerate(s)],
    ),
    ("replace each x by its distance from k", lambda s, k: [abs(x - k) for x in s]),
    (
        "replace each x by its nonnegative remainder modulo k+1",
        lambda s, k: [x % (k + 1) for x in s],
    ),
    ("reverse the first k entries or all if shorter", lambda s, k: s[:k][::-1] + s[k:]),
    (
        "swap adjacent pairs starting at index zero, leaving a singleton tail",
        lambda s, k: swap_pairs(s),
    ),
    ("reverse the order of all entries", lambda s, k: s[::-1]),
    (
        "collapse each run of equal values to one",
        lambda s, k: [x for i, x in enumerate(s) if not i or x != s[i - 1]],
    ),
    (
        "replace each entry by the sum of all entries through it",
        lambda s, k: [sum(s[: i + 1]) for i in range(len(s))],
    ),
    (
        "move values below k to the front preserving order in both groups",
        lambda s, k: sorted(s, key=lambda x: x >= k),
    ),
    ("keep indices divisible by k+1", lambda s, k: s[:: k + 1]),
    (
        "drop k entries from each end, yielding empty if the removals overlap",
        lambda s, k: s[k : max(k, len(s) - k)],
    ),
    ("append the number of occurrences of k", lambda s, k: s + [s.count(k)]),
    (
        "move the first minimum to the end if nonempty",
        lambda s, k: remove_first(s, min(s)) + [min(s)] if s else s,
    ),
    (
        "replace each value after the first by itself minus its original predecessor",
        lambda s, k: s[:1] + [b - a for a, b in zip(s, s[1:])],
    ),
    (
        "clamp each value to the interval from -k to k inclusive",
        lambda s, k: [max(-k, min(k, x)) for x in s],
    ),
]


def remove_first(s, x):
    out = s.copy()
    if x in out:
        out.remove(x)
    return out


TEXT = [
    ("prepend the decimal digit k", lambda s, k: str(k) + s),
    (
        "remove every occurrence of the decimal digit k",
        lambda s, k: s.replace(str(k), ""),
    ),
    (
        "replace the first k lowercase a characters with underscores",
        lambda s, k: s.replace("a", "_", k),
    ),
    ("rotate right by k characters cyclically", lambda s, k: rotate(s, -k)),
    (
        "reverse the order of underscore-separated fields preserving empty fields",
        lambda s, k: "_".join(s.split("_")[::-1]),
    ),
    (
        "replace each decimal digit d by digit (d+k) modulo ten",
        lambda s, k: "".join(str((int(c) + k) % 10) if c.isdigit() else c for c in s),
    ),
    (
        "toggle the case of each letter at an even index",
        lambda s, k: "".join(c if i % 2 else c.swapcase() for i, c in enumerate(s)),
    ),
    ("strip leading and trailing underscores", lambda s, k: s.strip("_")),
    ("keep only ASCII letters", lambda s, k: "".join(c for c in s if c.isalpha())),
    (
        "sort characters by lowercase form with stable ties",
        lambda s, k: "".join(sorted(s, key=str.lower)),
    ),
    (
        "keep first occurrence of each character in order, case sensitive",
        lambda s, k: "".join(dict.fromkeys(s)),
    ),
    (
        "collapse each run of identical characters to one",
        lambda s, k: "".join(c for i, c in enumerate(s) if not i or c != s[i - 1]),
    ),
    ("append the decimal length of the current text", lambda s, k: s + str(len(s))),
    (
        "swap adjacent pairs starting at index zero, preserving an unmatched tail",
        lambda s, k: swap_pairs(s),
    ),
    (
        "reverse each consecutive block of k+1 characters including a short final block",
        lambda s, k: "".join(s[i : i + k + 1][::-1] for i in range(0, len(s), k + 1)),
    ),
    ("uppercase the first k characters", lambda s, k: s[:k].upper() + s[k:]),
    ("lowercase all letters", lambda s, k: s.lower()),
    (
        "insert an underscore at index k or at the end if shorter",
        lambda s, k: s[:k] + "_" + s[k:],
    ),
    (
        "move all decimal digits to the front preserving order in both groups",
        lambda s, k: "".join(sorted(s, key=lambda c: not c.isdigit())),
    ),
    (
        "keep the last k characters, empty when k is zero",
        lambda s, k: s[-k:] if k else "",
    ),
    (
        "replace every vowel (a e i o u in either case) with the decimal digit k",
        lambda s, k: "".join(str(k) if c in "aeiouAEIOU" else c for c in s),
    ),
    ("reverse all characters", lambda s, k: s[::-1]),
    (
        "remove the first underscore and everything after it, keeping all if absent",
        lambda s, k: s.split("_")[0],
    ),
    ("keep just the characters at indices divisible by k+1", lambda s, k: s[:: k + 1]),
]


def drop(s, key):
    return {i: v for i, v in s.items() if i != key}


def merge(s, k):
    out = {}
    for i, v in s.items():
        out[i % (k + 1)] = out.get(i % (k + 1), 0) + v
    return out


BAG = [
    (
        "add one to the count at key k, treating missing as zero",
        lambda s, k: {**s, k: s.get(k, 0) + 1},
    ),
    ("delete key k if present", lambda s, k: drop(s, k)),
    (
        "keep only counts strictly above k",
        lambda s, k: {i: v for i, v in s.items() if v > k},
    ),
    (
        "subtract k from every count and delete nonpositive entries",
        lambda s, k: {i: v - k for i, v in s.items() if v > k},
    ),
    ("cap every count at k+1", lambda s, k: {i: min(v, k + 1) for i, v in s.items()}),
    ("add k to every key", lambda s, k: {i + k: v for i, v in s.items()}),
    ("negate every key", lambda s, k: {-i: v for i, v in s.items()}),
    (
        "replace each key by its nonnegative remainder modulo k+1, summing counts at collisions",
        merge,
    ),
    ("remove the smallest key if any", lambda s, k: drop(s, min(s)) if s else s),
    (
        "delete one key having highest count, ties largest key, if nonempty",
        lambda s, k: drop(s, max(s, key=lambda i: (s[i], i))) if s else s,
    ),
    (
        "retain the k largest keys or all if fewer",
        lambda s, k: {i: s[i] for i in sorted(s, reverse=True)[:k]},
    ),
    (
        "keep keys with the same parity as k",
        lambda s, k: {i: v for i, v in s.items() if (i - k) % 2 == 0},
    ),
    (
        "set the count at k to the current number of keys plus one",
        lambda s, k: {**s, k: len(s) + 1},
    ),
    (
        "replace each count by twice that count",
        lambda s, k: {i: 2 * v for i, v in s.items()},
    ),
    (
        "replace each count by the number of keys having that same count",
        lambda s, k: {i: list(s.values()).count(v) for i, v in s.items()},
    ),
    (
        "if nonempty combine all counts at key k and discard every other key",
        lambda s, k: {k: sum(s.values())} if s else s,
    ),
    ("insert key k with count k+1 only if absent", lambda s, k: {k: k + 1, **s}),
    (
        "increment counts at negative keys by k",
        lambda s, k: {i: v + (k if i < 0 else 0) for i, v in s.items()},
    ),
    (
        "delete all entries with an even count",
        lambda s, k: {i: v for i, v in s.items() if v % 2},
    ),
    (
        "replace key i by k minus i throughout",
        lambda s, k: {k - i: v for i, v in s.items()},
    ),
    (
        "keep only keys at distance at most k from zero",
        lambda s, k: {i: v for i, v in s.items() if abs(i) <= k},
    ),
    ("set every existing count to k+1", lambda s, k: {i: k + 1 for i in s}),
    (
        "delete the key closest to k if any, ties smaller key",
        lambda s, k: drop(s, min(s, key=lambda i: (abs(i - k), i))) if s else s,
    ),
    (
        "replace each count by the sum of all counts at keys less than or equal to its key",
        lambda s, k: {i: sum(v for j, v in s.items() if j <= i) for i in s},
    ),
]
LIB = {
    "seq": (LIST, "a list of integers"),
    "text": (TEXT, "a string of ASCII letters, digits and underscores"),
    "bag": (BAG, "a dictionary mapping integer keys to positive integer counts"),
}


def designs():
    rng = random.Random(904728)
    for domain, (lib, _) in LIB.items():
        deps = [False, True] * 16
        rng.shuffle(deps)
        for j, dep in enumerate(deps):
            yield f"{domain}{j:02d}", domain, dep, rng.sample(range(len(lib)), 12)


def cases(domain, ids):
    rng = random.Random(911 + len(ids))
    for size in [0, 1, 4, 8, 13, 6, 10, 2, 7, 11]:
        if domain == "seq":
            start = [rng.randint(-3, 6) for _ in range(size)]
        elif domain == "bag":
            start = {rng.randint(-6, 7): rng.randint(1, 9) for _ in range(size)}
        else:
            start = "".join(rng.choices("aBAe__00a419uuZ", k=size))
        if not size:
            yield start, []
        for k in (0, 3, 6):
            commands = [(j, k) for j in range(1, len(ids) + 1)]
            rng.shuffle(commands)
            yield (
                start,
                commands
                + [(rng.randint(1, len(ids)), rng.randint(0, 6)) for _ in range(3)],
            )


def jobset(draw, n):
    name, domain, dep, idx = draw
    lib, typ = LIB[domain]
    ids = idx[:n]
    mode = (
        "Each command takes the previous result as its input, starting with seed."
        if dep
        else "Each command takes the original seed as its input, independently of previous results."
    )
    goal = (
        "Process commands in order. "
        + mode
        + " Apply exactly the matching operation to the entire input value. Preserve everything not specified by that operation. All indices are zero-based."
    )
    inputs = {
        "seed": typ,
        "commands": f"a list of (op, k) integer tuples with 1 <= op <= {n} and 0 <= k <= 6",
    }
    output = "a list of result snapshots in command order, one per command, each the same type as seed"
    rules = [
        dict(id=f"R{j}", cond=f"op equals {j}", act=lib[i][0])
        for j, i in enumerate(ids, 1)
    ]
    edge = "for an empty command list return an empty list"
    forbid = "modifying seed or commands"
    sig = "def process(seed, commands):"
    spec = dict(
        goal=goal,
        inputs=inputs,
        outputs=output,
        rules=rules,
        invariants=[],
        edge_cases=[edge],
        forbidden=[forbid],
        complexity="no additional constraint",
        examples=[],
    )
    task = dict(signature=sig, canonical=spec, category="algo")
    prose = (
        f"Implement {sig} {goal} The seed is {typ} and commands is {inputs['commands']}. Return {output}. "
        + " ".join(f"If {r['cond']}, {r['act']}." for r in rules)
        + f" Also, {edge}. Avoid {forbid}. No additional complexity constraint."
    )
    tests = []
    for start, cmds in cases(domain, ids):
        expected = []
        for op, k in cmds:
            s = expected[-1] if dep and expected else start
            expected.append(lib[ids[op - 1]][1](s, k))
        tests.append(
            f"seed={start!r}\ncommands={cmds!r}\nassert process(seed,commands)=={expected!r}\nassert seed=={start!r} and commands=={cmds!r}"
        )
    for arm, render in [
        ("P", None),
        ("F26", render_f26_trs_semantic_router),
        ("F34", render_f34_prolog_horn_clauses),
    ]:
        prompt = "\n\n".join(render(task)) if render else prose
        assert all(r["act"] in prompt and r["cond"] in prompt for r in rules)
        yield f"{name}_{n}", arm, prompt, "\n".join(tests), True


def jobs():
    for draw in designs():
        for n in (4, 8, 12):
            yield from jobset(draw, n)


if __name__ == "__main__":
    xs = list(jobs())
    assert len(set(j[2] for j in xs)) == len(xs) == 864
    for j in xs[::3]:
        compile(j[3], "tests", "exec")
    for j in xs[::96]:
        assert not grade("def process(seed,commands): return []", j[3])[0]
    print("All prompt and test checks passed")
