"""Temporary: showtime block markup of Mathaeser's programme page (short texts kept)."""
import re

import scrape


def skeleton(s, keep=45):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{%d,})<" % (keep + 1), ">…<", s)
    s = re.sub(r'(href|src|srcset|style|alt|title)="[^"]{30,}"', r'\1="…"', s)
    s = re.sub(r"\[[0-9A-Z,]{40,}\]", "[IDS]", s)
    s = re.sub(r"\b[0-9A-F]{4,8}8000023BWDJVCF\b", "ID", s)
    return s


def show(tag, text, limit=900):
    print("RESULT", tag, text[:limit])


page = scrape.fetch_allowed("https://www.mathaeser.de/mm/programm")
nav = re.search(r'<div class="prog-nav[^"]*"[^>]*>.*?(?=<div class="slider-6-program")', page, re.S)
show("nav:", skeleton(nav.group(0)) if nav else "none", 1500)
starts = [m.start() for m in re.finditer(r'<div class="prog2__cont', page)]
show("count prog2__cont", str(len(starts)))
show("first block:", skeleton(page[starts[0]:starts[1]]), 1800)
show("second block:", skeleton(page[starts[1]:starts[2]]), 1200)
# where do film titles live?
for m in list(re.finditer(r'/mm/filmdetail/', page))[:2]:
    show("film link context:", skeleton(page[max(0, m.start() - 700):m.start() + 400]), 1200)
shows = re.findall(r'class="prog2__(\w+)', page)
import collections
show("prog2 classes:", str(collections.Counter(shows).most_common(14)), 600)
wr = [m.start() for m in re.finditer(r"prog-day__wrapper", page)]
show("day wrappers:", str(len(wr)))
