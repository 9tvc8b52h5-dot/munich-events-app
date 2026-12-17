"""Temporary: markup skeleton (text removed) of Mathaeser's programme page."""
import re

import scrape


def skeleton(s):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{4,})<", lambda m: m.group(0) if re.fullmatch(r"\s*\d\d:\d\d\s*", m.group(1)) else ">…<", s)
    s = re.sub(r'(href|src|srcset|style|alt|title)="[^"]{30,}"', r'\1="…"', s)
    s = re.sub(r"/[A-Z0-9]{8,}\b", "/CODE", s)
    return s


def show(tag, text, limit=900):
    print("RESULT", tag, text[:limit])


for path in ["/mm/programm", "/mm/programm?datum=2026-12-19"]:
    try:
        page = scrape.fetch_allowed("https://www.mathaeser.de" + path)
    except Exception as err:
        show(path, "ERR " + type(err).__name__ + " " + str(err)[:100])
        continue
    times = re.findall(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", page)
    links = re.findall(r'href="(/mm/programm/vorstellung/[^"]+)"', page)
    show(path, f"bytes {len(page)} clock-times {len(times)} vorstellung-links {len(links)} filmdetail {len(set(re.findall(r'/mm/filmdetail/[^\"/]+', page)))}")
    days = re.findall(r'(?:data-(?:date|day|datum)|datum|date)=["\']?(\d{4}-\d\d-\d\d|\d\d\.\d\d\.\d{4})', page)
    show("  day markers", str(sorted(set(days))[:20]), 500)
    dl = sorted(set(re.sub(r"\d{4}-\d\d-\d\d", "YYYY-MM-DD", h)[:90] for h in re.findall(r'href="([^"]*(?:datum|date|tag|day)=[^"]*)"', page)))
    show("  date links", str(dl[:6]), 500)
    m = re.search(r'<a[^>]+/mm/programm/vorstellung/', page)
    if m:
        show("  around first showtime link:", skeleton(page[max(0, m.start() - 1400):m.start() + 450]), 1700)
    if path == "/mm/programm":
        break
