"""Temporary: courts, open hours and booked slots per sport at the Haar widget (structure only)."""
import collections
import json
import re
import urllib.error
import urllib.parse
import urllib.request

import scrape

HOME = "https://www.eversports.de"
SPORTS = [dict(id="433", name="Tennis", slug="tennis", uuid="b38729e9-69de-11e8-bdc6-02bd505aa7b2"),
          dict(id="3247", name="Rebound Ace", slug="rebound-ace", uuid="bb7fb5c5-87fe-4378-a3fb-7adfe2b86162")]


def flat(text, n):
    return " ".join(str(text).split())[:n]


def post(path, fields):
    request = urllib.request.Request(HOME + path, data=urllib.parse.urlencode(fields).encode(), headers={
        "User-Agent": scrape.UA, "X-Requested-With": "XMLHttpRequest", "Referer": "https://widget.eversports.com/w/hwhk63",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "Accept": "text/html,*/*"})
    return urllib.request.urlopen(request, timeout=60).read().decode("utf-8", "replace")


widget = scrape.fetch("https://widget.eversports.com/w/hwhk63")
print("RESULT all sport tabs:", re.findall(r"<li data-id='(\d+)' data-name=\"([^\"]+)\" data-slug=\"([^\"]+)\"", widget))

for sport in SPORTS:
    for days in ("14",):
        fields = {"facilityShortId": "hwhk63", "date": "2026-12-18", "calendarDays": days, "collapseDays": "false"}
        fields.update({f"sport[{k}]": v for k, v in sport.items()})
        try:
            html = post("/widget/api/booking/calendar/update", fields)
        except Exception as err:
            print("RESULT", sport["name"], "step1 error", type(err).__name__, getattr(err, "code", ""))
            continue
        dates = re.findall(r'<tbody data-date="([^"]+)"', html)
        courts = re.findall(r'<tr[^>]*data-court="(\d+)"[^>]*>\s*(?:<[^>]+>\s*)*?<[^>]*court-name[^>]*>(.*?)</', html, re.S)
        print("RESULT ====", sport["name"], "| calendarDays", days, "| days in grid", len(dates), dates[:2], dates[-1:], "| max-calendar-days",
              re.findall(r'data-max-calendar-days="(\d+)"', html)[:1], "interface-days", re.findall(r'data-interface-days="(\d+)"', html)[:1])
        print("RESULT courts:", [(c, flat(re.sub(r"<[^>]+>", " ", n), 40)) for c, n in courts[:10]])
        ids = sorted(set(re.findall(r'data-court="(\d+)"', html)))
        row = re.search(r'<tr[^>]*data-court="%s"[^>]*>' % ids[0], html) if ids else None
        if row:
            print("RESULT row tag |", flat(row.group(0), 200))
            print("RESULT row start |", flat(html[row.end():row.end() + 1300], 1300))
        hours = collections.Counter(re.findall(r'data-start="(\d{4})" data-end="\d{4}" data-open="(\w+)"', html))
        print("RESULT open flags:", dict(collections.Counter(flag for (_, flag) in hours.elements())), "| distinct starts", len({s for s, _ in hours}),
              sorted({s for s, _ in hours})[:3], sorted({s for s, _ in hours})[-2:])
        query = urllib.parse.urlencode([("facilityId", "24105"), ("sport", sport["slug"]), ("startDate", "2026-12-18")] + [("courts[]", c) for c in ids])
        try:
            slots = json.loads(scrape.fetch(f"{HOME}/widget/api/slot?{query}"))["slots"]
            per_day = collections.Counter(s["date"] for s in slots)
            print("RESULT booked half-hour slots per day:", dict(sorted(per_day.items())), "| statuses", collections.Counter((s["present"], bool(s["booking"])) for s in slots))
            print("RESULT sample start values:", sorted({s["start"] for s in slots})[:6], "| courts", sorted({s["court"] for s in slots}))
        except Exception as err:
            print("RESULT slot error", type(err).__name__, getattr(err, "code", ""), str(err)[:100])
