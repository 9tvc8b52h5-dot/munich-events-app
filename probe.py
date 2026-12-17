"""Temporary: find the CinemaxX Munich programme page through its sitemap."""
import re

import scrape

root = scrape.fetch_allowed("https://www.cinemaxx.de/sitemap.xml")
locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", root)
print("RESULT sitemap entries", len(locs), "| sample", locs[:4])
found = [u for u in locs if re.search(r"m(ue|ü|u)nchen", u, re.I)]
print("RESULT munich urls in root", len(found), found[:10])
children = [u for u in locs if u.endswith(".xml")][:8]
for child in children:
    try:
        text = scrape.fetch_allowed(child)
    except Exception as err:
        print("RESULT child", child[-50:], "ERR", type(err).__name__)
        continue
    inner = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)
    hits = [u for u in inner if re.search(r"m(ue|ü|u)nchen", u, re.I)]
    print("RESULT child", child[-60:], len(inner), "munich", len(hits), hits[:8])
