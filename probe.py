"""Temporary: why does the hammos arena reading find no free hours? Counts only."""
import collections
import datetime as dt
import re

import scrape

today = dt.datetime.now(scrape.TZ).date()
total = 0
for offset in range(0, 14, 1):
    day = today + dt.timedelta(offset)
    midnight = dt.datetime.combine(day, dt.time(0), scrape.TZ)
    url = f"https://www.hammos-arena.com/reservierung?c=2631&d={int(midnight.timestamp())}"
    html = scrape.fetch_allowed(url)
    stamps = re.findall(r'data-dt="(\d+)"', html)
    shown = sorted({dt.datetime.fromtimestamp(int(s), scrape.TZ).date().isoformat() for s in stamps})
    classes = collections.Counter(re.findall(r'<div class="(slot[^"]*|pastSlot)" data-id', html) + re.findall(r'<div class="(pastSlot)"', html))
    kinds = collections.Counter("av" if "av" in c.split() else "past" if c == "pastSlot" else "res" if "res" in c.split() else "other:" + c for c in classes.elements())
    found = scrape.etennis_slots(html)
    total += len(found)
    print("RESULT", day, "| page days", shown, "| len", len(html), "| kinds", dict(kinds), "| etennis_slots", len(found))
print("RESULT total free hours found", total)
sample = scrape.fetch_allowed("https://www.hammos-arena.com/reservierung?c=2631")
print("RESULT default page: av", len(re.findall(r'class="slot av', sample)), "| data-dt", len(re.findall(r'data-dt=', sample)), "| etennis_slots", len(scrape.etennis_slots(sample)))
print("RESULT any text about login/closed:", re.findall(r"(?:Winterpause|geschlossen|Saison|nicht buchbar|angemeldet)[^<]{0,80}", sample)[:5])
