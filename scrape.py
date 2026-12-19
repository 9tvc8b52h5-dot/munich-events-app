#!/usr/bin/env python3
"""Rebuild events.json from curated.json and the pages in sources.json.

Standard library only. Reads the schema.org "Event" data that listing pages
embed for search engines, and skips pages that robots.txt disallows.
"""
import collections
import contextlib
import datetime as dt
import io
import json
import math
import os
import re
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html import unescape
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("Europe/Berlin")
UA = "munich-events/1.0 (personal event calendar)"
DAYS_AHEAD = 14
BIG_VENUES = ("allianz arena", "olympiastadion", "theresienwiese", "messe münchen")
SKIP_TITLES = ("fanclubfahrt",)  # fan-club bus trips, not events in town
RADIUS_KM = 14  # around Marienplatz; leaves out Dachau and other towns
MONTHS = ["januar", "februar", "maerz", "april", "mai", "juni", "juli",
          "august", "september", "oktober", "november", "dezember"]
CATEGORIES = {"MusicEvent": "Concert", "SportsEvent": "Sport", "Festival": "Festival",
              "ExhibitionEvent": "Exhibition", "ComedyEvent": "Comedy",
              "TheaterEvent": "Theatre"}
LD_JSON = re.compile(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.S | re.I)


def load(name, default):
    try:
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def decode(body, header_charset):
    """The charset of the HTTP header; without one the page's own <meta charset> (artechock.de sends no header
    charset and writes ISO-8859-1), else UTF-8."""
    charset = header_charset
    if not charset:
        meta = re.search(rb"<meta[^>]+charset=[\"']?\s*([A-Za-z0-9_-]+)", body[:4096], re.I)
        charset = meta.group(1).decode("ascii") if meta else "utf-8"
    try:
        return body.decode(charset, "replace")
    except LookupError:  # a charset name Python does not know
        return body.decode("utf-8", "replace")


def fetch(url):
    request = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "de,en", "Accept": "text/html,application/json,*/*"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return decode(response.read(5_000_000), response.headers.get_content_charset())
        except TimeoutError:  # slow sites get one more try
            if attempt == 2:
                raise


def allowed(url):
    parts = urllib.parse.urlsplit(url)
    try:
        text = fetch(f"{parts.scheme}://{parts.netloc}/robots.txt")
    except urllib.error.HTTPError as err:
        return err.code not in (401, 403) and err.code < 500
    robots = urllib.robotparser.RobotFileParser()
    robots.parse(text.splitlines())
    return robots.can_fetch(UA, url)


def walk(node):
    if isinstance(node, list):
        for item in node:
            yield from walk(item)
    elif isinstance(node, dict):
        kinds = node.get("@type")
        kinds = kinds if isinstance(kinds, list) else [kinds]
        if node.get("startDate") and any(
                isinstance(k, str) and (k.endswith("Event") or k == "Festival") for k in kinds):
            yield node
        for value in node.values():
            yield from walk(value)


def when(value):
    """Return (date, time) in Munich, or None if the value is unreadable."""
    value = str(value).strip()
    try:
        if len(value) <= 10:
            return dt.date.fromisoformat(value).isoformat(), ""
        stamp = dt.datetime.fromisoformat(value)
    except ValueError:
        return None
    if stamp.tzinfo:
        stamp = stamp.astimezone(TZ)
    clock = stamp.strftime("%H:%M")
    return stamp.date().isoformat(), "" if clock == "00:00" else clock


def index(node, places):
    """Collect named nodes by @id, so that {"@id": ...} references can be followed."""
    if isinstance(node, list):
        for item in node:
            index(item, places)
    elif isinstance(node, dict):
        if node.get("@id") and node.get("name"):
            places[node["@id"]] = node
        for value in node.values():
            index(value, places)


def resolve(place, places):
    if not isinstance(place, dict) or place.get("name") or not place.get("@id"):
        return place
    ref = str(place["@id"])
    if ref in places:
        return places[ref]
    slug = re.search(r"/locations/([^/#?]+?)(?:\.html)?(?:#.*)?$", ref)
    return dict(place, name=slug.group(1).replace("-", " ").title()) if slug else place


def normalize(node, source, page_url, places):
    title = unescape(str(node.get("name") or "")).strip()
    start = when(node.get("startDate"))
    if not title or not start or "Cancelled" in str(node.get("eventStatus")):
        return None
    end = when(node.get("endDate") or node.get("startDate")) or start
    place = node.get("location")
    if isinstance(place, list):
        place = place[0] if place else None
    place = resolve(place, places)
    venue, city = "", ""
    if isinstance(place, dict):
        venue = unescape(str(place.get("name") or "")).strip()
        address = place.get("address")
        city = str(address.get("addressLocality") or "") if isinstance(address, dict) else str(address or "")
    elif place:
        venue = str(place)
    if city and not re.search(r"münchen|muenchen|munich", city, re.I):
        return None
    venue = venue or source.get("venue", "")
    kind = node.get("@type")
    kind = kind[0] if isinstance(kind, list) else kind
    link = node.get("url")
    link = urllib.parse.urljoin(page_url, link) if isinstance(link, str) else page_url
    return dict(title=title, start=start[0], end=max(end[0], start[0]), time=start[1], venue=venue,
                category=CATEGORIES.get(kind, source["category"]), url=link,
                major=any(v in venue.lower() for v in BIG_VENUES), source=source["name"], raw=node)


def parse_page(html, source, page_url):
    blocks, places = [], {}
    for block in LD_JSON.findall(html):
        try:
            blocks.append(json.loads(block.strip(), strict=False))
        except ValueError:
            continue
    index(blocks, places)
    return list(filter(None, (normalize(n, source, page_url, places) for n in walk(blocks))))


