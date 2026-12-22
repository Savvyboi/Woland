"""Stories that run across days: a day's stories (analysis.stories) joined into storylines.

Each day's stories in several outlets become **nodes** (Builder.story_node): the words most of their articles share,
how many articles and outlets, which framings. A node joins the storyline it resembles most among those still
running (seen in the last GAP_DAYS days), or starts one. Two resemblances must hold: to what the storyline has been
about lately (a profile that fades from day to day, so that a story may move on) and to what it was about
when it began and all along (so that it does not drift, step by step, into another story). Words are weighed by how
rare they are among the stories of the last IDF_DAYS days.

Days are taken in order and nothing later than a day is used to place its stories, so a storyline keeps its members,
and its id (the day it began and its first article), when the next day is added.
"""
from __future__ import annotations

import math
from collections import Counter
from datetime import date

from .textproc import stem, tokens
from .util import short_hash

SIM = 0.42            # least cosine similarity to the storyline's recent profile
SIM_CORE = 0.30       # ... and to all of it, every day counting the same
FADE = 0.6            # how much of the recent profile is left a day later
GAP_DAYS = 3          # a storyline not seen for longer than this has ended
IDF_DAYS = 14         # the days whose stories say how common a word is
MIN_DAYS = 3          # days a story must run to have a page
MIN_ARTICLES = 30     # ... and articles it must have, all days together
ROUTINE_DAYS = 14     # a storyline this long whose days all use much the same words is a routine report ("air
ROUTINE_SIM = 0.78    # defence shot down …", "restrictions at the airport of …"), not a story that develops
FRAMINGS_SHOWN = 10   # framings and topics on a storyline's page


def _unit(v: dict[str, float]) -> dict[str, float]:
    norm = math.sqrt(sum(x * x for x in v.values()))
    return {w: x / norm for w, x in v.items()} if norm else {}


def _dot(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b[w] for w, x in a.items() if w in b)


class Line:
    """A storyline while it is being put together."""

    def __init__(self, day: date, node: dict):
        self.id = f"{day.isoformat()}-{short_hash(node['first'], 6)}"
        self.first = self.last = day
        self.nodes: list[tuple[date, dict]] = []
        self.recent: Counter = Counter()
        self.core: Counter = Counter()

    def add(self, day: date, node: dict) -> None:
        if day != self.last:
            fade = FADE ** (day - self.last).days
            for w in list(self.recent):
                self.recent[w] *= fade
        self.last = day
        for w, x in node["w"].items():
            self.recent[w] += x
            self.core[w] += x
        self.nodes.append((day, node))

    @property
    def days(self) -> int:
        return len({d for d, _ in self.nodes})

    @property
    def routine(self) -> bool:
        if self.days < ROUTINE_DAYS:
            return False
        core = _unit(dict(self.core))
        return sum(_dot(_unit(n["w"]), core) for _, n in self.nodes) / len(self.nodes) >= ROUTINE_SIM

    @property
    def articles(self) -> int:
        return sum(n["a"] for _, n in self.nodes)


def link(by_day: list[tuple[date, list[dict]]], sim: float = SIM, sim_core: float = SIM_CORE) -> list[Line]:
    """Every storyline over the given days (in order), one-day stories included."""
    lines: list[Line] = []
    active: list[Line] = []
    window: list[tuple[date, Counter, int]] = []   # (day, how many of its stories have each word, stories)
    for day, nodes in by_day:
        df = Counter()
        for n in nodes:
            df.update(n["w"].keys())
        window = [x for x in window if (day - x[0]).days <= IDF_DAYS] + [(day, df, len(nodes))]
        total = Counter()
        for _, c, _ in window:
            total.update(c)
        n_all = sum(k for _, _, k in window)
        # smoothed: with few stories so far, every word would otherwise weigh nothing
        idf = lambda w: math.log((n_all + 1) / (total[w] + 0.5))  # noqa: E731, B023
        weigh = lambda v: _unit({w: x * max(0.0, idf(w)) for w, x in v.items()})  # noqa: E731, B023
        active = [ln for ln in active if (day - ln.last).days <= GAP_DAYS]
        cores = [weigh(ln.core) for ln in active]
        having: dict[str, list[tuple[int, float]]] = {}   # word → the storylines whose recent profile has it
        for i, ln in enumerate(active):
            for w, x in weigh(ln.recent).items():
                having.setdefault(w, []).append((i, x))
        joins: list[tuple[dict, Line | None]] = []
        for node in sorted(nodes, key=lambda x: (-x["a"], x["first"])):
            v = weigh(node["w"])
            scores: dict[int, float] = {}
            for w, x in v.items():
                for i, y in having.get(w, ()):
                    scores[i] = scores.get(i, 0.0) + x * y
            near = sorted((-s, i) for i, s in scores.items() if s >= sim)
            best = next((i for _, i in near if _dot(v, cores[i]) >= sim_core), None)
            joins.append((node, None if best is None else active[best]))
        for node, ln in joins:       # placed against yesterday's profiles, so that a day's order does not matter
            if ln is None:
                ln = Line(day, node)
                lines.append(ln)
                active.append(ln)
            ln.add(day, node)
    return lines


