"""Temporary: outline one film block, then check the same markup on other cinemas."""
import re
import time

import scrape

BASE = "https://www.kinoprogramm.com/kino/muenchen/"
page = scrape.fetch(BASE + "mathaeser-filmpalast-54158")
film = r'href="(/kino/muenchen/mathaeser-filmpalast/[^"?#]+)'
links = re.findall(film, page)
print("RESULT film links", len(links), "distinct", len(set(links)))
first = re.search(film, page)
stop = page.find("kino-week-time", first.start())
chunk = " ".join(page[max(0, first.start() - 700):stop + 60].split())
for i in range(0, len(chunk), 380):
    print("RESULT block |", chunk[i:i + 380])

start = first.start()
nxt = re.search(film, page[start + 200:])
block = page[start:start + 200 + (nxt.start() if nxt else 30000)]
days = re.findall(r"<h3[^>]*>\s*([^<]*\d+\.\s*\w+)\s*</h3>", block)
print("RESULT first block day headings", len(days), days[:3], days[-2:])
print("RESULT first block times", block.count("kino-week-time"), "versions", sorted(set(re.findall(r'data-kino-week-version="([^"]+)"', block))))
print("RESULT dash days", len(re.findall(r">\s*[–-]\s*<", block)))

for slug in ["cinemaxx-33802", "gloriapalast-32885", "royal-filmpalast-32892", "cinema-32869",
             "astor-film-lounge-im-arri-32867", "museumlichtspiele-32866", "neues-rottmann-32863"]:
    time.sleep(2)
    try:
        html = scrape.fetch(BASE + slug)
    except Exception as err:
        print("RESULT", slug, "error", type(err).__name__, getattr(err, "code", ""))
        continue
    name = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    films = set(re.findall(r'href="(/kino/muenchen/%s/[^"?#]+)' % re.escape(slug.rsplit("-", 1)[0]), html))
    print("RESULT", slug, "| h1", " ".join(re.sub(r"<[^>]+>", " ", name.group(1)).split())[:50] if name else None,
          "| films", len(films), "| times", html.count("kino-week-time"),
          "| versions", sorted(set(re.findall(r'data-kino-week-version="([^"]+)"', html)))[:12],
          "| days", sorted(set(re.findall(r"<h3[^>]*>\s*([^<]*\d+\.\s*\w+)\s*</h3>", html)))[:1], len(set(re.findall(r"<h3[^>]*>\s*([^<]*\d+\.\s*\w+)\s*</h3>", html))))
