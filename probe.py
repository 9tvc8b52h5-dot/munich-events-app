"""Temporary: how CinemaxX's scripts build the showings request (code only)."""
import re
import time

import scrape

page = "https://www.cinemaxx.de/kinoprogramm/munchen/jetzt-im-kino"
html = scrape.fetch_allowed(page)
print("RESULT cinemaId values", sorted(set(re.findall(r'cinemaId["\\]*\s*:\s*["\\]*([\w-]{3,40})', html)))[:6])
print("RESULT cinema names in context", sorted(set(re.findall(r'"cinemaName":"([^"]{3,40})"', html)))[:6])
shown = 0
for url in sorted(set(re.findall(r'<script[^>]+src="(https://www\.cinemaxx\.de/_next/static/[^"]+\.js)"', html))):
    text = scrape.fetch_allowed(url)
    name = url.rsplit("/", 1)[-1][:16]
    for m in re.finditer(r"/api/microservice|showings/cinemas|/showings|sessions\?|\bshowings\b[^;]{0,40}cinemas", text):
        if shown >= 7:
            break
        shown += 1
        print("RESULT code", name, re.sub(r"\s+", " ", text[max(0, m.start() - 220):m.end() + 330]))
    time.sleep(0.2)
    if shown >= 7:
        break
