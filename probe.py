"""Temporary: how the Eversports court calendar asks for its slots."""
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


def lines(label, text, size=230):
    text = flat(text, 4000)
    for i in range(0, len(text), size):
        print("RESULT", label, "|", text[i:i + size])


js = get("https://www.eversports.de/widget/r/single-court-booking.839160dc.js")
if js:
    at = js.find('$.get("/widget/api/slot"')
    lines("before slot call", js[max(0, at - 1500):at + 60])
    at = js.find("booking/calendar/update")
    lines("calendar update", js[max(0, at - 700):at + 500])

widget = get("https://widget.eversports.com/w/hwhk63")
if widget:
    for name in ["court", "sport", "calendar"]:
        found = re.findall(r"<[^>]+(?:data-%s[\w-]*|id=\"[^\"]*%s[^\"]*\")[^>]*>" % (name, name), widget)
        print("RESULT elements with", name, len(found))
        for tag in found[:6]:
            print("RESULT   |", flat(tag, 210))
    for m in list(re.finditer(r"<select[^>]*>.*?</select>", widget, re.S))[:3]:
        print("RESULT select |", flat(m.group(0), 400))
    for m in list(re.finditer(r'Rebound Ace', widget))[:2]:
        print("RESULT sport tab |", flat(widget[max(0, m.start() - 260):m.end() + 120], 400))
