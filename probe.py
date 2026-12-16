"""Temporary: slot markup of the hammos arena booking page and script locations of the Eversports widget."""
import collections
import re
import urllib.parse

import scrape


def get(url):
    try:
        return scrape.fetch(url)
    except Exception as err:
        print("RESULT fetch error", url[:90], type(err).__name__, getattr(err, "code", ""))
        return None


def flat(text, n):
    return " ".join(text.split())[:n]


print("RESULT ==== etennis slot markup")
html = get("https://www.hammos-arena.com/reservierung?c=2631&d=1797577200")
if html:
    for label, pattern in [("av", r'<\w+ class="slot av[^>]*>.{0,320}'), ("res", r'<\w+ class="slot [^"]*\bres\b[^>]*>.{0,320}'),
                           ("lastav", r'<\w+ class="slot av[^"]*last[^>]*>.{0,200}')]:
        for m in list(re.finditer(pattern, html, re.S))[:2]:
            print("RESULT", label, "|", flat(m.group(0), 380))
    cal = html.find('class="calendar')
    days = re.findall(r'<div class="day[^"]*"[^>]*data-dt="(\d+)"', html)
    print("RESULT day epochs on this page:", days)
    print("RESULT head dates:", re.findall(r"(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag)\s+\d\d\.\d\d\.\d{4}", html)[:8])
    per_day = re.findall(r'<div class="day-body">(.*?)</div></div></div>(?=<div class="day|$)', html, re.S)
    print("RESULT day bodies found", len(per_day))
    print("RESULT counts on this page: av", len(re.findall(r'class="slot av', html)), "| res", len(re.findall(r'class="slot [^"]*\bres\b', html)),
          "| pastSlot", html.count("pastSlot"), "| court columns", len(re.findall(r'<div class="court "[^>]*data-cid', html)))
    print("RESULT court ids:", sorted(set(re.findall(r'<div class="court "[^>]*data-cid="(\d+)"', html))))
    print("RESULT plain time labels:", re.findall(r'<div class="slot" style="height:\d+px"><span>(\d\d:\d\d)</span>', html)[:20])

print("RESULT ==== eversports widget page")
widget = get("https://widget.eversports.com/w/hwhk63")
if widget:
    print("RESULT base tag:", re.findall(r"<base[^>]*>", widget)[:2])
    for tag in re.findall(r"<script[^>]*>", widget)[:12]:
        print("RESULT script tag |", flat(tag, 200))
    hosts = collections.Counter(urllib.parse.urlparse(u).netloc for u in re.findall(r"https?://[^\s\"'<>)]+", widget))
    print("RESULT hosts in page:", dict(hosts.most_common(12)))
    root = re.search(r"<[^>]+data-facilityid[^>]*>", widget)
    if root:
        print("RESULT widget root attrs:", [a[:70] for a in re.findall(r"(data-[\w-]+)=", root.group(0))][:30])
        print("RESULT root urls:", re.findall(r'data-[\w-]*(?:url|api|endpoint|path)[\w-]*="([^"]+)"', root.group(0))[:8])
    print("RESULT window config:", [flat(m, 220) for m in re.findall(r"window\.\w+\s*=\s*\{[^;]{0,260}", widget)[:4]])
