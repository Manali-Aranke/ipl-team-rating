# Data

## matches.csv

One row per Indian Premier League match, oldest first: 1,243 matches from 18 April 2008 to 31 May 2026.

| Column | Meaning |
|---|---|
| `match_id` | Cricsheet's match number |
| `date` | Date of the match |
| `season` | Year the match was played |
| `stage` | League, or the playoff round (Qualifier 1, Eliminator, Qualifier 2, Final and the older Semi Final names) |
| `team1`, `team2` | The two teams, named as they were at the time |
| `toss_winner`, `toss_decision` | Who won the toss and whether they chose to bat or field |
| `batting_first` | The team that batted first |
| `result` | `win` or `no result` |
| `winner` | The winning team. For a tie settled by a super over, the super over winner |
| `decided_by` | Blank, `super over` or `D/L` (a rain-adjusted target) |
| `city` | City of the ground, where Cricsheet gives one |

## Source and licence

Contains information from Cricsheet, https://cricsheet.org, which is made available under the Open Data Commons Attribution License (ODC-By) 1.0: https://opendatacommons.org/licenses/by/1-0/

File used: `ipl_json.zip` from https://cricsheet.org/downloads/, downloaded on 25 December 2026.

`matches.csv` is a table made from those files and is shared under the same licence. Credit Cricsheet if you reuse it.

## What was changed from the source

- Only match-level facts are kept. The ball by ball records, the player lists and the names of the match officials are left out.
- `season` is the calendar year of the match. Cricsheet labels three seasons across two years (2007/08, 2009/10, 2020/21).
- A tie with a super over is recorded as a win for the side that won the super over.
- Team names are left as Cricsheet records them. The analysis script joins the renamed franchises.

## Rebuild it

```
python data/make_matches.py path/to/unzipped/ipl_json
```
