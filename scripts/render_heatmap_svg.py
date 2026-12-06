#!/usr/bin/env python3
"""
Render data/contributions.json as an editorial 3D isometric contribution card SVG
(lowlighter/metrics isocalendar style).
Canvas width: 860px.
"""
import datetime
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_INP = os.path.join(HERE, "..", "data", "contributions.json")
DEFAULT_OUT = os.path.join(HERE, "..", "contrib-heatmap.svg")

# 3D isometric face shading per contribution level: empty -> neon peak
TOP_COLORS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353", "#69f0a0"]
LEFT_COLORS = ["#11151b", "#09301d", "#004f24", "#1b7c2f", "#27a53f", "#45c47a"]
RIGHT_COLORS = ["#0d1016", "#072416", "#003d1b", "#145e23", "#1d8532", "#31995d"]

CANVAS_W = 860
PAD = 28

# Shallow isometric projection tailored to fit ~53 weeks symmetrically in 860px
STEP_WX, STEP_WY = 13.2, 3.2
STEP_DX, STEP_DY = -9.6, 4.6
BAR_DX, BAR_DY = 7.2, 3.4
MIN_H = 3.0
MAX_H = 52.0

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

COL_T = 0.014
ROW_T = 0.036
CELL_DUR = 0.38


def level_for(count: int) -> int:
    if count == 0:
        return 0
    if count <= 5:
        return 1
    if count <= 15:
        return 2
    if count <= 30:
        return 3
    if count <= 50:
        return 4
    return 5


def build_grid(days):
    if not days:
        return []
    first = datetime.date.fromisoformat(days[0]["date"])
    lead_pad = (first.weekday() + 1) % 7  # sunday=0
    grid = []
    col = [None] * lead_pad
    for d in days:
        date = datetime.date.fromisoformat(d["date"])
        weekday = (date.weekday() + 1) % 7
        while len(col) < weekday:
            col.append(None)
        count = d.get("count", 0)
        level = d.get("level", level_for(count))
        col.append((d["date"], count, level))
        if len(col) == 7:
            grid.append(col)
            col = []
    if col:
        while len(col) < 7:
            col.append(None)
        grid.append(col)
    return grid


def bar_height(count: int, max_count: int) -> float:
    if count <= 0 or max_count <= 0:
        return MIN_H
    ratio = math.log1p(count) / math.log1p(max_count)
    return 6.0 + (MAX_H - 6.0) * (ratio ** 1.1)


def iso_column(cx: float, cy: float, h: float, lvl: int, delay: float, tooltip: str) -> str:
    lvl = max(0, min(len(TOP_COLORS) - 1, lvl))
    ty = cy - h
    p_top = f"{cx:.1f},{ty-BAR_DY:.1f} {cx+BAR_DX:.1f},{ty:.1f} {cx:.1f},{ty+BAR_DY:.1f} {cx-BAR_DX:.1f},{ty:.1f}"
    p_left = f"{cx-BAR_DX:.1f},{ty:.1f} {cx:.1f},{ty+BAR_DY:.1f} {cx:.1f},{cy+BAR_DY:.1f} {cx-BAR_DX:.1f},{cy:.1f}"
    p_right = f"{cx:.1f},{ty+BAR_DY:.1f} {cx+BAR_DX:.1f},{ty:.1f} {cx+BAR_DX:.1f},{cy:.1f} {cx:.1f},{cy+BAR_DY:.1f}"
    stroke = ' stroke="#21262d" stroke-width="0.45"' if lvl == 0 else ""
    return (
        f'<g class="c" style="animation-delay:{delay:.3f}s">'
        f'<title>{tooltip}</title>'
        f'<polygon points="{p_left}" fill="{LEFT_COLORS[lvl]}"{stroke}/>'
        f'<polygon points="{p_right}" fill="{RIGHT_COLORS[lvl]}"{stroke}/>'
        f'<polygon points="{p_top}" fill="{TOP_COLORS[lvl]}"{stroke}/>'
        f'</g>'
    )


