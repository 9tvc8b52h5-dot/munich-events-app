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
    if "artechock" in url:
        raise OSError("not part of this test")  # the list of original versions has its own tests below
    raise AssertionError("a cinema that is only linked must not be fetched: " + url)
scrape.fetch_allowed = fake_fetch
old_film = dict(title="Old film", url="", fsk="", minutes=0, days={"2026-12-17": [["2D", ["18:00"]]], "2026-12-19": [["2D", ["20:00"]]]})
previous = dict(theaters=[dict(name="CinemaxX", url="x", films=[old_film]), dict(name="Royal Filmpalast", url="y", films=[old_film])])
result = scrape.read_cinemas(json.load(open(ROOT / "cinemas.json", encoding="utf-8")), previous, dt.date(2026, 12, 18))
scrape.fetch_allowed, scrape.time.sleep = real_fetch, real_sleep
assert [t["name"] for t in result["theaters"]] == ["Mathäser Filmpalast", "CinemaxX", "Museum-Lichtspiele"], [t["name"] for t in result["theaters"]]
assert result["theaters"][1].get("stale") and list(result["theaters"][1]["films"][0]["days"]) == ["2026-12-19"], result["theaters"][1]
assert [l["name"] for l in result["links"]] == ["Mathäser Filmpalast", "City-Atelier Kinos", "CinemaxX", "Museum-Lichtspiele"], result["links"]
assert result["links"][3]["url"] == "https://www.museum-lichtspiele.de/programm?filter=all" and len(fetched) == 3, (result["links"], fetched)
print("museum and cinema list tests passed")

# --- artechock.de original-version list ---
# Excerpts modelled on the markup of oton.htm (start row with title cell, cinema cell, time cell; further cinemas as plain rows).
# Titles are invented; the structure, notations and entities are those of the page.
assert scrape.decode("<meta http-equiv=\"Content-Type\" content=\"text/html; charset=iso-8859-1\">Mäthaeser".encode("latin-1"), None).endswith("Mäthaeser")
assert scrape.decode("Mäthaeser".encode("utf-8"), None) == "Mäthaeser" and scrape.decode("Mäthaeser".encode("latin-1"), "iso-8859-1") == "Mäthaeser"
assert scrape.decode(b"<meta charset=nonsense-9>ok", None).endswith("ok")  # an unknown charset name does not stop the run

OTON = """<html><head><meta http-equiv="Content-Type" content="text/html; charset=iso-8859-1"></head><body>
<div class="abschnitt"><div class="c_tab_text"><h2>Filme im Originalton in M&uuml;nchen: Do.&nbsp;17.12.2026 &ndash; Mi.&nbsp;23.12.2026</h2></div></div>
<table class="linien prog film">
<tr class="werbung"><td colspan="3">Anzeige</td></tr>
<tr class="start"><td class="left b"><a href="/film/test1.htm"><strong><span class="link">Der Testfilm</span> (OmU) </strong></a></td>
<td class="mid b"><a href="mathaeser.htm"><span class="link">Mathäser</span></a></td><td class="right c"> Sa. 10:15; So. 10:15, 20:45 </td></tr>
<tr><td class="left"></td><td class="mid"><a href="museum.htm"><span class="link">Museum Lichtspiele</span></a></td>
<td class="right c"> tgl. außer Do. 18:50; Sa. auch 14:50; Fr. 20:15 (Preview)<br><a href="/k.htm" target="_blank">(<span class="link">artechock</span>-Kritik)</a></td></tr>
<tr><td class="left"></td><td class="mid"><a href="rio.htm"><span class="link">Rio Filmpalast</span></a></td><td class="right c"> Do. 18:00 </td></tr>
<tr class="start"><td class="left b"><a href="/film/test2.htm"><strong><span class="link">Dritte Dimension</span> (OF) (3D) </strong></a></td>
<td class="mid b"><a href="city.htm"><span class="link">City-Atelier</span></a></td><td class="right c"> Fr./Sa. 21:00 </td></tr>
<tr><td class="left"></td><td class="mid"><a href="isabella.htm"><span class="link">Studio Isabella</span></a></td><td class="right c"> So. 18:00 </td></tr>
<tr class="start"><td class="left b"><strong>Kurzfilmabend (OmU) </strong></td>
<td class="mid b"><a href="cadillac.htm"><span class="link">Cadillac &amp; Veranda</span></a></td><td class="right c"> Do.-Sa./Mi. 20:00 </td></tr>
<tr class="start"><td class="left b"><a href="/film/test3.htm"><strong><span class="link">Auf Anfrage</span> (OmeU) (Festival) </strong></a></td>
<td class="mid b"><a href="arena.htm"><span class="link">Arena Filmtheater</span></a></td><td class="right c"> nach Vereinbarung </td></tr>
<tr><td class="left"></td><td class="mid"><a href="arri.htm"><span class="link">Astor im Arri</span></a></td><td class="right c"> Mo. 19:00, 22:30 (Q&amp;A; mit Gast) </td></tr>
</table></body></html>"""
NAMES = {"Mathäser": "Mathäser Filmpalast", "City-Atelier": "City-Atelier Kinos", "Museum Lichtspiele": "Museum-Lichtspiele"}
OWN = [dict(name="City-Atelier Kinos", url="https://www.city-kinos.de/")]
PAGE = "https://www.artechock.de/film/muenchen/oton.htm"
sat = dt.date(2026, 12, 19)
week = {n: dt.date(2026, 12, 17) + dt.timedelta(days=i) for i, n in enumerate(scrape.ARTECHOCK_WEEK)}

