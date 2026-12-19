"""Temporary: what are the 100 entries on muenchen.de's exhibition list? Counts only, no titles or venues."""
import collections, re, sys, time
sys.path.insert(0, ".")
import scrape

URL = "https://www.muenchen.de/veranstaltungen/event/ausstellungen"
html = scrape.fetch_allowed(URL)
lst = scrape.Listing(); lst.feed(html)
items = lst.items
print("RESULT items", len(items), "| with startDate", sum(1 for i in items if i.get("startDate")), "| with endDate", sum(1 for i in items if i.get("endDate")),
      "| with sessions", sum(1 for i in items if i["sessions"]), "| sessions per item", collections.Counter(len(i["sessions"]) for i in items).most_common(6))
spans = collections.Counter()
for i in items:
    s, e = i.get("startDate"), i.get("endDate")
    if s and e:
        d = (scrape.dt.date.fromisoformat(e) - scrape.dt.date.fromisoformat(s)).days
        spans["0" if d == 0 else "1-7" if d <= 7 else "8-31" if d <= 31 else "32-120" if d <= 120 else ">120"] += 1
    else:
        spans["missing"] += 1
print("RESULT raw startDate..endDate span buckets (days)", dict(spans))
titles = collections.Counter(" ".join(i["name"].lower().split()) for i in items)
print("RESULT distinct titles", len(titles), "| titles listed more than once", sum(1 for n in titles.values() if n > 1), "| max repeats", max(titles.values()))
print("RESULT distinct venues", len({" ".join(i["location"].split()) for i in items}))
starts = sorted(i.get("startDate", "") for i in items)
print("RESULT startDate range", starts[0], starts[-1], "| distinct start days", len(set(starts)))
kinds = collections.Counter()
for i in items:
    n = i["name"].lower()
    kinds["tour/workshop/talk"] += bool(re.search(r"führung|rundgang|workshop|vortrag|gespräch|lesung|kurs|familien|kinder|tour", n))
    kinds["opening"] += bool(re.search(r"vernissage|eröffnung|finissage", n))
print("RESULT title kinds", dict(kinds))
print("RESULT page markers", {k: len(re.findall(p, html)) for k, p in {"rel next": r'rel="next"', "page=": r'[?&]page=\d+', "seite=": r'seite=\d+', "weitere": r'(?i)mehr laden|weitere|load more'}.items()})
for query in ("?page=2", "?seite=2"):
    time.sleep(2)
    try:
        h2 = scrape.fetch_allowed(URL + query)
    except Exception as err:
        print("RESULT", query, "->", type(err).__name__, getattr(err, "code", "")); continue
    l2 = scrape.Listing(); l2.feed(h2)
    t2 = {" ".join(i["name"].lower().split()) for i in l2.items}
    print("RESULT", query, "items", len(l2.items), "| titles not on page 1", len(t2 - set(titles)))