def infranode(text, source):
    """Open-data feed. Keeps only records that carry a Creative Commons licence."""
    data = json.loads(text)
    starts = ("startDate", "start_date", "start", "starts_at", "date_from", "date")
    ends = ("endDate", "end_date", "end", "ends_at", "date_to")

    def records(node):
        if isinstance(node, list):
            for item in node:
                yield from records(item)
        elif isinstance(node, dict):
            if node.get("name") and any(node.get(k) for k in starts):
                yield node
            else:
                for value in node.values():
                    yield from records(value)

    found, first = [], None
    for item in records(data):
        first = first or item
        licence = str(item.get("license_raw") or item.get("license") or "")
        start = when(next(item[k] for k in starts if item.get(k)))
        if "cc" not in licence.lower() or not start:
            continue
        lat, lon = item.get("lat"), item.get("lon")
        if lat and lon and math.hypot((float(lat) - 48.137) * 111, (float(lon) - 11.575) * 74) > RADIUS_KM:
            continue
        end = when(next((item[k] for k in ends if item.get(k)), "")) or start
        place = item.get("venue") or item.get("location") or ""
        venue = str(place.get("name") or "") if isinstance(place, dict) else str(place)
        found.append(dict(
            title=str(item["name"]).strip(), start=start[0], end=max(end[0], start[0]), time=start[1],
            venue=venue, category=source["category"], url=item.get("url") or item.get("website") or "",
            major=any(v in venue.lower() for v in BIG_VENUES), source=source["name"],
            credit=f"destination.one, {licence}"))
    if not found:  # record the shape so the parser can be adjusted
        raise ValueError("no usable records: " + json.dumps(first or data, ensure_ascii=False)[:600])
    return found


def page_urls(template, today):
    urls = []
    for day in (today, today + dt.timedelta(days=DAYS_AHEAD)):
        url = template.format(month=MONTHS[day.month - 1], year=day.year)
        if url not in urls:
            urls.append(url)
    return urls


def ticketmaster(key, today):
    """Optional official feed, used when a TICKETMASTER_KEY secret is set."""
    last = today + dt.timedelta(days=DAYS_AHEAD)
    query = urllib.parse.urlencode({
        "apikey": key, "city": "Munich", "countryCode": "DE", "size": 200, "sort": "date,asc",
        "startDateTime": f"{today}T00:00:00Z", "endDateTime": f"{last}T23:59:59Z"})
    data = json.loads(fetch("https://app.ticketmaster.com/discovery/v2/events.json?" + query))
    names = {"Music": "Concert", "Sports": "Sport"}
    found = []
    for item in data.get("_embedded", {}).get("events", []):
        start = item.get("dates", {}).get("start", {})
        if not start.get("localDate"):
            continue
        venue = (item.get("_embedded", {}).get("venues") or [{}])[0].get("name", "")
        segment = (item.get("classifications") or [{}])[0].get("segment", {}).get("name", "")
        found.append(dict(title=item["name"], start=start["localDate"], end=start["localDate"],
                          time=start.get("localTime", "")[:5], venue=venue,
                          category=names.get(segment, "Event"), url=item.get("url", ""),
                          major=any(v in venue.lower() for v in BIG_VENUES), source="Ticketmaster"))
    return found


def key(event):
    return re.sub(r"\W+", "", event["title"].lower()), event["start"]


def same(a, b):
    """True when two listings on one day describe the same event."""
    if a["start"] != b["start"]:
        return False
    if a["time"] and a["time"] == b["time"] and a.get("venue") and a["venue"].lower() == b.get("venue", "").lower():
        words = [set(w for w in re.findall(r"\w+", e["title"].lower()) if len(w) > 3) for e in (a, b)]
        if words[0] & words[1]:
            return True
    here, there = (set(re.findall(r"\w{4,}", e.get("venue", "").lower())) - {"münchen", "munich"} for e in (a, b))
    elsewhere = here and there and not here & there
    short, long = sorted((re.findall(r"\w+", a["title"].lower()), re.findall(r"\w+", b["title"].lower())), key=len)
    if elsewhere and (len(short) < 3 or (a["time"] and b["time"] and a["time"] != b["time"])):
        return False
    return long[:len(short)] == short or (a["time"] == b["time"] and len(short) >= 3 and long[:3] == short[:3])


def merge(curated, scraped, old, failed, today):
    """Curated entries win over scraped duplicates; failed sources keep old data."""
    now, horizon = today.isoformat(), (today + dt.timedelta(days=DAYS_AHEAD)).isoformat()
    kept = [e for e in old if e.get("source") in failed]
    events = []
    for event in [dict(e, source="curated") for e in curated] + scraped + kept:
        if any(word in event["title"].lower() for word in SKIP_TITLES):
            continue
        duplicate = any(same(event, e) for e in events)
        if not duplicate and event["end"] >= now and (event["start"] <= horizon or event["major"]):
            events.append(event)
    seen = {key(e): e.get("firstSeen") for e in old}
    known = {e.get("source") for e in old}  # a source's first run is not "new"
    for event in events:
        event["firstSeen"] = seen.get(key(event), now if event["source"] in known else None)
    return sorted(events, key=lambda e: (e["start"], e["time"], e["title"]))


