"""The Western press as the Russian press shows it: which Western outlets headlines pass on (config/western_press.yaml),
on what, and under which framings.

An outlet counts when a headline cites it, not whenever it is named: "FT: …", "Bloomberg сообщил, что…", "…, пишет
Politico", "По данным Reuters, …", "… – NYT", "WSJ reports …", or, as InoSMI marks the articles it translates, "… (Politico, США)". A headline about the outlet
itself ("Трамп подал иск к CNN") is not a citation. Headlines only, so articles that name their source in the lead are missed.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from functools import lru_cache

import yaml

from .analysis import VERB_KIND
from .config import CONFIG_DIR
from .util import normalize

# verbs of passing on, beyond the speech verbs of analysis.py: "Bild узнал…", "пишет Axios"
_VERBS = set(VERB_KIND) | set("""
пишет пишут написал написала написало написали сообщает сообщают передает передают передал передала передало
передали узнал узнала узнало узнали выяснил выяснила выяснило выяснили раскрывает утверждает утверждают
утверждал опубликовал опубликовала опубликовало опубликовали указал указала указали указало считает считают
описал описала описало описали спрогнозировал спрогнозировала спрогнозировали спрогнозировало увидел увидела
увидели увидело отметил отметила отметили отметило называет предупреждает
сочла счел сочли сочло предрек предрекла предрекли предрекает обратила обратил обратили обратило задалась задался
reports report reported writes wrote cites cited
""".split())
# words that lead to a source: "по данным Reuters", "со ссылкой на FT", "журнал Economist"
_BEFORE = re.compile(r"(?:по (?:данным|информации|сведениям|версии|оценке)|со ссылкой на|ссылаясь на|according to|citing|per)"
                     r"(?:\s+(?:газет\w*|журнал\w*|агентств\w*|издани\w*|телеканал\w*|канал\w*|портал\w*|источник\w*))?\s*[«\"“]?$", re.I)
_KIND_WORD = re.compile(r"(?:газета|журнал|агентство|издание|телеканал|канал|портал)\s*$", re.I)
_WORD = re.compile(r"[^\W\d_]+")


class WesternPress:
    def __init__(self, path=None):
        raw = yaml.safe_load((path or CONFIG_DIR / "western_press.yaml").read_text(encoding="utf-8"))
        self.outlets = raw["outlets"]
        self.by_id = {o["id"]: o for o in self.outlets}
        if len(self.by_id) != len(self.outlets):
            raise ValueError("western_press.yaml: duplicate ids")
        self.of: dict[str, str] = {}
        for o in self.outlets:
            for n in o["names"]:
                if n in self.of:
                    raise ValueError(f"western_press.yaml: {n!r} names two outlets")
                self.of[n] = o["id"]
        names = sorted(self.of, key=len, reverse=True)
        # not a part of a longer Latin name ("Moscow Times", "Fox Business", "AP-7")
        self.rx = re.compile(r"(?<![\w.@/-])(?<![A-Za-z][ ])(" + "|".join(map(re.escape, names)) + r")(?![\w@/-])(?! [A-Z])")
        self.rx_en = re.compile(r"(?<![\w.@/-])(" + "|".join(map(re.escape, names)) + r")(?![\w@/-])")

    def cited(self, title: str, lang: str = "ru") -> set[str]:
        """The Western outlets a headline cites."""
        out = set()
        for m in (self.rx if lang == "ru" else self.rx_en).finditer(title):
            before, after = title[:m.start()], title[m.end():].lstrip("»\"”")
            if self._cites(before.rstrip("«\"“ "), after, lang):
                out.add(self.of[m.group(1)])
        return out

    @staticmethod
    def _cites(before: str, after: str, lang: str) -> bool:
        lead = _KIND_WORD.sub("", before).rstrip("«\"“ ")
        # at the start: "FT: …", "«Bild» узнал…", "Журнал Economist написал…"
        if not lead:
            if re.match(r"\s*:", after):
                return True
            w = _WORD.search(after)
            return bool(w and w.start() <= 2 and normalize(w.group()) in _VERBS)
        # at the end: "… – NYT", "… — Politico", "…: Bloomberg"
        if re.match(r"\s*[.!]?\s*$", after) and re.search(r"\s[–—-]$|:$", lead):
            return True
        # a translated article: "… (Politico, США)"
        if lead.endswith("(") and re.match(r",\s*[^()]+\)\s*$", after):
            return True
        if _BEFORE.search(before):
            return True
        # after the statement: "…, пишет Politico", "…, сообщила газета FT"; in English "…, WSJ reports", "… – NYT"
        words = _WORD.findall(lead)
        if words and normalize(words[-1]) in _VERBS and re.search(r"[,»\"”–—-]\s*$", lead[:lead.rfind(words[-1])]):
            return True
        if re.search(r"[,.»\"”–—]$", lead):
            w = _WORD.search(after)
            return bool(w and w.start() <= 2 and normalize(w.group()) in _VERBS)
        return False


@lru_cache(maxsize=1)
def press() -> WesternPress:
    return WesternPress()


TOPICS_SHOWN = 8
FRAMINGS_SHOWN = 8
EXAMPLES_SHOWN = 6
LIFT_MIN = 5      # citations a topic or framing must share with an outlet before its lift is worked out
OUTLETS_SHOWN = 60


def period(sums: list[dict], families: dict[str, str]) -> dict:
    """Over the days of `sums` (day summaries: "west", "totals", "nar", "countries"): each Western outlet cited, by how
    many headlines, by which outlets, on which topics, framings and countries. Lift compares the share of its citations
    under a topic or framing with that of all articles of the citing outlets (1 = as often)."""
    agg: dict[str, dict] = {}
    for i, s in enumerate(sums):
        for wid, e in (s.get("west") or {}).items():
            a = agg.setdefault(wid, {"o": Counter(), "k": Counter(), "c": Counter(), "d": [0] * len(sums), "ex": []})
            a["o"].update(e["o"])
            a["k"].update(e["k"])
            a["c"].update(e["c"])
            a["d"][i] += sum(e["o"].values())
            a["ex"] = [{**x, "d": s.get("_day")} for x in e["ex"]] + a["ex"]
    totals, nar = Counter(), defaultdict(Counter)
    for s in sums:
        totals.update(s.get("totals") or {})
        for nid, by in (s.get("nar") or {}).items():
            nar[nid].update(by)
    citing = Counter()          # how many citations each Woland outlet makes, over all Western outlets
    for a in agg.values():
        citing.update(a["o"])

    def usual(nid: str, by: Counter) -> float | None:
        """The framing's share of all articles, each citing outlet weighed by how much it cites."""
        n = sum(by.values())
        got = sum(c * nar[nid].get(o, 0) / totals[o] for o, c in by.items() if totals.get(o))
        return got / n if n else None

    def ranked(k: Counter, family: str, by: Counter, n: int, shown: int) -> list[list]:
        rows = []
        for nid, c in k.items():
            if families.get(nid) != family:
                continue
            base = usual(nid, by)
            rows.append([nid, c, round(c / n / base, 2) if c >= LIFT_MIN and base else None])
        return sorted(rows, key=lambda r: (-r[1], r[0]))[:shown]

    rows = []
    for wid, a in agg.items():
        if wid not in press().by_id:
            continue
        n = sum(a["o"].values())
        seen, ex = set(), []
        for x in a["ex"]:           # one per citing outlet first, the newest first
            if x["o"] not in seen:
                seen.add(x["o"])
                ex.append(x)
        ex = (ex + [x for x in a["ex"] if x not in ex])[:EXAMPLES_SHOWN]
        rows.append({"id": wid, "n": n, "o": dict(a["o"].most_common(10)), "d": a["d"],
                     "topics": ranked(a["k"], "topic", a["o"], n, TOPICS_SHOWN),
                     "framings": ranked(a["k"], "framing", a["o"], n, FRAMINGS_SHOWN),
                     "countries": [[c, k] for c, k in a["c"].most_common(6)], "ex": ex})
    rows.sort(key=lambda r: (-r["n"], r["id"]))
    every: Counter = Counter()
    for a in agg.values():
        every.update(a["k"])
    n_all = sum(r["n"] for r in rows)
    return {"n": n_all, "rows": rows[:OUTLETS_SHOWN], "outlets": len(rows), "citing": dict(citing.most_common()),
            "names": {o["id"]: {"name": o["name"], "country": o["country"]} for o in press().outlets if o["id"] in agg},
            "all": {"topics": ranked(every, "topic", citing, n_all, 12) if n_all else [],
                    "framings": ranked(every, "framing", citing, n_all, 12) if n_all else []},
            "min": LIFT_MIN}
