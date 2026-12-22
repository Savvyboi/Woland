"""The people with a page of their own (config/people.yaml): which headlines and leads name them, and which headlines
quote them. Names, not identities: a namesake that the entry's `not` and `unless` do not rule out is counted."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache

import yaml

from .config import CONFIG_DIR, Narrative
from .lexicon import Lexicon, _alternation, prepare
from .util import normalize

EXAMPLES = 12         # latest articles shown per person
SELF = 0.97           # a topic that nearly every article naming the person matches is the person's own ("Putin")
LIFT_MIN = 5          # shared articles before a framing's lift is worked out


class People:
    def __init__(self, path=None):
        raw = yaml.safe_load((path or CONFIG_DIR / "people.yaml").read_text(encoding="utf-8"))
        self.people = raw["people"]
        self.ids = [p["id"] for p in self.people]
        if len(set(self.ids)) != len(self.ids):
            raise ValueError("people.yaml: duplicate ids")
        self.by_id = {p["id"]: p for p in self.people}
        self.voice: dict[str, str] = {}
        for p in self.people:
            for key in p.get("voice") or []:
                if normalize(key) in self.voice:
                    raise ValueError(f"people.yaml: voice {key!r} belongs to two people")
                self.voice[normalize(key)] = p["id"]
        entries = []
        for p in self.people:
            pats = {lang: [{"match": list(p[lang]), "not": list(p.get("not") or [])}] for lang in ("ru", "en") if p.get(lang)}
            entries.append(Narrative(id=p["id"], family="person", label=p["label"], about={}, patterns=pats))
        self.lex = Lexicon(entries)
        self.unless = {p["id"]: _alternation(list(p["unless"])) for p in self.people if p.get("unless")}

    def _namesake(self, pid: str, text: str) -> bool:
        rx = self.unless.get(pid)
        return bool(rx and rx.search(prepare(text)[0]))

    def find(self, title: str, lead: str, lang: str) -> set[str]:
        """Who the headline and lead name."""
        found = set(self.lex.find(title, lang)) | set(self.lex.find(lead, lang))
        return {pid for pid in found if not self._namesake(pid, f"{title} {lead}")}

    def speaker(self, key: str, named: set[str]) -> str | None:
        """The person a headline quotes, from analysis.voice_key, if the headline or lead also names them (so that
        what rules out a namesake there rules them out here)."""
        pid = self.voice.get(normalize(key))
        return pid if pid in named else None


@lru_cache(maxsize=1)
def people() -> People:
    return People()


def profile(pid: str, sums: list[dict], framings: set[str], topics: set[str]) -> dict:
    """One person over the days of `sums` (day summaries: "people", "totals", "nar")."""
    lang_days = {"ru": [0] * len(sums), "en": [0] * len(sums)}
    quoted = [0] * len(sums)
    by, vby, verbs, ks = Counter(), Counter(), {"ru": Counter(), "en": Counter()}, Counter()
    examples: list[dict] = []
    totals, nar = Counter(), {}
    for i, s in enumerate(sums):
        totals.update(s.get("totals") or {})
        for nid, c in (s.get("nar") or {}).items():
            nar.setdefault(nid, Counter()).update(c)
        e = (s.get("people") or {}).get(pid)
        if not e:
            continue
        for o, n in e["o"].items():
            by[o] += n
        for lang, n in e["l"].items():
            lang_days[lang][i] += n
        for lang, c in e["v"].items():
            verbs[lang].update(c)
        vby.update(e["vo"])
        quoted[i] += sum(e["vo"].values())
        ks.update(e["k"])
        examples = [{**x, "d": s.get("_day")} for x in e["ex"]] + examples
    n = sum(by.values())

    def rows(ids: set[str]) -> list[list]:
        out = []
        for nid, c in ks.items():
            if nid not in ids or c >= SELF * n:
                continue
            # what one would expect if the outlets that name this person used the framing as they usually do
            base = sum(k * nar[nid].get(o, 0) / totals[o] for o, k in by.items() if totals.get(o)) if nid in nar else 0
            out.append([nid, c, round(c / base, 2) if base and c >= LIFT_MIN else None])
        return sorted(out, key=lambda r: (-r[1], r[0]))[:12]

    return {"n": n, "days": lang_days, "quoted": quoted, "o": dict(by.most_common()), "vo": dict(vby.most_common()),
            "v": {lang: dict(c.most_common(12)) for lang, c in verbs.items() if c},
            "framings": rows(framings), "topics": rows(topics), "ex": examples[:EXAMPLES],
            "totals": {o: totals[o] for o in by}}
