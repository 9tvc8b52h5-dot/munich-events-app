"""Temporary: structure (not text) of the CinemaxX Munich programme page."""
import collections
import json
import re

import scrape

URL = "https://www.cinemaxx.de/kinoprogramm/munchen/jetzt-im-kino"
html = scrape.fetch_allowed(URL)
times = re.findall(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", html)
print("RESULT bytes", len(html), "clock-times", len(times), "| next_data", "__NEXT_DATA__" in html, "| nuxt", "__NUXT__" in html, "| apollo/redux", "__APOLLO" in html or "__INITIAL_STATE__" in html)
types = collections.Counter()
for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S):
    try:
        data = json.loads(block)
    except ValueError:
        continue
    for item in (data if isinstance(data, list) else data.get("@graph", [data])):
        if isinstance(item, dict):
            types[str(item.get("@type"))] += 1
print("RESULT jsonld", dict(types))
print("RESULT keywords", {k: len(re.findall(k, html, re.I)) for k in ["showtime", "session", "performance", "vorstellung", "spielzeit", "data-film", "filmId", "cinemaId", "siteId"]})
scripts = sorted(set(re.sub(r"[0-9a-f]{8,}", "H", s)[:90] for s in re.findall(r'<script[^>]+src="([^"]+)"', html)))
print("RESULT scripts", scripts[:12])
apis = sorted(set(re.sub(r"\d+", "N", a)[:100] for a in re.findall(r'["\'](/?(?:api|rest|graphql|odata)[\w/.\-?=&%]*)["\']', html, re.I)))
print("RESULT api hints", apis[:12])
links = collections.Counter(re.sub(r"[^/]+$", "X", h)[:70] for h in re.findall(r'href="(/(?:kinoprogramm|film|kino)[^"#?]*)"', html))
print("RESULT links", links.most_common(8))
