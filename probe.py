"""Temporary: which data services do the CinemaxX film pages call for showtimes?"""
import re
import time

import scrape

root = scrape.fetch_allowed("https://www.cinemaxx.de/sitemap.xml")
films = [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", root) if "/film/" in u]
print("RESULT film pages in sitemap", len(films))
pages = ["https://www.cinemaxx.de/kinoprogramm/munchen/jetzt-im-kino", films[0]]
seen, found = set(), {}
for page in pages:
    html = scrape.fetch_allowed(page)
    print("RESULT page", page[-50:], "bytes", len(html), "clock-times", len(re.findall(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", html)))
    for url in sorted(set(re.findall(r'(?:src|href)="(https://www\.cinemaxx\.de/_next/static/[^"]+\.js)"', html))):
        if url in seen:
            continue
        seen.add(url)
        try:
            text = scrape.fetch_allowed(url)
        except Exception:
            continue
        for m in re.finditer(r'["\'`]((?:https?://[\w.-]+)?/api/[A-Za-z0-9_/\-{}.$?=&:%]*)', text):
            found.setdefault(re.sub(r"\d{3,}", "N", m.group(1))[:150], url.rsplit("/", 1)[-1][:22])
        time.sleep(0.2)
print("RESULT scripts scanned", len(seen), "| api paths", len(found))
for value, origin in sorted(found.items())[:60]:
    print("RESULT api", value, "<-", origin)
