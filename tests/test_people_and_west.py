"""Who is named and quoted (woland/people.py), and which Western outlets headlines cite (woland/western.py)."""
import pytest

from woland import analysis, people, western
from woland.config import load_lexicon

P, W = people.people(), western.press()


def quoted(title, lang="ru"):
    v = analysis.voice(title, lang)
    return P.speaker(analysis.voice_key(v[0], v[1]), P.find(title, "", lang)) if v else None


@pytest.mark.parametrize("title, lang, who", [
    ("Путин провёл переговоры со Стуббом", "ru", {"putin", "stubb"}),
    ("Зеленскому ответили в Кремле", "ru", {"zelensky"}),
    ("Rubio meets Lavrov in Miami", "en", {"rubio", "lavrov"}),
    ("Norwegian PM Støre calls Putin", "en", {"store", "putin"}),
    ("New app store opens", "en", set()),
    ("Теннисист Даниил Медведев вышел в финал", "ru", set()),
    ("Погода в Москве", "ru", set()),
])
def test_people_are_found_by_name(title, lang, who):
    assert P.find(title, "", lang) == who


def test_a_person_is_quoted_only_when_the_words_are_theirs():
    assert quoted("Песков: контакты с США продолжаются") == "peskov"
    assert quoted("Стубб призвал Европу говорить с Путиным") == "stubb"
    assert quoted("Рябков: диалог с США продолжается") == "ryabkov"      # not "of hazel grouse"
    # a plural verb after one name is said of them
    assert quoted("Зеленского обвинили в затягивании войны") is None
    assert quoted("Каллас высмеяли за слова о России") is None
    assert quoted("Уиткофф и Кушнер сообщили о ходе переговоров") == "kushner"
    assert analysis.voice("Хуситы заявили об ударе по порту", "ru")[0] == "Хуситы"


def test_every_entry_has_a_label_in_three_languages_and_a_country():
    codes = set(analysis.gazetteer().codes)
    for p in P.people:
        assert set(p["label"]) == {"en", "fi", "sv"} and p["country"] in codes, p["id"]
        assert p.get("ru") and p.get("en"), p["id"]
    for o in W.outlets:
        assert o["country"] in codes and o["names"], o["id"]


def day(iso, **kw):
    return {"_day": iso, "totals": {"ria": 100, "tass": 100}, "nar": {"russophobia": {"ria": 10}}, **kw}


def test_a_profile_adds_up_days_and_compares_with_the_same_outlets():
    e = {"o": {"ria": 10}, "l": {"ru": 10}, "v": {"ru": {"заявил": 2}}, "vo": {"ria": 2}, "k": {"russophobia": 5},
         "ex": [{"o": "ria", "t": "x", "u": "https://ria.ru/1", "p": "10:00"}]}
    prof = people.profile("putin", [day("2026-09-01", people={"putin": e}), day("2026-09-02")], {"russophobia"}, set())
    assert prof["n"] == 10 and prof["days"] == {"ru": [10, 0], "en": [0, 0]} and prof["quoted"] == [2, 0]
    # ria matches the framing in 20 of its 200 articles: 1 of these 10 would be usual, 5 did
    assert prof["framings"] == [["russophobia", 5, 5.0]] and prof["ex"][0]["d"] == "2026-09-01"


@pytest.mark.parametrize("title, lang, ids", [
    ("FT: Европа готовит новые санкции", "ru", {"ft"}),
    ("Bloomberg сообщил, что нефть подешевела", "ru", {"bloomberg"}),
    ("ЕС обсуждает активы, пишет Politico", "ru", {"politico"}),
    ("По данным Reuters, переговоры отложены", "ru", {"reuters"}),
    ("США сократят помощь — NYT", "ru", {"nyt"}),
    ("Европа устала (Politico, США)", "ru", {"politico"}),
    ("Trump may visit Beijing, WSJ reports", "en", {"wsj"}),
    ("Трамп подал иск к CNN", "ru", set()),
    ("Moscow Times признали нежелательной", "ru", set()),
    ("Песков уличил Economist во лжи", "ru", set()),
])
def test_an_outlet_counts_when_the_headline_cites_it(title, lang, ids):
    assert W.cited(title, lang) == ids


def test_a_period_ranks_outlets_and_topics():
    fam = {n.id: n.family for n in load_lexicon()}
    topic = next(k for k, v in fam.items() if v == "topic")
    ex = [{"o": "ria", "t": "FT: …", "u": "https://ria.ru/1", "p": "10:00"}]
    s = day("2026-09-01", west={"ft": {"o": {"ria": 6, "tass": 2}, "k": {topic: 6}, "c": {"US": 3}, "ex": ex},
                                "bild": {"o": {"ria": 1}, "k": {}, "c": {}, "ex": []}})
    s["nar"][topic] = {"ria": 25, "tass": 25}
    out = western.period([s], fam)
    assert [r["id"] for r in out["rows"]] == ["ft", "bild"] and out["n"] == 9 and out["citing"] == {"ria": 7, "tass": 2}
    assert out["rows"][0]["topics"] == [[topic, 6, 3.0]]          # 75% of its citations, 25% of all articles
    assert out["rows"][0]["d"] == [8] and out["rows"][0]["ex"][0]["d"] == "2026-09-01"
