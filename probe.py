"""Temporary: which data services do CinemaxX's page scripts call for showtimes?"""
import re
import time

import scrape

html = scrape.fetch_allowed("https://www.cinemaxx.de/kinoprogramm/munchen/jetzt-im-kino")
scripts = sorted(set(re.findall(r'<script[^>]+src="(https://www\.cinemaxx\.de/_next/static/[^"]+\.js)"', html)))
print("RESULT scripts", len(scripts))
found = {}
for url in scripts[:70]:
    try:
        text = scrape.fetch_allowed(url)
    except Exception as err:
        continue
    for m in re.finditer(r'["\'`]((?:https?://[\w.-]+)?/(?:api|rest|services|graphql|odata)[A-Za-z0-9_/\-{}.$?=&:%]*)', text):
        value = re.sub(r"\d{3,}", "N", m.group(1))[:140]
        if re.search(r"show|sess|film|cinema|program|vista|book|screen|perform|movie", value, re.I):
            found.setdefault(value, url.rsplit("/", 1)[-1][:24])
    time.sleep(0.25)
print("RESULT services found", len(found))
for value, origin in sorted(found.items())[:40]:
    print("RESULT svc", value, "<-", origin)
