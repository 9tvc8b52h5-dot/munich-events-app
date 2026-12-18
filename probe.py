"""Temporary: where do City-Kinos, Museum-Lichtspiele and kino.de (for CinemaxX) keep their showtimes?"""
import collections
import json
import re

import scrape


def skeleton(s, keep=40):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{%d,})<" % (keep + 1), ">…<", s)
    s = re.sub(r'(href|src|srcset|style|data-[\w-]+)="[^"]{40,}"', r'\1="…"', s)
    return s


def get(url):
    try:
        return scrape.fetch_allowed(url)
    except Exception as err:
        print("RESULT", url[-60:], "ERR", type(err).__name__, str(err)[:90])
        return ""


# a) City-Kinos film page: is there JSON with the showtimes?
html = get("https://www.city-kinos.de/filme/dune-part-three")
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
print("RESULT a) next_data", bool(m), "| scripts", sorted(set(re.sub(r"[0-9a-f]{8,}", "H", s)[:70] for s in re.findall(r'<script[^>]+src="([^"]+)"', html)))[:6])
if m:
    data = json.loads(m.group(1))
    stamps = []

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, path + "." + k)
        elif isinstance(node, list):
            for i, v in enumerate(node[:60]):
                walk(v, path + f"[{i}]")
        elif isinstance(node, str) and re.match(r"\d{4}-\d\d-\d\d", node) and len(stamps) < 5:
            stamps.append(path[-90:] + " = " + node[:30])

    walk(data, "")
    print("RESULT a) pageProps keys", list(data["props"]["pageProps"])[:12])
    for s in stamps:
        print("RESULT a) stamp", s)
else:
    for pat in [r"performances?", r"showtimes?", r"screenings?", r"\bshows?\b", r"startTime", r"\"date\""]:
        print("RESULT a) word", pat, len(re.findall(pat, html, re.I)))

# b) Museum-Lichtspiele programme
html = get("https://www.museum-lichtspiele.de/programm?filter=all")
classes = collections.Counter(c for cs in re.findall(r'class="([^"]+)"', html) for c in cs.split())
print("RESULT b) top classes", classes.most_common(18))
print("RESULT b) dates", sorted(set(re.findall(r"\b\d{4}-\d\d-\d\d\b", html)))[:6], "| ajax hints", sorted(set(re.findall(r"[\"'](/[\w/.-]*(?:ajax|json|api|programm|spielplan)[\w/.?=&-]*)[\"']", html)))[:8])
home = get("https://www.museum-lichtspiele.de/")
print("RESULT b) home movie blocks", len(re.findall(r'class="movieSlide"', home)), "| times", len(re.findall(r'class="playingTime"', home)))

# c) kino.de page of CinemaxX
city = get("https://www.kino.de/kinoprogramm/stadt/muenchen/")
links = sorted(set(re.findall(r'href="(https://www\.kino\.de/kinoprogramm/stadt/muenchen/[^"]*cinemaxx[^"]*)"', city)))
print("RESULT c) cinemaxx links", links[:4])
if links:
    page = get(links[0])
    body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    times = re.findall(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", re.sub(r"<[^>]+>", " ", body))
    print("RESULT c) bytes", len(page), "times in text", len(times))
    first = re.search(r">\s*(?:[01]?\d|2[0-3])[:.][0-5]\d\s*<", body)
    if first:
        print("RESULT c) markup:", skeleton(body[max(0, first.start() - 1200):first.start() + 400])[:1600])
    print("RESULT c) date params", sorted(set(re.sub(r"\d{4}-\d\d-\d\d", "D", u)[:100] for u in re.findall(r'href="([^"]*(?:date|datum|day|tag)=[^"]*)"', page)))[:6])
