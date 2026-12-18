"""Temporary: (A) counts inside the stored cinema data, (B) structure of two cinema sites."""
import collections
import json
import re

import scrape

# A: what does the stored list hold? Numbers only.
data = json.load(open("events.json", encoding="utf-8"))
cinema = data.get("cinema") or {}
print("RESULT A updated", cinema.get("updated"), "| theaters", len(cinema.get("theaters", [])))
for t in cinema.get("theaters", []):
    per_day = collections.Counter(d for f in t["films"] for d in f["days"])
    titles = collections.Counter(re.sub(r"[^a-z0-9]+", "", f["title"].lower()) for f in t["films"])
    print("RESULT A", t["name"], "| stale", t.get("stale"), "| films", len(t["films"]), "| distinct", len(titles),
          "| films per day", dict(sorted(per_day.items())[:8]))


# B: site structure
def skeleton(s, keep=60):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{%d,})<" % (keep + 1), ">…<", s)
    s = re.sub(r'(href|src|srcset|style|data-[\w-]+)="[^"]{40,}"', r'\1="…"', s)
    return s


def look(url):
    try:
        ok = scrape.allowed(url)
        html = scrape.fetch_allowed(url) if ok else ""
    except Exception as err:
        print("RESULT B", url, "ERR", type(err).__name__, str(err)[:90])
        return
    body = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)
    times = re.findall(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", re.sub(r"<[^>]+>", " ", body))
    print("RESULT B", url, "| allowed", ok, "| bytes", len(html), "| times in text", len(times))
    first = re.search(r">\s*(?:[01]?\d|2[0-3])[:.][0-5]\d\s*(?:Uhr)?\s*<", body)
    if first:
        print("RESULT B   around first time:", skeleton(body[max(0, first.start() - 1300):first.start() + 450])[:1700])
    links = collections.Counter(re.sub(r"\d+", "N", h)[:60] for h in re.findall(r'href="([^"#]+)"', html) if re.search(r"programm|spielplan|woche|film|datum|tag", h, re.I))
    print("RESULT B   links", links.most_common(8))


look("https://www.city-kinos.de/")
look("https://www.museum-lichtspiele.de/")
