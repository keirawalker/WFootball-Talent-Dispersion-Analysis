"""
Talent Dispersion: loyalty of 2025 top-100 players to the five highest-ranked UEFA women's clubs
(Barcelona case study).

Makes, from data/top100_2025_club_loyalty.csv:

  graphs/club_loyalty_table.html   One row per club. Every column can be sorted in either direction
                                   by clicking its header. Notes and significance tests below the table.
  data/loyalty_pvalues.csv         Every significance test reported on that page (and a few more).

Loyalty is measured as the share of a player's senior career spent at a club:
    years at the club / years of senior career, both counted to 31 December 2025.

Input (keep the repo's folder structure):
    data/top100_2025_club_loyalty.csv   one row per player per club

Run from anywhere:
    pip install pandas scipy
    python graphs/loyalty_table.py
"""

from pathlib import Path

import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent   # repo root (this file is in graphs/)
DATA_FILE = ROOT / "data" / "top100_2025_club_loyalty.csv"
OUT_FILE = ROOT / "graphs" / "club_loyalty_table.html"
P_FILE = ROOT / "data" / "loyalty_pvalues.csv"

# UEFA women's club coefficient ranking, in order (club name in CSV, label, coefficient)
CLUBS = [
    ("Barcelona", "Barcelona", 126.0),
    ("Lyon", "OL Lyonnes", 107.75),
    ("Chelsea", "Chelsea", 98.5),
    ("Bayern", "Bayern Munich", 81.25),
    ("Arsenal", "Arsenal", 79.0),
]
FOCUS = "Barcelona"


# ----------------------------------------------------------------------------
# Numbers
# ----------------------------------------------------------------------------
def club_rows(df):
    rows = []
    for rank, (club, label, coef) in enumerate(CLUBS, start=1):
        g = df[df.club == club]
        young = g[g.u23_signing == "Yes"]      # academy players and players signed at 23 or younger
        older = g[g.u23_signing == "No"]       # players signed at 24 or older
        half = int((g.share_of_career >= 50).sum())
        rows.append(dict(
            rank=rank, club=club, label=label, coef=coef, n=len(g),
            med_share=g.share_of_career.median(),
            med_years=g.years_at_club.median(),
            half=half, half_pct=half / len(g) * 100,
            young_n=len(young), young_share=young.share_of_career.median(), young_years=young.years_at_club.median(),
            older_n=len(older), older_share=older.share_of_career.median(), older_years=older.years_at_club.median(),
        ))
    return rows


def pct(x):
    return f"{x:.1f}%"


def yrs(x):
    return f"{x:.1f}"

# ----------------------------------------------------------------------------
# Significance tests
# ----------------------------------------------------------------------------
# Hypothesis, set before the data were collected: Barcelona's top-100 players spend longer at the club
# than other top clubs' players do. Comparisons with Barcelona are therefore one-sided (Barcelona higher).
# Mann-Whitney U compares two groups without assuming normal data; Kruskal-Wallis asks whether the
# five clubs differ at all, so it has no direction.
GROUPS = {
    "All players": lambda d: d,
    "Academy or signed at 23 or younger": lambda d: d[d.u23_signing == "Yes"],
    "Signed at 24 or older": lambda d: d[d.u23_signing == "No"],
}
METRICS = {"share_of_career": "Share of career at club", "years_at_club": "Years at club"}


def mwu_row(kind, group, metric, a, b, versus):
    res = stats.mannwhitneyu(a, b, alternative="greater")
    return dict(test="Mann-Whitney U (one-sided: Barcelona higher)", comparison=f"Barcelona vs {versus}",
                kind=kind, group=group, metric=METRICS[metric],
                n_barcelona=len(a), n_comparison=len(b),
                median_barcelona=round(float(a.median()), 2), median_comparison=round(float(b.median()), 2),
                statistic=round(float(res.statistic), 1), p_value=round(float(res.pvalue), 4))


