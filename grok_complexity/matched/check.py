from run_matched import HERE, jobs, pairs, check
from grok_complexity import verify


def validate():
    check()

    def matched_stress():
        for name, domain, n, indices in pairs():
            for dep in (0, 1):
                yield f"{name}{dep}_{n}", verify.stress(domain, indices, dep)

    # Supply the new prefix and mode assignments to the same grade checks.
    verify.validate(HERE, jobs, dict(matched_stress()))


if __name__ == "__main__":
    validate()
