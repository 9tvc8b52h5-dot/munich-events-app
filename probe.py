"""Temporary: raw look at the hammos arena slots."""
import re

import scrape

for label, url in [("default", "https://www.hammos-arena.com/reservierung?c=2631"), ("day", "https://www.hammos-arena.com/reservierung?c=2631&d=1797577200")]:
    html = scrape.fetch_allowed(url)
    print("RESULT", label, "len", len(html), "| 'slot av' substrings", html.count('slot av'), "| 'class=\"slot' ", html.count('class="slot'), "| pastSlot", html.count("pastSlot"),
          "| data-begin", html.count("data-begin"), "| data-cid", html.count("data-cid"))
    for m in list(re.finditer(r"slot av", html))[:2]:
        print("RESULT   av ctx |", " ".join(html[max(0, m.start() - 60):m.start() + 240].split()))
    for m in list(re.finditer(r"data-begin", html))[:2]:
        print("RESULT   begin ctx |", " ".join(html[max(0, m.start() - 120):m.start() + 120].split()))
    print("RESULT   ETENNIS matches", len(scrape.ETENNIS.findall(html)), "| etennis_slots", len(scrape.etennis_slots(html)))
