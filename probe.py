"""Temporary: showtime markup of the Museum-Lichtspiele programme and the City-Kinos pages (short texts kept)."""
import collections
import re

import scrape


def skeleton(s, keep=50):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{%d,})<" % (keep + 1), ">…<", s)
    s = re.sub(r'(href|src|srcset|style|data-[\w-]+)="[^"]{40,}"', r'\1="…"', s)
    return s


def look(url, around=r">\s*(?:[01]?\d|2[0-3])[:.][0-5]\d\s*(?:Uhr)?\s*<", before=1500, after=500, limit=2000):
    try:
        html = scrape.fetch_allowed(url)
    except Exception as err:
        print("RESULT", url[-50:], "ERR", type(err).__name__, str(err)[:90])
        return ""
    body = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)
    times = re.findall(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", re.sub(r"<[^>]+>", " ", body))
    print("RESULT", url[-60:], "| bytes", len(html), "| times in text", len(times))
    m = re.search(around, body)
    if m:
        print("RESULT   markup:", skeleton(body[max(0, m.start() - before):m.start() + after])[:limit])
    return html


html = look("https://www.museum-lichtspiele.de/programm?filter=all", before=900, after=900, limit=2400)
print("RESULT   playingTime count", len(re.findall(r'class="playingTime"', html)), "| day headings", re.findall(r"<h\d[^>]*>([^<]{3,40})</h\d>", html)[:8])
home = look("https://www.city-kinos.de/", around=r"Spielplan", before=200, after=1500, limit=1800)
film = look("https://www.city-kinos.de/filme/dune-part-three", before=700, after=500, limit=1300)
