"""Tests for scrape.py. Run from the repository root:  PYTHONDONTWRITEBYTECODE=1 python3 -I tests/test_scrape.py
Fixtures are real page excerpts (shortened), so a reader that stops matching the live site fails here first."""
import datetime as dt, json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import scrape
src = {"name": "t", "category": "Concert"}
page = '<script type="application/ld+json">' + json.dumps({"@graph": [
    {"@type": "MusicEvent", "name": "A &amp; B", "startDate": "2026-12-15T19:00:00Z",
     "location": {"name": "Olympiahalle", "address": {"addressLocality": "München"}}, "url": "/a"},
    {"@type": "Event", "name": "Elsewhere", "startDate": "2026-12-15", "location": {"address": {"addressLocality": "Berlin"}}},
    {"@type": "Event", "name": "Off", "startDate": "2026-12-15", "eventStatus": "https://schema.org/EventCancelled"},
    {"@type": "Event", "name": "Bad date", "startDate": "soon"}]}) + '</script><script type="application/ld+json">{broken</script>'
found = scrape.parse_page(page, src, "https://example.org/list")
assert [e["title"] for e in found] == ["A & B"], found
assert (found[0]["time"], found[0]["url"]) == ("20:00", "https://example.org/a")
feed = json.dumps({"data": [{"name": "Open", "start": "2026-12-14", "license": "CC-BY"},
                            {"name": "Closed", "start": "2026-12-14", "license": "unknown"}]})
assert [e["title"] for e in scrape.infranode(feed, src)] == ["Open"]
today = dt.date(2026, 12, 12)
ev = lambda title, start, **k: dict(dict(title=title, start=start, end=start, time="", major=False, source="t"), **k)
cur = [ev("PUR", "2026-12-16")]
old = scrape.merge(cur, [ev("Old show", "2026-12-20")], [], set(), today)
assert all(e["firstSeen"] is None for e in old)
new = scrape.merge(cur, [ev("PUR Tour", "2026-12-16"), ev("Fresh", "2026-12-17"), ev("Too far", "2027-03-01")], old, set(), today)
assert [e["title"] for e in new] == ["PUR", "Fresh"], new
assert new[1]["firstSeen"] == "2026-12-12"
kept = scrape.merge(cur, [], old, {"t"}, today)
assert "Old show" in [e["title"] for e in kept]
print("scraper tests passed")
ref = '<script type="application/ld+json">' + json.dumps({"@graph": [
    {"@type": "Event", "name": "In graph", "startDate": "2026-12-15", "location": {"@id": "#p"}},
    {"@type": "Place", "@id": "#p", "name": "Allianz Arena", "address": {"addressLocality": "München"}},
    {"@type": "Event", "name": "By slug", "startDate": "2026-12-15",
     "location": {"@id": "https://example.org/locations/muffathalle.html#place"}},
    {"@type": "Event", "name": "Away", "startDate": "2026-12-15", "location": {"@id": "#q"}},
    {"@type": "Place", "@id": "#q", "name": "Hall", "address": {"addressLocality": "Augsburg"}}]}) + '</script>'
