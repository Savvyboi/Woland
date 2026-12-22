"""Alerts (woland/alerts.py) and the events marked on the charts (woland/events.py)."""
from datetime import date, timedelta

import pytest

from woland import alerts, events

FAM = {"russophobia": "framing"}


def summaries(counts, totals=None, country=False):
    out = []
    for i, n in enumerate(counts):
        t = (totals or {}).get(i, {"ria": 500, "tass": 500})
        by = {o: n // len(t) for o in t}
        out.append({"_day": (date(2026, 9, 1) + timedelta(days=i)).isoformat(), "totals": t,
                    **({"countries": {"EE": by}} if country else {"nar": {"russophobia": by}})})
    return out


def test_a_day_far_above_usual_raises_one_alert():
    found = alerts.gather(summaries([20] * 20 + [80, 70, 22, 20]), FAM)
    assert len(found) == 1                                          # the day after belongs to the same rise
    a = found[0]
    assert a["day"] == "2026-09-21" and a["kind"] == "framing" and a["n"] == 80 and a["usual"] == 20 and a["x"] == 4
    assert alerts.title(a, "Russophobia") == "Russophobia: matched in 80 articles on 21 September 2026, 4.0 times the usual"
    assert "28 days before" in alerts.text(a, "Russophobia", {"ria": "RIA Novosti"})


def test_ordinary_swings_small_counts_and_short_histories_raise_none():
    assert alerts.gather(summaries([20, 60] * 12), FAM) == []         # 60 is usual here
    assert alerts.gather(summaries([4] * 20 + [16]), FAM) == []      # few articles
    assert alerts.gather(summaries([20] * 10 + [80]), FAM) == []     # too few days before


def test_a_busy_or_a_missing_outlet_is_not_a_rise():
    busy = {20: {"ria": 2000, "tass": 2000}}
    assert alerts.gather(summaries([20] * 20 + [80], busy), FAM) == []      # four times the articles, four times the matches
    half = {i: {"ria": 500} for i in range(20)}                            # tass was not collected before
    assert alerts.gather(summaries([20] * 20 + [40], half), FAM) == []


def test_countries_raise_alerts_from_a_higher_bar_and_russia_never():
    s = summaries([10] * 20 + [90], country=True)
    s[-1]["countries"]["RU"] = {"ria": 400}
    found = alerts.gather(s, FAM)
    assert [(a["kind"], a["key"]) for a in found] == [("country", "EE")]
    assert alerts.gather(summaries([20] * 20 + [50], country=True), FAM) == []     # enough for a framing


def test_the_event_list_is_in_order_and_sourced():
    evs = events.load_events()
    assert len(evs) >= 10 and evs == sorted(evs, key=lambda e: (e["date"], e["url"]))
    assert all(e["date"] >= "2026-09-01" and set(e["label"]) == {"en", "fi", "sv"} for e in evs)
    # sourced from outside the press it is set beside
    assert not any(h in e["url"] for e in evs for h in (".ru/", "rt.com", "tass.com", "sputnik"))


@pytest.mark.parametrize("bad", [
    "date: 2026-09-05\n    kind: party\n    label: {en: a, fi: b, sv: c}\n    url: https://a.org/",
    "date: 2026-09-05\n    to: 2026-09-01\n    kind: talks\n    label: {en: a, fi: b, sv: c}\n    url: https://a.org/",
    "date: 2026-09-05\n    kind: talks\n    label: {en: a, fi: b}\n    url: https://a.org/",
    "date: 2026-09-05\n    kind: talks\n    label: {en: a, fi: b, sv: c}",
])
def test_a_malformed_event_stops_the_build(tmp_path, bad):
    p = tmp_path / "events.yaml"
    p.write_text(f"events:\n  - {bad}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        events.load_events(p)
