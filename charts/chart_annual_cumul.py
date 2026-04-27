"""
Chart 2: Annual cumulative gas-influenced hours.

X-axis: day of year 1–365, labelled with month names at month starts
Y-axis: cumulative count from 0 on Jan 1
One line per year, end-of-line label with year + final count.
2026 line terminates at current date.
"""

import json
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import YEAR_COLOURS, YEAR_LINE_WIDTHS

MONTH_STARTS_DOY = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

NOTE_TEXT = "CCGT SRMC assumes 58% efficiency, 0.202 tCO₂/MWh thermal. Carbon cost uses annual average EUA assumption."


def _doy(year: int, month: int) -> int:
    return (date(year, month, 1) - date(year, 1, 1)).days + 1


def _base_layout(annotations: list[dict]) -> dict:
    return {
        "font": {
            "family": '"DM Sans", sans-serif',
            "color": "#4a4a4a",
            "size": 12,
        },
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "margin": {"t": 10, "r": 80, "b": 40, "l": 0, "pad": 0},
        "title": None,
        "xaxis": {
            "showgrid": False,
            "showline": False,
            "tickvals": MONTH_STARTS_DOY,
            "ticktext": MONTH_LABELS,
            "tickfont": {"size": 12, "color": "#4a4a4a", "family": '"DM Sans", sans-serif'},
            "tickcolor": "rgba(0,0,0,0)",
            "automargin": True,
            "range": [0, 370],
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
        "annotations": annotations,
    }


def build_traces_and_annotations(results: list[dict]) -> tuple[list[dict], list[dict]]:
    by_year: dict[int, list[tuple[int, int]]] = {}
    for r in results:
        by_year.setdefault(r["year"], []).append((r["month"], r["gas_influenced_hours"]))

    traces = []
    annotations = []

    for year in sorted(by_year):
        colour = YEAR_COLOURS.get(year, "#999999")
        width = YEAR_LINE_WIDTHS.get(year, 2)
        months_data = sorted(by_year[year])

        x, y = [0], [0]
        cumulative = 0
        for month, hours in months_data:
            cumulative += hours
            doy = (_doy(year, month + 1) - 1) if month < 12 else 365
            x.append(doy)
            y.append(cumulative)

        traces.append({
            "type": "scatter",
            "mode": "lines",
            "name": str(year),
            "x": x,
            "y": y,
            "line": {"color": colour, "width": width},
            "hovertemplate": f"{year} — Day %{{x}}: %{{y:,}} hours<extra></extra>",
        })

        annotations.append({
            "x": x[-1],
            "y": y[-1],
            "text": f"  {year} ({cumulative:,}h)",
            "showarrow": False,
            "xanchor": "left",
            "font": {"color": colour, "size": 11, "family": '"DM Sans", sans-serif'},
        })

    return traces, annotations


def render(results: list[dict], out_path: Path) -> None:
    template_path = Path(__file__).resolve().parents[1] / "templates" / "modo_chart_base.html"
    template = template_path.read_text()

    traces, annotations = build_traces_and_annotations(results)
    layout = _base_layout(annotations)

    html = (template
        .replace("{{CHART_TITLE}}", "Cumulative gas-influenced hours by year")
        .replace("{{HEADER_HTML}}", "Cumulative gas-influenced hours by year")
        .replace("{{SUBHEADER}}", "Hours where N2EX price ≥ CCGT SRMC, running total from Jan 1")
        .replace("{{SOURCE_LINE}}", "Source: Modo Energy, N2EX, National Grid ESO")
        .replace("{{NOTE_SECTION}}", f'<div class="chart-note">Note: {NOTE_TEXT}</div>')
        .replace("{{DATA_SECTION}}", f"const data = {json.dumps(traces, indent=2)};")
        .replace("{{LAYOUT_SECTION}}", f"const layout = {json.dumps(layout, indent=2)};"))

    out_path.write_text(html)
    print(f"Chart 2 written to {out_path}")


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parents[1] / "data"
    results = json.loads((data_dir / "monthly_results.json").read_text())
    render(results, Path(__file__).resolve().parents[1] / "charts" / "gas_influence_annual_cumul.html")