def pick(lines: list[Line]) -> list[Line]:
    """The storylines that get a page. Neither number can fall as days are added, so a page once made stays."""
    return [ln for ln in lines if ln.days >= MIN_DAYS and ln.articles >= MIN_ARTICLES]


def _surfaces(ln: Line, n: int = 3) -> list[str]:
    """The storyline's commonest words as its headlines write them ("usoltsev", not its stem), to search with."""
    forms: dict[str, Counter] = {}
    for _, node in ln.nodes:
        for w in set(tokens(node["ex"].get("te") or node["ex"]["t"])):
            forms.setdefault(stem(w), Counter())[w] += 1
    top = [w for w, _ in sorted(ln.core.items(), key=lambda kv: (-kv[1], kv[0])) if w in forms]
    return [forms[w].most_common(1)[0][0] for w in top[:n]]


def page(ln: Line, start: date, through: date, families: dict[str, str]) -> dict:
    """What a storyline's page shows (data/threads/<id>.json). `start` and `through` are the first and last day
    linked: a storyline of the first day may be older than the archive."""
    n_days = (ln.last - ln.first).days + 1
    at = lambda d: (d - ln.first).days  # noqa: E731
    articles = [0] * n_days
    outlets: dict[str, dict] = {}
    marks: dict[str, list[int]] = {}
    heads: dict[int, dict] = {}
    size: dict[int, int] = {}
    for d, node in ln.nodes:
        i = at(d)
        articles[i] += node["a"]
        for o, (n, first) in node["o"].items():
            e = outlets.setdefault(o, {"o": o, "d": d.isoformat(), "p": first, "days": [0] * n_days})
            if e["d"] == d.isoformat():
                e["p"] = min(e["p"], first)
            e["days"][i] += n
        for nid, n in node["k"].items():
            marks.setdefault(nid, [0] * n_days)[i] += n
        if node["a"] > size.get(i, 0):     # the day's largest story speaks for the day
            size[i] = node["a"]
            heads[i] = {**node["ex"], "d": d.isoformat(), "a": node["a"], "n": node["n"]}
    ranked = sorted(marks.items(), key=lambda kv: (-sum(kv[1]), kv[0]))
    peak = max(size, key=lambda i: (size[i], -i))
    title = {k: heads[peak][k] for k in ("o", "t", "te", "u") if heads[peak].get(k)}
    return {"id": ln.id, "from": ln.first.isoformat(), "to": ln.last.isoformat(), "through": through.isoformat(),
            "running": (through - ln.last).days < GAP_DAYS, "routine": ln.routine, "first_day": ln.first == start,
            "a": ln.articles, "n": len(outlets), "title": title,
            "days": articles, "peak": peak,
            "outlets": sorted(outlets.values(), key=lambda e: (e["d"], e["p"], e["o"])),
            "framings": [[nid, v] for nid, v in ranked if families.get(nid) == "framing"][:FRAMINGS_SHOWN],
            "topics": [[nid, v] for nid, v in ranked if families.get(nid) == "topic"][:FRAMINGS_SHOWN],
            "words": _surfaces(ln),
            "heads": [heads[i] for i in sorted(heads)]}