got = {e["title"]: e for e in scrape.parse_page(ref, src, "https://example.org/")}
assert set(got) == {"In graph", "By slug"}, got
assert got["In graph"]["venue"] == "Allianz Arena" and got["In graph"]["major"]
assert got["By slug"]["venue"] == "Muffathalle"
raw = json.dumps({"data": [{"name": "Show", "date_from": "2027-01-07T00:00:00+01:00", "location": "Haus der Kunst", "license_raw": "CC-BY"}]})
assert scrape.infranode(raw, src)[0]["venue"] == "Haus der Kunst"
print("venue tests passed")
item = lambda name, run, stamp, extra="": f'''<li><div itemscope itemtype="https://schema.org/Event" itemprop="event">
<time itemprop="startDate" datetime="{run[0]}T12:00:00Z"><span>x</span></time><time itemprop="endDate" datetime="{run[1]}T12:00:00Z"></time>
<h3 itemprop="name"><a itemprop="url" href="/e/{name}"><span>{name}</span></a></h3><img src=x>
<p><time datetime="{stamp}:00">d</time> bis <time datetime="{stamp}:00">t</time></p><p itemprop="location">  Some   Hall </p></div></li>'''
html = "<ul>" + item("Fair &amp; Fun", ("2027-04-24", "2027-05-02"), "24.04.2027 - 10:00") + item("Show", ("2026-12-13", "2027-07-03"), "14.12.2026 - 19:30") + "</ul><p itemprop='name'>outside</p>"
a, b_ = scrape.microdata(html, {"name": "m", "category": "Festival", "whole_run": True}, "https://example.org/x")
assert (a["title"], a["start"], a["end"], a["time"], a["venue"]) == ("Fair & Fun", "2027-04-24", "2027-05-02", "", "Some Hall"), a
assert (b_["start"], b_["end"], b_["time"], b_["url"]) == ("2026-12-14", "2026-12-14", "19:30", "https://example.org/e/Show"), b_
print("microdata tests passed")
ev = lambda title, time, venue: dict(title=title, start="2026-12-14", time=time, venue=venue)
assert not scrape.same(ev("Adventskonzert", "17:00", "St. Lukas"), ev("Adventskonzert", "17:00", "Heilig Geist Kirche"))
assert scrape.same(ev("Adventskonzert", "17:00", "Kirche St. Lukas"), ev("Adventskonzert", "17:00", "St. Lukas, München"))
assert scrape.same(ev("Rea Garvey Christmas Tour", "20:00", "Olympiahalle"), ev("Rea Garvey Christmas Tour", "", "Olympiapark"))
print("duplicate tests passed")
page = '''<section><article class="kino-week-film x" id="film-1" data-kino-week-film>
<a class="kino-week-poster" href="/kino/muenchen/x/film-1"><img src="p.jpg" alt=""></a>
<div class="min-w-0"><a class="text-lg font-semibold" href="/kino/muenchen/x/film-1">Film &amp; Co</a>
<p class="mb-3">FSK 12 · Laufzeit: 150 Min.</p><button>Trailer</button></div>
<div class="kino-week-days"><section class="kino-week-day" data-kino-week-day="2026-12-15"><h3>Heute</h3><div><span data-kino-week-no-showing>–</span></div></section>
<section class="kino-week-day" data-kino-week-day="2026-12-16"><h3>Mi</h3><div><div data-kino-week-version="deutsch"><p class="t">Deutsch</p><span class="kino-week-time">14:15</span><span class="kino-week-time">15:40</span></div>
<div data-kino-week-version="omu"><p>Original mit  Untertiteln</p><span class="kino-week-time">20:00</span></div></div></section></div></article>
<article class="kino-week-film" id="film-2" data-kino-week-film><a class="text-lg" href="/kino/muenchen/x/film-2">Nothing on</a><p>Laufzeit: 90 Min.</p>
<section class="kino-week-day" data-kino-week-day="2026-12-16"><span data-kino-week-no-showing>–</span></section></article></section>
<a class="text-lg" href="/elsewhere">Outside the list</a>'''
films = scrape.cinema_page(page, "https://www.kinoprogramm.com/kino/muenchen/x")
assert len(films) == 1, films
assert films[0] == dict(title="Film & Co", url="https://www.kinoprogramm.com/kino/muenchen/x/film-1", fsk="12", minutes=150,
                        days={"2026-12-16": [["Deutsch", ["14:15", "15:40"]], ["Original mit Untertiteln", ["20:00"]]]}), films
