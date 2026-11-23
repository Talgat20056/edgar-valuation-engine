# Gate 3 – Log of every backtest run

Every configuration that was run, in order, including reruns after fixes. Built from `gate3_runs.jsonl`. No parameter was changed to improve a result. Three configurations are pre-registered; one sector-neutral variant was added after the first results as an explicitly exploratory check and is never used for the verdict.

| # | Time (UTC) | Commit | Test | Note | Cohorts | Spread | t | Hit rate | Spread, cohorts before 2018 | Spread, cohorts from 2018 |
|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | 2026-11-22T20:31:50+00:00 | 6119f24 | primary_dcf_annual | first run of the pre-registered design | 13 | -1.3% | -0.37 | 46% | +0.6% | -2.4% |
| 2 | 2026-11-22T20:31:50+00:00 | 6119f24 | secondary_comps_annual | first run of the pre-registered design | 14 | -10.5% | -1.99 | 21% | -16.8% | -5.8% |
| 3 | 2026-11-22T20:31:50+00:00 | 6119f24 | robust_dcf_quarterly_ttm | first run of the pre-registered design | 51 | -2.5% | -1.11 | 37% | -1.5% | -3.1% |
| 4 | 2026-11-22T20:33:13+00:00 | 6119f24 | primary_dcf_annual | bug fix: row available_date was the latest item filing date, delaying 34% of rows; now rows are as originally reported in their own filing | 13 | -3.3% | -1.63 | 38% | -2.5% | -3.9% |
| 5 | 2026-11-22T20:33:13+00:00 | 6119f24 | secondary_comps_annual | bug fix: row available_date was the latest item filing date, delaying 34% of rows; now rows are as originally reported in their own filing | 16 | -12.0% | -2.55 | 31% | -13.9% | -10.1% |
| 6 | 2026-11-22T20:33:13+00:00 | 6119f24 | robust_dcf_quarterly_ttm | bug fix: row available_date was the latest item filing date, delaying 34% of rows; now rows are as originally reported in their own filing | 50 | -4.3% | -2.28 | 32% | -5.2% | -3.8% |
| 7 | 2026-11-22T20:34:15+00:00 | 6119f24 | primary_dcf_annual | adds exploratory sector-neutral variant (post-hoc); pre-registered configs unchanged | 13 | -3.3% | -1.63 | 38% | -2.5% | -3.9% |
| 8 | 2026-11-22T20:34:15+00:00 | 6119f24 | secondary_comps_annual | adds exploratory sector-neutral variant (post-hoc); pre-registered configs unchanged | 16 | -12.0% | -2.55 | 31% | -13.9% | -10.1% |
| 9 | 2026-11-22T20:34:15+00:00 | 6119f24 | robust_dcf_quarterly_ttm | adds exploratory sector-neutral variant (post-hoc); pre-registered configs unchanged | 50 | -4.3% | -2.28 | 32% | -5.2% | -3.8% |
| 10 | 2026-11-22T20:34:15+00:00 | 6119f24 | exploratory_dcf_annual_sector_neutral | adds exploratory sector-neutral variant (post-hoc); pre-registered configs unchanged | 13 | -3.7% | -1.54 | 23% | -2.8% | -4.4% |
| 11 | 2026-11-22T20:34:40+00:00 | 6119f24 | primary_dcf_annual | fix: rank IC of the sector-neutral variant now uses the sector-relative gap; constant-input Spearman returns n/a | 13 | -3.3% | -1.63 | 38% | -2.5% | -3.9% |
| 12 | 2026-11-22T20:34:40+00:00 | 6119f24 | secondary_comps_annual | fix: rank IC of the sector-neutral variant now uses the sector-relative gap; constant-input Spearman returns n/a | 16 | -12.0% | -2.55 | 31% | -13.9% | -10.1% |
| 13 | 2026-11-22T20:34:40+00:00 | 6119f24 | robust_dcf_quarterly_ttm | fix: rank IC of the sector-neutral variant now uses the sector-relative gap; constant-input Spearman returns n/a | 50 | -4.3% | -2.28 | 32% | -5.2% | -3.8% |
| 14 | 2026-11-22T20:34:40+00:00 | 6119f24 | exploratory_dcf_annual_sector_neutral | fix: rank IC of the sector-neutral variant now uses the sector-relative gap; constant-input Spearman returns n/a | 13 | -3.7% | -1.54 | 23% | -2.8% | -4.4% |

Parameters of each configuration are stored in full in `gate3_runs.jsonl`.

**Commit hashes.** The Commit column is as recorded at run time. The repository history was later rewritten (timestamps set to UTC, Yahoo figures removed from the Gate 2 spot-check report, a local settings file dropped); no code changed. Recorded hash → hash today: `6119f24` → `b00d254`.
