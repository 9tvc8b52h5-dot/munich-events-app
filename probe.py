"""Temporary: look at how four tennis hall booking pages publish free courts (structure only)."""
import json
import re
import urllib.parse
from html.parser import HTMLParser

import scrape


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.links, self.lines, self.skip, self.in_title, self.classes = "", [], [], 0, False, {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "svg"):
            self.skip += 1
        if tag == "title":
            self.in_title = True
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        for word in re.findall(r"[\w-]*(?:free|frei|avail|slot|booked|belegt|reserv|court|platz)[\w-]*", (a.get("class") or "") + " " + (a.get("id") or ""), re.I):
            self.classes[word] = self.classes.get(word, 0) + 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg"):
            self.skip = max(0, self.skip - 1)
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        text = " ".join(data.split())
        if self.in_title:
            self.title += text
        elif not self.skip and len(text) > 3 and len(self.lines) < 45:
            self.lines.append(text[:60])


def page(label, url, **kw):
    print("RESULT ====", label, url)
    host = urllib.parse.urlparse(url)
    try:
        print("RESULT robots allowed:", scrape.allowed(url))
    except Exception as err:
        print("RESULT robots check failed:", type(err).__name__)
    try:
        html = scrape.fetch(url)
    except Exception as err:
        print("RESULT fetch error", type(err).__name__, getattr(err, "code", ""))
        return None
    t = Text()
    t.feed(html)
    print("RESULT", len(html), "bytes | title:", t.title[:80], "| tables", html.count("<table"), "| ld+json", html.count("ld+json"))
    print("RESULT slot-like classes:", dict(list(t.classes.items())[:14]))
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
    print("RESULT scripts:", [s[:90] for s in scripts[:8]])
    uniq = []
    for link in t.links:
        if link not in uniq:
            uniq.append(link)
    print("RESULT links:", [l[:70] for l in uniq[:22]])
    for line in t.lines[:40]:
        print("RESULT text |", line)
    for pattern in kw.get("grep", []):
        for m in list(re.finditer(pattern, html))[:4]:
            print("RESULT grep", pattern, "|", " ".join(html[max(0, m.start() - 80):m.end() + 120].split())[:240])
    return html


w = page("eversports widget (Racket Park Haar)", "https://widget.eversports.com/w/hwhk63",
         grep=[r"facilit", r"venueId|venue_id", r"/api/"])
page("ebusy (MTTC Iphitos)", "https://mttc-iphitos.ebusy.de/", grep=[r"/api/|\.json|ajax"])
page("eTennis indoor (hammos arena)", "https://www.hammos-arena.com/reservierung?c=2631", grep=[r"slot|Slot", r"/api/|\.json|ajax"])

print("RESULT ==== playtomic availability")
base = "https://api.playtomic.io/v1/availability"
query = urllib.parse.urlencode(dict(user_id="me", tenant_id="12d41a84-4301-4dd9-b2ff-539c0f9b2d86", sport_id="TENNIS",
                                     local_start_min="2026-12-17T00:00:00", local_start_max="2026-12-17T23:59:59"))
print("RESULT robots allowed:", scrape.allowed(base + "?" + query))
try:
    data = json.loads(scrape.fetch(base + "?" + query))
    print("RESULT type", type(data).__name__, "| resources", len(data))
    first = data[0]
    print("RESULT keys", sorted(first), "| slots on first", len(first.get("slots", [])))
    print("RESULT sample", json.dumps(first, ensure_ascii=False)[:420])
    print("RESULT free slots total", sum(len(r.get("slots", [])) for r in data))
except Exception as err:
    print("RESULT playtomic error", type(err).__name__, getattr(err, "code", ""), str(err)[:150])