old = dict(name="A", url="u", films=[dict(title="T", url="", fsk="", minutes=0, days={"2026-12-14": [["Deutsch", ["10:00"]]], "2026-12-16": [["Deutsch", ["11:00"]]]})])
kept = scrape.older_data(old, dt.date(2026, 12, 15))
assert kept["stale"] and list(kept["films"][0]["days"]) == ["2026-12-16"], kept
assert scrape.older_data(old, dt.date(2026, 12, 20)) is None
print("cinema tests passed")
grid_html = '''<table class="date-table"><tbody data-date="2026-12-18"><tr><th><h2>Friday</h2></th><th class="calendar-header">7</th></tr>
<tr><th data-court="101"><span class="court-name">Court  1</span></th>
<td colspan="12" data-start="0700" data-end="0800" data-open="true" data-date="2026-12-18"></td>
<td data-start="0800" data-end="0900" data-open="true" data-date="2026-12-18"></td>
<td data-start="0900" data-end="1000" data-open="false" data-date="2026-12-18"></td></tr>
<tr><th data-court="102"><span class="court-name">Court 2</span></th>
<td data-start="0700" data-end="0800" data-open="true" data-date="2026-12-18"></td>
<td data-start="0800" data-end="0900" data-open="true" data-date="2026-12-18"></td></tr></tbody>
<tbody data-date="2026-12-19"><tr><th data-court="101"><span class="court-name">Court  1</span></th><td data-start="0700" data-end="0800" data-open="true"></td></tr></tbody></table>'''
grid = scrape.Grid()
grid.feed(grid_html)
assert grid.names == {"101": "Court  1", "102": "Court 2"}, grid.names
assert len(grid.cells) == 6 and grid.cells[0] == ("2026-12-18", "101", "0700", True) and grid.cells[5] == ("2026-12-19", "101", "0700", True), grid.cells
now = dt.datetime(2026, 12, 18, 7, 30, tzinfo=scrape.TZ)
booked = {("2026-12-18", "101", "0800"), ("2026-12-18", "102", "0830")}
free = scrape.free_hours(grid.cells, booked, now)
# 07:00 is over, 08:00 is booked on court 101 and (as 08:30) on court 102, 09:00 is closed, 19 Dec is untouched
assert {d: dict(c) for d, c in free.items()} == {"2026-12-19": {"07:00": 1}}, free
free = scrape.free_hours(grid.cells, set(), dt.datetime(2026, 12, 17, 12, 0, tzinfo=scrape.TZ))
assert dict(free["2026-12-18"]) == {"07:00": 2, "08:00": 2}, free
page = '''<div class="calendar"><div class="day-head"><div class="day-courts"><div class="court " style="width:50%">Platz 1</div></div></div>
<div class="day-body"><div class="court " data-cid="8142"><div class="pastSlot" style="height:44px;"></div>
<div class="slot price1 res abo ug2 " data-id="5" data-begin="1797577200" data-size="2" style="height:88px;"><span></span></div>
<div class="slot av price2 "
  data-id="" data-begin="1797584400"	data-size="2" style="height:88px;"><span></span></div></div>
<div class="court last" data-cid="8143"><div class="slot av price2 last " data-id="" data-begin="1797588000" data-size="1" style="height:44px;"><span></span></div></div></div>
<div class="slot" style="height:44px"><span>08:00</span></div></div>'''
assert scrape.etennis_slots(page) == {("8142", 1797584400), ("8142", 1797588000), ("8143", 1797588000)}, scrape.etennis_slots(page)
print("tennis tests passed")
mathaeser_html = '''<html><body><section class="bg-2 movie mb-2" data-fsk="12" data-genre='["action"]' data-version='["2d","ov"]'>
<div class="container"><ul class="share"><li><a onClick="share('facebook', '/mm/filmdetail/avengers-doomsday/ABC')">f</a></li></ul>
<h2 class="hl--1 hidden-min-sm"><a href="/mm/filmdetail/avengers-doomsday/ABC" class="hl-link">Avengers: Doomsday</a> </h2>
<h2 class="hl--1 hidden-max-xs"> <a href="/mm/filmdetail/avengers-doomsday/ABC" class="hl-link">Avengers: Doomsday</a> </h2>
<div class="movie__specs-el"><span class="movie__specs-title">FSK:</span> ab 12 Jahre</div>
<div class="movie__specs-el"><span class="movie__specs-title">Dauer:</span> 151 Minuten</div>
<div class="slider slider-6 prog-nav"><div class="prog-nav__item" data-index="0" data-performance-ids=[A1,A2]><div class="prog-nav__spacer"><div class="prog-nav__day">Heute </div><div class="prog-nav__price">ab 9,99 &euro;</div></div></div>
<div class="prog-nav__item" data-index="1" data-performance-ids=[]><div class="prog-nav__spacer"><div class="prog-nav__day">Morgen </div></div></div>
<div class="prog-nav__item" data-index="2" data-performance-ids=[A3,A4]><div class="prog-nav__spacer"><div class="prog-nav__day">Sa. 19.12.</div></div></div></div>
<div class="slider-6-program"><div class='prog-day__wrapper'>
<div class="prog2__cont " data-performance-id="A2"><div class="prog2__event"> </div><div class="prog2__wrap">
 <a class="prog2__time time__buy_btn" href="/x" rel="nofollow" >
   19:30 </a> <div class="prog2__hall"><a class="prog2__hall-num" href='#i'><div>Dolby Cinema</div></a></div>
 <div class="prog2__tech"><div class="tech__icon tech__ov">ov</div><div style="text-transform:none" class="tech__icon tech__ov">Englisch</div><a href="#t" class="tech__icon tech__dolbycinema"></a></div>
 <a href="/b" rel="nofollow" data-version='["2d","ov","ov","dolbycinema"]' class="buy__btn"><div class="buy__btn-in">ab <b>14,99</b></div></a></div></div>
<div class="prog2__cont " data-performance-id="A1"><div class="prog2__wrap"> <a class="prog2__time" href="/x"> 12:45 </a>
 <div class="prog2__tech"><a href="#t" class="tech__icon tech__4k"></a></div> <a href="/b" data-version='["2d","4k"]' class="buy__btn"></a></div></div>
</div><div class='prog-day__wrapper'>
<div class="prog2__cont " data-performance-id="A4"><div class="prog2__wrap"> <a class="prog2__time" href="/x"> 21:00 </a>
 <div class="prog2__tech"><div class="tech__icon tech__ov">ov</div><div class="tech__icon tech__ov">Englisch</div><a class="tech__icon tech__dolbycinema"></a></div> <a data-version='["2d","ov","ov","dolbycinema"]' class="buy__btn"></a></div></div>
<div class="prog2__cont " data-performance-id="A3"><div class="prog2__wrap"> <a class="prog2__time" href="/x"> 0:15 </a>
 <div class="prog2__tech"><div class="tech__icon tech__ov">ov</div><div class="tech__icon tech__ov">Englisch</div><a class="tech__icon tech__dolbycinema"></a></div> <a data-version='["2d","ov","ov","dolbycinema"]' class="buy__btn"></a></div></div>
</div></div><div class="tech__icon">Stray</div><div class="event-icon event__ov"><b>OV</b> (Originalversion)</div></div></section>
<div class="banner"></div>
<section class="bg-2 movie mb-2" data-fsk="0" data-version='["3d"]'><div class="container"><h2 class="hl--1"><a href="/mm/filmdetail/wie-verhext/XYZ">Wie  verhext</a></h2>
<div class="movie__specs-el"><span class="movie__specs-title">Dauer:</span> 95 Minuten</div>
<div class="prog-nav"><div class="prog-nav__item" data-index="6" data-performance-ids=[B1]><div class="prog-nav__day">Heute</div></div></div>
<div class="prog2__cont" data-performance-id="B1"><a class="prog2__time"> 15:00 </a><a data-version='["3d","2d"]' class="buy__btn"></a></div></div></section>
<section class="bg-2 movie" data-fsk="16"><h2 class="hl--1"><a href="/mm/filmdetail/leer/Q">No shows</a></h2></section></body></html>'''
films = scrape.mathaeser_page(mathaeser_html, "https://www.mathaeser.de/mm/programm", dt.date(2026, 12, 17))
assert [f["title"] for f in films] == ["Avengers: Doomsday", "Wie verhext"], [f["title"] for f in films]
film = films[0]
assert film["fsk"] == "12" and film["minutes"] == 151 and film["url"] == "https://www.mathaeser.de/mm/filmdetail/avengers-doomsday/ABC", film
assert list(film["days"]) == ["2026-12-17", "2026-12-19"], film["days"]
assert film["days"]["2026-12-17"] == [["2D", ["12:45"]], ["OV Englisch · Dolby Cinema", ["19:30"]]], film["days"]["2026-12-17"]
assert film["days"]["2026-12-19"] == [["OV Englisch · Dolby Cinema", ["21:00", "00:15"]]], film["days"]["2026-12-19"]
assert films[1]["days"] == {"2026-12-17": [["3D", ["15:00"]]]} and films[1]["fsk"] == "0" and films[1]["minutes"] == 95, films[1]
nav = lambda index, label: dict(index=index, label=label, ids=[])
got = scrape.mathaeser_days([nav(6, "Heute "), nav(7, "Morgen"), nav(8, "So. 20.12."), nav(9, "Mo."), nav(10, "Di. 22.12.")], dt.date(2026, 12, 18))
assert [d.isoformat() for _, d in got] == ["2026-12-18", "2026-12-19", "2026-12-20", "2026-12-21", "2026-12-22"], got
got = scrape.mathaeser_days([nav(0, "Sa. 19.12."), nav(1, "Do. 7.1.")], dt.date(2026, 12, 30))
assert [d.isoformat() for _, d in got] == ["2026-12-19", "2027-01-07"], got
print("mathaeser tests passed")
museum_html = '''<div id="playingTodaySlider"><h3>Heute im Programm:</h3>
<div class="movieSlide" style="width: 142px; margin: 10px;"> <a href="/detail/117486/Avengers%3A%20Doomsday%20%28OV%29"> <div style="overflow: hidden;"><img src="x" loading="lazy"> </div> <div class="movie-tec-icon-box" style="right: -10px"> <div class="movie-tec-icon">OV</div> </div> </a>
 <div class="movie-series-box"> <a href="/ticket?l=*kinoheld*%0AshowId%3A+1" class="playingTime">16:15</a><span class="timeSeparator">,</span> <a href="/ticket?l=2" class="playingTime">19:30</a><span class="timeSeparator">,</span> </div></div>
<div class="movieSlide"> <a href="/detail/5/Avengers%3A%20Doomsday"> <div><img src="y"></div> </a><div class="movie-series-box"><a href="/ticket?l=3" class="playingTime">9:00</a></div></div>
<div class="movieSlide"> <a href="/detail/6/Rocky%20Horror%20Picture%20Show%20%28OmU%29"> <div><img src="z"></div> <div class="movie-tec-icon-box"><div class="movie-tec-icon">OmU</div></div></a><div class="movie-series-box"><a href="/ticket?l=4" class="playingTime">22:00</a></div></div>
<div class="movieSlide"><a href="/detail/7/Ohne%20Zeiten"><div></div></a></div></div>'''
films = scrape.museum_page(museum_html, "https://www.museum-lichtspiele.de/", dt.date(2026, 12, 18))
assert [f["title"] for f in films] == ["Avengers: Doomsday", "Rocky Horror Picture Show"], [f["title"] for f in films]
assert films[0]["days"] == {"2026-12-18": [["OV", ["16:15", "19:30"]], ["2D", ["09:00"]]]}, films[0]
assert films[1]["days"] == {"2026-12-18": [["OmU", ["22:00"]]]} and films[0]["url"] == "https://www.museum-lichtspiele.de/detail/117486/Avengers%3A%20Doomsday%20%28OV%29", films
fetched = []
real_fetch, real_sleep = scrape.fetch_allowed, scrape.time.sleep
scrape.time.sleep = lambda seconds: None
def fake_fetch(url):
    fetched.append(url)
    if "mathaeser" in url:
        return mathaeser_html
    if "museum" in url:
        return museum_html
    raise AssertionError("a cinema that is only linked must not be fetched: " + url)
