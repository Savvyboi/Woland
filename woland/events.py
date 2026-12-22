"""The dated events marked on the charts (config/events.yaml): kept by hand, each with a source."""
from __future__ import annotations

from datetime import date

import yaml

from .config import CONFIG_DIR

KINDS = ("election", "talks", "summit", "truce", "sanctions", "border", "other")
LANGS = ("en", "fi", "sv")


def load_events(path=None) -> list[dict]:
    """[{date, to?, kind, label: {en, fi, sv}, url}], oldest first; ValueError when an entry is not in order."""
    raw = yaml.safe_load((path or CONFIG_DIR / "events.yaml").read_text(encoding="utf-8")) or {}
    out = []
    for e in raw.get("events") or []:
        day, to = e.get("date"), e.get("to")
        where = f"events.yaml, {day}"
        if not isinstance(day, date) or (to is not None and not (isinstance(to, date) and to > day)):
            raise ValueError(f"{where}: the days are not in order")
        if e.get("kind") not in KINDS:
            raise ValueError(f"{where}: unknown kind {e.get('kind')!r}")
        if any(not (e.get("label") or {}).get(lang) for lang in LANGS):
            raise ValueError(f"{where}: the label needs {', '.join(LANGS)}")
        if not str(e.get("url", "")).startswith("https://"):
            raise ValueError(f"{where}: needs an https source")
        out.append({"date": day.isoformat(), **({"to": to.isoformat()} if to else {}), "kind": e["kind"],
                    "label": e["label"], "url": e["url"]})
    return sorted(out, key=lambda e: (e["date"], e["url"]))