def p_values(df):
    rows = []
    others = [c for c, _, _ in CLUBS if c != FOCUS]
    for group, pick in GROUPS.items():
        g = pick(df)
        for metric in METRICS:
            a = g[g.club == FOCUS][metric]
            rows.append(mwu_row("Pooled", group, metric, a, g[g.club != FOCUS][metric], "other four clubs combined"))
    for group in ["All players", "Academy or signed at 23 or younger"]:
        g = GROUPS[group](df)
        for club in others:
            label = dict((c, l) for c, l, _ in CLUBS)[club]
            rows.append(mwu_row("Pairwise", group, "share_of_career",
                                g[g.club == FOCUS].share_of_career, g[g.club == club].share_of_career, label))
    for group, pick in GROUPS.items():
        g = pick(df)
        samples = [g[g.club == c].share_of_career for c, _, _ in CLUBS]
        res = stats.kruskal(*samples)
        rows.append(dict(test="Kruskal-Wallis (all five clubs, no direction)", comparison="All five clubs",
                         kind="All clubs", group=group, metric=METRICS["share_of_career"],
                         n_barcelona=len(samples[0]), n_comparison=sum(len(x) for x in samples[1:]),
                         median_barcelona=round(float(samples[0].median()), 2), median_comparison="",
                         statistic=round(float(res.statistic), 2), p_value=round(float(res.pvalue), 4)))
    out = pd.DataFrame(rows)
    out["significance"] = out.p_value.map(verdict)
    return out


def verdict(p):
    if p < 0.05:
        return "Significant at the 5% level"
    if p < 0.10:
        return "Significant at the 10% level, not at the 5% level"
    return "Not significant"


