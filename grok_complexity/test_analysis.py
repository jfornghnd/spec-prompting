"""Offline numerical checks using synthetic quantities only."""

import unittest
import numpy as np
from analyze import holm, summarize


class Tests(unittest.TestCase):
    def test_holm(self):
        np.testing.assert_allclose(
            holm([0.08, 0.001, 0.03, 0.6]), [0.16, 0.004, 0.09, 0.6]
        )

    def test_contrasts(self):
        rng = np.random.default_rng(11)
        dependent = np.arange(96) % 2 == 0
        logs = rng.normal(7, 0.4, (96, 3, 3))
        baseline = summarize(logs, dependent)
        # Apply exactly a twofold multiplier to F34 at eight rules only for dependent draws.
        logs[dependent, 1, 2] += np.log(2)
        after = summarize(logs, dependent)
        change = [b["effect"] - a["effect"] for a, b in zip(baseline, after)]
        np.testing.assert_allclose(
            change, np.log(2) * np.array([0, 1 / 6, 1 / 6, 0, 0.5, 0, 1]), atol=1e-12
        )
        # A shared increase in all arms at one level must cancel from relative effects.
        logs[:, 1, :] += 7
        shared = summarize(logs, dependent)
        np.testing.assert_allclose(
            [v["effect"] for v in shared], [v["effect"] for v in after]
        )


if __name__ == "__main__":
    unittest.main()
