"""Stories joined across days (woland/storylines.py)."""
from collections import Counter
from datetime import date, timedelta

from woland import analysis, storylines

D0 = date(2026, 9, 1)


def node(words: str, day: int, articles: int = 12, outlets=("ria", "tass", "rt", "iz"), k=None, name=None):
    ws = words.split()
    u = f"https://ria.ru/{name or ws[0]}-{day}"
    return {"w": {w: 1.0 for w in ws}, "a": articles, "n": len(outlets), "first": u, "k": k or {},
            "o": {o: [articles // len(outlets), f"{8 + i:02d}:00"] for i, o in enumerate(outlets)},
            "ex": {"o": "ria", "t": words, "te": words, "u": u, "p": "08:00"}}


def noise(day: int):
    """Other stories of the day, so that no word is in every story."""
    return [node(f"alpha{day}{i} beta{day}{i} gamma{day}{i}", day, name=f"noise{i}") for i in range(6)]


def days(*stories: list[dict]):
    return [(D0 + timedelta(days=i), [*st, *noise(i)]) for i, st in enumerate(stories)]


def line_of(lines, u):
    return next(ln for ln in lines if any(n["first"] == u for _, n in ln.nodes))


def test_a_story_is_followed_while_its_words_move_on():
    lines = storylines.link(days([node("dam breach river flood", 0)], [node("dam breach flood evacuation", 1)],
                                 [node("flood dam evacuation compensation", 2)]))
    ln = line_of(lines, "https://ria.ru/dam-0")
    assert ln.days == 3 and ln.articles == 36 and ln.id.startswith("2026-09-01-")
    assert all(x.days == 1 for x in lines if x is not ln)            # the noise joins nothing


def test_two_stories_that_share_one_word_stay_apart():
    lines = storylines.link(days([node("putin summit china shenzhen", 0, name="a")], [node("putin hockey league final", 1, name="b")]))
    assert line_of(lines, "https://ria.ru/a-0") is not line_of(lines, "https://ria.ru/b-1")


def test_a_story_ends_after_a_gap():
    s = lambda d: [node("dam breach river flood", d)]  # noqa: E731
    quiet = [[] for _ in range(storylines.GAP_DAYS - 1)]
    joined = storylines.link(days(s(0), *quiet, s(storylines.GAP_DAYS)))
    assert line_of(joined, "https://ria.ru/dam-0").days == 2
    apart = storylines.link(days(s(0), *quiet, [], s(storylines.GAP_DAYS + 1)))
    assert line_of(apart, "https://ria.ru/dam-0").days == 1


def test_later_days_never_move_a_story_already_placed():
    """A page's address and members must survive the next day's build."""
    by_day = days(*[[node("dam breach river flood", d), node("strike port odessa ship", d, name="port")] for d in range(6)])
    full = {n["first"]: ln.id for ln in storylines.link(by_day) for _, n in ln.nodes}
    for k in range(1, 6):
        for ln in storylines.link(by_day[:k]):
            for _, n in ln.nodes:
                assert full[n["first"]] == ln.id


def test_pages_need_days_and_articles_and_routine_reports_are_marked():
    same = [[node("drone shot down region night", d)] for d in range(storylines.ROUTINE_DAYS)]
    lines = storylines.pick(storylines.link(days(*same)))
    assert len(lines) == 1 and lines[0].routine
    small = [[node("dam breach river flood", d, articles=4)] for d in range(3)]
    assert storylines.pick(storylines.link(days(*small))) == []
    assert not storylines.link(days(*same[:5]))[0].routine


def test_a_page_says_who_came_when_and_what_was_matched():
    by_day = days([node("dam breach river flood", 0, k={"russophobia": 2, "ukraine-war": 5})], [],
                  [node("dam breach river flood", 2, articles=20, outlets=("tass", "kp", "ria", "rt"), k={"russophobia": 6})])
    ln = line_of(storylines.link(by_day), "https://ria.ru/dam-0")
    p = storylines.page(ln, D0, D0 + timedelta(days=2), {"russophobia": "framing", "ukraine-war": "topic"})
    assert p["days"] == [12, 0, 20] and p["peak"] == 2 and p["running"] and p["first_day"] and p["n"] == 5
    assert p["framings"] == [["russophobia", [2, 0, 6]]] and p["topics"] == [["ukraine-war", [5, 0, 0]]]
    assert [o["o"] for o in p["outlets"]] == ["ria", "tass", "rt", "iz", "kp"]     # by first article
    assert p["outlets"][-1]["d"] == "2026-09-03" and p["outlets"][0]["days"] == [3, 0, 5]
    assert [h["d"] for h in p["heads"]] == ["2026-09-01", "2026-09-03"] and set(p["words"]) <= {"dam", "breach", "river", "flood"}
    later = storylines.page(ln, D0, D0 + timedelta(days=2 + storylines.GAP_DAYS), {})
    assert not later["running"]


def test_common_terms_are_those_most_articles_share():
    bags = [Counter(dam=2, flood=1, a=1), Counter(dam=1, flood=1), Counter(dam=1, b=1)]
    assert analysis.common_terms(bags) == {"dam": 1.0, "flood": 0.667}
