"""Pages whose text came out missing or as the site's boilerplate, read again (woland/reread.py)."""
from __future__ import annotations

import re
from datetime import date

from woland import reread, store
from woland.config import Outlet, load_lexicon
from woland.lexicon import Lexicon
from woland.net import Response
from woland.util import fingerprint

D = date(2026, 12, 14)
RULES = "Пользователь обязуется высказываться уважительно " * 40


def outlet():
    return Outlet(id="t", name="T", name_ru="T", lang="ru", group="state", home="https://t.ru", about={},
                  article=re.compile(r"^https://t\.ru/a/\d+$"), sources=[{"type": "rss", "url": "x"}], fetch=True)


def rec(n, body=None, **kw):
    r = {"id": f"t:{n}", "o": "t", "u": f"https://t.ru/a/{n}", "p": f"2026-12-14T10:{n:02d}:00+03:00",
         "t": f"Заголовок {n}", "te": f"Headline {n}", "via": "page", "w": 0, "h": fingerprint(f"Заголовок {n}")}
    if body:
        r["w"], r["h"] = len(body.split()), fingerprint(body)
    return {**r, **kw}


def page(text):
    return (f'<html><head><meta property="og:title" content="x"></head><body><article><h1>x</h1>'
            f'<p>{text}</p><p>{text}</p></article></body></html>').encode()


class Pages:
    def __init__(self, texts):
        self.texts, self.calls = texts, []

    def get(self, url, **kw):
        self.calls.append(url)
        return Response(200, url, page(self.texts[url]))


def test_missing_and_boilerplate_texts_are_read_again_and_nothing_else(archive, monkeypatch):
    monkeypatch.setattr(reread, "SHARED", 3)
    good = "Совершенно обычный текст статьи о погоде в Москве и ее окрестностях, без всяких сюрпризов."
    store.write_day(D, "t", [rec(1), rec(2, RULES, kb={"x": "старый"}, kbe={"x": "old"}), rec(3, RULES),
                             rec(4, RULES), rec(5, good), rec(6, ar="20261214"), rec(7, va="2026-12-15T00:00:00Z")])
    assert reread.wrong_texts("t", [D]) == {D: [f"https://t.ru/a/{n}" for n in (1, 2, 3, 4)]}
    new = "Правительство намерено сократить почти две тысячи должностей в министерствах до конца года."
    fetcher = Pages({f"https://t.ru/a/{n}": f"{new} Номер {n}." for n in (1, 2, 3, 4)})
    res = reread.reread_outlet(outlet(), Lexicon(load_lexicon()), days=[D], fetcher=fetcher)
    assert res["fixed"] == 4 and res["asked"] == 4 and len(fetcher.calls) == 4
    after = {r["u"]: r for r in store.read_day(D, "t")}
    two = after["https://t.ru/a/2"]
    assert two["w"] >= 10 and two["h"] != fingerprint(RULES) and "kb" not in two and "kbe" not in two
    assert two["te"] == "Headline 2" and after["https://t.ru/a/5"]["w"] == len(good.split())
    assert reread.wrong_texts("t", [D]) == {}
