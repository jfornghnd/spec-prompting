"""Six nested command sets. Operation text and independent reference updates."""

from run import ROOT, batch, random, sys

sys.path.insert(0, str(ROOT.parent))
from formats.d2_hybrids import render_f26_trs_semantic_router
from formats.f31_f36_experimental import render_f34_prolog_horn_clauses

# (initial state, description, update expression). Expressions below are local constants.
FAMILIES = {
    "deck": (
        [],
        [
            ("append x", "s+[x]"),
            ("prepend x", "[x]+s"),
            (
                "remove the first occurrence of x if present",
                "s[:s.index(x)]+s[s.index(x)+1:] if x in s else s",
            ),
            ("reverse the list", "s[::-1]"),
            (
                "rotate left by x modulo length if nonempty",
                "s[x%len(s):]+s[:x%len(s)] if s else s",
            ),
            ("remove all elements smaller than x", "[i for i in s if i>=x]"),
            (
                "retain only the first occurrence of each value in order",
                "list(dict.fromkeys(s))",
            ),
            ("sort by distance from x, ties stable", "sorted(s,key=lambda i:abs(i-x))"),
            ("keep the first abs(x) elements", "s[:abs(x)]"),
            ("insert x at index len(s)//2", "s[:len(s)//2]+[x]+s[len(s)//2:]"),
            ("replace each element i with x-i", "[x-i for i in s]"),
            (
                "remove adjacent duplicates, leaving one per run",
                "[i for j,i in enumerate(s) if not j or s[j-1]!=i]",
            ),
        ],
    ),
    "register": (
        (0, 1),
        [
            ("add x to the first coordinate", "(a+x,b)"),
            ("swap coordinates", "(b,a)"),
            ("subtract x from the second", "(a,b-x)"),
            ("sort the pair ascending", "(min(a,b),max(a,b))"),
            ("set both coordinates to x", "(x,x)"),
            ("if first is smaller than x, negate the second", "(a,-b if a<x else b)"),
            ("replace the first by its remainder modulo abs(x)+1", "(a%(abs(x)+1),b)"),
            ("replace both by their absolute distances from x", "(abs(a-x),abs(b-x))"),
            ("replace pair by (sum, first minus second)", "(a+b,a-b)"),
            ("if sum is odd swap the pair", "(b,a) if (a+b)%2 else s"),
            (
                "clamp each coordinate to [-abs(x),abs(x)]",
                "tuple(max(-abs(x),min(abs(x),i)) for i in s)",
            ),
            (
                "replace the larger coordinate with x, first on tie",
                "(x,b) if a>=b else (a,x)",
            ),
        ],
    ),
    "lights": (
        set(),
        [
            ("insert x", "s|{x}"),
            ("discard x", "s-{x}"),
            ("toggle membership of -x", "s^{-x}"),
            ("keep only positive values", "{i for i in s if i>0}"),
            ("reflect each element about x", "{2*x-i for i in s}"),
            (
                "insert all integers between zero and x inclusive",
                "s|set(range(min(0,x),max(0,x)+1))",
            ),
            (
                "discard the closest value to x, smaller wins ties, if nonempty",
                "s-{min(s,key=lambda i:(abs(i-x),i))} if s else s",
            ),
            (
                "retain only values with same parity as x",
                "{i for i in s if (i-x)%2==0}",
            ),
            ("add x to every element", "{i+x for i in s}"),
            ("replace each element with its absolute value", "{abs(i) for i in s}"),
            (
                "toggle each integer from -abs(x) to abs(x) inclusive",
                "s^set(range(-abs(x),abs(x)+1))",
            ),
            (
                "keep just the largest abs(x) values",
                "set(sorted(s,reverse=True)[:abs(x)])",
            ),
        ],
    ),
    "buffer": (
        "",
        [
            ("append decimal abs(x)", "s+str(abs(x))"),
            ("drop the leftmost digit if any", "s[1:]"),
            ("reverse the string", "s[::-1]"),
            ("prepend decimal abs(x)", "str(abs(x))+s"),
            ("drop all copies of digit abs(x)", 's.replace(str(abs(x)),"")'),
            ("sort digits descending", '"".join(sorted(s,reverse=True))'),
            ("keep only digits at even zero-based indices", "s[::2]"),
            ("append the current length in decimal", "s+str(len(s))"),
            (
                "replace each digit d by (d+x) modulo ten",
                '"".join(str((int(d)+x)%10) for d in s)',
            ),
            ("strip leading zeros", 's.lstrip("0")'),
            (
                "swap letter-free digit pairs at indices (0,1),(2,3), etc., leaving an unmatched tail",
                '"".join(s[i:i+2][::-1] for i in range(0,len(s),2))',
            ),
            ("keep the last abs(x) digits, empty for zero", 's[-abs(x):] if x else ""'),
        ],
    ),
    "counts": (
        {},
        [
            ("increment count at key x, starting from zero", "{**s,x:s.get(x,0)+1}"),
            ("delete key x if present", "{k:v for k,v in s.items() if k!=x}"),
            (
                "increment count at key -x by two, starting from zero",
                "{**s,-x:s.get(-x,0)+2}",
            ),
            (
                "drop keys whose count is below abs(x)",
                "{k:v for k,v in s.items() if v>=abs(x)}",
            ),
            (
                "decrement all counts and drop zeros",
                "{k:v-1 for k,v in s.items() if v>1}",
            ),
            ("multiply each key by -1", "{-k:v for k,v in s.items()}"),
            (
                "remove key with greatest count, ties smallest key, if any",
                "{k:v for k,v in s.items() if k!=min(s,key=lambda i:(-s[i],i))}",
            ),
            (
                "set count at key x to current number of keys plus one",
                "{**s,x:len(s)+1}",
            ),
            ("add x to all keys", "{k+x:v for k,v in s.items()}"),
            ("cap counts at abs(x)+1", "{k:min(v,abs(x)+1) for k,v in s.items()}"),
            ("delete even keys", "{k:v for k,v in s.items() if k%2}"),
            (
                "replace with a single key x holding sum of counts, or empty if empty",
                "{x:sum(s.values())} if s else {}",
            ),
        ],
    ),
    "credit": (
        0,
        [
            ("add x", "s+x"),
            ("subtract twice x", "s-2*x"),
            ("negate if balance exceeds x", "-s if s>x else s"),
            ("set balance to the larger of balance and x", "max(s,x)"),
            ("set to absolute difference from x", "abs(s-x)"),
            ("multiply by x", "s*x"),
            ("floor divide by abs(x)+1", "s//(abs(x)+1)"),
            ("set balance to zero if negative", "max(0,s)"),
            (
                "add sum of decimal digits of absolute balance",
                "s+sum(map(int,str(abs(s))))",
            ),
            ("round down to multiple of abs(x)+1", "s-s%(abs(x)+1)"),
            ("set to x if even, otherwise double", "x if s%2==0 else 2*s"),
            ("subtract sign of balance", "s-(s>0)+(s<0)"),
        ],
    ),
}


