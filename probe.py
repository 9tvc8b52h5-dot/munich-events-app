"""Temporary: does muenchen.de list exhibitions in the markup the existing microdata reader understands? Counts and structure only."""
import collections, re, sys, time
sys.path.insert(0, ".")
import scrape

BASE = "https://www.muenchen.de"
hub = scrape.fetch_allowed(BASE + "/veranstaltungen/event")
slugs = sorted(set(re.findall(r'href="(?:https://www\.muenchen\.de)?/veranstaltungen/event/([a-z0-9-]+)"', hub)))
print("RESULT category slugs on the events page:", slugs)
cands = [s for s in slugs if re.search(r"ausstell|museum|kunst|galerie", s)]
print("RESULT candidates:", cands)
for number, slug in enumerate(cands[:4]):
    time.sleep(2)
    url = f"{BASE}/veranstaltungen/event/{slug}"
    try:
        html = scrape.fetch_allowed(url)
    except Exception as err:
        print("RESULT", slug, "failed", type(err).__name__, getattr(err, "code", ""))
        continue
    source = dict(name="p", category="Exhibition", whole_run=True)
    found = scrape.microdata(html, source, url)
    spans = [(scrape.dt.date.fromisoformat(e["end"]) - scrape.dt.date.fromisoformat(e["start"])).days for e in found]
    pages = re.findall(r'(?:rel="next"|[?&]page=\d+|seite=\d+)', html)
    print("RESULT", slug, "| bytes", len(html), "| events read", len(found), "| itemtype Event", html.count("schema.org/Event"),
          "| with venue", sum(1 for e in found if e["venue"]), "| ranges >0 days", sum(1 for d in spans if d > 0),
          "| longest range days", max(spans or [0]), "| start dates", (min((e["start"] for e in found), default=None), max((e["start"] for e in found), default=None)),
          "| pagination hints", len(pages))
