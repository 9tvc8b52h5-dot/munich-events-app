"""Temporary: print counts, dates and page numbering only."""
import re, time
import scrape

base = "https://www.muenchen.de/veranstaltungen/"
for name in ["events/sport.html", "events/messen.html", "event/konzerte"] + [f"event/konzerte?page={n}" for n in range(1, 5)]:
    try:
        html = scrape.fetch_allowed(base + name)
    except Exception as err:
        print("RESULT", name, type(err).__name__, getattr(err, "code", ""))
        continue
    found = scrape.microdata(html, {"name": "m", "category": "x"}, base + name)
    days = sorted(e["start"] for e in found)
    pages = sorted({int(n) for n in re.findall(r"[?&;]page=(\d+)", html)})
    print("RESULT", name, len(found), "entries", days[:1], days[-1:], "| distinct", len({(e["title"], e["start"], e["time"], e["venue"]) for e in found}),
          "| page links", pages[:3], pages[-3:], "| microdata events", html.count("schema.org/Event"), "| ld+json", html.count("ld+json"))
    time.sleep(2)
