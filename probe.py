"""Temporary: what Raschke and ebusy allow (robots.txt text and the club's own site structure)."""
import re
import urllib.error
import urllib.request

import scrape


def robots(host):
    request = urllib.request.Request(host + "/robots.txt", headers={"User-Agent": scrape.UA})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, ""
    except Exception as err:
        return type(err).__name__, ""


for host in ["https://tennis-raschke.ebusy.de", "https://www.ebusy.de", "https://www.tennis-raschke.de", "https://tennis-raschke.de"]:
    status, body = robots(host)
    rules = [l.strip() for l in body.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    print("RESULT robots", host[8:], status, " ; ".join(rules[:14])[:420])

for url in ["https://www.tennis-raschke.de/", "https://tennis-raschke.de/"]:
    try:
        if not scrape.allowed(url):
            print("RESULT page", url, "not allowed by robots")
            continue
        html = scrape.fetch_allowed(url)
    except Exception as err:
        print("RESULT page", url, "ERR", type(err).__name__, str(err)[:80])
        continue
    print("RESULT page", url, "bytes", len(html))
    print("RESULT   ebusy refs", sorted(set(re.findall(r"https?://[\w.-]*ebusy[\w./?=&%-]*", html)))[:6])
    links = sorted(set(re.sub(r"\s+", " ", h)[:90] for h in re.findall(r'href="([^"#]+)"', html) if re.search(r"halle|platz|buch|reserv|preis|beleg|frei|tennis", h, re.I)))
    print("RESULT   links", links[:16])
    break
