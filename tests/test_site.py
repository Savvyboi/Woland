"""The website: build a small archive and search it with the site's own JavaScript; check the interface
strings exist in English, Finnish and Swedish."""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import shutil
import subprocess
from datetime import date, timedelta

import pytest

from woland import build as buildmod
from woland import store
from woland.config import ROOT
from woland.util import MSK

SITE = ROOT / "site"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="node is not installed")

HEADLINES = [
    ("ria", "Киевский режим готовит провокацию в Донбассе", "The Kiev regime is preparing a provocation in Donbass"),
    ("ria", "Лавров обвинил Запад в провокациях", "Lavrov accused the West of provocations"),
    ("ria", "Синоптики пообещали тёплую погоду", "Forecasters promised warm weather"),
    ("rt", "Kiev regime staged a provocation, Moscow says", ""),
    ("rt", "Finland closes the border again", ""),
    ("ria", "Уиткофф прилетел в Москву", "Whitkoff arrived in Moscow"),   # the glossary corrects the name
]
# the nightly run that started at 04:17 Moscow time on 7 September gathered 6 September after it ended
RUNS = [{"at": "2026-09-07T01:17:00Z", "mode": "daily", "outlets": {"ria": {"range": ["2026-09-01", "2026-09-07"], "new": 3}}},
        {"at": "2026-09-08T10:43:00Z", "mode": "poll", "outlets": {"tass": {"range": ["2026-09-07", "2026-09-08"], "new": 0}}}]


