"""Temporary: raw slot markup (hammos arena) and the Eversports script host."""
import collections
import re

import scrape


def get(url):
    try:
        return scrape.fetch(url)
    except Exception as err:
        print("RESULT fetch error", url[:90], type(err).__name__, getattr(err, "code", ""))
        return None


def flat(text, n):
    return " ".join(text.split())[:n]


html = get("https://www.hammos-arena.com/reservierung?c=2631&d=1797577200")
if html:
    for label, needle in [("av", 'class="slot av'), ("res", 'class="slot price'), ("last av", ' last "')]:
        for m in list(re.finditer(re.escape(needle), html))[:2]:
            print("RESULT", label, "|", flat(html[max(0, m.start() - 160):m.start() + 330], 520))
    body = html.find('class="day-body"')
    print("RESULT day-body start |", flat(html[body:body + 900], 900))

for host in ["https://www.eversports.de", "https://widget.eversports.com"]:
    for name in ["single-court-booking.839160dc.js", "widget.72a2fbf3.js"]:
        js = get(f"{host}/widget/r/{name}")
        if js is None:
            continue
        paths = collections.Counter(re.findall(r"[\"'`](/(?:widget/)?(?:api|s)/[\w/\-\.${}\[\]?=&]+)", js))
        print("RESULT", host[8:], name, len(js), "bytes | paths:", dict(paths.most_common(14)))
        for m in list(re.finditer(r"slot", js))[:3]:
            print("RESULT   ctx |", flat(js[max(0, m.start() - 120):m.end() + 200], 300))
