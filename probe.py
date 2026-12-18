"""Temporary: why do most of Mathaeser's showings land on the wrong days?"""
import collections
import datetime as dt
import re

import scrape

html = scrape.fetch_allowed("https://www.mathaeser.de/mm/programm")
today = dt.datetime.now(scrape.TZ).date()
print("RESULT today", today, "| body date", re.search(r'data-x-date="([^"]+)"', html).group(1))
parser = scrape.Mathaeser()
parser.feed(html)
print("RESULT films", len(parser.films), "| perfs", sum(len(f["perfs"]) for f in parser.films))
labels = collections.Counter()
unmapped = mapped = 0
for film in parser.films:
    when = {i: n["index"] for n in film["navs"] for i in n["ids"]}
    for n in film["navs"]:
        labels[(n["index"], " ".join(n["label"].split()))] += 1
    for p in film["perfs"]:
        if p["id"] in when:
            mapped += 1
        else:
            unmapped += 1
print("RESULT mapped", mapped, "unmapped", unmapped)
print("RESULT nav labels (index, label): films", sorted(labels.items())[:16])
first = parser.films[0]
print("RESULT film 1", first["title"], "| navs", [(n["index"], " ".join(n["label"].split()), len(n["ids"])) for n in first["navs"]], "| perfs", len(first["perfs"]))
films = scrape.mathaeser_page(html, "https://www.mathaeser.de/mm/programm", today)
per_day = collections.Counter(d for f in films for d in f["days"])
print("RESULT films per day", dict(sorted(per_day.items())))
shows = collections.Counter()
for f in films:
    for d, groups in f["days"].items():
        shows[d] += sum(len(t) for _, t in groups)
print("RESULT showings per day", dict(sorted(shows.items())))
