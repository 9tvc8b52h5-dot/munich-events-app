"""Temporary: print the structure (never the text) of muenchen.de listing pages."""
import collections, json, re
import scrape

def mask(value):
    return re.sub(r"\d", "9", value)

def skeleton(html):
    body = re.sub(r"<(script|style|svg|head)\b.*?</\1>|<!--.*?-->", "", html, flags=re.S)
    tokens = [t for t in re.split(r"(<[^>]+>)", body) if t.strip()]
    hits = [i for i, t in enumerate(tokens) if not t.startswith("<") and re.search(r"\d\d\.\d\d\.(20)?\d\d", t)]
    if not hits:
        return ["no dd.mm.yyyy text found"]
    out = []
    for token in tokens[max(hits[0] - 30, 0):hits[0] + 50]:
        if token.startswith("<"):
            name = re.match(r"</?\s*([\w-]+)", token)
            keep = [f'{k}="{mask(v)[:70]}"' for k, v in re.findall(r'\s(class|itemprop|itemtype|datetime)="([^"]*)"', token)]
            attrs = sorted(set(re.findall(r'\s([\w-]+)=', token)) - {"class", "itemprop", "itemtype", "datetime"})
            close = "/" if token.startswith("</") else ""
            out.append(f"<{close}{name.group(1) if name else '?'} {' '.join(keep)} {' '.join(attrs)}>".replace("  ", " "))
        else:
            text = token.strip()
            dates = re.findall(r"(?:[A-Z][a-z]\.?,? )?\d\d\.\d\d\.(?:20)?\d\d|\d\d:\d\d", text)
            out.append("{" + (" | ".join(mask(d) for d in dates) if dates else "text") + "}")
    return out

for slug in ("feste-festivals", "konzerte", "sport", "messen"):
    url = "https://www.muenchen.de/veranstaltungen/event/" + slug
    try:
        if not scrape.allowed(url):
            print(slug, "blocked by robots.txt")
            continue
        html = scrape.fetch(url)
    except Exception as err:
        print(slug, type(err).__name__, getattr(err, "code", ""))
        continue
    kinds = collections.Counter()
    blocks = scrape.LD_JSON.findall(html)
    for block in blocks:
        kinds.update(re.findall(r'"@type"\s*:\s*"(\w+)"', block))
    print(f"== {slug}: {len(html)} chars, {len(blocks)} ld+json {dict(kinds)}, {html.count('<time')} <time>, {html.count('itemtype=')} itemtype")
    if slug in ("feste-festivals", "konzerte"):
        print("\n".join(skeleton(html)))
