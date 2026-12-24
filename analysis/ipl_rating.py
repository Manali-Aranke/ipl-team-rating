"""IPL team rating, and a test of whether it predicts the next match.

Run:    python analysis/ipl_rating.py
Reads:  data/matches.csv (one row per IPL match, 2008 to 2026, from Cricsheet)
Writes: outputs/*.csv, outputs/summary.md and outputs/chart.html, then runs the tests.

Standard library only.
"""
import csv
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"

# The same franchise under a new name. Teams that share a city but not an owner stay apart:
# Deccan Chargers and Sunrisers Hyderabad, Gujarat Lions and Gujarat Titans,
# Pune Warriors and Rising Pune Supergiant.
RENAMED = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}
START = 100.0          # rating of a team with no matches in the window
CLOSE = 40.0           # ratings closer than this count as evenly matched
WEIGHTS = {0: 1.0, 1: 2 / 3, 2: 1 / 3}   # this season, last season, the one before
GAP_BANDS = [(0, 10), (10, 20), (20, 40), (40, None)]


def load():
    with open(ROOT / "data" / "matches.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["year"] = int(row["season"])
        for key in ("team1", "team2", "winner"):
            row[key + "_recorded"] = row[key]
        for key in ("team1", "team2", "winner", "toss_winner", "batting_first"):
            row[key] = RENAMED.get(row[key], row[key])
    return rows


def match_points(winner_rating, loser_rating):
    """Points the winner and the loser earn from one match."""
    if abs(winner_rating - loser_rating) < CLOSE:
        return loser_rating + 50, winner_rating - 50
    if winner_rating > loser_rating:
        return winner_rating + 10, loser_rating - 10
    return winner_rating + 90, loser_rating - 90


class Ratings:
    """Rating = weighted points / weighted matches over the last three seasons."""

    def __init__(self, weights):
        self.weights = weights
        self.points = defaultdict(lambda: defaultdict(float))
        self.played = defaultdict(lambda: defaultdict(int))

    def rating(self, team, year):
        points = sum(w * self.points[team][year - back] for back, w in self.weights.items())
        played = sum(w * self.played[team][year - back] for back, w in self.weights.items())
        return points / played if played else START

    def add(self, team, year, points):
        self.points[team][year] += points
        self.played[team][year] += 1


def rate(rows, weights=WEIGHTS):
    """Go through the matches in date order. Each pick uses only earlier matches."""
    table = Ratings(weights)
    log, leaders = [], {}
    teams = defaultdict(set)
    for row in rows:
        teams[row["year"]].update([row["team1"], row["team2"]])
    for row in rows:
        year = row["year"]
        if row["stage"] != "League" and year not in leaders:
            leaders[year] = max(sorted(teams[year]), key=lambda t: table.rating(t, year))
        if row["result"] != "win":
            continue
        winner = row["winner"]
        loser = row["team2"] if winner == row["team1"] else row["team1"]
        rw, rl = table.rating(winner, year), table.rating(loser, year)
        log.append({"row": row, "year": year, "winner": winner, "loser": loser,
                    "winner_rating": rw, "loser_rating": rl, "gap": abs(rw - rl)})
        pw, pl = match_points(rw, rl)
        table.add(winner, year, pw)
        table.add(loser, year, pl)
    return log, table, teams, leaders


def wilson(right, total):
    """95% range for a share."""
    if not total:
        return 0.0, 0.0
    z = 1.96
    p = right / total
    centre = p + z * z / (2 * total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return (centre - half) / (1 + z * z / total), (centre + half) / (1 + z * z / total)


def share_text(right, total):
    low, high = wilson(right, total)
    return "%.1f%% (%.1f%% to %.1f%%)" % (100 * right / total, 100 * low, 100 * high)


def favourite_record(log):
    picks = [m for m in log if m["gap"] > 0]
    right = sum(1 for m in picks if m["winner_rating"] > m["loser_rating"])
    return right, len(picks)


def career_record(rows):
    """Baseline: pick the team with the better win share over all its earlier matches."""
    wins, played = Counter(), Counter()
    right = total = 0
    for row in rows:
        if row["result"] != "win":
            continue
        a, b = row["team1"], row["team2"]
        if played[a] and played[b] and wins[a] * played[b] != wins[b] * played[a]:
            pick = a if wins[a] * played[b] > wins[b] * played[a] else b
            total += 1
            right += pick == row["winner"]
        played[a] += 1
        played[b] += 1
        wins[row["winner"]] += 1
    return right, total


def coursework_rule(season_rows):
    """The rule in my 2023 dissertation, kept here so its problems can be shown."""
    points = defaultdict(lambda: 1000)
    for row in season_rows:
        a, b = row["team1_recorded"], row["team2_recorded"]
        gap = abs(points[a] - points[b])
        high, low = (a, b) if points[a] >= points[b] else (b, a)
        if row["result"] != "win":
            if gap >= 40:
                points[high] -= 40
                points[low] += 40
            continue
        winner = row["winner_recorded"]
        loser = b if winner == a else a
        if gap < 40:
            points[winner], points[loser] = points[winner] + points[loser] + 50, points[loser] - 50
        elif winner == high:
            points[winner], points[loser] = points[winner] + 10, points[loser] - 10
        else:
            points[winner], points[loser] = points[winner] + points[loser] + 90, points[loser] - 90
    return dict(points)


def coursework_pick_record(by_year):
    """How often the 2023 rule's leader of the two teams won the next match."""
    right = total = 0
    for season_rows in by_year.values():
        for i, row in enumerate(season_rows):
            if row["result"] != "win":
                continue
            before = coursework_rule(season_rows[:i])
            a, b = before.get(row["team1_recorded"], 1000), before.get(row["team2_recorded"], 1000)
            if a == b:
                continue
            pick = row["team1_recorded"] if a > b else row["team2_recorded"]
            total += 1
            right += pick == row["winner_recorded"]
    return right, total


def write_csv(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def bars(title, note, items):
    rows = []
    for label, right, total, on in items:
        rows.append(
            '<div class="%s"><span>%s</span><i><u style="width:%.1f%%"></u></i><b>%.1f%%</b><em>%s of %s</em></div>'
            % ("row on" if on else "row", label, 100 * right / total, 100 * right / total,
               format(right, ","), format(total, ","))
        )
    return "<section><h2>%s</h2>%s<p class=\"n\">%s</p></section>" % (title, "".join(rows), note)


def chart(rule_items, gap_items):
    html = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>IPL team rating: does it pick the winner?</title>
<style>
body{margin:0;padding:28px;background:#fbf8f1;color:#102f27;font:16px/1.45 system-ui,sans-serif}
h1{margin:0 0 4px;font-size:26px} p{margin:0 0 22px;max-width:820px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:22px}
section{background:#fff;border:1px solid #e2dccb;border-radius:12px;padding:18px 20px}
h2{margin:0 0 12px;font-size:18px}
.row{display:grid;grid-template-columns:150px 1fr 54px 104px;gap:10px;align-items:center;margin:9px 0;font-size:14px}
.row i{position:relative;height:16px;border-radius:3px;background:#eef0e8}
.row i:after{content:"";position:absolute;left:50%%;top:-4px;bottom:-4px;border-left:2px solid #102f27}
.row u{display:block;height:100%%;border-radius:3px;background:#b9c8bc}
.row b{font-weight:600;text-align:right} .row em{font-style:normal;color:#4c5e56;font-size:13px}
.on span,.on b{font-weight:700} .on u{background:#185844}
.n{margin:14px 0 0;font-size:13px;color:#4c5e56}
small{display:block;margin-top:18px;color:#4c5e56}
@media(max-width:820px){.grid{grid-template-columns:1fr}}
</style>
<h1>The higher rated team wins about half the time</h1>
<p>Every decided IPL match from 2008 to 2026. Each pick uses only the matches played before it.
The dark line marks 50%%, the result of a coin flip.</p>
<div class="grid">%s%s</div>
<small>Match data: Cricsheet (cricsheet.org), Open Data Commons Attribution License 1.0.</small></html>""" % (
        bars("How often each rule picks the winner", "Only the side batting second is clearly above 50%.",
             rule_items),
        bars("Rating favourite, by the gap between the two ratings",
             "A wider gap does not make the favourite any safer.", gap_items),
    )
    (OUT / "chart.html").write_text(html, encoding="utf-8")


def main():
    rows = load()
    years = sorted({r["year"] for r in rows})
    decided = [r for r in rows if r["result"] == "win"]

    log, table, teams, leaders = rate(rows)
    right, picks = favourite_record(log)
    toss = sum(1 for r in decided if r["toss_winner"] == r["winner"])
    chase = sum(1 for r in decided if r["batting_first"] != r["winner"])
    career_right, career_picks = career_record(rows)

    write_csv(
        "prediction-test.csv",
        ["rule", "matches_with_a_pick", "picked_the_winner", "share", "low_95", "high_95"],
        [[name, n, k, "%.1f%%" % (100 * k / n), "%.1f%%" % (100 * wilson(k, n)[0]), "%.1f%%" % (100 * wilson(k, n)[1])]
         for name, k, n in [
             ("Side batting second", chase, len(decided)),
             ("Better win share so far", career_right, career_picks),
             ("Higher rating", right, picks),
             ("Toss winner", toss, len(decided)),
         ]],
    )

    gap_rows, gap_items = [], []
    for low, high in GAP_BANDS:
        band = [m for m in log if m["gap"] > 0 and m["gap"] >= low and (high is None or m["gap"] < high)]
        k = sum(1 for m in band if m["winner_rating"] > m["loser_rating"])
        label = "%d to %d points" % (low, high) if high else "%d points or more" % low
        gap_rows.append([label, len(band), k, "%.1f%%" % (100 * k / len(band)),
                         "%.1f%%" % (100 * wilson(k, len(band))[0]), "%.1f%%" % (100 * wilson(k, len(band))[1])])
        gap_items.append((label, k, len(band), False))
    write_csv("by-rating-gap.csv",
              ["gap_between_ratings", "matches", "favourite_won", "share", "low_95", "high_95"], gap_rows)

    season_rows = []
    for year in years:
        season = [m for m in log if m["year"] == year and m["gap"] > 0]
        k = sum(1 for m in season if m["winner_rating"] > m["loser_rating"])
        season_rows.append([year, len(season), k, "%.1f%%" % (100 * k / len(season))])
    write_csv("by-season.csv", ["season", "matches_with_a_pick", "favourite_won", "share"], season_rows)

    variants = [
        ("This season 1, last 2/3, the one before 1/3 (used)", WEIGHTS),
        ("This season 1, last 1/2", {0: 1.0, 1: 0.5}),
        ("This season only", {0: 1.0}),
        ("Last three seasons, equal weight", {0: 1.0, 1: 1.0, 2: 1.0}),
        ("Every season, equal weight", {back: 1.0 for back in range(len(years))}),
    ]
    variant_rows, variant_shares = [], []
    for name, weights in variants:
        k, n = favourite_record(rate(rows, weights)[0])
        variant_rows.append([name, n, k, "%.1f%%" % (100 * k / n)])
        variant_shares.append(100 * k / n)
    write_csv("weight-check.csv", ["weights", "matches_with_a_pick", "favourite_won", "share"], variant_rows)

    champions = {r["year"]: r["winner"] for r in rows if r["stage"] == "Final"}
    leader_rows = [[y, leaders[y], champions[y], "yes" if leaders[y] == champions[y] else "no"] for y in years]
    leader_hits = sum(1 for y in years if leaders[y] == champions[y])
    write_csv("leader-and-champion.csv",
              ["season", "top_rated_before_the_playoffs", "champion", "same_team"], leader_rows)

    wins, games = Counter(), Counter()
    for r in decided:
        games[(r["year"], r["team1"])] += 1
        games[(r["year"], r["team2"])] += 1
        wins[(r["year"], r["winner"])] += 1
    rating_rows = []
    for year in years:
        order = sorted(teams[year], key=lambda t: -table.rating(t, year))
        for place, team in enumerate(order, start=1):
            rating_rows.append([year, team, games[(year, team)], wins[(year, team)],
                                "%.1f" % table.rating(team, year), place])
    write_csv("ratings-by-season.csv",
              ["season", "team", "decided_matches", "wins", "rating_at_season_end", "rank"], rating_rows)

    by_year = {y: [r for r in rows if r["year"] == y] for y in years}
    old_rows, old_changed = [], 0
    for year in years:
        forward = coursework_rule(by_year[year])
        backward = coursework_rule(by_year[year][::-1])
        lead_f, lead_b = max(forward, key=forward.get), max(backward, key=backward.get)
        old_changed += lead_f != lead_b
        old_rows.append([year, lead_f, forward[lead_f], lead_b, backward[lead_b],
                         "yes" if lead_f != lead_b else "no"])
    write_csv("coursework-rule-check.csv",
              ["season", "leader_matches_in_date_order", "points", "leader_matches_in_reverse_order",
               "points_reversed", "leader_changed"], old_rows)
    old_right, old_picks = coursework_pick_record(by_year)
    old_2008, old_2023 = coursework_rule(by_year[2008]), coursework_rule(by_year[2023])
    old_2023_reversed = coursework_rule(by_year[2023][::-1])

    chart(
        [("Side batting second", chase, len(decided), False),
         ("Better win share so far", career_right, career_picks, False),
         ("Higher rating", right, picks, True),
         ("Toss winner", toss, len(decided), False)],
        gap_items,
    )

    final_year = years[-1]
    top = sorted(teams[final_year], key=lambda t: -table.rating(t, final_year))
    lines = [
        "# Summary",
        "",
        "## Data",
        "",
        "- Matches: %s, from %s to %s, over %d seasons." % (format(len(rows), ","), rows[0]["date"], rows[-1]["date"], len(years)),
        "- Decided: %s. No result: %d. Decided by a super over: %d. Decided by D/L: %d."
        % (format(len(decided), ","), len(rows) - len(decided),
           sum(1 for r in rows if r["decided_by"] == "super over"), sum(1 for r in rows if r["decided_by"] == "D/L")),
        "",
        "## Does the rating pick the winner?",
        "",
        "- Higher rating: %s of %s, %s." % (format(right, ","), format(picks, ","), share_text(right, picks)),
        "- Side batting second: %s of %s, %s." % (format(chase, ","), format(len(decided), ","), share_text(chase, len(decided))),
        "- Better win share so far: %s of %s, %s." % (format(career_right, ","), format(career_picks, ","), share_text(career_right, career_picks)),
        "- Toss winner: %s of %s, %s." % (format(toss, ","), format(len(decided), ","), share_text(toss, len(decided))),
        "- By rating gap: " + "; ".join("%s %s (%s of %s)" % (g[0], g[3], g[2], g[1]) for g in gap_rows) + ".",
        "- Five ways of weighting the seasons give %.1f%% to %.1f%%." % (min(variant_shares), max(variant_shares)),
        "",
        "## Does it describe a season?",
        "",
        "- The top rated team before the playoffs won the title in %d of %d seasons." % (leader_hits, len(years)),
        "- Ratings after the %d final: %s." % (final_year, ", ".join("%s %.1f" % (t, table.rating(t, final_year)) for t in top[:3])),
        "",
        "## The 2023 coursework rule on the same matches",
        "",
        "- 2008 leader: %s, %s points. 2023 leader: %s, %s points."
        % (max(old_2008, key=old_2008.get), format(max(old_2008.values()), ","),
           max(old_2023, key=old_2023.get), format(max(old_2023.values()), ",")),
        "- With a season's matches in reverse order the leader changes in %d of %d seasons." % (old_changed, len(years)),
        "- Its leader of the two teams won the next match %s of %s times, %s."
        % (format(old_right, ","), format(old_picks, ","), share_text(old_right, old_picks)),
        "",
    ]
    (OUT / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))

    truncated = [r for r in rows if r["year"] < final_year]
    early = [(m["row"]["match_id"], round(m["winner_rating"], 6), round(m["loser_rating"], 6))
             for m in log if m["year"] < final_year]
    early_again = [(m["row"]["match_id"], round(m["winner_rating"], 6), round(m["loser_rating"], 6))
                   for m in rate(truncated)[0]]
    checks = [
        ("T1 1,243 matches over 19 seasons, 2008 to 2026", len(rows) == 1243 and years == list(range(2008, 2027))),
        ("T2 1,234 decided matches and 9 with no result", len(decided) == 1234 and len(rows) - len(decided) == 9),
        ("T3 every winner is one of the two teams", all(r["winner"] in (r["team1"], r["team2"]) for r in decided)),
        ("T4 one final per season; 2008 Rajasthan Royals, 2023 Chennai Super Kings",
         len(champions) == 19 and champions[2008] == "Rajasthan Royals" and champions[2023] == "Chennai Super Kings"),
        ("T5 a pick never uses later matches: dropping the last season leaves earlier ratings unchanged",
         early == early_again),
        ("T6 evenly matched teams: winner earns opponent + 50, loser opponent - 50",
         match_points(100, 100) == (150, 50) and match_points(90, 120) == (170, 40)),
        ("T7 uneven teams: favourite wins +10 and -10, favourite loses +90 and -90",
         match_points(150, 100) == (160, 90) and match_points(100, 150) == (190, 60)),
        ("T8 gap bands add up to every match with a pick", sum(g[1] for g in gap_rows) == picks),
        ("T9 higher rated team won 641 of 1,227", (right, picks) == (641, 1227)),
        ("T10 the 2023 rule gives the figures in my dissertation: 129,630 for 2008 and 835,740 for 2023",
         old_2008["Rajasthan Royals"] == 129630 and old_2023["Chennai Super Kings"] == 835740),
        ("T11 the 2023 rule depends on match order: 2023 leader changes when the season is reversed",
         max(old_2023, key=old_2023.get) != max(old_2023_reversed, key=old_2023_reversed.get)),
    ]
    for name, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + name)
    sys.exit(0 if all(ok for _, ok in checks) else 1)


if __name__ == "__main__":
    main()
