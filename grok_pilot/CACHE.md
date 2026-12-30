## Archived Poly8 sensitivity to cache accounting

These are estimates assuming the archived CLI counted cache reads separately, as the new CLI does. The original runner constructed its own total, so the original provider total is unavailable. Use equal task weights, then compare F26 versus prose.

| Tier | Input change incl. cache | Input + output change excl. cache | Input + output change incl. cache |
|---|---|---|---|
| Grok-4.6-Low | +261.7 | +0.60% | +0.70% |
| Grok-4.6-Medium | +260.5 | -2.74% | -2.36% |
| Grok-4.7-Low | +260.3 | -8.55% | -3.24% |
| Grok-4.7-Medium | +260.3 | -11.24% | -7.84% |

## How broadly did reasoning savings occur?

These post hoc checks compare F26 with prose using task means. Joint passes require all four trials to pass. Trimming drops the three largest absolute token savings within each tier. Both filters select on outcomes, so use them only to assess sensitivity. Non-reasoning output is reported output minus reasoning.

| Tier | Tasks using less reasoning | Overall | Without TypeScript and Bash | Joint passes | Trimmed | Non-reasoning output, prose → F26 |
|---|---|---|---|---|---|---|
| Grok-4.6-Low | 12/48 | -62.67% | -15.10% | +28.27% (34 tasks) | +34.52% | 973.4 → 942.4 |
| Grok-4.6-Medium | 33/48 | -28.72% | -22.49% | -28.03% (38 tasks) | -21.26% | 971.7 → 971.5 |
| Grok-4.7-Low | 38/48 | -26.13% | -19.66% | -25.18% (43 tasks) | -21.99% | 982.9 → 958.0 |
| Grok-4.7-Medium | 40/48 | -23.87% | -19.15% | -23.10% (42 tasks) | -18.47% | 1,045.9 → 995.3 |

On Grok 4.7 Medium, reasoning accounted for about 98.5% of the output reduction. On 4.6 Low, just 12 tasks used less reasoning. Dropping the three largest savings reverses the sign of the average effect.
