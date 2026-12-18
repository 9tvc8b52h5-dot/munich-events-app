"""Temporary: structure of artechock's Originalton pages (decoded as latin-1)."""
import collections
import re
import urllib.request

import scrape


def page(name):
    url = "https://www.artechock.de/film/muenchen/" + name
    assert scrape.allowed(url)
    request = urllib.request.Request(url, headers={"User-Agent": scrape.UA})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.headers.get_content_charset(), response.read(2_000_000).decode("iso-8859-1")


def skeleton(s, keep=90):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r">([^<]{%d,})<" % (keep + 1), ">…<", s)
    s = re.sub(r'(href|src)="[^"]{50,}"', r'\1="…"', s)
    return s


for name in ["oton.htm", "oton_do.htm"]:
    charset, html = page(name)
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    body = html[html.find("</head>"):]
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    print("RESULT", name, "| header charset", charset, "| bytes", len(html), "| title", re.sub(r"\s+", " ", title.group(1))[:110] if title else None)
    print("RESULT   versions", collections.Counter(re.findall(r"\((O[mM]e?U|OV|OF|OmdU|OmenglU|dt\.?[^)]{0,6})\)", text)).most_common(6), "| day marks", collections.Counter(re.findall(r"\b(Do|Fr|Sa|So|Mo|Di|Mi)\.", text)).most_common(7))
    if name == "oton.htm":
        m = re.search(r"Lebewohl", html) or re.search(r"\((?:OmU|OV)\)", html)
        start = html.rfind("<", 0, max(0, m.start() - 700)) if m else 0
        print("RESULT   entry markup:", skeleton(html[start:start + 2300])[:2300])
        print("RESULT   text after letters:", text[text.find("Y A B") if "Y A B" in text else 0:][:600])
