"""Temporary: counts inside the stored cinema data (numbers only)."""
import collections
import json

data = json.load(open("events.json", encoding="utf-8"))
cinema = data.get("cinema") or {}
print("RESULT updated", cinema.get("updated"), "| theaters", [t["name"] for t in cinema.get("theaters", [])], "| links", len(cinema.get("links", [])))
for t in cinema.get("theaters", []):
    per_day = collections.Counter(d for f in t["films"] for d in f["days"])
    shows = collections.Counter()
    for f in t["films"]:
        for d, groups in f["days"].items():
            shows[d] += sum(len(times) for _, times in groups)
    print("RESULT", t["name"], "| stale", t.get("stale"), "| films per day", dict(sorted(per_day.items())[:10]))
    print("RESULT   showings per day", dict(sorted(shows.items())[:10]))