def fmt_p(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


# ----------------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------------
COLUMNS = [
    # header text,                                         sort type
    ("UEFA rank",                                          "num"),
    ("Club",                                               "text"),
    ("Top-100 players",                                    "num"),
    ("Median share of career at club",                     "num"),
    ("Median years at club",                               "num"),
    ("Players with half or more of career at club",        "num"),
    ("Academy or signed at 23 or younger: median share",   "num"),
    ("Academy or signed at 23 or younger: median years",   "num"),
    ("Signed at 24 or older: median share",                "num"),
    ("Signed at 24 or older: median years",                "num"),
]


def table_html(rows):
    head = "\n".join(
        f'              <th scope="col" data-type="{t}" aria-sort="none">'
        f'<button type="button" class="sort-btn">{h}<span class="arrow" aria-hidden="true"></span></button></th>'
        for h, t in COLUMNS
    )
    body = []
    for r in rows:
        name = f"<strong>{r['label']}</strong>" if r["club"] == FOCUS else r["label"]
        cells = [
            (r["rank"], f"{r['rank']} ({r['coef']:g})"),
            (r["label"], name),
            (r["n"], str(r["n"])),
            (r["med_share"], pct(r["med_share"])),
            (r["med_years"], yrs(r["med_years"])),
            (r["half_pct"], f"{r['half']} of {r['n']} ({r['half_pct']:.0f}%)"),
            (r["young_share"], f"{pct(r['young_share'])} <span class=\"n\">(n = {r['young_n']})</span>"),
            (r["young_years"], yrs(r["young_years"])),
            (r["older_share"], f"{pct(r['older_share'])} <span class=\"n\">(n = {r['older_n']})</span>"),
            (r["older_years"], yrs(r["older_years"])),
        ]
        tds = "".join(f'<td data-value="{v}">{h}</td>' for v, h in cells)
        body.append(f"              <tr>{tds}</tr>")
    return f"""      <div class="table-wrap">
        <table id="loyalty-table">
          <caption>Loyalty of 2025 top-100 players to the five highest-ranked clubs in the UEFA women's club coefficient ranking, to 31 December 2025. Select a column header to sort; select it again to reverse the order.</caption>
          <thead>
            <tr>
{head}
            </tr>
          </thead>
          <tbody>
{chr(10).join(body)}
          </tbody>
        </table>
      </div>"""


def ptable_html(pv):
    """The significance tests discussed in the text, as a small fixed table."""
    def row(label, r, comp_median, unit):
        f = (lambda x: f"{x:.1f}%") if unit == "%" else (lambda x: f"{x:.1f}")
        cm = f(comp_median) if comp_median != "" else "&ndash;"
        return (f"<tr><td>{label}</td><td>{r.n_barcelona} / {r.n_comparison}</td><td>{f(r.median_barcelona)}</td>"
                f"<td>{cm}</td><td>{fmt_p(r.p_value)}</td><td>{r.significance}</td></tr>")
    pooled = pv[pv.kind == "Pooled"]
    lines = []
    for group in GROUPS:
        for metric, unit in [("Share of career at club", "%"), ("Years at club", "yrs")]:
            r = pooled[(pooled.group == group) & (pooled.metric == metric)].iloc[0]
            lines.append(row(f"{group}: {metric.lower()}", r, r.median_comparison, unit))
    pair = pv[(pv.kind == "Pairwise") & (pv.group == "All players")]
    for _, r in pair.iterrows():
        lines.append(row(f"All players, share of career: {r.comparison}", r, r.median_comparison, "%"))
    k = pv[(pv.kind == "All clubs") & (pv.group == "All players")].iloc[0]
    lines.append(f"<tr><td>All players, share of career: all five clubs (Kruskal&ndash;Wallis)</td>"
                 f"<td>{k.n_barcelona + k.n_comparison} in total</td><td>&ndash;</td><td>&ndash;</td>"
                 f"<td>{fmt_p(k.p_value)}</td><td>{k.significance}</td></tr>")
    body = "\n".join(f"              {l}" for l in lines)
    return f"""        <div class="table-wrap">
          <table class="p-table">
            <caption>Significance tests. Unless stated, each compares Barcelona with the other four clubs combined (one-sided Mann&ndash;Whitney U test). <em>n</em> is Barcelona / comparison group.</caption>
            <thead>
              <tr><th scope="col">Comparison</th><th scope="col"><em>n</em></th><th scope="col">Barcelona median</th><th scope="col">Comparison median</th><th scope="col"><em>p</em>-value</th><th scope="col">Result</th></tr>
            </thead>
            <tbody>
{body}
            </tbody>
          </table>
        </div>"""


def notes_html(rows, pv):
    r = {x["club"]: x for x in rows}
    b, a, ch, by = r["Barcelona"], r["Arsenal"], r["Chelsea"], r["Bayern"]

    def p(kind, group, metric, versus=None):
        q = pv[(pv.kind == kind) & (pv.group == group) & (pv.metric == metric)]
        if versus:
            q = q[q.comparison == f"Barcelona vs {versus}"]
        return float(q.iloc[0].p_value)

    SH, YR = "Share of career at club", "Years at club"
    ALL, YOUNG, OLD = "All players", "Academy or signed at 23 or younger", "Signed at 24 or older"
    p_all, p_all_y = p("Pooled", ALL, SH), p("Pooled", ALL, YR)
    p_young, p_young_y = p("Pooled", YOUNG, SH), p("Pooled", YOUNG, YR)
    p_old, p_old_y = p("Pooled", OLD, SH), p("Pooled", OLD, YR)
    p_ch, p_ly = p("Pairwise", ALL, SH, "Chelsea"), p("Pairwise", ALL, SH, "OL Lyonnes")
    p_by, p_ar = p("Pairwise", ALL, SH, "Bayern Munich"), p("Pairwise", ALL, SH, "Arsenal")
    p_kw = p("All clubs", ALL, SH)
    p_kw_old = p("All clubs", OLD, SH)
    p_ch_y, p_ly_y = p("Pairwise", YOUNG, SH, "Chelsea"), p("Pairwise", YOUNG, SH, "OL Lyonnes")
    p_by_y, p_ar_y = p("Pairwise", YOUNG, SH, "Bayern Munich"), p("Pairwise", YOUNG, SH, "Arsenal")

    return f"""      <div class="text">
        <h2>Reading the table</h2>
        <p>Each row counts every player on the 2025 top-100 list who has played senior football for that club, whether or not she is still there. A player who has played for more than one of these clubs is counted once for each of them. A player's <em>share of career</em> is the number of years she spent at the club divided by the length of her senior career, both counted to 31 December 2025. A share of 100% means she has played her whole senior career at the club.</p>
        <ul>
          <li><strong>Median share of career at club:</strong> the middle value of that share across the club's top-100 players. Half of the players spent a larger share of their careers at the club and half a smaller one. With an even number of players it is the average of the two middle values.</li>
          <li><strong>Median years at club:</strong> the middle number of years spent at the club, regardless of career length.</li>
          <li><strong>Players with half or more of career at club:</strong> how many of the club's top-100 players spent at least 50% of their senior careers there. The table sorts this column by percentage, because the clubs have different numbers of players.</li>
          <li><strong>Academy or signed at 23 or younger:</strong> players who came through the club's academy or joined when the signing year minus their birth year was 23 or less, the same age rule used for under-23 eligibility. Academy players are grouped with players signed at 23 or younger because no club has more than four academy players on the 2025 list, too few for a separate median to be meaningful. <em>n</em> is the number of such players.</li>
          <li><strong>Signed at 24 or older:</strong> every other player, that is, players the club signed as established professionals.</li>
        </ul>
        <h2>What the numbers show</h2>
        <p>Of the seven loyalty columns (the last seven), Barcelona has the highest value in all but one. Its top-100 players spent a median of {pct(b['med_share'])} of their senior careers at the club, and {b['half']} of {b['n']} spent at least half of their careers there. The difference comes from the players Barcelona developed or signed young: their median share is {pct(b['young_share'])}, over a median of {yrs(b['young_years'])} years.</p>
        <p>Barcelona does not have the highest median share for players signed at 24 or older: Arsenal's is {pct(a['older_share'])}, against {pct(b['older_share'])} for Barcelona. This column measures how long a club keeps players it signed as established professionals, not how it develops young ones, so it neither supports nor weakens the reading that Barcelona's loyalty is built on its youth pipeline. Barcelona's figure is close to Chelsea's ({pct(ch['older_share'])}) and above those of OL Lyonnes and Bayern Munich, and Barcelona still leads on median years for this group ({yrs(b['older_years'])} against {yrs(a['older_years'])} for Arsenal). Arsenal's top players stay comparatively long whatever age they were signed at, while Barcelona's long stays are concentrated among the players it brought in young.</p>
        <p>Bayern Munich is included because it ranks fourth in the UEFA coefficient table, but only {by['n']} of its players appear on the 2025 top-100 list, and only {by['older_n']} of them were signed at 24 or older. One player moving in or out of the club would change its medians substantially, so its figures should be read with caution.</p>
        <h2>Are the differences statistically significant?</h2>
{ptable_html(pv)}
        <p>A <em>p</em>-value is the probability of seeing a difference at least this large if club made no difference to how long top players stay. A value below 0.05 is conventionally treated as significant; a value below 0.10 is weaker evidence that is still worth reporting. Because the hypothesis that Barcelona's top players stay longer was set before the data were collected, the comparisons with Barcelona are one-sided.</p>
        <p><strong>Barcelona against the other four clubs combined.</strong> Barcelona's top-100 players spent a significantly larger share of their careers at the club ({fmt_p(p_all)}) and significantly more years there ({fmt_p(p_all_y)}). Within the players developed or signed young, the difference in share is also significant ({fmt_p(p_young)}), while the difference in years is significant only at the 10% level ({fmt_p(p_young_y)}). Part of the share result for young signings comes from the measure itself: a player signed young has a short career, so even a few seasons at one club give her a high share.</p>
        <p><strong>Players signed at 24 or older.</strong> There is no significant difference between Barcelona and the other clubs in share ({fmt_p(p_old)}) or in years ({fmt_p(p_old_y)}). This is consistent with the reading above: Barcelona keeps its established signings about as long as other top clubs do, and its overall lead comes from the players it brought in young. Across all five clubs, the shares for this group differ at the 10% level ({fmt_p(p_kw_old)}), mainly because Arsenal's established signings have stayed comparatively long.</p>
        <p><strong>Barcelona against each club separately.</strong> The difference in share is significant at the 5% level against Chelsea ({fmt_p(p_ch)}), significant at the 10% level against OL Lyonnes ({fmt_p(p_ly)}) and Bayern Munich ({fmt_p(p_by)}), and not significant against Arsenal ({fmt_p(p_ar)}). These one-to-one comparisons involve between {min(x['n'] for x in rows)} and {max(x['n'] for x in rows)} players per club, which is too few to detect a moderate difference reliably, so a result that is not significant here means the evidence is inconclusive rather than that the clubs are the same. Among players developed or signed young, Barcelona's share is significantly higher than Chelsea's ({fmt_p(p_ch_y)}), Bayern Munich's ({fmt_p(p_by_y)}) and Arsenal's ({fmt_p(p_ar_y)}), but not than OL Lyonnes' ({fmt_p(p_ly_y)}), whose academy players Selma Bacha and Delphine Cascarino and early signings Wendie Renard and Ada Hegerberg have also spent most of their careers at the club.</p>
        <p><strong>All five clubs at once.</strong> A Kruskal&ndash;Wallis test, which asks whether the five clubs differ at all, does not find a significant difference ({fmt_p(p_kw)}). The data therefore support the statement that Barcelona's top players stay longer than those of the other top clubs taken together, but not a full ranking of the five clubs.</p>
        <p>These players are not a random sample: they are every 2025 top-100 player who has played for these clubs. The tests should be read as asking how often a difference this large would appear if the same players had been assigned to clubs at random.</p>
        <h2>Method notes</h2>
        <p>A senior career starts with the player's first season in a club's senior first team. Reserve and B teams, youth teams and US college soccer are not counted. Time spent on loan away from a club is subtracted from her years there, and separate spells at the same club are added together. Moves made in 2026 are not reflected. Dates come from club announcements, Wikipedia and Soccerway, and are recorded to the nearest month where known and otherwise to the half-year. Each share is therefore accurate to within about half a season. All test results are listed in <a href="../data/loyalty_pvalues.csv">loyalty_pvalues.csv</a>.</p>
      </div>"""


SORT_JS = """  <script>
    // Sortable table: each header button sorts its column; pressing it again reverses the order.
    (function () {
      const table = document.getElementById("loyalty-table");
      const headers = table.querySelectorAll("thead th");
      headers.forEach((th, col) => {
        th.querySelector("button").addEventListener("click", () => {
          const asc = th.getAttribute("aria-sort") !== "ascending";
          headers.forEach((h) => h.setAttribute("aria-sort", "none"));
          th.setAttribute("aria-sort", asc ? "ascending" : "descending");
          const numeric = th.dataset.type === "num";
          const tbody = table.tBodies[0];
          const rows = Array.from(tbody.rows);
          rows.sort((a, b) => {
            const x = a.cells[col].dataset.value, y = b.cells[col].dataset.value;
            const d = numeric ? parseFloat(x) - parseFloat(y) : x.localeCompare(y);
            return asc ? d : -d;
          });
          rows.forEach((r) => tbody.appendChild(r));
        });
      });
    })();
  </script>"""


def page(body):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Club loyalty of top-100 players | Talent Dispersion</title>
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
    #loyalty-table caption {{ caption-side: top; text-align: left; padding: 0 0 8px; color: var(--navy); }}
    #loyalty-table thead th {{ padding: 0; vertical-align: bottom; }}
    .sort-btn {{ display: block; width: 100%; padding: 10px 14px; border: 0; background: transparent;
                 color: var(--white); font: inherit; font-weight: bold; text-align: left; cursor: pointer; }}
    .sort-btn:hover, .sort-btn:focus-visible {{ text-decoration: underline; }}
    .sort-btn:focus-visible {{ outline: 2px solid var(--gold); outline-offset: -4px; }}
    th[aria-sort="ascending"] .arrow::after {{ content: " \\25B2"; }}
    th[aria-sort="descending"] .arrow::after {{ content: " \\25BC"; }}
    #loyalty-table td {{ white-space: nowrap; }}
    #loyalty-table td:nth-child(n+3) {{ text-align: right; }}
    .n {{ font-size: 0.85em; }}
    .p-table caption {{ caption-side: top; text-align: left; padding: 0 0 8px; color: var(--navy); }}
    .p-table td:nth-child(n+2):nth-child(-n+5) {{ white-space: nowrap; text-align: right; }}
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
{SORT_JS}
</body>
</html>
"""


def main():
    df = pd.read_csv(DATA_FILE)
    rows = club_rows(df)
    pv = p_values(df)
    pv.to_csv(P_FILE, index=False)
    print(f"Wrote {P_FILE}")
    OUT_FILE.write_text(page(table_html(rows) + "\n" + notes_html(rows, pv)), encoding="utf-8")
    print(f"Wrote {OUT_FILE}")


if __name__ == "__main__":
    main()
