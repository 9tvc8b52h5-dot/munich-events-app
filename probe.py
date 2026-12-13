"""Temporary: print dates and paging links (no event text) from muenchen.de."""
import re
import scrape

for slug in ("feste-festivals", "konzerte", "sport", "messen"):
    url = "https://www.muenchen.de/veranstaltungen/event/" + slug
    try:
        html = scrape.fetch(url)
    except Exception as err:
        print("RESULT", slug, type(err).__name__, getattr(err, "code", ""))
        continue
    items = html.split('itemtype="https://schema.org/Event"')[1:]
    starts = [re.search(r'itemprop="startDate"[^>]*datetime="([^"]*)"', i) for i in items]
    days = sorted(m.group(1)[:10] for m in starts if m)
    print("RESULT", slug, len(items), "items,", days[:1], "to", days[-1:])
    for item in items[:4]:
        print("RESULT  ", re.findall(r'datetime="([^"]*)"', item)[:4])
    links = sorted(set(h for h in re.findall(r'href="([^"]*)"', html) if re.search(r"page|seite|offset", h)))
    print("RESULT  paging:", links[:6], "| count text:", re.findall(r"\d+ - \d+ von \d+", html)[:1])