scrape.fetch_allowed = fake_fetch
old_film = dict(title="Old film", url="", fsk="", minutes=0, days={"2026-12-17": [["2D", ["18:00"]]], "2026-12-19": [["2D", ["20:00"]]]})
previous = dict(theaters=[dict(name="CinemaxX", url="x", films=[old_film]), dict(name="Royal Filmpalast", url="y", films=[old_film])])
result = scrape.read_cinemas(json.load(open(ROOT / "cinemas.json", encoding="utf-8")), previous, dt.date(2026, 12, 18))
scrape.fetch_allowed, scrape.time.sleep = real_fetch, real_sleep
assert [t["name"] for t in result["theaters"]] == ["Mathäser Filmpalast", "CinemaxX", "Museum-Lichtspiele"], [t["name"] for t in result["theaters"]]
assert result["theaters"][1].get("stale") and list(result["theaters"][1]["films"][0]["days"]) == ["2026-12-19"], result["theaters"][1]
assert [l["name"] for l in result["links"]] == ["Mathäser Filmpalast", "City-Atelier Kinos", "CinemaxX", "Museum-Lichtspiele"], result["links"]
assert result["links"][3]["url"] == "https://www.museum-lichtspiele.de/programm?filter=all" and len(fetched) == 2, (result["links"], fetched)
print("museum and cinema list tests passed")