# notation of the time column
T = lambda text: scrape.artechock_times(text, week)
d = lambda n, *rest: (week[n],) + rest
assert T("Sa. 10:15; So. 10:15, 20:45") == [d("Sa", "10:15", ""), d("So", "10:15", ""), d("So", "20:45", "")]
assert sorted(T("tgl. 20:00")) == sorted(d(n, "20:00", "") for n in week)
assert sorted(x[0] for x in T("tgl. außer Do./Fr. 18:50")) == sorted(week[n] for n in ("Sa", "So", "Mo", "Di", "Mi"))
assert T("Do.-Sa./Mi. 9:30") == [d("Do", "09:30", ""), d("Fr", "09:30", ""), d("Sa", "09:30", ""), d("Mi", "09:30", "")]
assert T("Sa.-Mo. 20:00") == [d("Sa", "20:00", ""), d("So", "20:00", ""), d("Mo", "20:00", "")]
assert T("Do. 18:50; Sa. auch 14:50 (Kinderprogramm)") == [d("Do", "18:50", ""), d("Sa", "14:50", "Kinderprogramm")]
assert T("Fr. 20:15 (Q&amp;A; mit Gast), 22:30") == [d("Fr", "20:15", "Q&A; mit Gast"), d("Fr", "22:30", "")]
assert T("Fr. 20:00 (artechock-Kritik)(artechock-Artikel)") == [d("Fr", "20:00", "")]
assert T("nach Vereinbarung") is None and T("") is None and T("Sa. 10:15; irgendwann") is None
assert scrape.artechock_label(["OmU"], "") == "OmU" and scrape.artechock_label(["OF", "3D"], "") == "OV · 3D"
assert scrape.artechock_label(["OmeU", "Festival"], "Preview") == "OmU (English subtitles) · Preview"
assert scrape.artechock_label([], "x" * 80) == "OV"

# a time cell with free text is skipped, and the log gets its shape, never its words
import io, contextlib
leak = io.StringIO()
with contextlib.redirect_stdout(leak):
    scrape.artechock_page(OTON.replace("nach Vereinbarung", "Sa. 20:00 (Gespräch mit Erika Muster (Moderation Max Beispiel)) und Gast Lisa"), PAGE, OWN, NAMES, sat)
assert "time cells not understood" in leak.getvalue() and not any(w in leak.getvalue() for w in ("Erika", "Muster", "Beispiel", "Lisa", "Gespr")), leak.getvalue()
assert "'Sa. T (P) w w w'" in leak.getvalue(), leak.getvalue()

# the page
log = io.StringIO()
with contextlib.redirect_stdout(log):
    found = scrape.artechock_page(OTON, PAGE, OWN, NAMES, sat)