def panel(name, n):
    init, rules = FAMILIES[name]
    goal = f"Simulate a {name} state s initially {init!r}. For each event in sequence apply its one matching command to the current state and record a snapshot after that command. Unmentioned state is preserved."
    inputs = {"events": f"list of (op, x) integer tuples, 1 <= op <= {n}, -9 <= x <= 9"}
    output = "list of independent snapshots in event order, same state type as initial"
    spec = {
        "goal": goal,
        "inputs": inputs,
        "outputs": output,
        "rules": [
            {"id": f"R{i}", "cond": f"op equals {i}", "act": text}
            for i, (text, _) in enumerate(rules[:n], 1)
        ],
        "invariants": [],
        "edge_cases": ["empty events returns []"],
        "forbidden": ["mutating events"],
        "complexity": "no additional constraint",
        "examples": [],
    }
    sig = f"def simulate_{name}(events: list[tuple[int,int]]) -> list:"
    task = {"signature": sig, "canonical": spec, "category": "algo"}
    prose = (
        f"Implement {sig} {goal} Input events is a {inputs['events']}. Return a {output}. "
        + " ".join(f"If {r['cond']}, {r['act']}." for r in spec["rules"])
        + " Empty events returns []. Do not mutate events. No additional complexity constraint."
    )
    rng = random.Random(48)
    tests = []
    for count in [0, 1, 2, 5] + [36] * 25:
        events = [(rng.randint(1, n), rng.randint(-9, 9)) for _ in range(count)]
        ans = []
        s = init
        for op, x in events:
            s = eval(
                rules[op - 1][1],
                {
                    "s": s,
                    "x": x,
                    "a": s[0] if name == "register" else None,
                    "b": s[1] if name == "register" else None,
                },
            )
            ans.append(s)
        tests.append(
            f"ev={events!r}\nactual=simulate_{name}(ev)\nassert ev=={events!r} and actual=={ans!r}"
        )
    for arm, renderer in [
        ("F26", render_f26_trs_semantic_router),
        ("F34", render_f34_prolog_horn_clauses),
        ("P", None),
    ]:
        p = "\n\n".join(renderer(task)) if renderer else prose
        yield f"{name}_{n}", arm, p, "\n".join(tests), True
        if n == 8 and renderer:
            yield f"{name}_{n}", arm + "_default", p, "\n".join(tests), False


def jobs():
    for name in FAMILIES:
        for n in [4, 8, 12]:
            yield from panel(name, n)


if __name__ == "__main__":
    batch(list(jobs()), 6)
