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
shares = [m.start() for m in re.finditer(r"share\('facebook'", page)]
conts = [m.start() for m in re.finditer(r'class="prog2__cont', page)]
show("films/shares:", f"{len(shares)} conts {len(conts)}")
film1_first_cont = next(c for c in conts if c > shares[0])
show("film 1 from share to first showtime:", skeleton(page[shares[0]:film1_first_cont]), 4500)
before_second = max(c for c in conts if c < shares[1])
show("end of film 1 to share of film 2:", skeleton(page[before_second + 800:shares[1]]), 1800)
for m in list(re.finditer(r"FSK|Min\.?<|\d+ Min", page))[:2]:
    show("meta context:", skeleton(page[max(0, m.start() - 300):m.start() + 120]), 500)
