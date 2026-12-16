"""Temporary: try the two requests behind the Haar court calendar (structure only)."""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

import scrape

HOME = "https://www.eversports.de"


def flat(text, n):
    return " ".join(str(text).split())[:n]


def lines(label, text, size=230, limit=1600):
    text = flat(text, limit)
    for i in range(0, len(text), size):
        print("RESULT", label, "|", text[i:i + size])


def post(path, fields):
    request = urllib.request.Request(HOME + path, data=urllib.parse.urlencode(fields).encode(), headers={
        "User-Agent": scrape.UA, "X-Requested-With": "XMLHttpRequest", "Referer": "https://widget.eversports.com/w/hwhk63",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "Accept": "text/html,application/json,*/*"})
    try:
        return urllib.request.urlopen(request, timeout=60).read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        print("RESULT POST", path, "HTTP", err.code, flat(err.read().decode("utf-8", "replace"), 160))
    except Exception as err:
        print("RESULT POST", path, type(err).__name__)


js = scrape.fetch(HOME + "/widget/r/single-court-booking.839160dc.js")
for needle in ["calendarDays", "collapseDays", "function updateAllSlots", "calendar={", "calendar ="]:
    for m in list(re.finditer(re.escape(needle), js))[:2]:
        lines("js " + needle, js[max(0, m.start() - 150):m.start() + 420], limit=560)
widget = scrape.fetch("https://widget.eversports.com/w/hwhk63")
lines("calendar-title", re.search(r'<div id="calendar-title"[^>]*>', widget).group(0), limit=700)
for m in list(re.finditer(r"calendar\s*=\s*\{", widget))[:2]:
    lines("page calendar", widget[m.start():m.start() + 400], limit=420)

sport = dict(id="3247", name="Rebound Ace", slug="rebound-ace", uuid="bb7fb5c5-87fe-4378-a3fb-7adfe2b86162")
fields = {"facilityShortId": "hwhk63", "date": "2026-12-18", "calendarDays": "7", "collapseDays": "false"}
fields.update({f"sport[{k}]": v for k, v in sport.items()})
html = post("/widget/api/booking/calendar/update", fields)
if html:
    print("RESULT step1", len(html), "bytes | courts:", sorted(set(re.findall(r'data-court="([^"]+)"', html)))[:12],
          "| court-name", html.count("court-name"), "| date-table", html.count("date-table"))
    lines("grid start", html[html.find("date-table") - 80:], limit=900)
    cells = re.findall(r"<td[^>]*data-[^>]*>", html)
    print("RESULT cells", len(cells), [flat(c, 150) for c in cells[:4]])
    courts = sorted(set(re.findall(r'data-court="([^"]+)"', html)))
    query = urllib.parse.urlencode([("facilityId", "24105"), ("sport", "rebound-ace"), ("startDate", "2026-12-18")] + [("courts[]", c) for c in courts])
    try:
        data = json.loads(scrape.fetch(f"{HOME}/widget/api/slot?{query}"))
        slots = data.get("slots", data) if isinstance(data, dict) else data
        print("RESULT step2 type", type(data).__name__, "keys", sorted(data)[:8] if isinstance(data, dict) else "", "| slots", len(slots))
        for slot in slots[:3]:
            print("RESULT   slot |", flat(json.dumps(slot, ensure_ascii=False), 260))
    except Exception as err:
        print("RESULT step2 error", type(err).__name__, getattr(err, "code", ""), str(err)[:100])
