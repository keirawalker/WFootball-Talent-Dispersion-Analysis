"""
Talent Dispersion: Barcelona case study charts.

Makes two interactive chart pages:

  graphs/loyalty_dotplot.html   Every 2025 top-100 player who has played for one of the five highest-ranked
                                UEFA women's clubs, placed by the share of her senior career spent at that
                                club. One row per club, with each club's median marked.
  graphs/top50_clubs.html       Treemap of the clubs of the top-ranked players, with buttons for the 2025 or
                                2026 list and the top 50 or top 100: the five clubs in club colours, every
                                other club in grey.

Inputs (keep the repo's folder structure):
    data/top100_2025_club_loyalty.csv   one row per player per club
    data/womensT100.csv                 the Guardian top-100 lists to 2025 (year, name, rank, club, country, league)
    data/womensT100_2026.csv            the Guardian 2026 top-100 list (year, name, rank, club)

Run from anywhere:
    pip install pandas plotly
    python graphs/barcelona_charts.py
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent   # repo root (this file is in graphs/)
LOYALTY_FILE = ROOT / "data" / "top100_2025_club_loyalty.csv"
T100_FILE = ROOT / "data" / "womensT100.csv"
T100_2026_FILE = ROOT / "data" / "womensT100_2026.csv"   # 2026 list kept separate (no country/league columns yet)
OUT_DIR = ROOT / "graphs"

FONT = "Times New Roman, Times, serif"
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}

# Dark chart surface (same as the Arsenal charts)
CHART_BG = "#333333"
INK = "#F2F0EF"
INK_MUTED = "#C8C8C8"
GRID = "#4A4A4A"
GREY = "#9A9A9A"
GOLD = "#99824c"

# The five clubs, in UEFA women's club coefficient order.
#   key in loyalty CSV, name in top-100 CSV, label, fill, outline (for dark fills on the dark surface)
CLUBS = [
    ("Barcelona", "Barcelona",     "Barcelona",     "#A50044", "#FFFFFF"),
    ("Lyon",      "OL Lyonnes",    "OL Lyonnes",    "#D29D46", "#D29D46"),
    ("Chelsea",   "Chelsea",       "Chelsea",       "#034694", "#DBA111"),
    ("Bayern",    "Bayern Munich", "Bayern Munich", "#002D72", "#FFFFFF"),
    ("Arsenal",   "Arsenal",       "Arsenal",       "#CE0041", "#99824C"),
]


# ----------------------------------------------------------------------------
# Shared page template (same header/footer as the other chart pages)
# ----------------------------------------------------------------------------
def page(title, body):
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


def base_layout(fig, height, title):
    fig.update_layout(
        title=dict(text=title, font=dict(family=FONT, size=22, color=INK), x=0.02, xanchor="left"),
        font=dict(family=FONT, size=14, color=INK),
        paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
        height=height, margin=dict(l=130, r=30, t=80, b=70),
        hoverlabel=dict(font=dict(family=FONT, size=14)),
    )


# ----------------------------------------------------------------------------
# Chart 1: loyalty dot plot
# ----------------------------------------------------------------------------
def chart_loyalty(df):
    fig = go.Figure()
    n_clubs = len(CLUBS)
    ypos = {key: n_clubs - i for i, (key, *_rest) in enumerate(CLUBS)}   # Barcelona at the top

    for key, _t100, label, fill, outline in CLUBS:
        g = df[df.club == key].sort_values("share_of_career").reset_index(drop=True)
        # Deterministic vertical jitter so players with similar shares do not hide each other
        offsets = [((i % 5) - 2) * 0.09 for i in range(len(g))]
        g = g.assign(y=[ypos[key] + o for o in offsets])

        for young in (True, False):
            for at_club in (True, False):
                s = g[(g.u23_signing == ("Yes" if young else "No")) & (g.at_club_end_2025 == ("Yes" if at_club else "No"))]
                if s.empty:
                    continue
                hover = [
                    f"<b>{r.player}</b> (2025 rank {int(r.rank_2025)})<br>"
                    f"{label} · {'academy' if r.route == 'Academy' else ('signed at 23 or younger' if r.route == 'U23' else 'signed at 24 or older')}<br>"
                    f"{r.years_at_club:.1f} of {r.senior_career_years:.1f} career years at {label} ({r.share_of_career:.0f}%)<br>"
                    f"{'At the club at the end of 2025' if at_club else 'Had left by the end of 2025'}"
                    for r in s.itertuples()
                ]
                fig.add_trace(go.Scatter(
                    x=s.share_of_career, y=s.y, mode="markers", showlegend=False,
                    marker=dict(
                        symbol="star" if at_club else "circle",
                        size=17 if at_club else 12,
                        color=fill if young else GREY,
                        # club outline on club-colour marks; a plain light rim on grey marks
                        line=dict(color=outline if young else INK_MUTED, width=1.5 if young else 1),
                    ),
                    hovertext=hover, hoverinfo="text",
                ))

        med = g.share_of_career.median()
        fig.add_trace(go.Scatter(
            x=[med, med], y=[ypos[key] - 0.32, ypos[key] + 0.32], mode="lines", showlegend=False,
            line=dict(color=INK, width=2), hoverinfo="text",
            hovertext=f"{label}: median share {med:.1f}% (n = {len(g)})",
        ))

    # Legend: neutral symbols, so the legend explains the encoding rather than repeating the clubs
    legend_items = [
        ("Academy or signed at 23 or younger (club colour)", "circle", INK, 12),
        ("Signed at 24 or older (grey)", "circle", GREY, 12),
        ("Star: at the club at the end of 2025", "star", INK, 15),
        ("Line: club median", "line-ns", INK, 16),
    ]
    for name, symbol, color, size in legend_items:
        fig.add_trace(go.Scatter(
            x=[None], y=[None], mode="markers", name=name,
            marker=dict(symbol=symbol, color=color, size=size, line=dict(color=color, width=2)),
        ))

    base_layout(fig, 620, "Share of senior career spent at the club, 2025 top-100 players")
    fig.update_layout(
        legend=dict(orientation="h", x=0, y=-0.13, font=dict(color=INK, size=13), bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=130, r=30, t=80, b=110),
    )
    fig.update_xaxes(range=[-3, 103], ticksuffix="%", dtick=10, gridcolor=GRID, zeroline=False,
                     tickfont=dict(color=INK_MUTED), title=dict(text="Share of senior career at the club", font=dict(color=INK)))
    fig.update_yaxes(tickvals=list(ypos.values()), ticktext=[f"{c[2]} (n = {len(df[df.club == c[0]])})" for c in CLUBS],
                     range=[0.4, n_clubs + 0.6], gridcolor=GRID, zeroline=False, tickfont=dict(color=INK, size=14))

    text = """      <div class="text">
        <p>Each mark is one player on the 2025 top-100 list who has played senior football for that club, placed by the share of her senior career she has spent there, counted to 31 December 2025. A player who has played for more than one of these clubs appears once in each of their rows. Coloured marks are players who came through the club's academy or joined at 23 or younger; grey marks are players signed at 24 or older. Stars are players who were at the club at the end of 2025, and circles are players who had left. The white line marks each club's median. Hover over a mark for the player's name, rank and years at the club.</p>
      </div>"""
    body = f"""      <div class="chart-box">
{fig.to_html(full_html=False, include_plotlyjs="cdn", config=PLOT_CONFIG)}
      </div>
{text}"""
    (OUT_DIR / "loyalty_dotplot.html").write_text(page("Club loyalty of 2025 top-100 players", body), encoding="utf-8")


# ----------------------------------------------------------------------------
# Chart 2: clubs of the top-50 / top-100 players, 2025 or 2026 (treemap with toggles)
# ----------------------------------------------------------------------------
YEARS = [2025, 2026]
CUTS = [50, 100]
DEFAULT = (2025, 50)


def treemap_trace(t, year, cut):
    """One treemap trace (as a plain dict) for one year and one cut-off."""
    t = t[(t.year == year) & (t["rank"] <= cut)]
    counts = t.club.value_counts()
    focus = {t100name: (label, fill) for _k, t100name, label, fill, _o in CLUBS}

    labels, values, colors, text_colors, hovers, words = [], [], [], [], [], []
    # The five clubs first, in UEFA order, then every other club in grey (largest first)
    order = [c[1] for c in CLUBS] + [c for c in counts.index if c not in focus]
    for club in order:
        n = int(counts.get(club, 0))
        if n == 0:
            continue
        players = t[t.club == club].sort_values("rank")
        names = "<br>".join(f"{int(r['rank'])}. {r['name']}" for _, r in players.iterrows())
        label, fill = focus.get(club, (club, GREY))
        labels.append(label)
        values.append(n)
        words.append("player" if n == 1 else "players")
        colors.append(fill)
        text_colors.append("#333333" if fill in (GREY, "#D29D46") else "#FFFFFF")
        hovers.append(f"<b>{label}</b><br>{n} of {cut} players ({n / cut:.0%})<br><br>{names}")

    trace = go.Treemap(
        labels=labels, parents=[""] * len(labels), values=values, customdata=words,
        marker=dict(colors=colors, line=dict(color=CHART_BG, width=3)),
        texttemplate="<b>%{label}</b><br>%{value} %{customdata} (%{percentRoot:.0%})",
        textfont=dict(family=FONT, size=15, color=text_colors),
        hovertext=hovers, hoverinfo="text",
        sort=False, tiling=dict(packing="squarify", pad=0), pathbar=dict(visible=False),
    )
    in_five = sum(int(counts.get(c[1], 0)) for c in CLUBS)
    return trace, in_five


def chart_top_clubs(t100):
    import json
    views, fig = {}, None
    for year in YEARS:
        for cut in CUTS:
            trace, in_five = treemap_trace(t100, year, cut)
            key = f"{year}-{cut}"
            views[key] = dict(trace=json.loads(go.Figure(trace).to_json())["data"][0],
                              title=f"Clubs of the {year} top-{cut} players", in_five=in_five, cut=cut, year=year)
            if (year, cut) == DEFAULT:
                fig = go.Figure(trace)
                base_layout(fig, 620, views[key]["title"])
                fig.update_layout(margin=dict(l=20, r=20, t=50, b=20), title=dict(y=0.97, yanchor="top"))

    d = views[f"{DEFAULT[0]}-{DEFAULT[1]}"]
    seg = lambda name, opts, current: "".join(
        f'<button type="button" data-{name}="{o}" aria-pressed="{str(o == current).lower()}"'
        f'{" class=\"active\"" if o == current else ""}>{label}</button>' for o, label in opts)
    controls = f"""        <div class="tm-controls">
          <div class="seg" role="group" aria-label="List year">{seg("year", [(y, str(y)) for y in YEARS], DEFAULT[0])}</div>
          <div class="seg" role="group" aria-label="Players shown">{seg("cut", [(c, f"Top {c}") for c in CUTS], DEFAULT[1])}</div>
        </div>"""
    chart = fig.to_html(full_html=False, include_plotlyjs="cdn", config=PLOT_CONFIG, div_id="top-clubs")
    script = f"""  <script>
    (function () {{
      const VIEWS = {json.dumps(views)};
      let year = "{DEFAULT[0]}", cut = "{DEFAULT[1]}";
      const div = document.getElementById("top-clubs");
      function draw() {{
        const v = VIEWS[year + "-" + cut];
        Plotly.react(div, [v.trace], Object.assign({{}}, div.layout, {{ title: Object.assign({{}}, div.layout.title, {{ text: v.title }}) }}));
        document.getElementById("tm-year").textContent = v.year;
        document.getElementById("tm-cut").textContent = v.cut;
        document.getElementById("tm-cut2").textContent = v.cut;
        document.getElementById("tm-five").textContent = v.in_five;
        document.getElementById("tm-pct").textContent = Math.round(v.in_five / v.cut * 100) + "%";
      }}
      document.querySelectorAll(".tm-controls button").forEach((b) => b.addEventListener("click", () => {{
        if (b.dataset.year) year = b.dataset.year; else cut = b.dataset.cut;
        b.parentElement.querySelectorAll("button").forEach((x) => {{
          const on = x === b; x.classList.toggle("active", on); x.setAttribute("aria-pressed", on);
        }});
        draw();
      }}));
    }})();
  </script>"""
    text = f"""      <div class="text">
        <p>Each rectangle is a club, sized by how many of the <span id="tm-cut">{d['cut']}</span> highest-ranked players on the Guardian's <span id="tm-year">{d['year']}</span> list played for it when the list was published. Use the buttons to switch between the 2025 and 2026 lists and between the top 50 and the top 100. The five clubs at the top of the UEFA women's club coefficient ranking are shown in club colours; every other club is grey. Together the five account for <span id="tm-five">{d['in_five']}</span> of the <span id="tm-cut2">{d['cut']}</span> players (<span id="tm-pct">{d['in_five'] / d['cut']:.0%}</span>). Hover over a rectangle to see the players; in the top-100 view, the smallest rectangles have small labels, but hovering still shows their players.</p>
      </div>"""
    style = f"""  <style>
    .tm-controls {{ display: flex; flex-wrap: wrap; gap: 12px 24px; padding: 14px 16px 0; }}
    .seg button {{ font-family: {FONT}; font-size: 1rem; padding: 6px 14px; cursor: pointer;
                   background: {CHART_BG}; color: {INK}; border: 2px solid {GOLD}; margin-right: -2px; }}
    .seg button.active {{ background: {GOLD}; color: #FFFFFF; font-weight: bold; }}
    .seg button:focus-visible {{ outline: 3px solid #FFFFFF; outline-offset: 2px; }}
  </style>"""
    body = f"""{style}
      <div class="chart-box">
{controls}
{chart}
      </div>
{text}
{script}"""
    (OUT_DIR / "top50_clubs.html").write_text(page("Clubs of the top-ranked players", body), encoding="utf-8")


def main():
    chart_loyalty(pd.read_csv(LOYALTY_FILE))
    t100 = pd.concat([pd.read_csv(T100_FILE), pd.read_csv(T100_2026_FILE)], ignore_index=True)
    chart_top_clubs(t100)
    print("Wrote graphs/loyalty_dotplot.html and graphs/top50_clubs.html")


if __name__ == "__main__":
    main()
