"""README figure: the primary backtest's Q5 − Q1 spread for each annual cohort.

Writes reports/figures/gate3_spread_by_year.svg as plain SVG (no plotting library,
no file metadata). Light and dark colours switch with the viewer's colour scheme.
It recomputes the logged primary configuration and refuses to write the figure if
the result differs from the last logged run, so the chart cannot drift from the
reports.

Usage: python -m edgar_engine.readme_chart
"""
from __future__ import annotations

import math
import sys
from html import escape

from . import config

OUT = config.REPORTS_DIR / "figures" / "gate3_spread_by_year.svg"

W, H = 720, 360
LEFT, RIGHT, TOP, BOTTOM = 64, 24, 72, 48

STYLE = """
.bg{fill:#fcfcfb}.t1{fill:#0b0b0b}.t2{fill:#52514e}.grid{stroke:#e4e3df}.zero{stroke:#52514e}
.pos{fill:#2a78d6}.neg{fill:#e34948}.mean{stroke:#52514e}
@media (prefers-color-scheme: dark){
.bg{fill:#1a1a19}.t1{fill:#f0efec}.t2{fill:#c3c2b7}.grid{stroke:#383835}.zero{stroke:#c3c2b7}
.pos{fill:#3987e5}.neg{fill:#e66767}.mean{stroke:#c3c2b7}}
text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
"""


def _bar_path(x: float, y0: float, y1: float, w: float, r: float = 4) -> str:
    """Bar from the baseline y0 to the data end y1, rounded only at the data end."""
    top, bottom = min(y0, y1), max(y0, y1)
    r = min(r, w / 2, bottom - top)
    if y1 < y0:   # positive bar: round the top corners
        return (f"M{x:.1f},{bottom:.1f}V{top + r:.1f}Q{x:.1f},{top:.1f} {x + r:.1f},{top:.1f}"
                f"H{x + w - r:.1f}Q{x + w:.1f},{top:.1f} {x + w:.1f},{top + r:.1f}V{bottom:.1f}Z")
    return (f"M{x:.1f},{top:.1f}V{bottom - r:.1f}Q{x:.1f},{bottom:.1f} {x + r:.1f},{bottom:.1f}"
            f"H{x + w - r:.1f}Q{x + w:.1f},{bottom:.1f} {x + w:.1f},{bottom - r:.1f}V{top:.1f}Z")


def render(years: list[str], spreads: list[float], mean: float, t: float, hit: float) -> str:
    lo = min(-0.20, math.floor(min(spreads) / 0.05) * 0.05)
    hi = max(0.15, math.ceil(max(spreads) / 0.05) * 0.05)
    ph, pw = H - TOP - BOTTOM, W - LEFT - RIGHT
    y = lambda v: TOP + (hi - v) / (hi - lo) * ph
    slot = pw / len(years)
    bw = slot * 0.62
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'role="img" aria-labelledby="title desc">',
           '<title id="title">Primary backtest: Q5 minus Q1 spread by annual cohort</title>',
           f'<desc id="desc">Mean {mean:+.1%} a year, t = {t:.2f}, positive in {hit:.0%} of '
           f'{len(years)} cohorts. ' + "; ".join(f"{yr}: {s:+.1%}" for yr, s in zip(years, spreads))
           + '</desc>', f"<style>{STYLE}</style>",
           f'<rect class="bg" width="{W}" height="{H}" rx="8"/>',
           f'<text class="t1" x="{LEFT}" y="28" font-size="16" font-weight="600">Cheap stocks did not '
           'beat expensive ones</text>',
           f'<text class="t2" x="{LEFT}" y="50" font-size="13">12-month excess return of the most '
           'undervalued fifth (DCF gap) minus the most overvalued fifth, by 1 July cohort</text>']
    v = lo
    while v <= hi + 1e-9:
        cls = "zero" if abs(v) < 1e-9 else "grid"
        out.append(f'<line class="{cls}" x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v):.1f}" y2="{y(v):.1f}" '
                   f'stroke-width="1"/>')
        label = "0%" if cls == "zero" else f"{v:+.0%}"
        out.append(f'<text class="t2" x="{LEFT - 8}" y="{y(v) + 4:.1f}" font-size="11" '
                   f'text-anchor="end">{label}</text>')
        v += 0.05
    for i, (yr, s) in enumerate(zip(years, spreads)):
        x = LEFT + i * slot + (slot - bw) / 2
        cls = "pos" if s > 0 else "neg"
        out.append(f'<path class="{cls}" d="{_bar_path(x, y(0), y(s), bw)}"><title>{escape(yr)}: '
                   f'{s:+.1%}</title></path>')
        out.append(f'<text class="t2" x="{x + bw / 2:.1f}" y="{H - BOTTOM + 18}" font-size="11" '
                   f'text-anchor="middle">{escape(yr)}</text>')
    ym = y(mean)
    out.append(f'<line class="mean" x1="{LEFT}" x2="{W - RIGHT}" y1="{ym:.1f}" y2="{ym:.1f}" '
               'stroke-width="1.5" stroke-dasharray="5 4"/>')
    out.append(f'<text class="t1" x="{W - RIGHT}" y="{H - 10}" font-size="12" text-anchor="end">'
               f'Dashed line: mean {mean:+.1%} a year · t = {t:.2f} · positive in {hit:.0%} of years</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main() -> int:
    from . import app_data as D
    from . import backtest as B
    r = B.run_config(B.PREREGISTERED[0], B.load_data())
    s = r["summary"]
    if not D.matches_log(s, D.latest_logged_summary(B.PREREGISTERED[0].name, D.logged_runs())):
        print("Recomputed result differs from the last logged run; rerun the backtest first.")
        return 1
    per = r["per_cohort"]
    per = per[per["skipped"] == ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render([d[:4] for d in per["R"]], per["spread"].tolist(), s["mean_spread"],
                          s["t_spread"], s["hit_rate"]))
    print(f"wrote {OUT.relative_to(config.PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
