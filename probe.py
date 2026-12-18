"""Temporary: grammar of the weekly Originalton page on artechock (notation, title cell, week header). Shapes and counts only."""
import collections
import re
import urllib.error
import urllib.request
import urllib.robotparser

UA = "munich-events/1.0 (personal event calendar)"
URL = "https://www.artechock.de/film/muenchen/oton.htm"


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


assert allowed(URL)
request = urllib.request.Request(URL, headers={"User-Agent": UA, "Accept-Language": "de,en"})
with urllib.request.urlopen(request, timeout=60) as response:
    html = response.read(2_000_000).decode("iso-8859-1")


def plain(fragment):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", fragment).replace("&nbsp;", " ")).strip()


WEEKDAY = r"(?:Mo|Di|Mi|Do|Fr|Sa|So)"

# 1. the week header: dates only
body = html[html.find("</head>"):]
text = plain(body)
for found in list(re.finditer(r"\d{1,2}\.\s?\d{1,2}\.\s?\d{4}", text))[:3]:
    print("RESULT   header context:", text[max(0, found.start() - 40):found.end() + 40])
raw = re.search(r"\d{1,2}\.\d{1,2}\.\d{4}", body)
print("RESULT   first date, raw html around it:", re.sub(r"\s+", " ", body[max(0, raw.start() - 120):raw.end() + 60]) if raw else None)

# 2. notation of the right-hand cell, only the part before the first line break or link
table = re.search(r"<table[^>]*class=\"[^\"]*\bfilm\b[^\"]*\"[^>]*>(.*?)</table>", html, re.S).group(1)
rows = [(a, re.findall(r"<td\b([^>]*)>(.*?)</td>", inner, re.S)) for a, inner in re.findall(r"<tr\b([^>]*)>(.*?)</tr>", table, re.S)]
patterns, leftover = collections.Counter(), collections.Counter()
for attrs, cells in rows:
    if "werbung" in attrs or not cells or "right" not in cells[-1][0]:
        continue
    head = re.split(r"<br|<a\b", cells[-1][1], 1)[0]
    note = plain(head)
    parens = re.sub(r"\([^)]*\)", "(P)", note)
    norm = re.sub(r"\d{1,2}:\d\d", "T", parens)
    norm = re.sub(WEEKDAY + r"\b", "D", norm)
    patterns[norm] += 1
    for word in re.findall(r"[A-Za-z\u00e4\u00f6\u00fc\u00df]+", re.sub(r"\([^)]*\)", "", note)):
        if not re.fullmatch(WEEKDAY, word):
            leftover[word] += 1
print("RESULT   notation patterns", len(patterns))
for pattern, count in patterns.most_common(60):
    print("RESULT     ", count, repr(pattern))
print("RESULT   words besides weekdays", leftover.most_common(12))
print("RESULT   parenthetical remarks in the time cell", sum(1 for a, c in rows if c and "(" in plain(re.split(r"<br|<a\b", c[-1][1], 1)[0])))

# 3. title cell of start rows
trailing, spans_with_paren, no_link, no_span = collections.Counter(), 0, 0, 0
for attrs, cells in rows:
    if "start" not in attrs or not cells:
        continue
    left = cells[0][1]
    if "<a " not in left:
        no_link += 1
    span = re.search(r'<span class="link">(.*?)</span>', left, re.S)
    if not span:
        no_span += 1
        continue
    if "(" in span.group(1):
        spans_with_paren += 1
    rest = plain(left[span.end():])
    trailing[re.sub(r"[^()\s\w]", "", rest)[:40]] += 1
print("RESULT   start rows without link", no_link, "| without span", no_span, "| span text containing a bracket", spans_with_paren)
print("RESULT   text after the title span", trailing.most_common(25))

# 4. entities that occur in time cells or title cells
entities = collections.Counter(re.findall(r"&[a-zA-Z#0-9]+;", table))
print("RESULT   entities", entities.most_common(12))