def save(result):
    with open(os.path.join(HERE, "events.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


def keep_log(text):
    """The details of a locked run go into the encrypted list, where the owner can read them, not into the public log."""
    path = os.path.join(HERE, "events.json")
    if not text or not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["log"] = text[-20000:]
    save(data)


def main():
    """While the list is locked, the run says nothing about what it read: names, counts and errors of the sources would
    tell anyone who can see the public Actions log what the app shows. The details are kept in the encrypted list."""
    if not os.environ.get("APP_PASSWORD", "").strip() or "--health" in sys.argv:
        return run()
    buffer, code = io.StringIO(), 0
    with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
        try:
            run()
        except SystemExit as err:
            code = err.code or 0
        except Exception:
            traceback.print_exc()
            code = 1
    keep_log(buffer.getvalue())
    print("Update finished." if not code else "Update failed.")
    if code:
        sys.exit(code)


def run():
    offline = "--offline" in sys.argv
    today = dt.datetime.now(TZ).date()
    previous = load("events.json", {"events": [], "sources": []})

    if "--health" in sys.argv:
        if not any(s["count"] for s in previous.get("sources", [])):
            print("::error::No source returned any events. Check sources.json.")
            sys.exit(1)
        return

    if "--tennis" in sys.argv:  # quick refresh of the court hours only
        if not os.environ.get("APP_PASSWORD", "").strip():
            print("Court hours are fetched only while the list is locked.")
            return
        previous["tennis"] = read_tennis(load("tennis.json", []), previous.get("tennis"), today)
        save(previous)
        return

    locked = os.environ.get("APP_PASSWORD", "").strip()
    jobs = []
    if not offline:
        for source in load("sources.json", []):
            if source.get("private") and not locked:
                continue  # for personal use only: never fetched while the site is open
            jobs.append((source["name"], lambda s=source: read_source(s, today)))
        if os.environ.get("TICKETMASTER_KEY"):
            jobs.append(("Ticketmaster", lambda: ticketmaster(os.environ["TICKETMASTER_KEY"], today)))

    scraped, report, failed = [], [], set()
    for name, job in jobs:
        try:
            found, note = job(), ""
        except Exception as err:  # one broken site must not stop the others
            found, note = [], type(err).__name__ + (f" {err.code}" if hasattr(err, "code") else f": {err}")
        if not found:
            failed.add(name)
            print(f"::warning::{name}: no events. {note}")
        print(f"{name}: {len(found)} events")
        raw = [event.pop("raw", None) for event in found]
        entry = dict(name=name, count=len(found), note=note)
        if found and raw[0] and not any(event["venue"] for event in found):
            entry["sample"] = json.dumps(raw[0], ensure_ascii=False)[:900]
        scraped += found
        report.append(entry)

    events = merge(load("curated.json", []), scraped, previous["events"], failed, today)
    result = dict(updated=dt.datetime.now(TZ).isoformat(timespec="minutes"), sources=report, events=events)
    if locked:  # showtimes are for personal use only, so they exist only inside the locked list
        cinema = previous.get("cinema") if offline else read_cinemas(load("cinemas.json", []), previous.get("cinema"), today)
        if cinema and cinema["theaters"]:
            result["cinema"] = cinema
        tennis = previous.get("tennis") if offline else read_tennis(load("tennis.json", []), previous.get("tennis"), today)
        if tennis and tennis["halls"]:
            result["tennis"] = tennis
    save(result)
    print(f"Wrote {len(events)} events")
    shown = collections.Counter(e["source"] for e in events)  # counts only: the log is public
    for name in [n for n, _ in jobs] + ["curated"]:
        print(f"In the list from {name}: {shown[name]} ({sum(e['major'] for e in events if e['source'] == name)} major)")


class Listing(HTMLParser):
    """Events marked up with schema.org microdata (itemtype / itemprop)."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
    SESSION = re.compile(r"(\d\d)\.(\d\d)\.(\d{4}) - (\d\d:\d\d)(?::\d\d)?")

    def __init__(self):
        super().__init__()
        self.items, self.item, self.stack = [], None, []

    def handle_starttag(self, tag, attrs):
        attrs, field = dict(attrs), None
        if (attrs.get("itemtype") or "").endswith("schema.org/Event"):
            self.item = {"sessions": [], "name": "", "location": ""}
            self.items.append(self.item)
            field = "item"
        elif self.item is not None:
            prop = attrs.get("itemprop")
            if prop in ("startDate", "endDate"):
                self.item[prop] = (attrs.get("datetime") or "")[:10]
            elif prop == "url":
                self.item["url"] = attrs.get("href") or ""
            elif prop in ("name", "location"):
                field = prop
            stamp = self.SESSION.fullmatch(attrs.get("datetime") or "")
            if stamp:  # local date and time of this particular day
                day, month, year, clock = stamp.groups()
                self.item["sessions"].append((f"{year}-{month}-{day}", clock))
        if tag not in self.VOID:
            self.stack.append((tag, field))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if any(field == "item" for _, field in self.stack[i:]):
                    self.item = None
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self.item is not None:
            for _, field in self.stack:
                if field in ("name", "location"):
                    self.item[field] += data


def microdata(html, source, page_url):
    listing = Listing()
    listing.feed(html)
    found = []
    for item in listing.items:
        title = " ".join(item["name"].split())
        first, last = item.get("startDate", ""), item.get("endDate", "")
        day, clock = item["sessions"][0] if item["sessions"] else (first, "")
        if not title or not when(day):
            continue
        start = end = day
        # Festivals are listed once per day, so show the whole run as one entry.
        if source.get("whole_run") and when(first) and when(last) and first < last:
            if (dt.date.fromisoformat(last) - dt.date.fromisoformat(first)).days <= 31:
                start, end, clock = first, last, ""
        venue = " ".join(item["location"].split())
        found.append(dict(title=title, start=start, end=end, time="" if clock == "00:00" else clock,
                          venue=venue, category=source["category"],
                          url=urllib.parse.urljoin(page_url, item.get("url") or page_url),
                          major=any(v in venue.lower() for v in BIG_VENUES), source=source["name"]))
    return found


class Programme(HTMLParser):
    """Showtimes on a kinoprogramm.com cinema page: an <article> per film, a <section> per day."""

    def __init__(self):
        super().__init__()
        self.films, self.film, self.day, self.version, self.field = [], None, None, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag == "article" and "data-kino-week-film" in a:
            self.film = dict(title="", url="", meta="", days={})
            self.films.append(self.film)
            self.day = self.version = None
        elif self.film is None:
            return
        elif tag == "a" and "text-lg" in cls and a.get("href") and not self.film["title"]:
            self.film["url"], self.field = a["href"], "title"
        elif tag == "p" and self.day is None and self.film["title"] and not self.film["meta"]:
            self.field = "meta"
        elif tag == "section" and a.get("data-kino-week-day"):
            self.day = self.film["days"].setdefault(a["data-kino-week-day"], [])
            self.version = None
        elif tag == "div" and a.get("data-kino-week-version") and self.day is not None:
            self.version = ["", []]  # label, times
            self.day.append(self.version)
        elif tag == "p" and self.version is not None and not self.version[0]:
            self.field = "label"
        elif tag == "span" and "kino-week-time" in cls and self.version is not None:
            self.field = "time"

    def handle_endtag(self, tag):
        if tag in ("a", "p", "span"):
            self.field = None
        elif tag == "article":
            self.film = self.day = self.version = None

    def handle_data(self, data):
        if self.field == "title":
            self.film["title"] += data
        elif self.field == "meta":
            self.film["meta"] += data
        elif self.field == "label":
            self.version[0] += data
        elif self.field == "time" and data.strip():
            self.version[1].append(data.strip())


def cinema_page(html, page_url):
    parser = Programme()
    parser.feed(html)
    films = []
    for raw in parser.films:
        days = {}
        for day, versions in raw["days"].items():
            groups = [[" ".join(label.split()), times] for label, times in versions if times]
            if groups:
                days[day] = groups
        title = " ".join(raw["title"].split())
        if not title or not days:
            continue
        fsk, minutes = re.search(r"FSK\s*(\S+)", raw["meta"]), re.search(r"(\d+)\s*Min", raw["meta"])
        films.append(dict(title=title, url=urllib.parse.urljoin(page_url, raw["url"]),
                          fsk=fsk.group(1) if fsk else "", minutes=int(minutes.group(1)) if minutes else 0,
                          days=days))
    return films


class Mathaeser(HTMLParser):
    """Showtimes on mathaeser.de/mm/programm: a <section> per film, a day bar, a block per showtime."""

    def __init__(self):
        super().__init__()
        self.films, self.film, self.perf, self.nav = [], None, None, None
        self.field, self.in_title, self.depth = None, False, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if tag == "div" and self.perf is not None:
            self.depth += 1
        if tag == "section" and "data-fsk" in a and "movie" in cls:
            self.film = dict(title="", url="", fsk=a["data-fsk"], spec="", navs=[], perfs=[])
            self.films.append(self.film)
            self.perf = self.nav = self.field = None
            self.in_title = False
        elif self.film is None:
            return
        elif tag == "h2" and "hl--1" in cls and not self.film["title"]:
            self.in_title = True
        elif tag == "a" and self.in_title and a.get("href") and not self.film["url"]:
            self.film["url"], self.field = a["href"], "title"
        elif tag == "div" and "movie__specs-el" in cls:
            self.field = "spec"
        elif tag == "div" and "prog-nav__item" in cls and (a.get("data-index") or "").isdigit():
            ids = [i for i in (a.get("data-performance-ids") or "").strip("[]").split(",") if i]
            self.nav = dict(index=int(a["data-index"]), ids=ids, label="")
            self.film["navs"].append(self.nav)
        elif tag == "div" and "prog-nav__day" in cls and self.nav is not None:
            self.field = "day"
        elif tag == "div" and "prog2__cont" in cls and a.get("data-performance-id"):
            self.perf = dict(id=a["data-performance-id"], time="", tech=[], version=[])
            self.film["perfs"].append(self.perf)
            self.depth = 1
        elif self.perf is None:
            return
        elif tag == "a" and "prog2__time" in cls:
            self.field = "time"
        elif tag == "div" and "tech__icon" in cls:
            self.perf["tech"].append("")
            self.field = "tech"
        elif tag == "a" and "buy__btn" in cls and a.get("data-version"):
            try:
                self.perf["version"] = [str(v).lower() for v in json.loads(a["data-version"])]
            except ValueError:
                pass

    def handle_endtag(self, tag):
        if tag == "a" and self.field in ("title", "time"):
            self.field = None
        elif tag == "h2":
            self.in_title = False
        elif tag == "div":
            if self.field in ("day", "spec", "tech"):
                self.field = None
            if self.perf is not None:
                self.depth -= 1
                if self.depth <= 0:
                    self.perf = None

    def handle_data(self, data):
        if self.field == "title":
            self.film["title"] += data
        elif self.field == "spec":
            self.film["spec"] += data + " "
        elif self.field == "day":
            self.nav["label"] += data
        elif self.field == "time":
            self.perf["time"] += data
        elif self.field == "tech":
            self.perf["tech"][-1] += data


MATHAESER_FORMATS = {"3d": "3D", "imax": "IMAX", "dolbycinema": "Dolby Cinema", "dbox": "D-BOX"}


def mathaeser_days(navs, today):
    """Dates of one film's day bar. "Sa. 19.12." names its date, "Heute" and "Morgen" count from today, and an
    entry with neither follows the one before. (The index numbers run through the whole page, so they say nothing.)"""
    resolved, previous = [], None
    for nav in navs:
        label = " ".join(nav["label"].split()).lower()
        found, day = re.search(r"(\d{1,2})\.(\d{1,2})\.", label), None
        if found:
            try:
                day = dt.date(today.year + (1 if int(found.group(2)) < today.month - 6 else 0),
                              int(found.group(2)), int(found.group(1)))
            except ValueError:
                pass
        elif label.startswith("heute"):
            day = today
        elif label.startswith("übermorgen"):
            day = today + dt.timedelta(days=2)
        elif label.startswith("morgen"):
            day = today + dt.timedelta(days=1)
        elif previous:
            day = previous + dt.timedelta(days=1)
        if day:
            resolved.append((nav, day))
            previous = day
    return resolved


def mathaeser_label(perf):
    """Version of a showing, written the way the Cinema tab expects ("OV Englisch · Dolby Cinema", "3D", "2D")."""
    tokens = set(perf["version"])
    texts = [" ".join(t.split()) for t in perf["tech"] if t.strip()]
    low = {t.lower() for t in texts} | tokens
    kind = "OmU" if "omu" in low else "OV" if "ov" in low else ""
    language = [t for t in texts if t.lower() not in ("ov", "omu")][:1]
    formats = [name for key, name in MATHAESER_FORMATS.items() if key in tokens]
    return " · ".join(filter(None, [" ".join(filter(None, [kind] + language))] + formats)) or "2D"


def mathaeser_page(html, page_url, today):
    parser = Mathaeser()
    parser.feed(html)
    late = lambda clock: (clock < "05:00", clock)  # after-midnight shows belong to the evening before
    films = []
    for raw in parser.films:
        when = {ident: day.isoformat() for nav, day in mathaeser_days(raw["navs"], today) for ident in nav["ids"]}
        found = {}
        for perf in raw["perfs"]:
            clock = perf["time"].strip()
            if perf["id"] in when and re.fullmatch(r"\d{1,2}:\d\d", clock):
                found.setdefault(when[perf["id"]], {}).setdefault(mathaeser_label(perf), []).append(clock.zfill(5))
        days = {}
        for day in sorted(found):
            groups = [[label, sorted(set(times), key=late)] for label, times in found[day].items()]
            days[day] = sorted(groups, key=lambda group: late(group[1][0]))
        title = " ".join(raw["title"].split())
        if not title or not days:
            continue
        minutes = re.search(r"Dauer:\s*(\d+)", raw["spec"])
        films.append(dict(title=title, url=urllib.parse.urljoin(page_url, raw["url"]), fsk=raw["fsk"],
                          minutes=int(minutes.group(1)) if minutes else 0, days=days))
    return films


class Museum(HTMLParser):
    """"Heute im Programm" on museum-lichtspiele.de: a poster block per film with its showtimes for today."""

    def __init__(self):
        super().__init__()
        self.films, self.film, self.field = [], None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if tag == "div" and "movieSlide" in cls:
            self.film = dict(url="", label="", times=[])
            self.films.append(self.film)
        elif self.film is None:
            return
        elif tag == "a" and "/detail/" in (a.get("href") or "") and not self.film["url"]:
            self.film["url"] = a["href"]
        elif tag == "div" and "movie-tec-icon" in cls:
            self.field = "label"
        elif tag == "a" and "playingTime" in cls:
            self.field = "time"

    def handle_endtag(self, tag):
        if tag in ("a", "div"):
            self.field = None

    def handle_data(self, data):
        if self.field == "label":
            self.film["label"] += data
        elif self.field == "time" and data.strip():
            self.film["times"].append(data.strip())


def museum_page(html, page_url, today):
    parser = Museum()
    parser.feed(html)
    found = {}
    for raw in parser.films:
        slug = urllib.parse.unquote(raw["url"].rstrip("/").rsplit("/", 1)[-1])
        title = " ".join(re.sub(r"\s*\((?:OV|OmU|OmeU|OMU|DF)[^)]*\)\s*$", "", slug, flags=re.I).split())
        times = sorted({t.zfill(5) for t in raw["times"] if re.fullmatch(r"\d{1,2}:\d\d", t)})
        if title and times:
            label = " ".join(raw["label"].split()) or "2D"
            film = found.setdefault(title.lower(), dict(title=title, url=urllib.parse.urljoin(page_url, raw["url"]),
                                                        fsk="", minutes=0, days={today.isoformat(): []}))
            film["days"][today.isoformat()].append([label, times])
    return list(found.values())


ARTECHOCK_WEEK = ["Do", "Fr", "Sa", "So", "Mo", "Di", "Mi"]  # the page runs Thursday to Wednesday
_DAY = r"(?:Mo|Di|Mi|Do|Fr|Sa|So)\.(?:-(?:Mo|Di|Mi|Do|Fr|Sa|So)\.)?"
_DAYS = rf"{_DAY}(?:/{_DAY})*"
_TIMES = r"\d{1,2}:\d\d(?:\s*\([^)]*\))?(?:\s*,\s*\d{1,2}:\d\d(?:\s*\([^)]*\))?)*"
ARTECHOCK_SEGMENT = re.compile(rf"(?:(?P<daily>tgl\.)(?:\s+außer\s+(?P<exc>{_DAYS}))?|(?P<days>{_DAYS}))\s+(?:auch\s+)?(?P<times>{_TIMES})")
ARTECHOCK_TIME = re.compile(r"(\d{1,2}:\d\d)(?:\s*\(([^)]*)\))?")
ARTECHOCK_VERSIONS = {"omu": "OmU", "omdu": "OmU", "omeu": "OmU (English subtitles)", "of": "OV", "ov": "OV"}
ARTECHOCK_FORMATS = re.compile(r"3D|IMAX|\d+\s?mm", re.I)


def plain(fragment):
    """Text of a piece of HTML on one line."""
    return " ".join(unescape(re.sub(r"<[^>]+>", "", fragment)).replace("\xa0", " ").split())


def artechock_weekdays(text):
    """"Fr./Sa." or "Do.-Sa./Mi." as a list of weekday names; the week order decides what a range covers."""
    found = []
    for part in text.split("/"):
        first, _, last = part.rstrip(".").partition(".-")
        start = ARTECHOCK_WEEK.index(first.rstrip("."))
        stop = ARTECHOCK_WEEK.index(last) if last else start
        while True:
            found.append(ARTECHOCK_WEEK[start])
            if start == stop:
                break
            start = (start + 1) % 7
    return found


def artechock_times(text, week):
    """The time column of the weekly page as [(date, "20:15", remark)], or None when the notation is not understood.
    "tgl. außer Do. 18:50; Sa. auch 14:50" means every day but Thursday at 18:50, and Saturday at 14:50 as well."""
    text = " ".join(unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", " ", text))).replace("\xa0", " ").split())
    text = " ".join(re.sub(r"\(artechock-[^)]*\)", " ", text).split())  # links to reviews, videos, articles
    found = []
    for part in re.split(r";(?![^(]*\))", text):  # a ";" inside a remark does not separate segments
        segment = ARTECHOCK_SEGMENT.fullmatch(part.strip())
        if not segment:
            return None
        if segment["daily"]:
            skipped = artechock_weekdays(segment["exc"]) if segment["exc"] else []
            days = [d for d in ARTECHOCK_WEEK if d not in skipped]
        else:
            days = artechock_weekdays(segment["days"])
        for clock, remark in ARTECHOCK_TIME.findall(segment["times"]):
            found += [(day, clock.zfill(5), " ".join(remark.split())) for day in days]
    return [(week[day], clock, remark) for day, clock, remark in found]


def artechock_label(tokens, remark):
    """"OmU", "OV · 3D", "OmU · Preview": the versions and formats from the title, the remark of one showing."""
    kinds = [ARTECHOCK_VERSIONS[t.lower()] for t in tokens if t.lower() in ARTECHOCK_VERSIONS]
    formats = [" ".join(t.split()) for t in tokens if ARTECHOCK_FORMATS.fullmatch(t.strip())]
    note = remark if 0 < len(remark) <= 60 else ""  # a long remark is an event description, not a label
    return " · ".join([kinds[0] if kinds else "OV"] + formats + ([note] if note else []))


def artechock_page(html, page_url, sites, names, today):
    """Original-version showings of all Munich cinemas from the weekly page oton.htm: one <tr class="start"> per film and
    version, then a row per further cinema. Returns theaters in the Cinema tab's shape. "names" maps the page's cinema
    names to ours, and a cinema we have a website for keeps that website as its link."""
    header = re.search(r"<h2>[^<]*?(\d{1,2})\.(\d{1,2})\.(\d{4})", html.replace("&nbsp;", " "))
    if not header:
        raise ValueError("no week header")
    first = dt.date(int(header[3]), int(header[2]), int(header[1]))
    week = {name: first + dt.timedelta(days=n) for n, name in enumerate(ARTECHOCK_WEEK)}
    table = re.search(r'<table[^>]*class="[^"]*\bfilm\b[^"]*"[^>]*>(.*?)</table>', html, re.S)
    if not table:
        raise ValueError("no film table")
    late = lambda clock: (clock < "05:00", clock)  # after-midnight shows belong to the evening before
    own = {s["name"]: s["url"] for s in sites}
    cinemas, film, odd = {}, None, collections.Counter()
    for attrs, inner in re.findall(r"<tr\b([^>]*)>(.*?)</tr>", table[1], re.S):
        cells = re.findall(r"<td\b([^>]*)>(.*?)</td>", inner, re.S)
        if "werbung" in attrs or len(cells) < 2:
            continue
        if "start" in attrs:
            film = None  # until the title cell is understood, the rows below belong to no film
            if len(cells) >= 3:
                left = cells[0][1]
                span = re.search(r'<span class="link">(.*?)</span>', left, re.S)
                title = plain(span[1] if span else left)
                tokens = re.findall(r"\(([^()]*)\)", plain(left[span.end():]) if span else "")
                while True:  # a version written inside the title, or a title without a link
                    tail = re.search(r"\s*\((OmeU|OmU|OmdU|OF|OV|3D|IMAX|\d+\s?mm)\)$", title)
                    if not tail:
                        break
                    tokens.append(tail[1])
                    title = title[:tail.start()]
                link = re.search(r'href="([^"]*)"', left)
                if title:
                    film = dict(title=title, url=urllib.parse.urljoin(page_url, link[1]) if link else "", tokens=tokens)
        if film is None:
            continue
        place = plain(cells[-2][1])
        showings = artechock_times(cells[-1][1], week)
        if not place or showings is None:  # the shape only, never the text: the log is public
            known = {"Mo", "Di", "Mi", "Do", "Fr", "Sa", "So", "tgl", "außer", "auch"}
            shape = plain(cells[-1][1])
            while (inner := re.sub(r"\([^()]*\)", "\u2022", shape)) != shape:  # remarks, nested ones too, become a dot
                shape = inner
            shape = re.sub(r"[^\W\d_]+", lambda word: word[0] if word[0] in known else "w", shape)
            odd[re.sub(r"\d{1,2}:\d\d", "T", shape).replace("\u2022", "(P)")[:90]] += 1
            continue
        href = re.search(r'href="([^"]*)"', cells[-2][1])
        name = names.get(place, place)
        theater = cinemas.setdefault(name, dict(name=name, films={}, url=own.get(name) or (
            urllib.parse.urljoin(page_url, href[1]) if href else page_url)))
        entry = theater["films"].setdefault(film["title"].lower(), dict(
            title=film["title"], url=film["url"], fsk="", minutes=0, days={}))
        for day, clock, remark in showings:
            if day >= today:
                label = artechock_label(film["tokens"], remark)
                groups = entry["days"].setdefault(day.isoformat(), {})
                groups.setdefault(label, set()).add(clock)
    if odd:  # shapes only: the log is public
        print(f"::warning::artechock: {sum(odd.values())} time cells not understood, e.g. {list(odd)[:3]}")
    theaters = []
    for theater in cinemas.values():
        films = []
        for entry in theater["films"].values():
            days = {day: sorted(([label, sorted(times, key=late)] for label, times in groups.items()),
                                key=lambda group: late(group[1][0])) for day, groups in sorted(entry["days"].items())}
            if days:
                films.append(dict(entry, days=days))
        if films:
            theaters.append(dict(name=theater["name"], url=theater["url"], films=films,
                                 ovOnly=sorted({day for f in films for day in f["days"]})))
    return theaters


def merge_original_versions(theaters, extra):
    """Adds the original-version showings to the cinemas already read. A day that the cinema's own page covers stays
    as that page has it; the other days get the original-version showings, listed in "ovOnly" so the app can say that
    German-language showings of those days are not here."""
    by_name = {t["name"]: t for t in theaters}
    for add in extra:
        have = by_name.get(add["name"])
        if not have:
            theaters.append(add)
            by_name[add["name"]] = add
            continue
        covered = {day for f in have["films"] for day in f["days"]}
        key = lambda title: re.sub(r"[^a-z0-9äöüß]+", "", title.lower())
        titles = {key(f["title"]): f for f in have["films"]}
        added = set()
        for film in add["films"]:
            days = {d: v for d, v in film["days"].items() if d not in covered}
            if not days:
                continue
            added |= set(days)
            if key(film["title"]) in titles:
                titles[key(film["title"])]["days"].update(days)
            else:
                have["films"].append(dict(film, days=days))
                titles[key(film["title"])] = have["films"][-1]
        if added:
            have["ovOnly"] = sorted(set(have.get("ovOnly", [])) | added)


def older_original_versions(previous, today):
    """What a failed artechock page leaves behind: the original-version days kept in the saved theaters."""
    kept = []
    for theater in (previous or {}).get("theaters", []):
        days = set(theater.get("ovOnly", []))
        films = [dict(f, days={d: v for d, v in f["days"].items() if d in days and d >= today.isoformat()}) for f in theater["films"]]
        films = [f for f in films if f["days"]]
        if films:
            kept.append(dict(name=theater["name"], url=theater["url"], films=films,
                             ovOnly=sorted({d for f in films for d in f["days"]}), stale=True))
    return kept


def older_data(theater, today):
    """The last known showtimes of a cinema whose page failed, without days that are over."""
    films = []
    for film in theater["films"]:
        days = {d: v for d, v in film["days"].items() if d >= today.isoformat()}
        if days:
            films.append(dict(film, days=days))
    return dict(theater, films=films, stale=True) if films else None


def without_original_versions(theater):
    """A saved cinema without the days that came from the original-version list, which is read again every time."""
    days = set(theater.get("ovOnly", []))
    films = [dict(f, days={d: v for d, v in f["days"].items() if d not in days}) for f in theater["films"]]
    return dict(theater, films=[f for f in films if f["days"]], ovOnly=[])


def read_cinemas(sites, previous, today):
    ov_site = next((s for s in sites if s.get("parser") == "artechock"), None)
    sites = [s for s in sites if s.get("parser") != "artechock"]
    old = {t["name"]: without_original_versions(t) for t in (previous or {}).get("theaters", [])}
    theaters = []
    for number, site in enumerate(sites):
        if number:
            time.sleep(2)  # be gentle with the site
        kind = site.get("parser")
        try:
            if kind == "link":  # no page a program can read: keep what is known and link to the cinema
                raise LookupError("not read automatically")
            html = fetch_allowed(site["url"])
            films = (mathaeser_page(html, site["url"], today) if kind == "mathaeser"
                     else museum_page(html, site["url"], today) if kind == "museum"
                     else cinema_page(html, site["url"]))
            if not films:
                raise ValueError("no showtimes found")
            theaters.append(dict(name=site["name"], url=site["url"], films=films))
            print(f"Cinema {site['name']}: {len(films)} films, "
                  f"{sum(len(t) for f in films for g in f['days'].values() for _, t in g)} showtimes")
        except Exception as err:  # one broken page must not stop the others
            kept = older_data(old[site["name"]], today) if site["name"] in old else None
            if kind == "link":
                print(f"Cinema {site['name']}: not read automatically." + (" Showing older data." if kept else ""))
            else:
                note = type(err).__name__ + (f" {err.code}" if hasattr(err, "code") else f": {err}")
                print(f"::warning::Cinema {site['name']}: no showtimes. {note}" + (" Keeping older data." if kept else ""))
            if kept:
                theaters.append(kept)
    if ov_site:
        time.sleep(2)
        try:
            extra = artechock_page(fetch_allowed(ov_site["url"]), ov_site["url"], sites, ov_site.get("names", {}), today)
            if not extra:
                raise ValueError("no showtimes found")
            print(f"Original versions (artechock): {len(extra)} cinemas, {sum(len(t['films']) for t in extra)} films")
        except Exception as err:
            note = type(err).__name__ + (f" {err.code}" if hasattr(err, "code") else f": {err}")
            extra = older_original_versions(previous, today)
            print(f"::warning::Original versions: no showtimes. {note}" + (" Keeping older data." if extra else ""))
        merge_original_versions(theaters, extra)
    links = [dict(name=s["name"], url=s.get("link") or s["url"]) for s in sites]
    return dict(updated=dt.datetime.now(TZ).isoformat(timespec="minutes"), theaters=theaters, links=links,
                ovSource=dict(name="artechock.de", url=ov_site["url"]) if ov_site else None)


def post(url, fields, referer):
    if not allowed(url):
        raise PermissionError("blocked by robots.txt")
    request = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(), headers={
        "User-Agent": UA, "X-Requested-With": "XMLHttpRequest", "Referer": referer, "Accept": "text/html,*/*",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read(5_000_000).decode("utf-8", "replace")


class Grid(HTMLParser):
    """Court calendar of an Eversports booking widget: a <tbody> per day, a cell per court and hour."""

    def __init__(self):
        super().__init__()
        self.day = self.court = None
        self.cells, self.names, self.naming = [], {}, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tbody" and a.get("data-date"):
            self.day = a["data-date"]
        if a.get("data-court"):
            self.court = a["data-court"]
        if "court-name" in (a.get("class") or "") and self.court:
            self.naming, self.names[self.court] = True, ""
        if tag == "td" and a.get("data-start") and a.get("data-end") and self.day and self.court:
            self.cells.append((a.get("data-date") or self.day, self.court, a["data-start"], a.get("data-open") == "true"))

    def handle_endtag(self, tag):
        self.naming = False

    def handle_data(self, data):
        if self.naming:
            self.names[self.court] += data


def free_hours(cells, booked, now):
    """Hours without a booking. cells: (date, court, 'HHMM', open); booked: (date, court, 'HHMM') half hours."""
    free = collections.defaultdict(collections.Counter)
    for date, court, begin, is_open in cells:
        if not is_open or (date, court, begin) in booked or (date, court, begin[:2] + "30") in booked:
            continue
        if dt.datetime.combine(dt.date.fromisoformat(date), dt.time(int(begin[:2]), int(begin[2:])), TZ) <= now:
            continue
        free[date][f"{begin[:2]}:{begin[2:]}"] += 1
    return free


def eversports_hours(hall, today, now):
    home, short, sport = "https://www.eversports.de", hall["facility"], hall["sport"]
    free, names = collections.defaultdict(collections.Counter), {}
    for week in (0, 7):  # the widget shows seven days at a time
        start = (today + dt.timedelta(week)).isoformat()
        fields = {"facilityShortId": short, "date": start, "calendarDays": "7", "collapseDays": "false"}
        fields.update({f"sport[{key}]": value for key, value in sport.items()})
        grid = Grid()
        grid.feed(post(home + "/widget/api/booking/calendar/update", fields, f"https://widget.eversports.com/w/{short}"))
        courts = sorted({court for _, court, _, _ in grid.cells})
        if not courts:
            raise ValueError("no courts in the calendar")
        query = urllib.parse.urlencode([("facilityId", hall["facility_id"]), ("sport", sport["slug"]), ("startDate", start)]
                                       + [("courts[]", court) for court in courts])
        booked = {(s["date"], str(s["court"]), s["start"]) for s in json.loads(fetch_allowed(f"{home}/widget/api/slot?{query}"))["slots"]}
        names.update({court: " ".join(name.split()) for court, name in grid.names.items()})
        for date, counts in free_hours(grid.cells, booked, now).items():
            free[date].update(counts)
        time.sleep(1)
    return free, [names.get(court, court) for court in sorted(names)] or sorted(names)


class Calendar(HTMLParser):
    """eTennis booking page: a column per court (data-cid), free hours are slots marked "av"."""

    def __init__(self):
        super().__init__()
        self.court, self.free = None, set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "div" and "court" in classes and a.get("data-cid"):
            self.court = a["data-cid"]
        elif tag == "div" and "slot" in classes and "av" in classes and (a.get("data-begin") or "").isdigit():
            begin, size = int(a["data-begin"]), int(a.get("data-size") or 1)
            self.free.update((self.court, begin + 3600 * hour) for hour in range(size))


def etennis_slots(html):
    """Free hours on an eTennis booking page: (court, start as unix time)."""
    calendar = Calendar()
    calendar.feed(html)
    return calendar.free


def etennis_hours(hall, today, now):
    slots = set()
    for offset in range(DAYS_AHEAD):
        midnight = dt.datetime.combine(today + dt.timedelta(offset), dt.time(0), TZ)
        slots |= etennis_slots(fetch_allowed(f"{hall['site']}/reservierung?c={hall['calendar']}&d={int(midnight.timestamp())}"))
        time.sleep(1.5)
    free, last = collections.defaultdict(collections.Counter), today + dt.timedelta(DAYS_AHEAD - 1)
    for _, begin in slots:
        start = dt.datetime.fromtimestamp(begin, TZ)
        if start > now and start.date() <= last:
            free[start.date().isoformat()][start.strftime("%H:%M")] += 1
    return free, []


def read_tennis(halls, previous, today):
    now = dt.datetime.now(TZ)
    old = {h["name"]: h for h in (previous or {}).get("halls", [])}
    result = []
    for hall in halls:
        entry = {key: value for key, value in hall.items() if key not in ("kind", "facility", "facility_id", "sport", "site", "calendar")}
        entry["live"] = hall["kind"] in ("eversports", "etennis")
        if entry["live"]:
            try:
                free, courts = (eversports_hours if hall["kind"] == "eversports" else etennis_hours)(hall, today, now)
                entry["days"] = {date: sorted(counts.items()) for date, counts in sorted(free.items())}
                print(f"Tennis {hall['name']}: {sum(len(v) for v in entry['days'].values())} free hours on {len(entry['days'])} days"
                      + (f", courts: {', '.join(courts)}" if courts else ""))
            except Exception as err:  # one broken calendar must not stop the others
                note = type(err).__name__ + (f" {err.code}" if hasattr(err, "code") else f": {err}")
                kept = {d: v for d, v in old.get(hall["name"], {}).get("days", {}).items() if d >= today.isoformat()}
                print(f"::warning::Tennis {hall['name']}: no hours. {note}" + (" Keeping older data." if kept else ""))
                entry["days"], entry["stale" if kept else "failed"] = kept, True
        result.append(entry)
    return dict(updated=now.isoformat(timespec="minutes"), halls=result)


def read_source(source, today):
    if source.get("format") == "microdata":
        return microdata(fetch_allowed(source["url"]), source, source["url"])
    if source.get("format") == "infranode":
        return infranode(fetch_allowed(source["url"]), source)
    return [event for url in page_urls(source["url"], today)
            for event in parse_page(fetch_allowed(url), source, url)]


def fetch_allowed(url):
    if not allowed(url):
        raise PermissionError("blocked by robots.txt")
    return fetch(url)


if __name__ == "__main__":
    main()
