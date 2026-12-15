"""Reading an article page: headline, lead, timestamps, section, tags, author and body text.

Only headline, lead, metadata and short keyword-in-context snippets are ever stored or published;
the body text is used in memory for narrative tagging and then discarded.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime

import lxml.html

from .util import clean, parse_dt

log = logging.getLogger("woland.extract")

try:
    import trafilatura
except ImportError:  # pragma: no cover
    trafilatura = None

ARTICLE_TYPES = {"newsarticle", "article", "reportagenewsarticle", "blogposting", "analysisnewsarticle",
                 "opinionnewsarticle", "backgroundnewsarticle", "report", "videoobject", "webpage"}

# Suffixes that sites glue onto titles and descriptions.
SITE_NAMES = ["РИА Новости", "РИА «Новости»", "ТАСС", "TASS", "RT на русском", "RT", "Известия", "iz.ru",
              "Российская газета", "rg.ru", "Вести.ру", "Вести", "vesti.ru", "Звезда", "Телеканал Звезда",
              "Президент России", "President of Russia", "Парламентская газета", "Комсомольская правда",
              "KP.RU", "kp.ru", "АиФ", "Аргументы и факты", "aif.ru", "МК", "Московский комсомолец", "mk.ru",
              "Лента.ру", "Lenta.ru", "Газета.Ru", "Life.ru", "Life", "Царьград", "Украина.ру", "ИноСМИ",
              "Sputnik Globe", "Sputnik", "Радио Sputnik", "TASS English"]
_names = "|".join(re.escape(n) for n in sorted(SITE_NAMES, key=len, reverse=True))
_TITLE_SUFFIX = re.compile(rf"\s+[|—–-]\s+(?:{_names})(?:\s+[\w.]+)?(?:,?\s*\d{{2}}\.\d{{2}}\.\d{{4}})?(?:\s*[|—–-].*)?$", re.I)
# "… РИА Новости Спорт, 23.09.2026" at the end of RIA-family descriptions
_LEAD_SUFFIX = re.compile(rf"\s*(?:{_names})(?:\s+[\w.]+){{0,2}},\s*\d{{2}}\.\d{{2}}\.\d{{4}}\.?\s*$", re.I)
_AUTHOR_IS_SITE = re.compile(rf"^(?:(?:{_names})(?:\s+[\w.]+){{0,2}}|[\w.-]+\.(?:ru|com|tv|su|net))$", re.I)
# Site-specific boilerplate: "… - Новости на Вести.ru", "Последние новости на сайте Вести: …"
_TITLE_TAIL = re.compile(r"\s+[-—–|]\s+(?:Новости на Вести\.?(?:ru)?|Вести\.?ru)\.?$", re.I)
_LEAD_HEAD = re.compile(r"^(?:Последние новости на сайте Вести:\s*|Парламентская газета\.\s*Новости:\s*[^.]{1,40}\.\s*)", re.I)
_LEAD_TAIL = re.compile(r"\s*(?:Актуальные события России и мира на сайте Вести\.?|Дата публикации:\s*\d\d\.\d\d\.\d{4}\.?)$", re.I)
# Leads that say nothing: "read more on the website" stubs (Tsargrad's twitter:description, among others).
_LEAD_STUB = re.compile(r"^(?:Подробнее|Читайте(?: также)?|Читать далее|Смотрите|Read more)(?:\s+на сайте)?(?:\s+[\w.«»\"-]+){0,3}[\s.…:!]*$", re.I)


def _meta(doc) -> tuple[dict, list[str]]:
    meta, tags = {}, []
    for m in doc.iter("meta"):
        key = (m.get("property") or m.get("name") or m.get("itemprop") or "").strip().lower()
        val = m.get("content")
        if not key or val is None:
            continue
        if key == "article:tag":
            tags.append(clean(val))
        meta.setdefault(key, val)
    return meta, tags


def _jsonld(doc) -> dict:
    """First JSON-LD object that looks like an article."""
    found = []
    for s in doc.xpath('//script[@type="application/ld+json"]'):
        raw = (s.text or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw, strict=False)
        except ValueError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            obj = stack.pop(0)
            if isinstance(obj, list):
                stack.extend(obj)
                continue
            if not isinstance(obj, dict):
                continue
            if "@graph" in obj:
                stack.extend(obj["@graph"] if isinstance(obj["@graph"], list) else [obj["@graph"]])
            t = obj.get("@type")
            types = {x.lower() for x in (t if isinstance(t, list) else [t]) if isinstance(x, str)}
            if types & ARTICLE_TYPES:
                found.append((0 if types & {"newsarticle", "article", "reportagenewsarticle"} else 1, obj))
    if not found:
        return {}
    found.sort(key=lambda x: x[0])
    return found[0][1]


def _author(ld: dict, meta: dict) -> str:
    a = ld.get("author")
    names = []
    for x in (a if isinstance(a, list) else [a]):
        if isinstance(x, dict) and x.get("name"):
            names.append(clean(x["name"]))
        elif isinstance(x, str):
            names.append(clean(x))
    names = [n for n in names if n and not n.startswith("http") and not _AUTHOR_IS_SITE.match(n)]
    if not names and meta.get("author") and not meta["author"].startswith("http"):
        names = [clean(meta["author"])]
    return ", ".join(dict.fromkeys(names))[:120]


def clean_title(t: str) -> str:
    t = clean(t)
    t = _TITLE_TAIL.sub("", t)
    t = _TITLE_SUFFIX.sub("", t)
    return t.strip(" |—–-")


def clean_lead(d: str) -> str:
    d = _LEAD_HEAD.sub("", _LEAD_SUFFIX.sub("", clean(d))).strip()
    d = _LEAD_TAIL.sub("", d).strip()
    if _LEAD_STUB.match(d):
        return ""
    d = re.sub(r"(?:\.{3}|…)[.…]*$", "…", d)          # "…." / "...." → "…"
    d = re.sub(r"(?<!\.)\.\.(?!\.)", ".", d)          # stray double full stops
    return d


def same_text(a: str, b: str) -> bool:
    """Equal apart from punctuation, spacing and case (a lead that only repeats the headline)."""
    def norm(x):
        return re.sub(r"\W+", " ", x).strip().lower()
    return norm(a) == norm(b)


def first_paragraph(body: str, title: str = "") -> str:
    """The opening paragraph of an article's text — in news writing, the lead. (Extracted texts often
    begin with the headline itself, which is skipped.)"""
    for para in body.split("\n"):
        para = clean(para)
        if len(para) >= 60 and not para.endswith(":") and not same_text(para, title):
            return para
    return ""


# Pop-up dialogs are never the article. Rossiya Segodnya's sites (RIA, InoSMI, Ukraina.ru…) hide their rules for
# commenters in one, and on InoSMI, whose texts come in many short blocks between banners, trafilatura took
# those rules for the article on about a quarter of its pages (or, once it had seen them often in one run,
# deduplicated them away and kept nothing), until December 2026.
_DIALOGS = ('//*[contains(concat(" ", normalize-space(@class), " "), " modal ") or @role="dialog" '
            'or @aria-modal="true"]')


def _without_dialogs(html: str, doc) -> str:
    dialogs = doc.xpath(_DIALOGS)
    for d in dialogs:
        if d.getparent() is not None:
            d.drop_tree()
    return lxml.html.tostring(doc, encoding="unicode") if dialogs else html


def body_text(html: str, url: str, ld: dict) -> str:
    text = ""
    if trafilatura is not None:
        try:
            text = trafilatura.extract(html, url=url, include_comments=False, include_tables=False,
                                       favor_precision=True, deduplicate=True) or ""
        except Exception as exc:  # trafilatura can choke on odd markup
            log.debug("trafilatura failed on %s: %s", url, exc)
    if len(text) < 200 and isinstance(ld.get("articleBody"), str):
        text = clean(ld["articleBody"])
    return text


def extract(html: str, url: str, headline: str = "meta") -> dict:
    """Metadata and body text from an article page.

    headline: "meta" takes the headline from og:title / twitter:title / JSON-LD (the usual case);
    "h1" takes the page's visible <h1>, for sites whose meta titles are written for search engines."""
    try:
        doc = lxml.html.document_fromstring(html)
    except (lxml.etree.ParserError, ValueError):
        return {}
    meta, tags = _meta(doc)
    ld = _jsonld(doc)

    title = meta.get("og:title") or meta.get("twitter:title") or ld.get("headline") or ""
    if headline == "h1":
        h1 = [clean(h.text_content()) for h in doc.xpath("//h1")]
        title = next((h for h in h1 if h), title)
    if not title:
        h1 = doc.xpath("//h1")
        title = h1[0].text_content() if h1 else (doc.findtext(".//title") or "")
    title = clean_title(title)
    # The outlet's own summary: the first description that says something other than the headline.
    descriptions = (meta.get("og:description"), meta.get("description"), meta.get("twitter:description"),
                    ld.get("description"))
    lead = next((d for d in (clean_lead(x) for x in descriptions if isinstance(x, str))
                 if d and not same_text(d, title)), "")

    published = None
    for cand in (meta.get("article:published_time"), ld.get("datePublished"), meta.get("datepublished"),
                 meta.get("mediator_published_time"), meta.get("pubdate"), meta.get("publish-date"),
                 meta.get("analytics:p_ts"), meta.get("dc.date")):
        published = parse_dt(cand)
        if published:
            break
    if not published:
        t = doc.xpath("//time[@datetime]")
        published = parse_dt(t[0].get("datetime")) if t else None
    modified = parse_dt(meta.get("article:modified_time") or ld.get("dateModified"))

    section = meta.get("article:section") or ld.get("articleSection") or meta.get("analytics:rubric") or ""
    if isinstance(section, list):
        section = section[0] if section else ""
    if not tags:
        kw = meta.get("news_keywords") or meta.get("keywords") or meta.get("analytics:tags") or ""
        if isinstance(ld.get("keywords"), list):
            tags = [clean(k) for k in ld["keywords"]]
        else:
            tags = [clean(k) for k in re.split(r"[,;]", kw)]
    tags = [t for t in dict.fromkeys(tags) if t and len(t) < 60][:8]

    body = body_text(_without_dialogs(html, doc), url, ld)  # (the last use of doc: it is changed)
    return {
        "title": title,
        "lead": lead or clean_lead(first_paragraph(body, title)),  # no summary of its own: the opening paragraph
        "published": published,
        "modified": modified,
        "section": clean(section)[:60],
        "tags": tags,
        "author": _author(ld, meta),
        "body": body,
    }


def published_from_url(url: str) -> datetime | None:
    """Last resort: dates embedded in URLs (ria.ru/20260923/…, mk.ru/…/2026/09/23/…)."""
    m = re.search(r"/(20\d{2})(\d{2})(\d{2})/", url) or re.search(r"/(20\d{2})/(\d{2})/(\d{2})/", url)
    if m:
        return parse_dt(f"{m.group(1)}-{m.group(2)}-{m.group(3)}T12:00:00+03:00")
    return None
