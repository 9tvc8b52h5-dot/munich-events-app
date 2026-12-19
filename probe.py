"""Temporary: find muenchen.de's exhibition listing and check the markup. Counts and path shapes only."""
import collections, re, sys, time
sys.path.insert(0, ".")
import scrape

BASE = "https://www.muenchen.de"
hub = scrape.fetch_allowed(BASE + "/veranstaltungen/event")
print("RESULT hub bytes", len(hub), "| itemtype Event", hub.count("schema.org/Event"))
paths = collections.Counter(re.sub(r"[?#].*", "", p) for p in re.findall(r'href="((?:https://www\.muenchen\.de)?/veranstaltungen[^"]*)"', hub))
short = sorted({re.sub(r"^https://www\.muenchen\.de", "", p) for p in paths if p.count("/") <= 4})
print("RESULT hub paths (up to 4 segments):", len(short), short[:60])
words = sorted({p for p in re.findall(r'/veranstaltungen/[a-z0-9/-]*(?:ausstell|museum|kunst)[a-z0-9/-]*', hub)})
print("RESULT hub paths mentioning ausstell/museum/kunst:", words[:20])

guesses = ["/veranstaltungen/event/ausstellungen", "/veranstaltungen/event/ausstellung", "/veranstaltungen/event/museen", "/veranstaltungen/event/kunst-ausstellungen",
           "/veranstaltungen/event/kunst-und-ausstellungen", "/veranstaltungen/ausstellungen", "/veranstaltungen/event/museen-ausstellungen"]
for guess in words[:3] + guesses:
    time.sleep(2)
    try:
        html = scrape.fetch_allowed(BASE + guess)
    except Exception as err:
        print("RESULT", guess, "->", type(err).__name__, getattr(err, "code", ""))
        continue
    found = scrape.microdata(html, dict(name="p", category="Exhibition", whole_run=True), BASE + guess)
    spans = [(scrape.dt.date.fromisoformat(e["end"]) - scrape.dt.date.fromisoformat(e["start"])).days for e in found]
    print("RESULT", guess, "| bytes", len(html), "| itemtype Event", html.count("schema.org/Event"), "| events read", len(found),
          "| with venue", sum(1 for e in found if e["venue"]), "| ranges >0 days", sum(1 for d in spans if d > 0), "| longest", max(spans or [0]),
          "| pagination hints", len(re.findall(r'rel="next"|[?&]page=\d+|seite=\d+', html)))
