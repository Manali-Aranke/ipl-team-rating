"""Build data/matches.csv from Cricsheet's IPL match files.

Run:    python data/make_matches.py path/to/unzipped/ipl_json
Reads:  one JSON file per match, from https://cricsheet.org/downloads/ipl_json.zip
Writes: data/matches.csv, one row per match, oldest first.

Standard library only.
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLUMNS = ["match_id", "date", "season", "stage", "team1", "team2", "toss_winner", "toss_decision",
           "batting_first", "result", "winner", "decided_by", "city"]


def row(path):
    match = json.loads(path.read_text(encoding="utf-8"))
    info = match["info"]
    outcome = info.get("outcome", {})
    event = info.get("event", {})
    if "winner" in outcome:
        result, winner = "win", outcome["winner"]
        decided_by = "D/L" if "method" in outcome else ""
    elif outcome.get("result") == "tie" and "eliminator" in outcome:
        result, winner, decided_by = "win", outcome["eliminator"], "super over"
    elif outcome.get("result") == "tie":
        result, winner, decided_by = "tie", "", ""
    else:
        result, winner, decided_by = "no result", "", ""
    innings = match.get("innings", [])
    date = info["dates"][0]
    return {
        "match_id": path.stem,
        "date": date,
        "season": date[:4],
        "stage": event.get("stage", "League"),
        "team1": info["teams"][0],
        "team2": info["teams"][1],
        "toss_winner": info["toss"]["winner"],
        "toss_decision": info["toss"]["decision"],
        "batting_first": innings[0]["team"] if innings else "",
        "result": result,
        "winner": winner,
        "decided_by": decided_by,
        "city": info.get("city", ""),
        "_number": event.get("match_number", 999),
    }


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python data/make_matches.py path/to/unzipped/ipl_json")
    rows = [row(p) for p in sorted(Path(sys.argv[1]).glob("*.json"))]
    rows.sort(key=lambda r: (r["date"], r["_number"], int(r["match_id"])))
    with open(HERE / "matches.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print("%d matches, %s to %s" % (len(rows), rows[0]["date"], rows[-1]["date"]))


if __name__ == "__main__":
    main()
