"""Temporary: what do the sites answer for robots.txt? (status and rules only)"""
import urllib.error
import urllib.request

import scrape

HOSTS = ["https://www.kinoprogramm.com", "https://www.in-muenchen.de", "https://www.eventfinder.de", "https://www.muenchen.de",
         "https://www.mathaeser.de", "https://www.cinemaxx.de", "https://www.museum-lichtspiele.de", "https://www.kino.de",
         "https://www.filmstarts.de", "https://www.hammos-arena.com", "https://www.eversports.de"]
PAGES = {"https://www.kinoprogramm.com": "/kino/muenchen/mathaeser-filmpalast-54158", "https://www.in-muenchen.de": "/konzerte"}
for host in HOSTS:
    request = urllib.request.Request(host + "/robots.txt", headers={"User-Agent": scrape.UA})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body, status = response.read(20000).decode("utf-8", "replace"), response.status
    except urllib.error.HTTPError as err:
        status, body = err.code, err.read(300).decode("utf-8", "replace")
    except Exception as err:
        status, body = type(err).__name__, ""
    rules = [l.strip() for l in body.splitlines() if l.strip() and not l.startswith("#")]
    print("RESULT", host[8:], "| status", status, "|", " ; ".join(rules[:8])[:260].replace("\n", " "))
    if host in PAGES:
        try:
            with urllib.request.urlopen(urllib.request.Request(host + PAGES[host], headers={"User-Agent": scrape.UA}), timeout=30) as r:
                print("RESULT   page", PAGES[host], "status", r.status, "bytes", len(r.read(2_000_000)))
        except urllib.error.HTTPError as err:
            print("RESULT   page", PAGES[host], "status", err.code, err.read(200).decode("utf-8", "replace").replace("\n", " ")[:160])
        except Exception as err:
            print("RESULT   page", PAGES[host], type(err).__name__)
