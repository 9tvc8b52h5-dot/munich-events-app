"""Temporary: print counts and dates only, using the real parser."""
import datetime as dt, json
import scrape

for source in json.load(open("sources.json", encoding="utf-8")):
    if not source.get("private"):
        continue
    try:
        found = scrape.read_source(source, dt.datetime.now(scrape.TZ).date())
    except Exception as err:
        print("RESULT", source["name"], type(err).__name__, getattr(err, "code", ""))
        continue
    days = sorted(e["start"] for e in found)
    print("RESULT", source["name"], len(found), "entries", days[:1], "to", days[-1:],
          "| venue", sum(bool(e["venue"]) for e in found), "| time", sum(bool(e["time"]) for e in found))