def render_heatmap(data, out_path=DEFAULT_OUT, user=None):
    days = data.get("days", [])
    grid = build_grid(days)
    n_cols = len(grid) if grid else 53
    max_count = max((d.get("count", 0) for d in days), default=1) or 1

    # Symmetrical horizontal centering inside CANVAS_W
    x_min_rel = 6 * STEP_DX - BAR_DX
    x_max_rel = (n_cols - 1) * STEP_WX + BAR_DX
    ox = (CANVAS_W - (x_min_rel + x_max_rel)) / 2.0
    oy = 126.0

    # Month labels placed along the unobstructed front-bottom edge
    month_labels = []
    seen_months = set()
    for ci, column in enumerate(grid):
        for cell in column:
            if cell is None:
                continue
            date = datetime.date.fromisoformat(cell[0])
            key = (date.year, date.month)
            if key not in seen_months and date.day <= 7:
                seen_months.add(key)
                month_labels.append((ci, date.strftime("%b")))
            break

    front_y_max = oy + (n_cols - 1) * STEP_WY + 6 * STEP_DY + BAR_DY
    sep_y = max(356, int(round(front_y_max + 32)))
    canvas_h = sep_y + 84

    css = f"""
@keyframes cell {{
  0%   {{ opacity: 0; transform: translateY(-8px); }}
  100% {{ opacity: 1; transform: translateY(0); }}
}}
.c {{ opacity: 0; animation: cell {CELL_DUR:.2f}s cubic-bezier(.2,.8,.2,1) both; }}
@media (prefers-reduced-motion: reduce) {{
  .c {{ opacity: 1 !important; transform: none !important; animation: none !important; }}
}}
""".strip()

    rng = data.get("range", {"start": "—", "end": "—"})

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" height="{canvas_h}" '
        f'viewBox="0 0 {CANVAS_W} {canvas_h}">',
        f'<style>{css}</style>',
        '<defs>',
        '<linearGradient id="isoBg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#0d1117"/><stop offset="100%" stop-color="#0a0e14"/>'
        '</linearGradient></defs>',
        f'<rect width="{CANVAS_W}" height="{canvas_h}" rx="14" fill="url(#isoBg)"/>',
        f'<rect x="0.5" y="0.5" width="{CANVAS_W-1}" height="{canvas_h-1}" rx="14" fill="none" stroke="#30363d"/>',
    ]

    # Header bar
    parts.append(
        f'<text x="{PAD}" y="38" fill="#f0f6fc" font-family="{FONT_SANS}" '
        f'font-size="16" font-weight="700">Contribution Activity</text>'
        f'<text x="{PAD}" y="56" fill="#8b949e" font-family="{FONT_MONO}" font-size="11">'
        f'{rng["start"]} &#8594; {rng["end"]} · synced daily</text>'
    )

    # Top-right legend
    leg_end = CANVAS_W - PAD
    parts.append(
        f'<text x="{leg_end}" y="39" fill="#8b949e" font-family="{FONT_SANS}" '
        f'font-size="10.5" text-anchor="end">More</text>'
    )
    swatches_start = leg_end - 32 - len(TOP_COLORS) * 14
    parts.append(
        f'<text x="{swatches_start - 8}" y="39" fill="#8b949e" font-family="{FONT_SANS}" '
        f'font-size="10.5" text-anchor="end">Less</text>'
    )
    lx = swatches_start
    for color in TOP_COLORS:
        parts.append(f'<rect x="{lx}" y="29" width="11" height="11" rx="2.5" fill="{color}"/>')
        lx += 14

    # Weekday labels along left isometric edge (shifted clear of foreground bars)
    for wi, wname in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        wx = ox + wi * STEP_DX - BAR_DX - 26
        wy = oy + wi * STEP_DY + 5
        parts.append(
            f'<text x="{wx:.1f}" y="{wy:.1f}" fill="#8b949e" font-family="{FONT_MONO}" '
            f'font-size="9" text-anchor="end">{wname}</text>'
        )

    # 3D isometric columns in painter's order
    for ci, column in enumerate(grid):
        for ri, cell in enumerate(column):
            if cell is None:
                continue
            date_s, count, lvl = cell
            cx = ox + ci * STEP_WX + ri * STEP_DX
            cy = oy + ci * STEP_WY + ri * STEP_DY
            h = bar_height(count, max_count)
            delay = ci * COL_T + ri * ROW_T
            plural = "s" if count != 1 else ""
            parts.append(iso_column(cx, cy, h, lvl, delay, f"{date_s}: {count} contribution{plural}"))

    # Month labels along bottom-front edge
    for ci, label in month_labels:
        mx = ox + ci * STEP_WX + 6 * STEP_DX
        my = oy + ci * STEP_WY + 6 * STEP_DY + BAR_DY + 15
        parts.append(
            f'<text x="{mx:.1f}" y="{my:.1f}" fill="#8b949e" font-family="{FONT_MONO}" '
            f'font-size="9.5" text-anchor="middle">{label}</text>'
        )

    # Bottom 4-column metric strip
    parts.append(f'<line x1="0" y1="{sep_y}" x2="{CANVAS_W}" y2="{sep_y}" stroke="#21262d"/>')
    for div_x in (215, 430, 645):
        parts.append(f'<line x1="{div_x}" y1="{sep_y+14}" x2="{div_x}" y2="{canvas_h-14}" stroke="#21262d"/>')

    cs = data.get("current_streak", {}).get("length", 0)
    ls = data.get("longest_streak", {}).get("length", 0)
    total = data.get("total_contributions", 0)
    active = data.get("active_days", 0)
    avg = data.get("avg_per_active_day", 0.0)
    best = data.get("best_day", {"count": 0, "date": "—"})

    metrics = [
        (28, f"{total:,}", "Annual contributions", "#39d353"),
        (238, f"{ls} days", f"Longest streak ({cs}d cur)", "#f0f6fc"),
        (453, f"{best['count']:,}", f"Best day ({best['date']})", "#f2cc60"),
        (668, f"{active} days", f"Active ({avg:.1f} / day)", "#58a6ff"),
    ]
    for mx, val, sub, col in metrics:
        parts.append(
            f'<text x="{mx}" y="{sep_y+39}" fill="{col}" font-family="{FONT_MONO}" '
            f'font-size="21" font-weight="700">{val}</text>'
            f'<text x="{mx}" y="{sep_y+60}" fill="#8b949e" font-family="{FONT_SANS}" '
            f'font-size="11">{sub}</text>'
        )

    parts.append("</svg>")
    svg = "".join(parts)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {out_path} ({len(svg)} bytes, {CANVAS_W} x {canvas_h})")
    return out_path


if __name__ == "__main__":
    inp = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INP
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    with open(inp, "r", encoding="utf-8") as f:
        data = json.load(f)
    render_heatmap(data, out)
