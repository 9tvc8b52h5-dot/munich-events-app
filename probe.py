"""Temporary: shape of the __NEXT_DATA__ JSON on the CinemaxX Munich page."""
import json
import re

import scrape

html = scrape.fetch_allowed("https://www.cinemaxx.de/kinoprogramm/munchen/jetzt-im-kino")
data = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S).group(1))
print("RESULT top keys", list(data), "| pageProps keys", list(data["props"]["pageProps"])[:20])
lines, stamps = [], []


def brief(v):
    if isinstance(v, (int, float, bool)) or v is None:
        return repr(v)
    if isinstance(v, str):
        return repr(v[:28])
    return type(v).__name__ + (str(len(v)) if hasattr(v, "__len__") else "")


def walk(node, path, depth):
    if depth > 9:
        return
    if isinstance(node, dict):
        for k, v in node.items():
            walk(v, path + "." + k, depth + 1)
    elif isinstance(node, list):
        if node and isinstance(node[0], dict):
            lines.append(f"{path}[{len(node)}] keys: " + ", ".join(f"{k}={brief(v)}" for k, v in list(node[0].items())[:14]))
        for item in node[:1]:
            walk(item, path + "[0]", depth + 1)
    elif isinstance(node, str) and re.match(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d", node) and len(stamps) < 4:
        stamps.append(f"{path} = {node}")


walk(data["props"], "props", 0)
for line in lines[:26]:
    print("RESULT", line[:430])
for s in stamps:
    print("RESULT stamp", s[:200])
