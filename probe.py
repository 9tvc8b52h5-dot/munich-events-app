"""Temporary: film header markup of Mathaeser's programme page (short texts kept)."""
import re

import scrape


def skeleton(s, keep=70):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{%d,})<" % (keep + 1), ">…<", s)
    s = re.sub(r'(href|src|srcset|style|data-options|onClick)="[^"]{30,}"', r'\1="…"', s)
    s = re.sub(r"\[[0-9A-Z,]{40,}\]", "[IDS]", s)
    s = re.sub(r"\b[0-9A-F]{4,8}8000023BWDJVCF\b", "ID", s)
    s = re.sub(r"/[0-9A-Z]{10,}", "/CODE", s)
    return s


def show(tag, text, limit=900):
    print("RESULT", tag, text[:limit])


page = scrape.fetch_allowed("https://www.mathaeser.de/mm/programm")
navs = [m.start() for m in re.finditer(r'<div class="prog-nav"', page)] or [m.start() for m in re.finditer(r'prog-nav__item" data-index="0"', page)]
show("film sections (nav index-0 items):", str(len(navs)))
shares = [m.start() for m in re.finditer(r"share\('facebook'", page)]
show("share markers:", str(len(shares)))
first_nav = navs[0]
show("region before first nav:", skeleton(page[max(0, first_nav - 3200):first_nav]), 3200)
second_nav = navs[1]
last_cont_before = page.rfind('class="prog2__cont', 0, second_nav)
show("between films (end of film 1 to nav of film 2):", skeleton(page[last_cont_before + 700:second_nav]), 2800)
heads = re.findall(r"<h([1-4])([^>]*)>\s*(?:<a[^>]*>)?([^<]{3,60})<", page)
show("headings sample:", str([(h[0], h[1][:40], h[2][:30]) for h in heads[:12]]), 1500)
