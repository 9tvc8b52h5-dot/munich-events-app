"""Temporary: structure (never text) of cinema pages that may replace kinoprogramm.com."""
import collections
import json
import re

import scrape

URLS = [
    "https://www.mathaeser.de/",
    "https://www.kino.de/kinoprogramm/stadt/muenchen/stadtteil/ludwigsvorstadt-isarvorstadt/kino/mathaeser-der-filmpalast/",
]
for url in URLS:
    try:
        ok = scrape.allowed(url)
        html = scrape.fetch_allowed(url) if ok else ""
    except Exception as err:
        print("RESULT", url[8:70], "ERR", type(err).__name__, str(err)[:100])
        continue
    print("RESULT", url[8:70], "| allowed", ok, "| bytes", len(html))
    types = collections.Counter()
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            types["(bad json)"] += 1
            continue
        for item in (data if isinstance(data, list) else data.get("@graph", [data])):
            if isinstance(item, dict):
                types[str(item.get("@type"))] += 1
    print("RESULT   jsonld", dict(types), "| next_data", "__NEXT_DATA__" in html, "| nuxt", "__NUXT__" in html)
    times = re.findall(r'\b([01]\d|2[0-3]):[0-5]\d\b', html)
    print("RESULT   clock-times in html", len(times))
    ctx = collections.Counter()
    for m in re.finditer(r'<(\w+)([^>]*)>\s*(?:[01]\d|2[0-3]):[0-5]\d\s*<', html):
        cls = re.search(r'class="([^"]+)"', m.group(2))
        ctx[(m.group(1), (cls.group(1) if cls else "")[:60])] += 1
    print("RESULT   time wrappers", ctx.most_common(5))
    links = collections.Counter(re.sub(r'\d+', 'N', h)[:70] for h in re.findall(r'href="([^"#]+)"', html) if re.search(r'programm|spielplan|film|kino', h, re.I))
    print("RESULT   links", links.most_common(12))
