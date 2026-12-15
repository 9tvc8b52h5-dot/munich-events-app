"""Temporary: find where the showtimes sit inside the kinoprogramm.com page."""
import json
import re

import scrape

url = "https://www.kinoprogramm.com/kino/muenchen/mathaeser-filmpalast-54158"
page = scrape.fetch(url)

print("RESULT scripts:")
for m in re.finditer(r"<script([^>]*)>(.*?)</script>", page, re.S):
    attrs, body = m.group(1), m.group(2)
    if len(body) > 2000 or "ld+json" in attrs or "__NEXT_DATA__" in attrs:
        print("RESULT |", " ".join(attrs.split())[:80], "|", len(body), "bytes |", " ".join(body[:70].split()))

for m in re.finditer(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', page, re.S):
    try:
        data = json.loads(m.group(1))
    except ValueError as err:
        print("RESULT ld+json unreadable", err)
        continue
    items = data if isinstance(data, list) else [data]
    for item in items:
        if not isinstance(item, dict):
            continue
        kind = item.get("@type")
        print("RESULT ld+json", kind, "keys:", sorted(item)[:14])
        for key in ("event", "events", "subEvent", "itemListElement", "containsPlace", "workPresented"):
            if key in item:
                sub = item[key]
                print("RESULT   ", key, type(sub).__name__, len(sub) if hasattr(sub, "__len__") else "")
                first = sub[0] if isinstance(sub, list) and sub else sub
                if isinstance(first, dict):
                    print("RESULT     first keys:", sorted(first)[:16])
                    print("RESULT     first:", json.dumps(first, ensure_ascii=False)[:500])

print("RESULT counts: ScreeningEvent", page.count("ScreeningEvent"), "| startDate", page.count("startDate"),
      "| performances", page.count("performances"), "| showtimes", page.count("showtimes"), "| self.__next_f", page.count("self.__next_f"))
times = [m.start() for m in re.finditer(r"\b[012]\d:[0-5]\d\b", page)]
print("RESULT time-like strings", len(times))
for pos in times[:2]:
    print("RESULT around time |", " ".join(page[max(0, pos - 420):pos + 160].split()))
