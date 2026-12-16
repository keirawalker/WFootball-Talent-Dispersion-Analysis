"""
Talent Dispersion: Michele Kang case study charts.

Makes two pages:

  graphs/kang_clubs_table.html     Table of Kang's clubs: league, when she acquired each one, and
                                   whether she also owns the club's men's side.
  graphs/spirit_valuation.html     Dumbbell chart of the Washington Spirit's value in 2022 and 2026,
                                   next to two NWSL peers (Gotham FC and Angel City FC).

Inputs (keep the repo's folder structure):
    data/kang_clubs.csv
    data/nwsl_valuations_2022_2026.csv

Run from anywhere:
    pip install pandas plotly
    python graphs/kang_charts.py
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent   # repo root (this file is in graphs/)
CLUBS_FILE = ROOT / "data" / "kang_clubs.csv"
VALUES_FILE = ROOT / "data" / "nwsl_valuations_2022_2026.csv"
OUT_DIR = ROOT / "graphs"

FONT = "Times New Roman, Times, serif"
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}

# Dark chart surface (same as the Arsenal and Barcelona charts)
CHART_BG = "#333333"
INK = "#F2F0EF"
INK_MUTED = "#C8C8C8"
GRID = "#4A4A4A"
GREY = "#9A9A9A"
GOLD = "#99824c"
HIGHLIGHT = "#CE0041"     # the Spirit, highlighted
FOCUS = "Washington Spirit"


# ----------------------------------------------------------------------------
# Shared page template (same header/footer as the other chart pages)
# ----------------------------------------------------------------------------
def page(title, body, extra_style=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | Talent Dispersion</title>
  <link rel="stylesheet" href="../css/style.css">
  <script>
    // Inside another page's frame, hide the site header and footer (that page has its own).
    if (window.self !== window.top) document.documentElement.classList.add("embedded");
  </script>
  <style>
    .wrap {{ flex: 1; width: 100%; max-width: 1200px; margin: 0 auto; padding: 16px 24px 32px; }}
    .text {{ max-width: 900px; }}
    .embedded .site-header, .embedded .site-footer {{ display: none; }}
    .embedded body {{ min-height: 0; }}
    .chart-box {{ border: 10px solid {GOLD}; background: {CHART_BG}; }}
{extra_style}
  </style>
</head>
<body>
  <header class="site-header">
    <div class="container">
      <a class="site-title" href="../index.html"><span class="mark">&#9632;</span> Talent Dispersion</a>
      <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav">Menu</button>
      <nav class="site-nav" id="site-nav" aria-label="Main">
        <ul>
          <li><a href="../index.html">Home</a></li>
          <li class="has-dropdown">
            <button class="dropdown-toggle" type="button" aria-expanded="false" aria-controls="case-menu">Case Studies</button>
            <ul class="dropdown" id="case-menu">
              <li><a href="../case-arsenal.html">Women's Arsenal FC</a></li>
              <li><a href="../case-barcelona.html">Barcelona Femení</a></li>
              <li><a href="../case-kang.html">Michele Kang</a></li>
            </ul>
          </li>
          <li><a href="../methodology.html">Methodology</a></li>
        </ul>
      </nav>
    </div>
  </header>

  <div class="wrap">
{body}
  </div>

  <footer class="site-footer">
    <div class="container">
      <span>Talent Dispersion</span>
    </div>
  </footer>
  <script src="../js/main.js"></script>
</body>
</html>
"""


# ----------------------------------------------------------------------------
# Table: Kang's clubs
# ----------------------------------------------------------------------------
def table_clubs(clubs):
    rows = "\n".join(
        f"            <tr><th scope=\"row\">{r.club}</th><td>{r.league} ({r.country})</td>"
        f"<td>{r.acquired}</td><td>{r.owns_mens_side}"
        f"{' (since June 2026)' if r.owns_mens_side == 'Yes' else ''}</td></tr>"
        for r in clubs.itertuples()
    )
    body = f"""      <div class="table-wrap">
        <table id="kang-clubs">
          <caption>Clubs owned by Michele Kang, grouped under Kynisca Sports International.</caption>
          <thead>
            <tr><th scope="col">Club</th><th scope="col">League</th><th scope="col">Acquired</th><th scope="col">Owns the men's side?</th></tr>
          </thead>
          <tbody>
{rows}
          </tbody>
        </table>
      </div>"""
    style = """    #kang-clubs caption { caption-side: top; text-align: left; padding: 0 0 8px; color: var(--navy); }
    #kang-clubs tbody th { text-align: left; font-weight: bold; }"""
    (OUT_DIR / "kang_clubs_table.html").write_text(page("Michele Kang's clubs", body, style), encoding="utf-8")


