"""Temporary: showtime details of Museum-Lichtspiele film pages and City-Kinos film pages."""
import re

import scrape


def get(url):
    try:
        return scrape.fetch_allowed(url)
    except Exception as err:
        print("RESULT", url[-60:], "ERR", type(err).__name__, str(err)[:90])
        return ""


def text_of(html):
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", "", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))


# Museum-Lichtspiele: a film page
home = get("https://www.museum-lichtspiele.de/")
links = [l for l in re.findall(r'href="([^"]*/detail/\d+/[^"]*)"', home)]
print("RESULT m) detail links", len(links), re.sub(r"/detail/\d+/.*", "/detail/N/…", links[0]) if links else "")
if links:
    url = links[0] if links[0].startswith("http") else "https://www.museum-lichtspiele.de" + links[0]
    page = get(url)
    body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    text = text_of(page)
    print("RESULT m) detail bytes", len(page), "| times", len(re.findall(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", text)), "| dates", re.findall(r"\b\d{1,2}\.\d{1,2}\.(?:\d{2,4})?", text)[:8])
    first = re.search(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", text)
    if first:
        print("RESULT m) text around first time:", text[max(0, first.start() - 350):first.start() + 450])
    m = re.search(r'class="playingTime"|class="[^"]*(?:time|termin|vorstellung)[^"]*"', body)
    if m:
        print("RESULT m) markup:", re.sub(r"\s+", " ", body[max(0, m.start() - 500):m.start() + 600])[:1100])

# City-Kinos: where is the day for the times on a film page?
page = get("https://www.city-kinos.de/filme/dune-part-three")
text = text_of(page)
first = re.search(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b", text)
if first:
    print("RESULT c) text around first time:", text[max(0, first.start() - 500):first.start() + 400])
print("RESULT c) day words", {w: len(re.findall(w, text)) for w in ["Heute", "Morgen", "Montag", "Freitag", "Dezember", "Spielplan", "Vorstellungen"]})