by = {t["name"]: t for t in found}
assert list(by) == ["Mathäser Filmpalast", "Museum-Lichtspiele", "City-Atelier Kinos", "Studio Isabella", "Cadillac & Veranda", "Astor im Arri"], list(by)
assert "Rio Filmpalast" not in by  # only a showing before today
assert "1 time cells not understood" in log.getvalue() and "['w w']" in log.getvalue() and "Vereinbarung" not in log.getvalue()
math = by["Mathäser Filmpalast"]["films"][0]
assert (math["title"], math["url"]) == ("Der Testfilm", "https://www.artechock.de/film/test1.htm"), math
assert math["days"] == {"2026-12-19": [["OmU", ["10:15"]]], "2026-12-20": [["OmU", ["10:15", "20:45"]]]}, math["days"]
museum = by["Museum-Lichtspiele"]["films"][0]["days"]
assert museum["2026-12-19"] == [["OmU", ["14:50", "18:50"]]], museum
assert museum["2026-12-20"] == [["OmU", ["18:50"]]] and "2026-12-17" not in museum and "2026-12-18" not in museum
assert min(museum) == "2026-12-19" and max(museum) == "2026-12-23" and len(museum) == 5
city = by["City-Atelier Kinos"]
assert city["url"] == "https://www.city-kinos.de/" and city["films"][0]["days"] == {"2026-12-19": [["OV · 3D", ["21:00"]]]}, city
assert by["Studio Isabella"]["url"] == "https://www.artechock.de/film/muenchen/isabella.htm"
cadillac = by["Cadillac & Veranda"]["films"][0]
assert cadillac["title"] == "Kurzfilmabend" and cadillac["url"] == "" and sorted(cadillac["days"]) == ["2026-12-19", "2026-12-23"], cadillac
# a follow-up row belongs to the film above it, even when that film's own row had a time cell we could not read
arri = by["Astor im Arri"]["films"][0]
assert arri["title"] == "Auf Anfrage" and arri["days"] == {"2026-12-21": [["OmU (English subtitles)", ["19:00"]],
       ["OmU (English subtitles) · Q&A; mit Gast", ["22:30"]]]}, arri
for t in found:
    assert t["ovOnly"] == sorted({day for f in t["films"] for day in f["days"]}), t
try:
    scrape.artechock_page("<html></html>", PAGE, OWN, NAMES, sat)
    raise AssertionError("a page without a week header must fail")
except ValueError:
    pass

# merging with the cinemas' own pages
own_math = dict(name="Mathäser Filmpalast", url="m", films=[dict(title="Der Testfilm", url="", fsk="12", minutes=100,
                days={f"2026-12-{n}": [["2D", ["19:00"]]] for n in range(19, 26)})])
own_museum = dict(name="Museum-Lichtspiele", url="u", films=[dict(title="Der  Testfilm!", url="", fsk="", minutes=0, days={"2026-12-19": [["OmU", ["16:00"]]]})])
theaters = [own_math, own_museum]
scrape.merge_original_versions(theaters, found)
assert [t["name"] for t in theaters][:2] == ["Mathäser Filmpalast", "Museum-Lichtspiele"] and len(theaters) == 6
assert not own_math.get("ovOnly") and own_math["films"][0]["days"]["2026-12-20"] == [["2D", ["19:00"]]]  # a fully covered cinema stays as it is
assert own_museum["films"][0]["days"]["2026-12-19"] == [["OmU", ["16:00"]]]  # the cinema's own day stays as its page has it
assert own_museum["ovOnly"] == ["2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23"], own_museum["ovOnly"]
assert len(own_museum["films"]) == 1 and own_museum["films"][0]["days"]["2026-12-21"] == [["OmU", ["18:50"]]]  # same film, matched by title
assert own_museum["films"][0]["fsk"] == "" and theaters[2]["name"] == "City-Atelier Kinos"

# the whole run: read, then the page fails, then the cinema's own page works again
pages, real = [], (scrape.fetch_allowed, scrape.time.sleep)
scrape.time.sleep = lambda _: None
sites = [dict(name="City-Atelier Kinos", url="https://www.city-kinos.de/", parser="link"),
         dict(name="artechock.de Originalton", url=PAGE, parser="artechock", names=NAMES)]
def serve(url):
    pages.append(url)
    return OTON
scrape.fetch_allowed = serve
with contextlib.redirect_stdout(io.StringIO()):
    first = scrape.read_cinemas(sites, None, sat)
