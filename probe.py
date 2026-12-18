"""Temporary: can an OV (original version) programme page be read, and how is it laid out?"""
import collections
import re
import urllib.error
import urllib.request

import scrape


def robots(host):
    request = urllib.request.Request(host + "/robots.txt", headers={"User-Agent": scrape.UA})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read(3000).decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, ""
    except Exception as err:
        return type(err).__name__, ""


for host in ["https://www.artechock.de", "https://kinofans.com", "https://www.indiekino.de"]:
    status, body = robots(host)
    rules = [l.strip() for l in body.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    print("RESULT robots", host[8:], status, " ; ".join(rules[:10])[:300])


def skeleton(s, keep=70):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    s = re.sub(r">([^<]{%d,})<" % (keep + 1), ">…<", s)
    s = re.sub(r'(href|src|style)="[^"]{50,}"', r'\1="…"', s)
    return s


for url in ["https://www.artechock.de/film/muenchen/oton_fr.htm", "https://www.artechock.de/film/muenchen/oton.htm"]:
    try:
        ok = scrape.allowed(url)
        html = scrape.fetch_allowed(url) if ok else ""
    except Exception as err:
        print("RESULT", url[-40:], "ERR", type(err).__name__, str(err)[:80])
        continue
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)))
    print("RESULT", url[-40:], "| allowed", ok, "| bytes", len(html), "| times", len(re.findall(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", text)), "| encoding hint", re.findall(r"charset=([\w-]+)", html[:2000])[:1])
    if html:
        print("RESULT   text start:", text[:700])
        first = re.search(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", html)
        if first:
            print("RESULT   markup:", skeleton(html[max(0, first.start() - 900):first.start() + 700])[:1500])
        print("RESULT   links", collections.Counter(re.sub(r"\d+", "N", h)[:60] for h in re.findall(r'href="([^"#]*oton[^"]*)"', html)).most_common(8))
        break
