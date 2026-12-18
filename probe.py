"""Temporary: Museum-Lichtspiele home markup (one film block) and City-Kinos data service."""
import re
import time

import scrape


def get(url):
    try:
        return scrape.fetch_allowed(url)
    except Exception as err:
        print("RESULT", url[-60:], "ERR", type(err).__name__, str(err)[:90])
        return ""


home = get("https://www.museum-lichtspiele.de/")
start = home.find('id="playingTodaySlider"')
blocks = [m.start() for m in re.finditer(r'<div class="movieSlide"', home)]
print("RESULT m) blocks", len(blocks))
if blocks:
    chunk = re.sub(r"\s+", " ", home[blocks[0]:blocks[1] if len(blocks) > 1 else blocks[0] + 2500])
    chunk = re.sub(r'(src|srcset)="[^"]{30,}"', r'\1="…"', chunk)
    print("RESULT m) first block:", chunk[:1500])
    titles = re.findall(r'class="movieSlide".*?(?:alt|title)="([^"]{2,60})"', home[start:start + 60000], re.S)
    print("RESULT m) title attrs", titles[:4])
    print("RESULT m) day marker", re.findall(r'(?:Heute im Programm|Morgen im Programm|Programm am|im Programm)[^<]{0,40}', home)[:4])

html = get("https://www.city-kinos.de/filme/dune-part-three")
scripts = sorted(set(re.findall(r'<script[^>]+src="(/_next/static/[^"]+\.js)"', html)))
found = {}
for path in scripts:
    text = get("https://www.city-kinos.de" + path)
    for m in re.finditer(r'["\'`]((?:https?://[\w.-]+)?/(?:api|graphql|rest|v\d)[A-Za-z0-9_/\-{}.$?=&:%]*)', text):
        found.setdefault(m.group(1)[:140], path.rsplit("/", 1)[-1][:20])
    for m in re.finditer(r"(?:showtimes?|screenings?|performances?|Spielzeit|vorstellungen)[A-Za-z]*\W{1,4}[^;]{0,120}", text, re.I):
        if len(found) < 40:
            found.setdefault("kw: " + re.sub(r"\s+", " ", m.group(0))[:130], path.rsplit("/", 1)[-1][:20])
    time.sleep(0.2)
print("RESULT c) scripts", len(scripts), "| hits", len(found))
for value, origin in sorted(found.items())[:24]:
    print("RESULT c)", value, "<-", origin)