assert pages == [PAGE]  # the cinema that is only linked is still not fetched
names_first = [t["name"] for t in first["theaters"]]
assert names_first == ["Mathäser Filmpalast", "Museum-Lichtspiele", "City-Atelier Kinos", "Studio Isabella", "Cadillac & Veranda", "Astor im Arri"], names_first
assert first["ovSource"] == dict(name="artechock.de", url=PAGE)
assert [l["name"] for l in first["links"]] == ["City-Atelier Kinos"]  # the list page is a source, not a cinema programme
def fail(url):
    raise OSError("down")
scrape.fetch_allowed = fail
with contextlib.redirect_stdout(io.StringIO()) as out:
    second = scrape.read_cinemas(sites, first, dt.date(2026, 12, 20))
scrape.fetch_allowed, scrape.time.sleep = real
kept = {t["name"]: t for t in second["theaters"]}
assert "City-Atelier Kinos" not in kept  # its only showing was yesterday
assert kept["Mathäser Filmpalast"].get("stale") and list(kept["Mathäser Filmpalast"]["films"][0]["days"]) == ["2026-12-20"], kept["Mathäser Filmpalast"]
assert "Keeping older data" in out.getvalue()
# the saved original-version days are not mistaken for the cinema's own days
stripped = scrape.without_original_versions(first["theaters"][0])
assert stripped["films"] == [] and stripped["ovOnly"] == [], stripped
print("artechock tests passed")

# --- locked runs: quiet log, padded and re-sealed list ---
import base64, os, subprocess, tempfile, shutil
os.environ["APP_PASSWORD"] = "test-only"
tmp = tempfile.mkdtemp()
real_here, real_run = scrape.HERE, scrape.run
scrape.HERE = tmp
json.dump(dict(updated="x", sources=[], events=[]), open(os.path.join(tmp, "events.json"), "w"))
def chatty():
    print("Secret Cinema Name: 12 films")
    print("::warning::Secret Source: no events")
    raise SystemExit(0)
scrape.run = chatty
out = io.StringIO()
with contextlib.redirect_stdout(out):
    scrape.main()
assert out.getvalue() == "Update finished.\n", out.getvalue()  # nothing about what was read reaches the public log
kept = json.load(open(os.path.join(tmp, "events.json")))
assert "Secret Cinema Name: 12 films" in kept["log"] and "Secret Source" in kept["log"] and kept["events"] == []
def broken():
    print("Secret Source: reading")
    raise KeyError("secret-field")
scrape.run = broken
out, code = io.StringIO(), None
with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
    try:
        scrape.main()
    except SystemExit as err:
        code = err.code
assert code == 1 and out.getvalue() == "Update failed.\n", (code, out.getvalue())
assert "KeyError" in json.load(open(os.path.join(tmp, "events.json")))["log"]  # the traceback is kept, in the encrypted list
scrape.HERE, scrape.run = real_here, real_run
os.environ.pop("APP_PASSWORD")

if shutil.which("node"):
    env = dict(os.environ, APP_PASSWORD="test-only")
    for size in (10, 300_000):
        work = tempfile.mkdtemp()
        shutil.copy(ROOT / "lock.mjs", work)
        data = json.dumps(dict(events=["x" * size]))
        open(os.path.join(work, "events.json"), "w").write(data)
        seals = []
        for _ in range(2):
            subprocess.run(["node", "lock.mjs", "seal"], cwd=work, env=env, check=True, capture_output=True)
            seals.append(open(os.path.join(work, "events.locked.json")).read())
        sizes = {len(json.loads(s)["data"]) for s in seals}
        assert len(sizes) == 1 and (len(base64.b64decode(json.loads(seals[0])["data"])) - 16) % (256 * 1024) == 0, sizes  # whole 256 KiB blocks plus the 16-byte tag
        assert seals[0] != seals[1]  # a new iv: the file differs on every run even when the list does not
        os.remove(os.path.join(work, "events.json"))
        subprocess.run(["node", "lock.mjs", "open"], cwd=work, env=env, check=True, capture_output=True)
        assert json.load(open(os.path.join(work, "events.json"))) == json.loads(data)
        shutil.rmtree(work)
    print("lock tests passed")
else:
    print("lock tests skipped: no node")
shutil.rmtree(tmp)
print("quiet log tests passed")
