"""Temporary: robots rules and data sources of tennis booking systems (structure only)."""
import collections
import json
import re
import urllib.parse

import scrape


def get(url):
    try:
        return scrape.fetch(url)
    except Exception as err:
        print("RESULT fetch error", url[:80], type(err).__name__, getattr(err, "code", ""), str(err)[:80])
        return None


print("RESULT ==== robots.txt")
for host in ["tennis-raschke.ebusy.de", "mttc-iphitos.ebusy.de", "widget.eversports.com", "www.eversports.de", "playtomic.com", "www.hammos-arena.com"]:
    text = get(f"https://{host}/robots.txt")
    if text is None:
        continue
    lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
    print("RESULT", host, "|", " ; ".join(lines[:10])[:300])
print("RESULT allowed raschke court page:", scrape.allowed("https://tennis-raschke.ebusy.de/court-module/3080?selectedDate=12/20/2026"))

print("RESULT ==== eversports scripts")
for name in ["single-court-booking.839160dc.js", "widget.72a2fbf3.js", "request.93c4c8d5.js"]:
    js = get("https://widget.eversports.com/widget/r/" + name)
    if js is None:
        continue
    paths = collections.Counter(re.findall(r"[\"'`](/(?:widget/)?api/[\w/\-\.${}]+)", js))
    print("RESULT", name, len(js), "bytes | api paths:", dict(paths.most_common(12)))
    for m in list(re.finditer(r"slot", js))[:3]:
        print("RESULT   slot ctx |", " ".join(js[max(0, m.start() - 110):m.end() + 160].split())[:260])

print("RESULT ==== etennis structure")
html = get("https://www.hammos-arena.com/reservierung?c=2631")
if html:
    print("RESULT slot classes:", dict(collections.Counter(re.findall(r'class="([^"]*\bslot\b[^"]*)"', html)).most_common(10)))
    for m in list(re.finditer(r'<[^>]+day-courts[^>]*>', html))[:3]:
        print("RESULT day-courts tag |", m.group(0)[:200])
    for m in list(re.finditer(r'<[^>]+class="[^"]*\bslot\b(?![^"]*pastSlot)[^"]*"[^>]*>', html))[:4]:
        print("RESULT slot tag |", m.group(0)[:260])
    for m in list(re.finditer(r'<[^>]+pastSlot[^>]*>', html))[:1]:
        print("RESULT pastSlot tag |", m.group(0)[:260])
    for m in list(re.finditer(r'<[^>]+class="[^"]*\bcourt\b[^"]*"[^>]*>', html))[:2]:
        print("RESULT court tag |", m.group(0)[:200], "|", " ".join(re.sub(r"<[^>]+>", " ", html[m.end():m.end() + 300]).split())[:80])
    first = re.search(r'day-courts', html)
    if first:
        print("RESULT first day block |", " ".join(html[first.start() - 60:first.start() + 1500].split())[:1500])

print("RESULT ==== playtomic")
tenant = "12d41a84-4301-4dd9-b2ff-539c0f9b2d86"
for url in [
    f"https://playtomic.com/api/clubs/availability?tenant_id={tenant}&date=2026-12-17&sport_id=TENNIS",
    f"https://api.playtomic.com/v1/availability?user_id=me&tenant_id={tenant}&sport_id=TENNIS&local_start_min=2026-12-17T00:00:00&local_start_max=2026-12-17T23:59:59",
]:
    try:
        print("RESULT robots allowed:", scrape.allowed(url))
    except Exception as err:
        print("RESULT robots check failed", type(err).__name__)
    text = get(url)
    if not text:
        continue
    try:
        data = json.loads(text)
    except ValueError:
        print("RESULT not json:", text[:150].replace("\n", " "))
        continue
    print("RESULT ok", url.split("?")[0], type(data).__name__, "| resources", len(data))
    if data:
        print("RESULT keys", sorted(data[0]), "| slots on first", len(data[0].get("slots", [])))
        print("RESULT sample", json.dumps(data[0], ensure_ascii=False)[:420])
        print("RESULT free slots total", sum(len(r.get("slots", [])) for r in data))
