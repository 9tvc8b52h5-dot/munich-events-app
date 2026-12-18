"""Temporary: markup structure of artechock's Originalton pages. Logs counts and shapes only, never titles or showtimes."""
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


def page(name):
    url = BASE + name
    assert allowed(url), "blocked by robots.txt: " + name
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "de,en"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.headers.get_content_charset(), response.read(2_000_000).decode("iso-8859-1")


def shape(fragment, limit=900):
    """Tags and attributes kept, every text and link target replaced, so no content reaches the public log."""
    s = re.sub(r"\s+", " ", fragment)
    s = re.sub(r'href="[^"]*"', 'href="H"', s)
    s = re.sub(r'src="[^"]*"', 'src="S"', s)
    s = re.sub(r">([^<]+)<", lambda m: ">" + ("_" if not m.group(1).strip() else "T") + "<", s)
    return s[:limit]


def notation(text):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip()
    return re.sub(r"\d{1,2}:\d\d", "HH:MM", text)


def rows_of(html):
    tables = re.findall(r"<table[^>]*class=\"[^\"]*\bfilm\b[^\"]*\"[^>]*>(.*?)</table>", html, re.S)
    rows = []
    for table in tables:
        for attrs, inner in re.findall(r"<tr\b([^>]*)>(.*?)</tr>", table, re.S):
            cells = re.findall(r"<td\b([^>]*)>(.*?)</td>", inner, re.S)
            rows.append((attrs.strip(), cells))
    return len(tables), rows


names = ["oton.htm", "oton_do.htm", "oton_fr.htm", "oton_sa.htm", "oton_so.htm", "oton_mo.htm", "oton_di.htm", "oton_mi.htm"]
for number, name in enumerate(names):
    if number:
        time.sleep(2)
    charset, html = page(name)
    meta = re.search(r"<meta[^>]+charset=[\"']?([\w-]+)", html, re.I) or re.search(r"content=\"[^\"]*charset=([\w-]+)", html, re.I)
    tables, rows = rows_of(html)
    classes = collections.Counter(a for a, _ in rows)
    cellshapes = collections.Counter(tuple(re.sub(r"\s+", " ", c[0]).strip() for c in cells) for _, cells in rows)
    print("RESULT", name, "| header charset", charset, "| meta charset", meta.group(1) if meta else None, "| bytes", len(html),
          "| film tables", tables, "| rows", len(rows))
    print("RESULT   tr attrs", classes.most_common(6))
    print("RESULT   td attr shapes", cellshapes.most_common(6))
    print("RESULT   popups", len(re.findall(r'<div[^>]*class="[^"]*\bpopup\b', html)))
    if name not in ("oton.htm", "oton_do.htm", "oton_sa.htm"):
        continue

    header = re.search(r"(?:Mo|Di|Mi|Do|Fr|Sa|So)\.\s*\d{1,2}\.\d{1,2}\.\d{4}(?:\s*[\u2013\-]\s*(?:Mo|Di|Mi|Do|Fr|Sa|So)\.\s*\d{1,2}\.\d{1,2}\.\d{4})?", html.replace("&ndash;", "\u2013"))
    print("RESULT   header", header.group(0) if header else None)

    # right-hand cell: which notations occur (times and digits normalised)
    right = [notation(cells[-1][1]) for _, cells in rows if cells]
    print("RESULT   time notations", collections.Counter(right).most_common(18))

    # cinemas: names and file names only
    mids = [re.search(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', cells[1][1], re.S) for _, cells in rows if len(cells) > 1]
    names_seen = collections.Counter((m.group(1), notation(m.group(2))) for m in mids if m)
    print("RESULT   cinemas", len(names_seen), names_seen.most_common(40))
    print("RESULT   rows without a cinema link", sum(1 for m in mids if not m))

    # versions in the left-hand cell
    lefts = " ".join(cells[0][1] for _, cells in rows if cells)
    print("RESULT   versions", collections.Counter(re.findall(r"\(([^()<>]{1,14})\)", re.sub(r"<[^>]+>", "", lefts))).most_common(12))

    # groups: a row with class start opens a film, what follows belongs to it
    groups, current = [], None
    for attrs, cells in rows:
        if "start" in attrs or current is None:
            current = []
            groups.append(current)
        current.append((attrs, cells))
    sizes = collections.Counter(len(g) for g in groups)
    print("RESULT   films (groups)", len(groups), "| rows per film", sorted(sizes.items())[:10])
    multi = next((g for g in groups if len(g) >= 3), None)
    single = next((g for g in groups if len(g) == 1), None)
    for label, group in (("multi", multi), ("single", single)):
        if group:
            for attrs, cells in group[:4]:
                print("RESULT   %s row <tr %s>:" % (label, attrs), shape("".join("<td%s>%s</td>" % (" " + c[0].strip() if c[0].strip() else "", c[1]) for c in cells)))
    followers = collections.Counter(shape(cells[0][1], 300) for g in groups for _, cells in g[1:] if cells)
    print("RESULT   follow-up left cells", followers.most_common(4))
    first_popup = re.search(r'<div[^>]*class="[^"]*\bpopup\b.*?</div>', html, re.S)
    print("RESULT   first popup shape", shape(first_popup.group(0), 1100) if first_popup else None)