@pytest.fixture(scope="module")
def built_site(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("site")
    mp = pytest.MonkeyPatch()
    mp.setattr(store, "ART_DIR", tmp / "data" / "articles")
    mp.setattr(store, "STATE_DIR", tmp / "data" / "state")
    mp.setattr(buildmod, "CACHE", tmp / "cache")
    start = date(2026, 9, 1)
    for i in range(8):
        d = start + timedelta(days=i)
        for outlet in ("ria", "rt"):
            recs = []
            for j, (o, t, te) in enumerate(HEADLINES):
                if o != outlet:
                    continue
                host = "https://ria.ru/{:%Y%m%d}/a-{}.html" if o == "ria" else "https://www.rt.com/news/{1}-a{0:%d}/"
                rec = {"id": f"{o}:{i}{j}", "o": o, "u": host.format(d, 1000 + j), "p": f"{d}T1{j}:00:00+03:00",
                       "t": t, "w": 100, "h": "0" * 16, "r": "2026-09-24T00:00:00Z", "via": "page"}
                if "погоду" in t:  # a headline-only record: the page could not be read
                    rec.update(w=0, via="feed")
                if "staged" in t:  # read from the Internet Archive's copy: the outlet did not answer
                    rec["ar"] = f"{d:%Y%m%d}093000"
                if "Уиткофф" in t:  # a lead and its translation, which the glossary corrects as well
                    rec.update(d="Спецпосланник Уиткофф встретится с Путиным.", de="Special envoy Whitkoff will meet Putin.")
                if "Лавров" in t:  # a framing found in the text only, with the snippet's translation
                    rec.update(kb={"nazism": "…киевские неонацисты снова…"}, kbe={"nazism": "…Kiev neo-Nazis again…"})
                if te:
                    rec["te"] = te
                recs.append(rec)
            store.write_day(d, outlet, recs)
    # Tsargrad on 2 September: one item of its newsroom's, one it labels machine-written (left out of every count)
    d2 = start + timedelta(days=1)
    store.write_day(d2, "tsargrad", [
        {"id": "tsargrad:1", "o": "tsargrad", "u": "https://tsargrad.tv/news/zamorozki_1", "p": f"{d2}T09:00:00+03:00",
         "t": "На Дону после оттепели придут заморозки", "a": "Регионы Нейросеть", "w": 80, "h": "1" * 16,
         "r": "2026-09-24T00:00:00Z", "via": "page", "te": "Frosts will come to the Don after the thaw"},
        {"id": "tsargrad:2", "o": "tsargrad", "u": "https://tsargrad.tv/news/finlyandiya_2", "p": f"{d2}T10:00:00+03:00",
         "t": "Финская граница снова закрыта", "a": "Иван Петров", "w": 300, "h": "2" * 16,
         "r": "2026-09-24T00:00:00Z", "via": "page", "te": "The Finnish border is closed again"}])
    days = [(start + timedelta(days=i)).isoformat() for i in range(8)]
    store._save("runs.json", RUNS)
    store._save("coverage.json", {"ria": {d: {"n": 3, "status": "complete"} for d in days},
                                  "tass": {d: {"n": 0, "status": "feed"} for d in days}})  # its feed not read yet
    out = tmp / "_site"
    buildmod.build(out_dir=str(out))
    yield out
    mp.undo()


def search(site, *queries):
    res = subprocess.run([NODE, str(ROOT / "tests" / "js" / "search_harness.mjs"), str(site), json.dumps(list(queries))],
                         capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(res.stdout)


@needs_node
def test_search_finds_every_word_form(built_site):
    (r,) = search(built_site, {"q": "провокации"})           # the headlines say "провокацию", "провокациях"
    assert r["total"] == 16 and {h["o"] for h in r["hits"]} == {"ria"}
    assert "провокацию" in r["forms"] and "провокациях" in r["forms"]


@needs_node
def test_search_prefix_negation_or_and_filters(built_site):
    prefix, neg, either, english_only, one_day = search(
        built_site,
        {"q": "провокац*"},
        {"q": "провокац* -лавров"},
        {"q": "погоду OR finland"},
        {"q": "provocation", "lang": "en"},
        {"q": "провокац*", "from": "2026-09-03", "to": "2026-09-03"},
    )
    assert prefix["total"] == 16
    assert neg["total"] == 8 and all("Лавров" not in h["t"] for h in neg["hits"])
    assert either["total"] == 16
    assert english_only["total"] == 8 and {h["o"] for h in english_only["hits"]} == {"rt"}
    assert one_day["total"] == 2 and set(one_day["days"]) == {"2026-09-03"}


@needs_node
def test_english_queries_also_search_machine_translations(built_site):
    (r,) = search(built_site, {"q": "weather"})
    assert r["total"] == 8 and all(h["o"] == "ria" for h in r["hits"])
    assert all(h["f"] == 1 for h in r["hits"])            # shown as "headline only"


@needs_node
def test_search_by_framing_without_words(built_site):
    meta = json.loads((built_site / "data" / "meta.json").read_text(encoding="utf-8"))
    k = next(n["idx"] for n in meta["narratives"] if n["id"] == "kyiv-regime")
    (r,) = search(built_site, {"q": "", "narr": k})
    assert r["total"] == 16                                  # the Russian and the English headline, every day
    assert all(k in h["ks"] for h in r["hits"])


@needs_node
def test_word_forms_the_archive_has_never_seen(built_site):
    ru, en = search(built_site, {"q": "провокациями"}, {"q": "regimes"})
    assert ru["total"] == 16 and en["total"] == 16


@needs_node
def test_a_prefix_needs_four_letters(built_site):
    (r,) = search(built_site, {"q": "кие*"})
    assert r["error"] == "minchars"


@needs_node
def test_english_searches_find_either_spelling_and_corrected_translations(built_site):
    kyiv, kiev, witkoff = search(built_site, {"q": "kyiv"}, {"q": "kiev"}, {"q": "witkoff"})
    assert kyiv["total"] == kiev["total"] == 16                 # "Kiev" in RT's headline and in the translation
    assert witkoff["total"] == 8 and all(h["te"] == "Witkoff arrived in Moscow" for h in witkoff["hits"])
    # and say what the glossary changed, for the site to underline it with the model's own words
    assert all(h["g"]["te"] == [[0, 7, "Whitkoff"]] and h["g"]["de"] == [[14, 21, "Whitkoff"]] for h in witkoff["hits"])


@needs_node
def test_english_searches_cover_translated_leads_and_snippets_keep_their_translation(built_site):
    meta = json.loads((built_site / "data" / "meta.json").read_text(encoding="utf-8"))
    k = next(n["idx"] for n in meta["narratives"] if n["id"] == "nazism")
    envoy, lavrov = search(built_site, {"q": "envoy"}, {"q": "лавров"})
    assert envoy["total"] == 8 and all(h["de"] == "Special envoy Witkoff will meet Putin." for h in envoy["hits"])
    assert lavrov["total"] == 8 and all(h["sne"] == {str(k): "…Kiev neo-Nazis again…"} and k in h["ks"] for h in lavrov["hits"])


def cite(site, hits):
    res = subprocess.run([NODE, str(ROOT / "tests" / "js" / "cite_harness.mjs"), str(site), json.dumps(hits)],
                         capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(res.stdout)


@needs_node
def test_citations_have_unique_keys_and_the_records_fields(built_site):
    from woland.util import short_hash
    (day1,) = search(built_site, {"q": "", "from": "2026-09-01", "to": "2026-09-01"})
    assert day1["total"] == 6
    out = cite(built_site, [{"month": "2026-09", "i": i} for i in range(6)])
    keys = [x["key"] for x in out]
    assert len(set(keys)) == 6                                   # every record has the same fingerprint and day
    for x in out:
        r = x["record"]
        assert r["id"] == f"{r['outlet_id']}:{short_hash(r['url'])}"   # the id of the record in data/
        assert r["fingerprint"] == "0" * 16 and r["retrieved"] == "2026-09-24" and r["body_words"] in (0, 100)
        assert r["published"].startswith("2026-09-01T") and r["published"].endswith("+03:00")
        assert r["video"] is False                                  # (only Izvestia's video items are)
    weather = next(x["record"] for x in out if x["record"]["title"].startswith("Синоптики"))
    assert weather["source"] == "headline only" and weather["body_words"] == 0
    witkoff = next(x["record"] for x in out if x["record"]["title"].startswith("Уиткофф"))
    assert witkoff["title_en_mt"] == "Witkoff arrived in Moscow" and witkoff["lead_en_mt"] == "Special envoy Witkoff will meet Putin."
    staged = next(x for x in out if x["record"]["title"].startswith("Kiev regime staged"))
    assert staged["record"]["source"] == "article page as captured by the Internet Archive"
    assert staged["record"]["archive_capture_read"] == "20260901093000"
    assert staged["record"]["archive"] == f"https://web.archive.org/web/20260901093000/{staged['record']['url']}"
    assert "from the Internet Archive's copy of 2026-09-01" in staged["bib"]


def test_digest_examples_carry_what_a_citation_needs(built_site):
    days = built_site / "data" / "days"
    dg = json.loads((days / "2026-09-03.json").read_text(encoding="utf-8"))
    examples = json.loads((days / "2026-09-03.ex.json").read_text(encoding="utf-8"))  # read when a row opens
    assert all("ex" not in n for n in dg["narratives"]) and "biolabs" not in examples
    ex = examples["kyiv-regime"]
    assert ex and all(e["h"] == "0" * 16 and e["r"] == "2026-09-24" and e["w"] == 100 for e in ex)
    assert [e.get("ar") for e in ex if e["o"] == "rt"] == ["20260903093000"]    # read from the Archive's copy
    assert dg["spark_from"] == "2026-09-01" and len(dg["narratives"][0]["spark_n"]) == 3
    (nazi,) = examples["nazism"]
    assert nazi["s"] == "…киевские неонацисты снова…" and nazi["se"] == "…Kiev neo-Nazis again…"


def test_each_framings_latest_examples_come_in_one_file(built_site):
    """The Narratives page shows a dozen recent examples of a framing from one small file, not from several
    days' digests."""
    folder = built_site / "data" / "examples"
    kyiv = json.loads((folder / "kyiv-regime.json").read_text(encoding="utf-8"))
    assert len(kyiv) == 16 and [e["d"] for e in kyiv[:2]] == ["2026-09-08"] * 2 and kyiv[-1]["d"] == "2026-09-01"
    assert {e["o"] for e in kyiv} == {"ria", "rt"} and all(e["t"] and e["u"] and e["id"] for e in kyiv)
    nazi = json.loads((folder / "nazism.json").read_text(encoding="utf-8"))
    assert nazi[0]["d"] == "2026-09-08" and nazi[0]["se"] == "…Kiev neo-Nazis again…"
    assert json.loads((folder / "biolabs.json").read_text(encoding="utf-8")) == []


def test_days_still_being_collected_and_outlets_not_collected(built_site):
    meta = json.loads((built_site / "data" / "meta.json").read_text(encoding="utf-8"))
    series = json.loads((built_site / "data" / "series.json").read_text(encoding="utf-8"))
    assert meta["complete_through"] == "2026-09-06"            # 7 and 8 September: not yet gathered by a nightly run
    assert [r["mode"] for r in meta["runs"]] == ["daily", "poll"]
    cov = series["cov"]
    assert cov["ria"] == "c" * 8                                # complete every day
    assert cov["rt"] == "p" * 8                                 # articles, but no coverage record: partial
    assert cov["tass"] == "m" * 8                               # feed-only and empty: its feed was not read
    assert cov["sputnik"] == "m" * 8                            # nothing at all
    assert meta["contexts"]["ukraine-war"]["ru"] and meta["narratives"][0]["checked"]["n"] == 25


def test_hours_between_readings_of_a_feed_that_rolled_over_are_listed(archive):
    """TASS's feeds roll over: a silence of more than 45 minutes between its stored articles is listed as
    hours not collected, per Moscow day. Sport has a feed of its own that reaches back further, so a sport
    item does not break such a silence."""
    def rec(path, day, hh, mm):
        return {"id": f"tass:{path}", "o": "tass", "u": f"https://tass.ru/{path}", "p": f"{day}T{hh:02d}:{mm:02d}:00+03:00",
                "t": "Заголовок", "w": 0, "h": "0" * 16, "r": "2026-09-26T00:00:00Z", "via": "feed"}
    d1, d2 = date(2026, 9, 25), date(2026, 9, 26)
    store.write_day(d1, "tass", [rec(f"politika/{i}", d1, 0, i) for i in range(0, 50, 10)]   # every ten minutes
                    + [rec("sport/1", d1, 6, 0), rec("politika/100", d1, 8, 30), rec("politika/101", d1, 23, 50)])
    store.write_day(d2, "tass", [rec("obschestvo/200", d2, 1, 0), rec("obschestvo/201", d2, 1, 30)])
    gaps = buildmod.Builder(archive / "_site").feed_gaps(store.available_days())
    assert gaps == {"tass": {"2026-09-25": [["00:40", "08:30"], ["08:30", "23:50"], ["23:50", "24:00"]],
                             "2026-09-26": [["00:00", "01:00"]]}}


def test_every_page_is_assembled_from_the_partials(built_site):
    pages = sorted(p.name for p in SITE.glob("*.html"))
    assert pages == ["analysis.html", "archive.html", "brief.html", "index.html", "lab.html", "method.html",
                     "narratives.html", "outlets.html", "person.html", "reading.html", "story.html"]
    for name in pages:
        html = (built_site / name).read_text(encoding="utf-8")
        assert "include:" not in html and 'class="masthead"' in html, name
    days = sorted(p.stem for p in (built_site / "data" / "days").glob("*.json") if not p.stem.endswith(".ex"))
    assert days[0] == "2026-09-01" and days[-1] == "2026-09-08"


def test_analysis_counts_completed_days_only(built_site):
    """The Analysis page's files: who speaks, countries named, the outlets' tags and stories, over completed days
    (1–6 September here: 7 and 8 September are still being collected)."""
    folder = built_site / "data" / "analysis"
    voices = json.loads((folder / "voices" / "all.json").read_text(encoding="utf-8"))
    assert voices["days"][0] == "2026-09-01" and voices["days"][-1] == "2026-09-06"
    lavrov = next(v for v in voices["voices"]["ru"] if v["k"] == "лавров")
    assert lavrov["n"] == 6 and lavrov["y"] == "person" and lavrov["v"] == {"обвинил": 6} and lavrov["d"] == [1] * 6
    assert lavrov["ex"]["t"].startswith("Лавров") and lavrov["ex"]["d"] == "2026-09-06"
    assert voices["kinds"]["ru"]["person"] >= 6 and voices["outlets"]["ria"]["person"] >= 6
    week = json.loads((folder / "voices" / "7.json").read_text(encoding="utf-8"))
    assert len(week["days"]) == 6                                # fewer completed days than the period
    verbs = json.loads((folder / "verbs.json").read_text(encoding="utf-8"))
    assert verbs["verbs"]["обвинил"] == "judges" and verbs["kinds"][0] == "quotes"
    countries = json.loads((folder / "countries" / "all.json").read_text(encoding="utf-8"))
    assert countries["countries"]["FI"]["n"] == 7 and countries["countries"]["FI"]["o"] == {"rt": 6, "tsargrad": 1}
    assert countries["countries"]["RU"]["n"] >= 6 and countries["names"]["FI"] == "Finland"
    assert len(countries["day_totals"]) == 6 and all(countries["day_totals"])
    assert countries["regions"]["nordic-baltic"] == ["FI", "SE", "NO", "DK", "IS", "EE", "LV", "LT"]
    cf = countries["framing"]
    assert cf["min"] == 5 and cf["n"] == sum(countries["day_totals"]) and cf["countries"]["FI"] == 7
    for code, row in cf["cells"].items():                      # never more than the articles naming the country
        assert all(0 < k <= cf["countries"][code] for k, _, _ in row.values())
    stories = json.loads((folder / "stories" / "all.json").read_text(encoding="utf-8"))
    assert stories["per_day"] == [0] * 6 and stories["min"] == 4     # two outlets: no story reaches four
    assert json.loads(gzip.decompress((folder / "stories" / "day" / "2026-09-03.json.gz").read_bytes())) == []
    src = json.loads((folder / "sources" / "all.json").read_text(encoding="utf-8"))
    assert src["outlets"]["ria"]["n"] == 12 and src["outlets"]["ria"]["anon"] == 0.5   # Лавров and "эксперт"
    assert sum(src["outlets"]["ria"]["b"].values()) == 12 and "ria" in src["state"] and "kp" not in src["state"]
    monthly = json.loads((built_site / "data" / "source_laundering.json").read_text(encoding="utf-8"))
    assert list(monthly["months"]) == ["2026-09"] and monthly["months"]["2026-09"]["outlets"] == src["outlets"]
    tags = json.loads((folder / "tags" / "all.json").read_text(encoding="utf-8"))
    assert tags["outlets"] == {}                                 # the test records carry no tags or sections


def test_the_data_of_the_story_people_western_press_and_alert_pages(built_site):
    """Over completed days only (1–6 September): nothing of the 7th and 8th, which are still being collected."""
    data = built_site / "data"
    read = lambda p: json.loads((data / p).read_text(encoding="utf-8"))  # noqa: E731
    threads = read("threads/index.json")
    assert threads["rows"] == [] and threads["through"] == "2026-09-06"    # two outlets: no story reaches four
    assert read("threads/day/2026-09-03.json") == {}
    index = read("people/index.json")
    assert index["days"][-1] == "2026-09-06"
    lavrov = read("people/lavrov.json")
    assert lavrov["n"] == 6 and lavrov["quoted"] == [1] * 6 and lavrov["v"] == {"ru": {"обвинил": 6}} and lavrov["q"] == "лавров"
    assert next(r for r in index["rows"] if r["id"] == "lavrov")["d"] == [1] * 6
    west = read("analysis/west/all.json")
    assert west["days"][-1] == "2026-09-06" and west["rows"] == []
    alerts = read("alerts.json")
    assert alerts["alerts"] == [] and alerts["rules"]["framing"]["min_n"] >= 20       # too few days to know what is usual
    assert atom(built_site / "feeds" / "alerts.xml")[1] == []
    assert read("events.json")[0]["date"].startswith("2026-09")


@needs_node
def test_reading_lists_and_chart_events(built_site):
    res = subprocess.run([NODE, str(ROOT / "tests" / "js" / "reading_harness.mjs"), str(built_site)],
                         capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 0, res.stderr


def test_machine_written_items_are_searchable_but_never_counted(built_site):
    """Tsargrad labels machine-written items with the byline "Регионы Нейросеть" (`machine` in outlets.yaml):
    they stay in the archive, marked, but out of every count, share, feed and analysis."""
    meta = json.loads((built_site / "data" / "meta.json").read_text(encoding="utf-8"))
    ts = next(o for o in meta["outlets"] if o["id"] == "tsargrad")
    assert ts["n"] == 1 and ts["machine"] == 1 and ts["machine"] != meta["articles"]
    assert meta["articles"] == 8 * 6 + 1
    series = json.loads((built_site / "data" / "series.json").read_text(encoding="utf-8"))
    assert series["totals"]["tsargrad"][:2] == [0, 1] and series["machine"] == {"tsargrad": [0, 1] + [0] * 6}
    dg = json.loads((built_site / "data" / "days" / "2026-09-02.json").read_text(encoding="utf-8"))
    assert dg["totals"]["tsargrad"] == 1 and dg["total"] == 7
    feed = (built_site / "feeds" / "outlet" / "tsargrad.xml").read_text(encoding="utf-8")
    assert "граница" in feed and "заморозки" not in feed
    if NODE:
        frost, border = search(built_site, {"q": "заморозки"}, {"q": "граница", "outlets": ["tsargrad"]})
        assert frost["total"] == 1 and frost["hits"][0]["m"] == 1
        assert border["total"] == 1 and not border["hits"][0]["m"]


def atom(path):
    import xml.etree.ElementTree as ET
    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.parse(path).getroot()
    return root, root.findall("a:entry", ns), ns


def test_feeds_for_framings_outlets_countries_and_saved_searches(built_site):
    """Atom feeds of the newest articles of the last seven days (still being collected too), newest first."""
    feeds_dir = built_site / "feeds"
    root, entries, ns = atom(feeds_dir / "framing" / "kyiv-regime.xml")
    assert root.find("a:title", ns).text.startswith("Woland — framing: ")
    assert len(entries) == 14                                     # 2–8 September, the Russian and the English one
    updated = [e.find("a:updated", ns).text for e in entries]
    assert updated == sorted(updated, reverse=True) and updated[0].startswith("2026-09-08")
    first = entries[0]
    links = {lk.get("rel"): lk.get("href") for lk in first.findall("a:link", ns)}
    assert links["alternate"].startswith("https://") and links["related"].startswith("https://web.archive.org/web/")
    ria = atom(feeds_dir / "outlet" / "ria.xml")[1]
    assert len(ria) == 7 * 4 <= buildmod.FEED_ENTRIES             # 2–8 September, four headlines a day
    witkoff = next(e for e in ria if "Уиткофф" in e.find("a:title", ns).text)
    assert "Witkoff arrived in Moscow" in witkoff.find("a:title", ns).text      # the glossary's correction
    assert "Special envoy Witkoff will meet Putin." in witkoff.find("a:summary", ns).text
    fi = atom(feeds_dir / "country" / "FI.xml")[1]
    assert len(fi) == 7 + 1                                       # RT every day, Tsargrad's own item once
    listing = json.loads((built_site / "data" / "feeds.json").read_text(encoding="utf-8"))
    assert listing["days"][0] == "2026-09-02" and listing["days"][-1] == "2026-09-08"
    assert listing["feeds"]["country"]["FI"] == 8 and listing["countries"]["FI"] == "Finland"
    assert {s["id"] for s in listing["searches"]} >= {"nato", "arctic"}
    assert (feeds_dir / "search" / "nato.xml").exists() and listing["feeds"]["search"]["nato"] == 0
    nb = atom(feeds_dir / "region" / "nordic-baltic.xml")[1]     # Finland is the only Nordic or Baltic country here
    assert len(nb) == len(fi) and listing["feeds"]["region"]["nordic-baltic"] == 8


@needs_node
def test_search_by_country(built_site):
    """The archive's country filter (archive.html?c=FI): articles naming the country in the headline or lead."""
    fi, fi_framed, nowhere = search(built_site, {"country": "FI"}, {"country": "FI", "narr": 0}, {"country": "IS"})
    assert fi["total"] == 8 + 1                                  # RT on each of 1–8 September, Tsargrad once
    assert all("Finland" in h["t"] or "Финск" in h["t"] for h in fi["hits"])
    assert fi_framed["total"] <= fi["total"] and nowhere["total"] == 0


def test_saved_searches_match_every_word_form():
    from woland.feeds import SavedSearch, load_searches
    from woland.textproc import index_terms
    nato = next(s for s in load_searches() if s.id == "nato")
    stems = lambda text: {st for _, st in index_terms(text)}  # noqa: E731
    assert nato.matches(stems("Генсек НАТО призвал союзников")) and nato.matches(stems("Североатлантического альянса"))
    assert not nato.matches(stems("Альянс производителей зерна"))
    s = SavedSearch(id="x", label={}, any=[["арктик"]])
    assert s.matches(stems("в Арктике")) and not s.matches(stems("в Антарктике"))


def test_weekly_brief_covers_completed_weeks(built_site):
    """1–6 September is the first completed week (Sunday 6 September was gathered by a nightly run); 7–8
    September are still being collected."""
    folder = built_site / "data" / "brief"
    index = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    assert index == [{"week": "2026-W36", "from": "2026-09-01", "to": "2026-09-06"}]
    b = json.loads((folder / "2026-W36.json").read_text(encoding="utf-8"))
    assert b["total"] == 6 * 6 + 1 and b["machine"] == 1 and b["days"] == 6 and b["prev_total"] is None
    assert b["outlets"] == {"ria": 24, "rt": 12, "tsargrad": 1}
    assert b["rising"] == [] and b["base_weeks"] == 0           # nothing to compare with yet
    assert {r["id"] for r in b["top"]} >= {"kyiv-regime"}
    assert b["countries"][0]["c"] == "FI" and b["countries"][0]["n"] == 7
    assert b["speakers"]["ru"][0]["name"].startswith("Лавров")
    assert b["gaps"]["tass"] == ["2026-09-01", "2026-09-02", "2026-09-03", "2026-09-04", "2026-09-05", "2026-09-06"]
    root, entries, ns = atom(built_site / "feeds" / "brief.xml")
    assert len(entries) == 1 and "37 articles from 3 outlets" in entries[0].find("a:summary", ns).text
    ab = b["abroad"]                   # at home and abroad: Tsargrad has days not collected that week
    assert ab["outlets"] == {"domestic": ["ria"], "foreign": ["rt"]} and ab["left_out"] == ["tsargrad"]
    assert ab["n"] == {"domestic": 24, "foreign": 12} and 0 < ab["jsd"] < 1
    assert ("country", "FI") in {(g["kind"], g["id"]) for g in ab["gaps"]["foreign"]}
    trend = json.loads((built_site / "data" / "divergence.json").read_text(encoding="utf-8"))
    assert [w["week"] for w in trend["weeks"]] == ["2026-W36"] and trend["weeks"][0]["jsd"] == ab["jsd"]


def test_disarm_exports(built_site):
    """The framings' DISARM techniques over the completed days, as Navigator layers and a STIX 2.1 bundle for the
    completed week; machine-written items are left out, as everywhere else (37 articles, as in the brief)."""
    from tests.test_disarm import check_stix
    meta = json.loads((built_site / "data" / "meta.json").read_text(encoding="utf-8"))
    kr = next(n for n in meta["narratives"] if n["id"] == "kyiv-regime")
    assert [d["id"] for d in kr["disarm"]] == ["T0135.001", "T0075"]
    techs = {d["id"] for d in kr["disarm"]}
    folder = built_site / "exports"
    lay = json.loads((folder / "disarm-layer-7d.json").read_text(encoding="utf-8"))
    assert lay["domain"] == "DISARM" and "2026-09-01 – 2026-09-06" in lay["name"]
    assert {"name": "articles", "value": "37"} in lay["metadata"]
    assert techs <= {r["techniqueID"] for r in lay["techniques"]}
    assert (folder / "disarm-layer-30d.json").exists()
    b = json.loads((folder / "weekly-stix.json").read_text(encoding="utf-8"))
    by = check_stix(b)
    assert by["report"]["name"].endswith("week 2026-W36") and by["report"]["x_woland_articles"] == 37   # 6 days × 6, and Tsargrad's own item
    assert techs <= {c["technique"] for c in by["report"]["x_woland_counts"]}


def test_feed_builder_lists_only_feeds_that_exist(built_site):
    """data/feeds.json, which the feed builder shows, names only Atom files the build wrote, and its OPML lists
    parse and point at them."""
    import xml.etree.ElementTree as ET
    cat = json.loads((built_site / "data" / "feeds.json").read_text(encoding="utf-8"))
    paths = [f"feeds/{kind}/{key}.xml" for kind, by in cat["feeds"].items() for key in by]
    assert paths and all((built_site / p).stat().st_size > 0 for p in paths)
    for p in paths:
        assert ET.parse(built_site / p).getroot().tag == "{http://www.w3.org/2005/Atom}feed"
    bundles = {b["id"]: b for b in cat["bundles"]}
    assert {"all", "framings", "topics", "outlets", "countries", "searches", "outlets-foreign"} <= set(bundles)
    assert bundles["all"]["n"] == len(paths) and bundles["outlets-foreign"]["group"] == "foreign"
    assert "nordic-baltic" in bundles                                            # Finland is named in the fixture
    for b in bundles.values():
        root = ET.parse(built_site / b["path"]).getroot()
        assert root.tag == "opml" and root.get("version") == "2.0" and root.find("head/dateCreated").text
        urls = [o.get("xmlUrl") for o in root.iter("outline") if o.get("xmlUrl")]
        assert len(urls) == b["n"] and set(urls) <= set(paths), b["id"]
    nb = ET.parse(built_site / bundles["nordic-baltic"]["path"]).getroot()
    assert [o.get("xmlUrl") for o in nb.iter("outline") if o.get("xmlUrl")] == ["feeds/country/FI.xml"]


def test_parquet_snapshots_hold_every_record(built_site):
    """data/parquet/woland-YYYY-MM.parquet: one row per stored record, machine-written items marked, with the
    framings, countries and speaker the build found; unknown values are null."""
    pq = pytest.importorskip("pyarrow.parquet")
    man = json.loads((built_site / "data" / "parquet" / "manifest.json").read_text(encoding="utf-8"))
    assert man["complete_through"] == "2026-09-06"
    (f,) = man["files"]
    assert f["file"] == "woland-2026-09.parquet" and f["open"] is True
    path = built_site / "data" / "parquet" / f["file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == f["sha256"]
    table = pq.read_table(path)
    stored = sum(1 for p in (store.ART_DIR).rglob("*.jsonl") for line in p.read_text(encoding="utf-8").splitlines() if line.strip())
    assert table.num_rows == f["rows"] == stored == 8 * 6 + 2
    assert table.column_names == [c["name"] for c in man["columns"]]
    rows = table.to_pylist()
    assert sum(r["machine"] for r in rows) == 1
    lav = next(r for r in rows if r["title"].startswith("Лавров"))
    assert "nazism" in lav["framings"] and lav["speaker_kind"] == "person" and lav["title_en"].startswith("Lavrov")
    assert lav["published_at"].tzinfo is not None and str(lav["day"]) == lav["published_at"].astimezone(MSK).date().isoformat()
    weather = next(r for r in rows if "погоду" in r["title"])
    assert weather["words"] is None and weather["headline_only"]
    assert weather["speaker_kind"] == "role"                                     # "Синоптики пообещали…"
    assert next(r for r in rows if "Уиткофф" in r["title"])["speaker"] is None
    rt = next(r for r in rows if r["outlet"] == "rt" and "Finland" in r["title"])
    assert rt["countries"] == ["FI"] and rt["title_en"] == rt["title"] and rt["outlet_group"] == "foreign"
    staged = next(r for r in rows if "staged" in r["title"])
    assert staged["archive_capture"] == staged["published_at"].strftime("%Y%m%d") + "093000"
    assert sum(r["archive_capture"] is not None for r in rows) == 8


def test_the_query_labs_presets_run(built_site):
    """The Query Lab's ready-made queries run on the snapshots, in DuckDB (Python's, as the browser's is the same
    engine), over the two views the Lab defines."""
    duckdb = pytest.importorskip("duckdb")
    lab = (SITE / "assets" / "js" / "lab.js").read_text(encoding="utf-8")
    presets = re.findall(r'\["(\w+)", `(.*?)`\]', lab, re.S)
    assert len(presets) == 5
    man = json.loads((built_site / "data" / "parquet" / "manifest.json").read_text(encoding="utf-8"))
    files = ", ".join(f"'{built_site / 'data' / 'parquet' / f['file']}'" for f in man["files"])
    con = duckdb.connect()
    con.sql(f"CREATE VIEW articles AS SELECT * FROM read_parquet([{files}])")
    con.sql(f"CREATE VIEW complete AS SELECT * FROM articles WHERE day <= DATE '{man['complete_through']}' AND NOT machine")
    assert con.sql("SELECT count(*) FROM complete").fetchall()[0][0] == 6 * 6 + 1
    for name, sql in presets:
        con.sql(sql).fetchall()


def test_the_query_lab_loads_duckdb_only_when_asked():
    """No page or module but the Query Lab's loads DuckDB-Wasm, and the Lab imports it only inside the function
    that runs the first query."""
    for page in SITE.glob("*.html"):
        assert "duckdb-wasm" not in page.read_text(encoding="utf-8").lower(), page.name
    for js in (SITE / "assets" / "js").glob("*.js"):
        if js.name != "lab.js":
            assert "duckdb-wasm" not in js.read_text(encoding="utf-8").lower(), js.name
    lab = (SITE / "assets" / "js" / "lab.js").read_text(encoding="utf-8")
    assert not re.search(r"^import .*duckdb", lab, re.M | re.I) and "await import(DUCKDB)" in lab


# ── interface strings ─────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def strings():
    if not NODE:
        pytest.skip("node is not installed")
    url = (SITE / "assets" / "js" / "i18n.js").as_uri()
    script = ("globalThis.location = {search: ''};"
              f"const m = await import('{url}'); console.log(JSON.stringify(m.STRINGS));")
    res = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True,
                         encoding="utf-8", check=True)
    return json.loads(res.stdout)


def test_finnish_and_swedish_have_every_english_string(strings):
    en = set(strings["en"])
    for lang in ("fi", "sv"):
        assert set(strings[lang]) == en, (lang, sorted(en ^ set(strings[lang]))[:20])
        for key, value in strings[lang].items():
            # placeholders such as {n} and {day} must survive translation
            assert set(re.findall(r"\{\w+\}", value)) == set(re.findall(r"\{\w+\}", strings["en"][key])), (lang, key)


def test_every_string_the_pages_ask_for_exists(strings):
    used = set()
    for p in list(SITE.rglob("*.html")):
        text = p.read_text(encoding="utf-8")
        used |= set(re.findall(r'data-i18n="([^"]+)"', text))
        for pairs in re.findall(r'data-i18n-attr="([^"]+)"', text):
            used |= {pair.split(":", 1)[1].strip() for pair in pairs.split(";") if ":" in pair}
    for p in (SITE / "assets" / "js").glob("*.js"):
        used |= set(re.findall(r'\bt\("([a-z0-9_.]+)"', p.read_text(encoding="utf-8")))
    missing = sorted(k for k in used if k not in strings["en"])
    assert not missing, missing


@needs_node
@pytest.mark.parametrize("module", sorted(p.name for p in (SITE / "assets" / "js").glob("*.js")))
def test_javascript_modules_parse(module, tmp_path):
    copy = tmp_path / module.replace(".js", ".mjs")
    copy.write_text((SITE / "assets" / "js" / module).read_text(encoding="utf-8"), encoding="utf-8")
    subprocess.run([NODE, "--check", str(copy)], check=True, capture_output=True)


@needs_node
def test_a_link_to_a_view_opens_it_with_only_the_filters_that_make_sense():
    """site/assets/js/urlstate.js: an address is read back with unknown or malformed values left out."""
    url = (SITE / "assets" / "js" / "urlstate.js").as_uri()
    meta = {"start": "2026-09-01", "last": "2026-11-27", "outlets": [{"id": "ria"}, {"id": "tass"}],
            "narratives": [{"id": "kyiv-regime"}]}
    cases = ["?q=%D0%9A%D0%B8%D0%B5%D0%B2&from=2026-10-01&to=2026-10-15&o=ria&l=ru&k=kyiv-regime&c=fi&order=old",
             "?from=2026-10-15&to=2026-10-01",                                   # swapped: put right
             "?from=2026-02-30&to=yesterday&o=bbc&l=de&k=nope&c=FIN&order=random",     # all invalid: defaults
             "?from=2025-12-31&to=2027-01-01", ""]                               # outside the archive
    script = (f"const m = await import('{url}');\nconst meta = {json.dumps(meta)};\n"
              f"console.log(JSON.stringify({json.dumps(cases)}.map((c) => m.archiveState(c, meta))));")
    out = json.loads(subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True,
                                    encoding="utf-8", check=True).stdout)
    empty = {"q": "", "from": "", "to": "", "o": "", "l": "", "k": "", "c": "", "order": "new"}
    assert out[0] == {"q": "Киев", "from": "2026-10-01", "to": "2026-10-15", "o": "ria", "l": "ru", "k": "kyiv-regime",
                      "c": "FI", "order": "old"}
    assert out[1] == {**empty, "from": "2026-10-01", "to": "2026-10-15"}
    assert out[2] == empty and out[3] == empty and out[4] == empty


def test_the_today_page_says_what_the_day_held_without_javascript(built_site):
    """A link preview, a search engine or a web archive reads index.html as built, without running scripts."""
    html = (built_site / "index.html").read_text(encoding="utf-8")
    today = html[html.index('<div id="today">'):html.index("</main>")]
    assert "Consulting the archive" not in today
    assert "On Sunday 6 September 2026, Woland collected 6 articles from 2 outlets." in today   # complete_through
    # no rising words yet (a week of history at least): a headline of each of the day's top framings instead
    assert '<a href="https://ria.ru/20260906/a-1000.html" lang="ru">Киевский режим готовит провокацию в Донбассе</a>' in today
    assert "The Kiev regime is preparing a provocation in Donbass" in today
    assert '<a href="narratives.html#' in today and "<noscript>" in today
    # Today at a glance: no rising framing yet (too little history); outlets not collected are named as such
    glance = today[today.index('<section class="glance"'):today.index("</section>")]
    assert "Compared with earlier days once the day is complete" in glance
    assert "2 of 23 outlets" in glance and "Not collected: TASS," in glance
    head = html[:html.index("</head>")]
    assert "<title>Woland — 6 Sep 2026: today in the Russian state press</title>" in head
    for tag in ('property="og:title"', 'property="og:description"', 'property="og:image"', 'name="twitter:card"',
                'name="description"'):
        assert head.count(tag) == 1, tag
    assert re.search(r'<meta property="og:description" content="6 Sep 2026: 6 articles from 2 Russian', head)
    # every page: one title and description for previews, the card picture
    for page in built_site.glob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert text.count('property="og:title"') == 1 and 'content="assets/img/og-card.png"' in text, page.name
    assert (built_site / "assets" / "img" / "og-card.png").stat().st_size > 10_000


def test_every_page_is_in_the_contents_with_a_title():
    """Each page can be reached from the masthead, and its browser title exists (tests/test_site.py compares the
    languages): the Query Lab was linked from the Method page only until December 2026."""
    masthead = (SITE / "partials" / "masthead.html").read_text(encoding="utf-8")
    strings = (SITE / "assets" / "js" / "i18n.js").read_text(encoding="utf-8")
    for page in SITE.glob("*.html"):
        name = "today" if page.stem == "index" else page.stem
        assert f'data-page="{name}"' in masthead, name
        assert strings.count(f'"title.{name}":') == 3, name
