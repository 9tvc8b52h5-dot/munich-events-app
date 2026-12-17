"""Temporary: does CinemaxX's robots.txt allow its data service, and how do its scripts call it?"""
import re
import urllib.request

import scrape

request = urllib.request.Request("https://www.cinemaxx.de/robots.txt", headers={"User-Agent": scrape.UA})
with urllib.request.urlopen(request, timeout=30) as response:
    body = response.read(20000).decode("utf-8", "replace")
rules = [l.strip() for l in body.splitlines() if l.strip() and not l.startswith("#")]
print("RESULT robots rules", len(rules), "|", " ; ".join(rules)[:900])
for path in ["/api/films", "/api/ShowingListings/screenAttributeColorRules/", "/kinoprogramm/munchen/jetzt-im-kino"]:
    print("RESULT allowed", path, scrape.allowed("https://www.cinemaxx.de" + path))
html = scrape.fetch_allowed("https://www.cinemaxx.de/kinoprogramm/munchen/jetzt-im-kino")
for url in sorted(set(re.findall(r'<script[^>]+src="(https://www\.cinemaxx\.de/_next/static/[^"]+\.js)"', html))):
    name = url.rsplit("/", 1)[-1]
    if not (name.startswith("1793-") or name.startswith("_app-")):
        continue
    text = scrape.fetch_allowed(url)
    for m in list(re.finditer(r'/api/(?:films|ShowingListings)[^"\'`]*', text))[:3]:
        print("RESULT code", name[:12], re.sub(r"\s+", " ", text[max(0, m.start() - 260):m.end() + 260]))
