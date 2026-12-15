"""Temporary: print the outline of cinema listing pages (text trimmed)."""
import re
import urllib.parse
from html.parser import HTMLParser

import scrape

BASE = "https://www.kinoprogramm.com"


class Outline(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__()
        self.lines, self.depth, self.on = [], 0, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.on and len(self.lines) < 140 and tag not in ("script", "style", "svg", "path"):
            cls = (a.get("class") or "")[:50]
            extra = " ".join(f'{k}="{str(a[k])[:50]}"' for k in ("href", "datetime", "itemprop", "data-date", "data-time") if a.get(k))
            self.lines.append(f"{'  ' * min(self.depth, 12)}<{tag} {cls} {extra}>")
        if tag not in self.VOID:
            self.depth += 1

    def handle_endtag(self, tag):
        self.depth = max(0, self.depth - 1)

    def handle_data(self, data):
        text = " ".join(data.split())
        if self.on and text and len(self.lines) < 140:
            self.lines.append(f"{'  ' * min(self.depth, 12)}\"{text[:40]}\"")
        if "Heute" in text:
            self.on = True


def show(label, html):
    print("RESULT", label, len(html), "bytes | microdata", html.count("itemtype"), "| ld+json", html.count("ld+json"))


url = BASE + "/kino/muenchen/mathaeser-filmpalast-54158"
print("RESULT robots allowed:", scrape.allowed(url), scrape.allowed(BASE + "/kino/muenchen/"))
try:
    robots = scrape.fetch(BASE + "/robots.txt")
    for line in robots.splitlines()[:25]:
        print("RESULT robots |", line[:100])
except Exception as err:
    print("RESULT robots error", type(err).__name__, getattr(err, "code", ""))

try:
    page = scrape.fetch(url)
    show("mathaeser", page)
    outline = Outline()
    outline.feed(page)
    for line in outline.lines:
        print("RESULT |", line)
except Exception as err:
    print("RESULT mathaeser error", type(err).__name__, getattr(err, "code", ""))

try:
    index = scrape.fetch(BASE + "/kino/muenchen/")
    show("munich index", index)
    seen = {}
    for href, inner in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', index, re.S):
        name = " ".join(re.sub(r"<[^>]+>", " ", inner).split())
        if re.fullmatch(r"/kino/muenchen/[a-z0-9-]+-\d+", urllib.parse.urlparse(href).path) and name:
            seen[urllib.parse.urlparse(href).path] = name
    print("RESULT cinemas", len(seen))
    for path, name in list(seen.items())[:60]:
        print("RESULT cinema |", path, "|", name[:40])
except Exception as err:
    print("RESULT index error", type(err).__name__, getattr(err, "code", ""))
