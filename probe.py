"""Temporary: run the real artechock reader on the live page. Logs counts and shapes only, no titles or times."""
import collections
import contextlib
import datetime as dt
import io
import re
import sys

sys.path.insert(0, ".")
import scrape

URL = "https://www.artechock.de/film/muenchen/oton.htm"
NAMES = {"Mathäser": "Mathäser Filmpalast", "City-Atelier": "City-Atelier Kinos", "Museum Lichtspiele": "Museum-Lichtspiele"}
OWN = [dict(name=n, url="https://example.invalid/") for n in NAMES.values()]
today = dt.datetime.now(scrape.TZ).date()

html = scrape.fetch_allowed(URL)
print("RESULT page chars", len(html), "| 'Ã' (mis-decoded UTF-8) count", html.count("\u00c3"), "| 'ä' count", html.count("\u00e4"))

# 1. what the reader makes of it
log = io.StringIO()
with contextlib.redirect_stdout(log):
    theaters = scrape.artechock_page(html, URL, OWN, NAMES, today)
print("RESULT today", today, "| cinemas", len(theaters), "| films", sum(len(t["films"]) for t in theaters),
      "| showings", sum(len(x) for t in theaters for f in t["films"] for g in f["days"].values() for _, x in g))
print("RESULT days covered", sorted({d for t in theaters for f in t["films"] for d in f["days"]}))
print("RESULT labels", collections.Counter(re.sub(r"·.*", "· …", lab) for t in theaters for f in t["films"] for g in f["days"].values() for lab, _ in g).most_common(8))
print("RESULT warnings", log.getvalue().strip()[:900] or "none")
print("RESULT own four", {t["name"]: (len(t["films"]), len(t["ovOnly"])) for t in theaters if t["name"] in NAMES.values()})

# 2. rows the reader skips, by shape: the rows with an empty time column
table = re.search(r'<table[^>]*class="[^"]*\bfilm\b[^"]*"[^>]*>(.*?)</table>', html, re.S)[1]
kinds = collections.Counter()
empty_shapes = collections.Counter()
for attrs, inner in re.findall(r"<tr\b([^>]*)>(.*?)</tr>", table, re.S):
    cells = re.findall(r"<td\b([^>]*)>(.*?)</td>", inner, re.S)
    start = "start" in attrs
    if "werbung" in attrs or len(cells) < 2:
        kinds[("skipped", attrs.strip()[:20], len(cells))] += 1
        continue
    times = scrape.artechock_times(cells[-1][1], {n: dt.date(2026, 1, 1) for n in scrape.ARTECHOCK_WEEK})
    kinds[("start" if start else "follow", len(cells), "understood" if times else "NOT understood")] += 1
    if not times:
        shape = re.sub(r"\s+", " ", cells[-1][1])
        shape = re.sub(r'href="[^"]*"', 'href="H"', shape)
        shape = re.sub(r">([^<]+)<", lambda m: ">T<" if m.group(1).strip() else "><", shape)
        empty_shapes[(cells[-1][0].strip(), shape[:160])] += 1
for kind, count in sorted(kinds.items(), key=lambda kv: -kv[1]):
    print("RESULT row kind", kind, count)
for shape, count in empty_shapes.most_common(8):
    print("RESULT not understood, cell shape", count, shape)
