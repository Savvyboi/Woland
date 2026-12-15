"""Read again the pages whose text came out wrong: a record read from its own page with no text at all, or with a
text that many other articles of the same outlet share word for word (a site's boilerplate taken for the article;
RT's podcast pages, which all carry their show's blurb and nothing else, are an honest case of this, so the
nightly run is limited to the outlets known to need it).

    python -m woland reread [--outlets inosmi] [--budget 20] [--dry-run]

Until December 2026, trafilatura took InoSMI's rules for commenters, hidden in a pop-up on every page, for the
article on about a quarter of its pages (see extract._DIALOGS): those records hold the rules' fingerprint and
word count, or, once the run had deduplicated the rules away, no text. Run nightly, this asks for such pages again,
with the outlet's usual pause and robots.txt obeyed, and puts the new text's word count, fingerprint and body
matches (kb) in their place; translations of snippets that changed are dropped, for `translate` to make again.
Only when the page now gives a text of its own: otherwise the record is left as it was, and asked for again
another night. Nothing else in the record changes, and pages the site has since taken down are left alone.
"""
from __future__ import annotations

import logging
import time
from collections import Counter
from datetime import date

from . import net
from .config import START_DATE, Outlet, load_lexicon
from .store import read_day, write_day
from .util import daterange, fingerprint, today_msk

log = logging.getLogger("woland.reread")

SHARED = 20         # a text this many of an outlet's articles share is not any one article's text
REFUSED_LIMIT = 3   # refusals in a row that end an outlet's night


def eligible(rec: dict) -> bool:
    """Read from the site's own page (not the Internet Archive's copy), and not since taken down."""
    return rec.get("via") == "page" and not rec.get("ar") and "va" not in rec


def wrong_texts(outlet: str, days: list[date]) -> dict[date, list[str]]:
    """Day → URLs of the outlet's records whose text is missing or shared by SHARED or more articles."""
    by_day = {d: [r for r in read_day(d, outlet) if eligible(r)] for d in days}
    # (RIA files the same evergreen page under several dates: one article, whatever the URL's date says)
    pages = {(r["h"], r["u"].rstrip("/").rsplit("/", 1)[-1]) for recs in by_day.values() for r in recs if r.get("w")}
    shared = Counter(h for h, _ in pages)
    boiler = {h for h, n in shared.items() if n >= SHARED}
    out = {}
    for d, recs in by_day.items():
        urls = [r["u"] for r in recs if not r.get("w") or r["h"] in boiler]
        if urls:
            out[d] = urls
    return out


def _update(rec: dict, body: str, lex, lang: str) -> bool:
    """Put the new text's word count, fingerprint and body matches into rec. False if it gives nothing new."""
    from .collect import BODY_FAMILIES
    words = len(body.split())
    h = fingerprint(body)
    if not words or (words, h) == (rec.get("w"), rec.get("h")):
        return False
    rec["w"], rec["h"] = words, h
    head, hits = lex.tag(rec["t"], rec.get("d", ""), body, lang)
    kb = {nid: snip for nid, snip in hits.items() if nid not in head and lex.by_id[nid].family in BODY_FAMILIES}
    old_kb, old_kbe = rec.pop("kb", {}), rec.pop("kbe", {})
    if kb:
        rec["kb"] = kb
        kbe = {nid: en for nid, en in old_kbe.items() if kb.get(nid) == old_kb.get(nid)}
        if kbe:
            rec["kbe"] = kbe
    return True


def reread_outlet(o: Outlet, lex, *, days: list[date], budget=None, fetcher=None, dry_run: bool = False) -> dict:
    from .extract import extract
    fetcher = fetcher or o.fetcher()
    todo = wrong_texts(o.id, days)
    out = {"wrong": sum(map(len, todo.values())), "asked": 0, "fixed": 0, "stopped": ""}
    refused = 0
    for d in sorted(todo, reverse=True):  # the newest first: they are the ones being read and counted now
        fixed = {}
        for url in todo[d]:
            if budget is not None and budget.exceeded():
                out["stopped"] = "time budget exhausted"
                break
            if net.HEALTH.down(o.host):
                out["stopped"] = "the site stopped answering"
                break
            r = fetcher.get(url)
            if r.status is None:  # disallowed by robots.txt, or no answer
                continue
            out["asked"] += 1
            if r.slow_down():
                out["stopped"] = "the site asked to slow down"
                break
            if r.status in (401, 403) or r.challenged():
                refused += 1
                if refused >= REFUSED_LIMIT:
                    out["stopped"] = "the site refused its pages"
                    break
                continue
            refused = 0
            if r.ok:
                body = (extract(r.text, url, o.headline) or {}).get("body") or ""
                if body:
                    fixed[url] = body
        if fixed and not dry_run:
            records = read_day(d, o.id)
            n = sum(_update(rec, fixed[rec["u"]], lex, o.lang) for rec in records if rec["u"] in fixed)
            if n:
                write_day(d, o.id, records)
            out["fixed"] += n
        elif fixed:
            out["fixed"] += len(fixed)
        if out["stopped"]:
            break
    return out


def reread(outlets: list[Outlet], *, budget_minutes: float | None = None, dry_run: bool = False) -> dict:
    """The night's re-reading, one outlet after another (most have nothing to do). Returns what it did per outlet."""
    from .collect import Budget
    from .lexicon import Lexicon
    budget = Budget(budget_minutes)
    lex = Lexicon(load_lexicon())
    days = list(daterange(START_DATE, today_msk()))
    summary: dict[str, dict] = {}
    t0 = time.monotonic()
    for o in outlets:
        if not o.fetch:
            continue
        try:
            res = reread_outlet(o, lex, days=days, budget=Budget(None, within=budget), dry_run=dry_run)
        except Exception as exc:  # one outlet failing must not sink the rest
            log.exception("%s failed", o.id)
            summary[o.id] = {"error": f"{type(exc).__name__}: {exc}"[:300]}
            continue
        if res["wrong"]:
            summary[o.id] = res
            log.info("%-10s %d wrong, %d asked, %d fixed%s", o.id, res["wrong"], res["asked"], res["fixed"],
                     f" ({res['stopped']})" if res["stopped"] else "")
        if budget.exceeded():
            break
    return {"seconds": round(time.monotonic() - t0), "outlets": summary}
