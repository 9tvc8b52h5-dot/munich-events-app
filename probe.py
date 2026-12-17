"""Temporary: markup skeleton (text removed) of the cinema showtime blocks."""
import re

import scrape


def skeleton(s):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{4,})<", lambda m: m.group(0) if re.fullmatch(r"\s*\d\d:\d\d\s*", m.group(1)) else ">…<", s)
    s = re.sub(r'(href|src|srcset|style|alt|title|data-[\w-]*image[\w-]*)="[^"]{40,}"', r'\1="…"', s)
    return s


def show(tag, text, limit=900):
    print("RESULT", tag, text[:limit])


kino = scrape.fetch_allowed("https://www.kino.de/kinoprogramm/stadt/muenchen/stadtteil/ludwigsvorstadt-isarvorstadt/kino/mathaeser-der-filmpalast/")
first = re.search(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", kino)
start = max(0, first.start() - 1800)
show("kino.de around first time:", skeleton(kino[start:first.start() + 500]), 1800)
params = re.findall(r'href="([^"]*(?:datum|date|day|tag)=[^"]*)"', kino)
show("kino.de date links:", str(sorted(set(re.sub(r"\d{4}-\d\d-\d\d", "YYYY-MM-DD", p)[:110] for p in params))[:6]))

home = scrape.fetch_allowed("https://www.mathaeser.de/")
film = re.search(r'href="(/mm/filmdetail/[^"]+)"', home)
show("mathaeser first film link shape:", re.sub(r"[A-Z0-9]{6,}$", "CODE", film.group(1))[:90])
page = scrape.fetch_allowed("https://www.mathaeser.de" + film.group(1))
show("mathaeser film page bytes:", str(len(page)) + " times " + str(len(re.findall(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", page))))
hints = sorted(set(re.sub(r"\d+", "N", h)[:80] for h in re.findall(r'(?:"|\')(/[\w/.-]*(?:api|json|ajax|vorstellung|spielzeit|shows|performance|programm)[\w/.?=&-]*)(?:"|\')', page, re.I)))
show("mathaeser endpoint hints:", str(hints[:14]), 1200)
first = re.search(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", page)
if first:
    show("mathaeser film page around first time:", skeleton(page[max(0, first.start() - 900):first.start() + 300]), 1300)
hint2 = sorted(set(re.sub(r"\d+", "N", h)[:90] for h in re.findall(r'(?:src|href)="([^"]*(?:\.js|api)[^"]*)"', home)))
show("mathaeser scripts:", str(hint2[:10]), 1000)
