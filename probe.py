"""Temporary: what are the odd custom tags on artechock's day pages, and which cinemas are listed? Logs counts and shapes only."""
import collections
import re
import time
import urllib.error
import urllib.request
import urllib.robotparser

UA = "munich-events/1.0 (personal event calendar)"
BASE = "https://www.artechock.de/film/muenchen/"


def allowed(url):
    request = urllib.request.Request("https://www.artechock.de/robots.txt", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            text = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code not in (401, 403) and err.code < 500
    robots = urllib.robotparser.RobotFileParser()
    robots.parse(text.splitlines())
    return robots.can_fetch(UA, url)


def get(url, decode="iso-8859-1"):
    assert allowed(url), "blocked by robots.txt: " + url
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "de,en"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read(2_000_000).decode(decode, "replace")


def shape(fragment, limit=700):
    s = re.sub(r"\s+", " ", fragment)
    s = re.sub(r'href="[^"]*"', 'href="H"', s)
    s = re.sub(r">([^<]+)<", lambda m: ">" + ("_" if not m.group(1).strip() else "T") + "<", s)
    return s[:limit]


def plain(fragment):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", fragment).replace("&nbsp;", " ")).strip()


TIME = re.compile(r"\d{1,2}:\d\d")
CUSTOM = re.compile(r"<(n\d[a-z0-9]*)\b([^>]*)>(.*?)</\1>", re.S)

for number, name in enumerate(["oton_do.htm", "oton.htm"]):
    if number:
        time.sleep(2)
    html = get(BASE + name)
    print("RESULT", name, "bytes", len(html))
    tags = collections.Counter(re.findall(r"<(n\d[a-z0-9]*)\b", html))
    print("RESULT   custom tag names", len(tags), "occurrences", sum(tags.values()), tags.most_common(8))
    attrs = collections.Counter(a.strip() for _, a, _ in CUSTOM.findall(html))
    print("RESULT   custom tag attributes", attrs.most_common(5))
    sheets = re.findall(r'<link[^>]+rel="?stylesheet"?[^>]*href="([^"]+)"', html, re.I)
    print("RESULT   stylesheets", sheets)
    styles = re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I)
    print("RESULT   inline style blocks", len(styles), [len(s) for s in styles])
    for block in styles:
        for rule in re.findall(r"[^{}]*\bn\d[a-z0-9]*\b[^{}]*\{[^}]*\}", block)[:8]:
            print("RESULT   css rule on custom tag:", re.sub(r"\s+", " ", rule).strip()[:200])

    cells = re.findall(r'<td class="right[^"]*">(.*?)</td>', html, re.S)
    odd = [c for c in cells if CUSTOM.search(c)]
    print("RESULT   right cells", len(cells), "| with custom tags", len(odd))
    for cell in odd[:5]:
        stripped = plain(cell)
        without = plain(CUSTOM.sub("", cell))
        print("RESULT   odd cell shape:", shape(cell, 500))
        print("RESULT     times with tags kept", len(TIME.findall(stripped)), "| times outside the custom tags", len(TIME.findall(without)),
              "| text shape", TIME.sub("HH:MM", stripped)[:160], "| outside only", TIME.sub("HH:MM", without)[:160])
    inner = collections.Counter(TIME.sub("HH:MM", plain(body))[:50] for _, _, body in CUSTOM.findall(html))
    print("RESULT   text inside custom tags (times normalised)", inner.most_common(10))

    # which cinemas, only the cinema pages (no reviews)
    links = re.findall(r'<td class="mid[^"]*">\s*<a[^>]*href="([a-z_0-9]+\.htm)"[^>]*>(.*?)</a>', html, re.S)
    count = collections.Counter((h, plain(t)) for h, t in links)
    print("RESULT   cinema rows", len(links), "| cinemas", len(count))
    print("RESULT   cinemas", sorted(count.items(), key=lambda kv: -kv[1]))
