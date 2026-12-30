import sys
from pathlib import Path
import random
from itertools import product

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tasks
import collect


def pairs():
    rng = random.Random(780395)
    seen = {(d, tuple(idx[:n])) for _, d, _, idx in tasks.designs() for n in (4, 8, 12)}
    for domain, n in product(tasks.LIB, (4, 8, 12)):
        for j in range(16):
            while True:
                ids = rng.sample(range(len(tasks.LIB[domain][0])), n)
                key = (domain, tuple(ids))
                if key not in seen:
                    seen.add(key)
                    break
            yield f"{domain}{n}x{j:02d}", domain, n, ids


def jobs():
    for name, domain, n, ids in pairs():
        for dep in [False, True]:
            yield from tasks.jobset((name + str(int(dep)), domain, dep, ids), n)


def check():
    xs = list(jobs())
    assert len(set(j[2] for j in xs)) == len(xs) == 864
    for i in range(0, len(xs), 6):
        for j in range(i, i + 3):
            a = xs[j][2].replace(
                "Each command takes the original seed as its input, independently of previous results.",
                "Each command takes the previous result as its input, starting with seed.",
            )
            assert a == xs[j + 3][2]
            assert xs[j][3] != xs[j + 3][3]
    print("144 matched sets verified")


if __name__ == "__main__":
    check()
    if "--collect" in sys.argv:
        collect.ROOT = HERE
        collect.jobs = jobs
        collect.collect()
