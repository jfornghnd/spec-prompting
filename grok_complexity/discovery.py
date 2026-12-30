"""Reproduce the two post hoc questions that motivated the fresh matched design."""

from analyze import ARMS, PAIRS, csvfile, measures, pct
from tasks import designs
from scipy import stats
import numpy as np


def main():
    y = np.log1p(np.array([r["thinking"] for r in measures()]).reshape(-1, 3, 3))
    dep = np.array([d for _, _, d, _ in designs()])
    rows = []
    for a, b in PAIRS:
        d = y[:, :, a] - y[:, :, b]
        z = d.mean(1)
        t = stats.ttest_ind(z[dep], z[~dep], equal_var=False)
        rows.append(
            {
                "first": ARMS[a],
                "second": ARMS[b],
                "independent": pct(z[~dep].mean()),
                "dependent": pct(z[dep].mean()),
                "shift": pct(z[dep].mean() - z[~dep].mean()),
                "nominal_p": t.pvalue,
                "high_to_low": pct((d[:, 2] - d[:, 0]).mean()),
                "high_to_low_p": stats.ttest_rel(d[:, 2], d[:, 0]).pvalue,
            }
        )
    csvfile("exploratory.csv", rows)


if __name__ == "__main__":
    main()
