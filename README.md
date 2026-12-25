# IPL team rating: the higher rated team wins 52% of the time

In my 2023 MSc dissertation I ranked IPL teams with a points rule taken from the ICC's one-day team rating method. I called the ranking fair and accurate, and I never tested it. This repository rebuilds the rating so that it holds up, then asks the question I skipped: does it pick the winner of the next match?

**Tools:** Python, VS Code, pandas, Excel. **Portfolio:** [manaliaranke.vercel.app](https://manaliaranke.vercel.app)

## The 2023 original, in Python

![The points rule in VS Code, from my dissertation](original-2023/vscode-points-rule.png)

How I built it:

1. Took the match results for the 16 seasons from 2008 to 2023 from a public Kaggle data set and kept one Excel file per season: date, the two teams, season, match id and winner.
2. Wrote the points rule in Python, in VS Code, with pandas.
3. Ran it for each season, then added the 16 seasons together.
4. Divided the totals by matches played to get a rating.
5. Charted the average score per season, the win percentage per season and a heatmap of win percentage by home team and season, with matplotlib and seaborn.

![Average score per season, from my dissertation](original-2023/chart-seasonal-trend.png)

![Match win percentage by home team and season, from my dissertation](original-2023/chart-home-win-percentage.png)

## The 2026 rebuild

![How often each rule picks the winner](outputs/chart.png)

## The question

Can a team rating built only from past results pick the winner of an IPL match?

## The rating

The rule follows the ICC team rating method designed by David Kendix, applied one match at a time.

- A team's rating is the points it has earned divided by the matches it has played.
- Older seasons count for less: this season in full, last season two thirds, the one before one third. A team with no matches in those three seasons starts at 100.
- When two ratings are fewer than 40 points apart, the winner earns the opponent's rating plus 50 and the loser earns the opponent's rating minus 50.
- When they are 40 or more apart and the favourite wins, the favourite earns its own rating plus 10 and the loser its own rating minus 10. When the favourite loses, the winner earns its own rating plus 90 and the favourite its own rating minus 90.
- A match with no result changes nothing. A tie settled by a super over counts as a win, as it does in the league table.

Every pick uses only the matches played before it. Nothing was tuned to the results.

## What the data says

1,243 matches from April 2008 to May 2026, 1,234 of them decided.

| Rule | Picked the winner | Share | 95% range |
|---|---|---|---|
| Side batting second | 672 of 1,234 | 54.5% | 51.7% to 57.2% |
| Better win share so far | 638 of 1,209 | 52.8% | 50.0% to 55.6% |
| Higher rating | 641 of 1,227 | 52.2% | 49.4% to 55.0% |
| Toss winner | 634 of 1,234 | 51.4% | 48.6% to 54.2% |

The rating's range includes 50%, so it cannot be told apart from a coin flip.

A wider gap between the two ratings does not help:

| Gap between ratings | Matches | Favourite won |
|---|---|---|
| 0 to 10 points | 595 | 52.1% |
| 10 to 20 points | 370 | 52.2% |
| 20 to 40 points | 201 | 52.7% |
| 40 points or more | 61 | 52.5% |

Changing how the seasons are weighted does not help either. Five versions, from "this season only" to "every season counts the same", give between 52.2% and 53.1%.

The rating does better at describing a season than at calling a match. The top rated team before the playoffs won the title in 8 of 19 seasons. A random pick among the teams would be right about twice. This is a description, not a forecast, because the rating is built from the same league matches that decide who reaches the playoffs.

## What it means

- A rating can show who has had the better seasons and still say almost nothing about one match. A 20-over game between two professional sides is close to even.
- The plainest rule in the table, the side batting second, did better than the rating. A model should be checked against simple rules before anyone relies on it.
- I would use this rating as a league table that carries form from one season to the next. I would not use it to forecast a single match.

## What was wrong with my 2023 version

The script keeps the old rule so each point can be checked.

- Points were added on top of running totals, so they grew without limit. The 2008 leader finished on 129,630 points and the 2023 leader on 835,740. The script reproduces both figures from the open data.
- The result depended on the order of the matches. With a season's matches in reverse order, the leader changes in 18 of 19 seasons.
- It did not predict anything. On the same matches, the team ahead on points won 565 of 1,125, which is 50.2%.
- Renamed franchises were counted as separate teams in the combined table.

## Franchise names

Treated as one team: Delhi Daredevils and Delhi Capitals, Kings XI Punjab and Punjab Kings, Royal Challengers Bangalore and Royal Challengers Bengaluru, Rising Pune Supergiants and Rising Pune Supergiant.

Kept apart, because they are different franchises: Deccan Chargers and Sunrisers Hyderabad, Gujarat Lions and Gujarat Titans, Pune Warriors and Rising Pune Supergiant.

## What I would do next

Add what a rating cannot see: the ground, the toss decision and the eleven picked on the day. Then run the same test against the same simple rules.

## Run it

```
python analysis/ipl_rating.py
```

Python 3, standard library only. It reads `data/matches.csv`, writes the tables and the chart, and runs 11 tests. Three of the tests are tied to this copy of the data, which ends on 31 May 2026.

To rebuild the match table from the source, download `ipl_json.zip` from https://cricsheet.org/downloads/, unzip it and run:

```
python data/make_matches.py path/to/unzipped/folder
```

## What is in the repository

| Path | What it is |
|---|---|
| `data/matches.csv` | One row per match: date, teams, toss, result, winner |
| `data/make_matches.py` | Builds that table from Cricsheet's match files |
| `analysis/ipl_rating.py` | The rating, the test, the old rule and the tests |
| `outputs/prediction-test.csv` | The four rules compared |
| `outputs/by-rating-gap.csv`, `outputs/by-season.csv` | The rating's record by gap and by season |
| `outputs/weight-check.csv` | Five ways of weighting the seasons |
| `outputs/ratings-by-season.csv` | Every team's rating at the end of each season |
| `outputs/leader-and-champion.csv` | Top rated team before the playoffs against the champion |
| `outputs/coursework-rule-check.csv` | The 2023 rule in date order and in reverse order |
| `outputs/summary.md`, `outputs/chart.html`, `outputs/chart.png` | The summary and the chart |

## Source

Match data from Cricsheet, https://cricsheet.org, made available under the Open Data Commons Attribution License 1.0. See `data/README.md`.
