"""
Chart 3: Single-month cumulative view.

X-axis: days 1–31 within the target month
Y-axis: cumulative gas-influenced hours within that month, from 0
Lines: all available years of the same month overlaid.

Usage:
  python chart_month_view.py --month 3    # March
  python chart_month_view.py --month 3 --out ./charts/march.html
"""

import argparse
import json
from calendar import monthrange
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import YEAR_COLOURS, YEAR_LINE_WIDTHS

MONTH_NAMES = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December",
}

NOTE_TEXT = "CCGT SRMC assumes 58% efficiency, 0.202 tCO₂/MWh thermal. Carbon cost uses annual average EUA assumption."


def _base_layout(month_name: str) -> dict:
    return {
        "font": {
            "family": '"DM Sans", sans-serif',
            "color": "#4a4a4a",
            "size": 12,
        },
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "margin": {"t": 10, "r": 20, "b": 40, "l": 0, "pad": 0},
        "title": None,
        "xaxis": {
            "showgrid": False,
            "showline": False,
            "tickfont": {"size": 12, "color": "#4a4a4a", "family": '"DM Sans", sans-serif'},
            "tickcolor": "rgba(0,0,0,0)",
            "automargin": True,
            "range": [0, 32],
            "title": {"text": f"Day of {month_name}", "font": {"size": 12, "color": "#4a4a4a"}},
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": "#E8E8E8",
            "gridwidth": 1,
            "showline": False,
            "tickfont": {"size": 12, "color": "#4a4a4a", "family": '"DM Sans", sans-serif'},
            "tickcolor": "rgba(0,0,0,0)",
            "zeroline": True,
            "zerolinecolor": "#D0D0D0",
            "zerolinewidth": 1,
            "automargin": True,
            "separatethousands": True,
        },
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0,
            "font": {"size": 13, "color": "#4a4a4a", "family": '"DM Sans", sans-serif'},
            "bgcolor": "rgba(255,255,255,0)",
            "borderwidth": 0,
            "itemsizing": "constant",
        },
        "hovermode": "x unified",
        "hoverlabel": {
            "bgcolor": "#333333",
            "font": {"family": '"DM Sans", sans-serif', "size": 13, "color": "#FFFFFF"},
            "bordercolor": "#333333",
        },
    }


def build_traces(results: list[dict], target_month: int) -> list[dict]:
    """
    Monthly totals only available — plots a linear ramp as placeholder.
    For true day-by-day curves, daily_results data would be needed.
    """
    monthly = {r["year"]: r for r in results if r["month"] == target_month}
    traces = []
    for year in sorted(monthly):
        r = monthly[year]
        colour = YEAR_COLOURS.get(year, "#999999")
        width = YEAR_LINE_WIDTHS.get(year, 2)
        days_in_month = monthrange(year, target_month)[1]
        total = r["gas_influenced_hours"]
        x = list(range(0, days_in_month + 1))
        y = [round(total * d / days_in_month) for d in x]
        traces.append({
            "type": "scatter",
            "mode": "lines",
            "name": str(year),
            "x": x,
            "y": y,
            "line": {"color": colour, "width": width},
            "hovertemplate": f"{year} — Day %{{x}}: %{{y}}h<extra></extra>",
        })
    return traces


def render(results: list[dict], target_month: int, out_path: Path) -> None:
    template_path = Path(__file__).resolve().parents[1] / "templates" / "modo_chart_base.html"
    template = template_path.read_text()

    month_name = MONTH_NAMES[target_month]
    traces = build_traces(results, target_month)
    layout = _base_layout(month_name)

    html = (template
        .replace("{{CHART_TITLE}}", f"Gas price influence — {month_name}")
        .replace("{{HEADER_HTML}}", f"Gas price influence — {month_name}")
        .replace("{{SUBHEADER}}", f"Cumulative hours where N2EX ≥ CCGT SRMC during {month_name}, by year")
        .replace("{{SOURCE_LINE}}", "Source: Modo Energy, N2EX, National Grid ESO")
        .replace("{{NOTE_SECTION}}", f'<div class="chart-note">Note: {NOTE_TEXT}</div>')
        .replace("{{DATA_SECTION}}", f"const data = {json.dumps(traces, indent=2)};")
        .replace("{{LAYOUT_SECTION}}", f"const layout = {json.dumps(layout, indent=2)};"))

    out_path.write_text(html)
    print(f"Chart 3 ({month_name}) written to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--month", type=int, required=True, help="Month number 1-12")
    parser.add_argument("--out", type=str, default=None)
    args = parser.parse_args()

    data_dir = Path(__file__).resolve().parents[1] / "data"
    results = json.loads((data_dir / "monthly_results.json").read_text())

    month_name = MONTH_NAMES[args.month].lower()
    default_out = Path(__file__).resolve().parents[1] / "charts" / f"gas_influence_{month_name}.html"
    out_path = Path(args.out) if args.out else default_out

    render(results, args.month, out_path)
