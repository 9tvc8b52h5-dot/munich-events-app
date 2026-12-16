"""Temporary: week structure of the hammos arena booking page and data source of the Eversports widget."""
import collections
import re
import urllib.parse

import scrape


def get(url):
    try:
        return scrape.fetch(url)
    except Exception as err:
        print("RESULT fetch error", url[:90], type(err).__name__, getattr(err, "code", ""))
        return None


def flat(text, n):
    return " ".join(text.split())[:n]


print("RESULT ==== etennis")
url = "https://www.hammos-arena.com/reservierung?c=2631"
html = get(url)
if html:
    head = html.find('class="day-head"')
    print("RESULT before first day-head |", flat(html[max(0, head - 2600):head], 2600))
    for label, pattern in [("av", r'<div class="slot av[^"]*"[^>]*>.{0,260}'), ("res", r'<div class="slot [^"]*\bres\b[^"]*"[^>]*>.{0,200}'),
                           ("plain", r'<div class="slot"[^>]*>.{0,200}'), ("last", r'<div class="slot[^"]*\blast\b[^"]*"[^>]*>.{0,200}')]:
        for m in list(re.finditer(pattern, html, re.S))[:2]:
            print("RESULT", label, "|", flat(m.group(0), 330))
    nav = collections.Counter(re.findall(r'href="([^"]*(?:reservierung|week|woche|datum|date|\?d=|&d=)[^"]*)"', html))
    print("RESULT nav links:", [k[:90] for k in list(nav)[:14]])
    print("RESULT data-date:", re.findall(r'data-(?:date|day|datum)="([^"]+)"', html)[:12])
    print("RESULT data attrs on day columns:", collections.Counter(re.findall(r'<div class="day"[^>]*>', html)).most_common(3))
    print("RESULT header text |", flat(re.sub(r"<[^>]+>", " ", html[head - 1200:head + 400]), 500))
    print("RESULT hours-like text |", re.findall(r"\b[01]?\d[:.]00\b", re.sub(r"<[^>]+>", " ", html[head - 2600:head + 3000]))[:20])

print("RESULT ==== eversports")
widget = get("https://widget.eversports.com/w/hwhk63")
if widget:
    sources = re.findall(r'<script[^>]+src="([^"]+)"', widget)
    for src in sources:
        if "booking" not in src and "widget." not in src and "request" not in src:
            continue
        full = urllib.parse.urljoin("https://widget.eversports.com/w/hwhk63", src)
        js = get(full)
        if js is None:
            continue
        paths = collections.Counter(re.findall(r"[\"'`](/(?:widget/)?(?:api|s)/[\w/\-\.${}\[\]?=&]+)", js))
        print("RESULT", full[-50:], len(js), "bytes | paths:", dict(paths.most_common(14)))
        for m in list(re.finditer(r"slot", js))[:3]:
            print("RESULT   ctx |", flat(js[max(0, m.start() - 120):m.end() + 200], 300))
