"""
Chart 1: Monthly % of hours gas-influenced, one line per year.

X-axis: Jan–Dec (categorical)
Y-axis: % gas-influenced, range 50–100
One line per year, 2026 slightly thicker, markers on all lines.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import YEAR_COLOURS, YEAR_LINE_WIDTHS

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

NOTE_TEXT = "CCGT SRMC assumes 58% efficiency, 0.202 tCO₂/MWh thermal. Carbon cost uses annual average EUA assumption."


def _base_layout() -> dict:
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
            "categoryorder": "array",
            "categoryarray": MONTHS,
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": "#E8E8E8",
            "gridwidth": 1,
            "showline": False,
            "tickfont": {"size": 12, "color": "#4a4a4a", "family": '"DM Sans", sans-serif'},
            "tickcolor": "rgba(0,0,0,0)",
            "zeroline": False,
            "automargin": True,
            "ticksuffix": "%",
            "range": [50, 100],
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
            "traceorder": "normal",
        },
        "hovermode": "x unified",
        "hoverlabel": {
            "bgcolor": "#333333",
            "font": {"family": '"DM Sans", sans-serif', "size": 13, "color": "#FFFFFF"},
            "bordercolor": "#333333",
        },
    }


def build_traces(results: list[dict]) -> list[dict]:
    by_year: dict[int, dict[int, float]] = {}
    for r in results:
        by_year.setdefault(r["year"], {})[r["month"]] = r["pct_gas_influenced"]

    traces = []
    for year in sorted(by_year):
        colour = YEAR_COLOURS.get(year, "#999999")
        width = YEAR_LINE_WIDTHS.get(year, 2)
        month_data = by_year[year]
        x = [MONTHS[m - 1] for m in sorted(month_data)]
        y = [month_data[m] for m in sorted(month_data)]
        traces.append({
            "type": "scatter",
            "mode": "lines+markers",
            "name": str(year),
            "x": x,
            "y": y,
            "line": {"color": colour, "width": width},
            "marker": {"color": colour, "size": 6},
            "hovertemplate": f"{year}: %{{y:.1f}}%<extra></extra>",
        })
    return traces


def render(results: list[dict], out_path: Path) -> None:
    template_path = Path(__file__).resolve().parents[1] / "templates" / "modo_chart_base.html"
    template = template_path.read_text()

    traces = build_traces(results)
    layout = _base_layout()

    html = (template
        .replace("{{CHART_TITLE}}", "Gas price influence on N2EX day-ahead power prices")
        .replace("{{HEADER_HTML}}", "Gas price influence on N2EX day-ahead power prices")
        .replace("{{SUBHEADER}}", "% of hours where N2EX price ≥ CCGT short-run marginal cost, by month")
        .replace("{{SOURCE_LINE}}", "Source: Modo Energy, N2EX, National Grid ESO")
        .replace("{{NOTE_SECTION}}", f'<div class="chart-note">Note: {NOTE_TEXT}</div>')
        .replace("{{DATA_SECTION}}", f"const data = {json.dumps(traces, indent=2)};")
        .replace("{{LAYOUT_SECTION}}", f"const layout = {json.dumps(layout, indent=2)};"))

    out_path.write_text(html)
    print(f"Chart 1 written to {out_path}")


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parents[1] / "data"
    results = json.loads((data_dir / "monthly_results.json").read_text())
    render(results, Path(__file__).resolve().parents[1] / "charts" / "gas_influence_monthly_pct.html")
