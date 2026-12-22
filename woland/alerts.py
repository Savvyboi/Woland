"""Alerts: the completed days on which a framing or a country rose well above usual.

What is usual is worked out per outlet: how often it named the country (or matched the framing) over the BASE_DAYS days
before, times how much it published on the day. So a day on which some outlets were not collected, or published
twice as much as usual, does not look like a rise or a fall. A day counts when the articles are at least `min_n`, at
least `ratio` times what was expected (RULES), and further above it than the days before swung around their own
expectation (Z). A country needs more than a framing: a visit or a match multiplies the mentions of a small one.
Topics raise none: most are countries, people or subjects that the country alerts already tell of.

After an alert, the same framing or country is quiet for COOLDOWN days, unless it at least doubles again.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date

BASE_DAYS = 28        # the days before that say what is usual
MIN_BASE_DAYS = 14    # ... at least this many, or there is no alert
Z = 5.0
COOLDOWN = 7
FEED_ENTRIES = 60
EXAMPLES = 3
SKIP = {"RU"}         # named every day in the Russian press: its count says nothing
RULES = {"framing": {"min_n": 25, "ratio": 2.0}, "country": {"min_n": 50, "ratio": 3.0}}


def gather(sums: list[dict], families: dict[str, str]) -> list[dict]:
    """Every alert over the days of `sums` (day summaries in order: "totals", "nar", "countries", "examples"),
    newest first: {day, kind: framing|country, key, n, usual, x, o: {outlet: articles}, ex}. The build adds the day's
    largest story behind each (Builder.alert_story)."""
    totals = [s.get("totals") or {} for s in sums]
    series: dict[tuple[str, str], list[dict]] = defaultdict(lambda: [{} for _ in sums])
    for i, s in enumerate(sums):
        for nid, by in (s.get("nar") or {}).items():
            if families.get(nid) == "framing":
                series[("framing", nid)][i] = by
        for code, by in (s.get("countries") or {}).items():
            if code not in SKIP:
                series[("country", code)][i] = by
    out = []
    for (kind, key), days in series.items():
        rule = RULES[kind]
        last: tuple[int, float] | None = None
        for i in range(MIN_BASE_DAYS, len(sums)):
            n = sum(days[i].values())
            if n < rule["min_n"]:
                continue
            usual, z = expected(days, totals, i)
            if n < rule["ratio"] * usual or z < Z:
                continue
            if last and i - last[0] <= COOLDOWN and n < 2 * last[1]:
                continue
            last = (i, n)
            pool = (sums[i].get("examples") or {}) if kind == "framing" else {}
            out.append({"day": sums[i].get("_day"), "kind": kind, "key": key, "n": n, "usual": round(usual, 1),
                        "x": round(n / usual, 1) if usual >= 0.5 else None,
                        "o": dict(sorted(days[i].items(), key=lambda kv: (-kv[1], kv[0]))),
                        "ex": [{k: x[k] for k in ("o", "p", "t", "te", "u") if x.get(k)} for x in (pool.get(key) or [])[:EXAMPLES]]})
    out.sort(key=lambda a: (a["day"], a["n"] - a["usual"], a["key"]), reverse=True)
    return out


def expected(days: list[dict], totals: list[dict], i: int) -> tuple[float, float]:
    """How many articles day `i` would have had at each outlet's usual rate, and how many standard deviations
    above that it came: counts vary at least as a Poisson count does, and more where the days before did."""
    base = range(max(0, i - BASE_DAYS), i)
    hits, pubs = defaultdict(int), defaultdict(int)
    for j in base:
        for o, n in totals[j].items():
            pubs[o] += n
            hits[o] += days[j].get(o, 0)
    pooled = sum(hits.values()) / max(1, sum(pubs.values()))
    rate = lambda o: hits[o] / pubs[o] if pubs.get(o) else pooled  # noqa: E731
    usual = sum(n * rate(o) for o, n in totals[i].items())
    spread = []
    for j in base:
        e = sum(n * rate(o) for o, n in totals[j].items())
        if e > 0:
            spread.append((sum(days[j].values()) - e) ** 2 / e)
    phi = max(1.0, sum(spread) / len(spread)) if spread else 1.0
    return usual, (sum(days[i].values()) - usual) / math.sqrt(phi * max(usual, 1.0))


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def title(a: dict, name: str) -> str:
    times = f"{a['x']} times the usual" if a["x"] else "almost never seen before"
    what = "named in" if a["kind"] == "country" else "matched in"
    return f"{name}: {what} {a['n']} articles on {_day(a['day'])}, {times}"


def text(a: dict, name: str, outlets: dict[str, str]) -> str:
    """The entry's text in the feed."""
    lines = [f"{name}: {a['n']} articles on {_day(a['day'])} (Moscow time); about {a['usual']:g} would be usual, going by "
             f"each outlet's rate over the {BASE_DAYS} days before.",
             "Most: " + ", ".join(f"{outlets.get(o, o)} ({n})" for o, n in list(a["o"].items())[:5]) + "."]
    lines += [f"– {outlets.get(x['o'], x['o'])}: {x['t']}" + (f" [EN, machine translation] {x['te']}" if x.get("te") else "")
              for x in a["ex"]]
    lines.append("Pattern matches in headlines and leads: a count of words, not a judgement of the articles.")
    return "\n".join(lines)