# ----------------------------------------------------------------------------
# Chart: Spirit valuation, 2022 vs 2026, with NWSL peers (dumbbell)
# ----------------------------------------------------------------------------
def chart_valuation(values):
    # Spirit at the top, then the peers
    values = pd.concat([values[values.club == FOCUS], values[values.club != FOCUS]])
    ys = list(range(len(values), 0, -1))
    fig = go.Figure()

    for y, r in zip(ys, values.itertuples()):
        color = HIGHLIGHT if r.club == FOCUS else GREY
        multiple = r.value_2026_musd / r.value_2022_musd
        fig.add_trace(go.Scatter(
            x=[r.value_2022_musd, r.value_2026_musd], y=[y, y], mode="lines",
            line=dict(color=color, width=5), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(
            x=[r.value_2022_musd], y=[y], mode="markers+text", showlegend=False,
            marker=dict(symbol="circle", size=18, color=CHART_BG, line=dict(color=color, width=3)),
            text=[f"${r.value_2022_musd:,.0f}M"], textposition="middle left",
            textfont=dict(family=FONT, size=15, color=INK),
            hovertemplate=f"<b>{r.club}</b><br>2022: ${r.value_2022_musd:,.0f}M<br>{r.basis_2022}<extra></extra>"))
        fig.add_trace(go.Scatter(
            x=[r.value_2026_musd], y=[y], mode="markers+text", showlegend=False,
            marker=dict(symbol="circle", size=18, color=color, line=dict(color=INK, width=1.5)),
            text=[f"<b>${r.value_2026_musd:,.0f}M</b> ({multiple:.1f}&times;)"], textposition="middle right",
            textfont=dict(family=FONT, size=15, color=INK),
            hovertemplate=f"<b>{r.club}</b><br>2026: ${r.value_2026_musd:,.0f}M "
                          f"({multiple:.1f} times its 2022 value)<br>{r.basis_2026}<extra></extra>"))

    # Legend explains the two markers
    for name, fill in (("2022 value", CHART_BG), ("2026 value (Sportico estimate)", INK)):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name,
                                 marker=dict(symbol="circle", size=14, color=fill, line=dict(color=INK, width=2))))

    fig.update_layout(
        title=dict(text="NWSL club values, 2022 and 2026 (US$ millions)", x=0.02, xanchor="left",
                   font=dict(family=FONT, size=22, color=INK)),
        font=dict(family=FONT, size=15, color=INK),
        paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG, height=430,
        margin=dict(l=170, r=40, t=80, b=90),
        hoverlabel=dict(font=dict(family=FONT, size=14)),
        legend=dict(orientation="h", x=0, y=-0.22, font=dict(color=INK), bgcolor="rgba(0,0,0,0)"),
        dragmode=False,
    )
    fig.update_xaxes(range=[-20, 430], tickprefix="$", ticksuffix="M", dtick=50, gridcolor=GRID,
                     zeroline=False, tickfont=dict(color=INK_MUTED), fixedrange=True)
    fig.update_yaxes(tickvals=ys, ticktext=[f"<b>{c}</b>" if c == FOCUS else c for c in values.club],
                     range=[0.4, len(values) + 0.6], showgrid=False, zeroline=False,
                     tickfont=dict(color=INK, size=15), fixedrange=True)

    spirit = values[values.club == FOCUS].iloc[0]
    text = f"""      <div class="text">
        <p>Each line runs from a club's value in 2022 (open circle) to its estimated value in 2026 (filled circle); the figure in brackets is how many times its 2022 value the club is now worth. The Washington Spirit, highlighted, rose from the ${spirit.value_2022_musd:,.0f} million Michele Kang paid for it to an estimated ${spirit.value_2026_musd:,.0f} million. The 2022 values come from a purchase and two investment rounds reported by Sportico (Angel City's from a round in April 2021), and the 2026 values are Sportico's estimates, so each year's figures are measured the same way for all three clubs. Hover over a circle for the basis of each figure.</p>
      </div>"""
    body = f"""      <div class="chart-box">
{fig.to_html(full_html=False, include_plotlyjs="cdn", config=PLOT_CONFIG)}
      </div>
{text}"""
    (OUT_DIR / "spirit_valuation.html").write_text(page("NWSL club values, 2022 and 2026", body), encoding="utf-8")


def main():
    table_clubs(pd.read_csv(CLUBS_FILE))
    chart_valuation(pd.read_csv(VALUES_FILE))
    print("Wrote graphs/kang_clubs_table.html and graphs/spirit_valuation.html")


if __name__ == "__main__":
    main()
