# Woland — a chronicle of the Russian state press

> *«Рукописи не горят.»* — Manuscripts don't burn.

Woland reads the Russian state and pro-Kremlin press every day, from **1 September 2026** onwards, and keeps
a searchable, citable record of what it published: every headline, its lead, when it appeared, and which
propaganda framings its words match. It is made for researchers, journalists and activists, and runs entirely on
GitHub: GitHub Actions collects, the repository stores, GitHub Pages publishes.

The website has seven chapters (and an interface in English, Finnish and Swedish):

| | Page | What it shows |
|---|---|---|
| I | **Today** — *Black Magic and Its Exposure* | the last completed day: its volume, which framings its articles matched and how that compares with the previous weeks (beside the usual share), which outlets were not collected, words suddenly rising in headlines (grouped into events), who published what |
| II | **Narratives** — *There Were Doings at Griboyedov's* | one framing or topic over time, on completed days: overall (with the articles and outlets behind every share), by type of outlet, at home vs. abroad, by outlet, outlet × day heatmap (not collected ≠ no articles), optionally only the outlets collected every day; recent examples, the exact patterns and how many of a sample of matches fit the definition |
| III | **Archive** — *Manuscripts Don't Burn* | full-text search over every headline and lead (all word forms; English queries also hit the machine translations of Russian headlines and leads, and either spelling of place names), active filters as chips, timeline, per-outlet counts, CSV export |
| IV | **Outlets** — *Satan's Great Ball* | the 23 outlets: owner, language, EU-blocking status, how Woland reads them, what is known about gaps, headline-only records, what they lean on, collection day by day, the log of collection runs |
| V | **Analysis** — *Sturgeon of the Second Freshness* | over the last 7 or 30 completed days, or all of them: who the headlines quote (people, institutions, unnamed "experts", other outlets) and with which verb; how much each outlet leans on unnamed sources, and which outlets pass on Telegram channels and hardline outlets; which Western outlets Russian headlines cite, on what and with which framings; the stories that four or more outlets ran on the same day, who ran each first and how long the others took; the countries named, on a map, and crossed with the framings (with a Nordic and Baltic preset); the outlets' own tags and sections |
| VI | **Week** — *News from Yalta* | each completed Monday-to-Sunday week: the framings and topics that rose or fell against the four weeks before, the words that rose most, the stories the most outlets ran, who was quoted and which countries were named, how the outlets writing for readers abroad differ from those writing at home, what was not collected; the alerts (framings and countries far above usual on one day); and the Atom feeds that let readers follow Woland in a feed reader |
| ❦ | **Stories** — *The Thread of the Story* (`story.html`) | the same story followed across days: when it began, which outlets picked it up and when, its framings day by day, and one headline for each day |
| ❦ | **People** — *Persons of the Play* (`person.html`) | the people Russian headlines name most: how much each is named, the verbs that introduce their words, which outlets quote them, and the framings and topics around them |
| ❦ | **Reading list** — *The Manuscript Drawer* (`reading.html`) | articles the reader saved anywhere on the site, with notes, in one or more lists; exported with citations as Markdown, CSV or BibTeX. Kept in the reader's own browser and sent nowhere |
| ❦ | **Method** — *Epilogue* | methodology, limitations, citation, data access, legal notes, the full lexicon |

**Feeds.** Every framing and topic, outlet, country named, the Nordic and Baltic countries together (`feeds/region/nordic-baltic.xml`) and saved search (`config/feeds.yaml`) has an Atom feed
(`feeds/<kind>/<id>.xml` on the site) of its newest 40 articles of the last seven days, with English machine
translations and a link to the Internet Archive's copy; the weekly brief has one too (`feeds/brief.xml`), and so do the
alerts (`feeds/alerts.xml`), which posts only when a framing or a country rises far above its usual level. Every feed
link opens a feed builder (`site/assets/js/feeds.js`) that shows and copies a feed's address and offers OPML lists
(`feeds/opml/<group>.opml`: every feed, all framings, topics, outlets, each outlet group, countries, the Nordic
and Baltic countries, saved searches) to subscribe to a whole group at once; `data/feeds.json` catalogues them.

**Machine-written items.** Items an outlet itself labels machine-written (Tsargrad's byline "Регионы Нейросеть",
61% of its items since 9 September 2026; `machine` in `config/outlets.yaml`) stay in the archive, marked, but are
left out of every count, share, feed and analysis.

Every article can be opened in the original, in the Internet Archive (important: many of these sites are
blocked in the EU) and cited in APA, Chicago or BibTeX, with a content fingerprint; its *Details* show how Woland
obtained it and which words made it count under a framing.

---

## Setting it up on GitHub (about ten minutes)

1. **Create a public repository** on GitHub, for example `woland` (GitHub Pages is free for public repositories).
2. **Push this folder** to it:
   ```bash
   git remote add origin https://github.com/<you>/woland.git
   git push -u origin main
   ```
3. In the repository, go to **Settings → Pages** and set **Source: GitHub Actions**.
4. Go to **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, and save.
5. Open the **Actions** tab, pick **Nightly collection** and press **Run workflow**. The repository already
   holds everything collected since 1 September 2026, so this first run only fills the gaps (Sputnik, which
   Finnish networks block, was to be collected from GitHub's servers, but on 27 September 2026 it did not
   answer them either: see `TODO.md`). In a fresh fork
   without `data/`, the first run fills in everything; that takes a few hours (it stops itself after four and
   a half and the next run carries on where it left off). When it finishes, it publishes the site.
6. The site appears at `https://<you>.github.io/woland/`. Run **Check outlets** once to see, from GitHub's
   servers, which outlets can be read.

From then on everything is automatic:

| Workflow | When | What |
|---|---|---|
| `collect.yml` — Nightly collection | 04:17 Moscow time | collects the previous day, looks again at the past week, repairs any older gap back to the start date, commits `data/`, checks it, rebuilds and publishes the site |
| `poll.yml` — Hourly feeds | every hour or so | reads the feeds that only hold a few hours of news (TASS, TASS English, Rossiyskaya Gazeta, Zvezda, the Kremlin); scheduled every 15 minutes because GitHub starts scheduled jobs late or drops them, a run skips its turn when the feeds were read less than 40 minutes before |
| `deploy.yml` — Build and publish | after the nightly run, and when code changes | builds `_site/` and deploys it to Pages |
| `test.yml` — Tests | on every push | the test-suite (see *Tests* below) |
| `check.yml` — Check outlets | Mondays, by hand, and when the check changes | can every outlet still be read from GitHub's servers? A table in the run summary, kept per outlet in `data/state/check.json` (for feed-only outlets also: do their pages, `robots.txt` and sitemap still refuse?); the run fails if an outlet is broken |

Optionally, a dead man's switch: create a check at a monitoring service such as
[healthchecks.io](https://healthchecks.io) (free) with a daily period, and store its ping URL as the repository
secret `HEALTHCHECKS_PING_URL` (**Settings → Secrets and variables → Actions**). The nightly run then pings it
when it ends (`…/fail` if collection or publishing failed), and the service warns you when a night fails or no
run comes at all. Without the secret nothing is sent.

> GitHub suspends scheduled workflows in repositories with no activity for 60 days. Woland commits data every
> day, which counts as activity, but if collection ever stops, re-enable the workflows from the Actions tab.

## How it works

```
  outlets' sitemaps, feeds, date archives
                 │  discover URLs for each Moscow day
                 ▼
  article pages ──► headline, lead, time, section, tags, author, body text
                 │  tag framings (headline, lead, body) · translate Russian headlines and leads offline
                 ▼
  data/articles/YYYY/MM/DD/<outlet>.jsonl        ← committed to the repository every night
                 │  python -m woland build
                 ▼
  _site/: pages + daily digests + time series + a static full-text index  ──►  GitHub Pages
```

* **Collection** (`woland/collect.py`, `discover.py`, `extract.py`) — per outlet, URLs come from date-based
  sitemaps, sitemap indexes, date archive and "show more" listing pages or feeds (`config/outlets.yaml`); for
  older gaps also from the Internet Archive's list of captured pages. Each article page is then read from the
  outlet for its metadata and body. Woland identifies itself as `WolandMonitor`, obeys `robots.txt`, pauses
  between requests, backs off when a site says it is being asked too often, and **never** tries to get around
  bot checks or CAPTCHAs: TASS's Russian service, which refuses automated readers, is read through its own
  public feeds only (with most full texts since 30 September 2026), and so is the Kremlin, whose feed carries the
  full texts.
* **Framings** (`config/lexicon.yaml`, `woland/lexicon.py`) — 24 propaganda framings and 22 neutral topics, each
  a list of Russian and English word patterns (`нацист*`, `киевск* режим*`, `сво`). A pattern can count only
  *with* a context (`теракт*` only next to words about Ukraine and the war) or *not* inside given phrases
  (`вброс*` but not `вброс* бюллетен*`). Headlines and leads are matched at build time, so lexicon edits apply to
  the whole archive; full-text matches are recorded when an article is collected, with a short snippet as
  evidence. `site/assets/js/lexicon.js` applies the same rules in the browser to show which words matched. A
  random sample of each framing's matches was read in September 2026: [`docs/lexicon-audit.md`](docs/lexicon-audit.md).
* **DISARM** (`config/disarm.yaml`, `woland/disarm.py`) — each framing is mapped (`disarm` in the lexicon) to the
  [DISARM](https://www.disarm.foundation/) Red Framework techniques Woland reads it as, *direct* or *partial*; the
  names and tactics are kept once, in `config/disarm.yaml`, with the date and a fingerprint of the DISARM index
  they were read from. The mapping is Woland's analytical reading, not DISARM's. Framing pages show the
  techniques, and every build writes `exports/disarm-layer-7d.json` and `-30d.json` (DISARM Navigator layers,
  domain `DISARM`, scored by the percentage of the period's articles that matched a framing mapped to each
  technique) and `exports/weekly-stix.json` (a STIX 2.1 bundle for the latest completed week: Woland as an
  identity, one attack-pattern per technique seen, and a report carrying the counts; UUIDv5 ids, so rebuilds give
  the same file). Counts are pattern matches, not evidence of an operation.
* **Translation** (`woland/translate.py`, `woland/glossary.py`) — Russian headlines, leads and the snippets of
  body matches are translated to English offline, sentence by sentence, with the open Argos Translate / OPUS-MT
  model through CTranslate2. No API keys, no cost. Names and terms the model gets wrong (Witkoff, Kallas, the SVO)
  are corrected by `config/glossary.yaml` when the site is built; `data/` keeps the model's own output.
* **Rising words** (`woland/build.py`, `woland/textproc.py`) — headline words grouped by dictionary form
  (pymorphy3 for Russian, Snowball stems otherwise) and, when they share most of their headlines or were first
  used in the same one, into one event.
* **Analysis** (`woland/analysis.py`, `config/countries.yaml`) — speakers found by headline patterns ("Песков: …",
  "Лавров заявил…", "… – Lavrov") and sorted with pymorphy3; stories grouped by tf-idf similarity of each day's
  English headlines and leads (machine translations for Russian ones); countries from a word list matched in every
  grammatical form; the outlets' own tags as stored. Computed at build time for the Analysis page.
* **Stories across days** (`woland/storylines.py`) — each day's groups of similar headlines are joined to the
  running story they share enough distinctive words with, allowing up to three days' silence. A story gets a page
  after 3 days and 30 articles; ones made of near-identical daily reports (shoot-down counts, airport closures)
  are marked as routine. Joining is by words, so a story can break in two or run on as a recurring subject.
* **People and the Western press** (`woland/people.py`, `config/people.yaml`; `woland/western.py`,
  `config/western_press.yaml`) — kept lists of the names and spellings that count. A person is *quoted* only where
  the headline names them as the speaker; a Western outlet is *cited* only where the headline gives it as the source.
* **Events** (`config/events.yaml`, `woland/events.py`) — a short list of dated events, each with a source, marked
  on the charts so that a peak can be read against what happened. It explains nothing by itself.
* **Alerts** (`woland/alerts.py`) — a framing at twice, or a country at three times, what its share of the 28 days
  before would give, with a minimum number of articles and well beyond chance; then silent for a week unless it
  doubles again. Only completed days raise alerts.
* **The site** (`site/`, `woland/build.py`) — plain HTML, CSS and JavaScript modules; no framework, no build
  tool. Search runs in the browser against a static inverted index sharded by month and by word, so only a
  few small gzip files are downloaded per query. Unchanged months are cached between builds, and within the last two months unchanged days, so the nightly build works out only the week it collected again.
  The Today page is written with the latest complete day's summary already in it (`woland/prerender.py`), and
  every page carries a title, description and preview picture (`site/assets/img/og-card.png`, made by
  `tools/og_card.py`), so that link previews, search engines and web archives see more than "Consulting the
  archive".

## Running it on your own computer

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip
.venv/bin/python -m woland collect --catch-up 2     # the last few days
.venv/bin/python -m woland build                    # → _site/
python -m http.server 8000 --directory _site         # open http://localhost:8000
```

Other commands: `backfill 2026-09-01 2026-09-10` (a date range; add `--wayback` for the Internet Archive sources),
`poll`, `translate`, `probe ria --date 2026-09-23` (tries one outlet and prints what would be stored), `check`
(discovers yesterday's articles for every outlet and reads a few: a health table) and `mtcheck` (what the
translation glossary corrects, and translations of its names that still look wrong), `sample enemies-within --seed 3`
(a random sample of a framing's matches to read, as in `docs/lexicon-audit.md`) and `reindex` (rebuilds the URL
index). `--outlets ria,tass --limit 20` narrows any run. Collection runs may work side by side on different
outlets (state files are merged per outlet and day, not overwritten), and runs that pushed data at the same time
merge record by record once the merge driver is set up in the clone (the workflows do it in
`.github/commit-data.sh`): `git config merge.woland.driver "python -m woland merge %O %A %B %P"`
(see `woland/merge.py` and `.gitattributes`).

### Tests

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest -q                       # everything offline; Node.js is needed for the site tests
WOLAND_LIVE=1 .venv/bin/python -m pytest -m live -q # also read every outlet for real
```

* `tests/test_discovery.py` — listings, paged feeds, feeds failing beside others, sitemap indexes and Internet Archive lookups, against canned pages
* `tests/test_collect.py` — what is kept or rejected, saving progress, merging state, which days are planned, what
  is translated (sentence by sentence; texts cut off mid-sentence)
* `tests/test_site.py` — builds a small site and runs the website's own search and citation code on it in Node
  (word forms, `*`, `-`, `OR`, filters, English queries over corrected translations and either spelling, unique
  BibTeX keys, record ids), checks completed days and coverage codes; checks that every interface string exists in
  English, Finnish and Swedish and that every JavaScript module parses
* `tests/test_storylines.py`, `test_people_and_west.py`, `test_alerts_and_events.py` — joining stories across days,
  who counts as quoted or cited, when an alert is raised, and that the kept lists are well-formed
* `tests/test_data.py` — every record in `data/` is well-formed, filed under the right day and outlet, and unique
* `tests/test_merge.py` — the merge driver for data files, down to a real `git rebase` of two runs that wrote the
  same day file, coverage and URL index
* `tests/test_woland.py` — dates, lexicon (contexts, exclusions, and the same matches in Python and the browser),
  the translation glossary, rising-word lemmas, extraction, tokeniser parity between Python and the browser, a build
* `tests/test_live.py` — the real outlets (off unless `WOLAND_LIVE=1`)

**In the EU:** internet providers block many of these domains at the DNS level under the sanctions broadcasting
ban. For local testing you can set `WOLAND_DOH=1`, which resolves names through Cloudflare's DNS-over-HTTPS.
GitHub's runners are in the United States and do not need it. Consider whether this is appropriate for your
own situation.

## Configuration

* **Outlets** — `config/outlets.yaml`. Every source type and option is explained at the top of the file.
  To add an outlet, copy an entry with a similar site structure, then check it with
  `python -m woland probe <id> --date <yesterday>` and `python -m woland check --outlets <id>`.
* **Lexicon** — `config/lexicon.yaml` (the syntax, contexts and exclusions are explained at its top). Headline
  and lead matches are recomputed for the whole archive at the next build. Body-text matches cannot be recomputed
  for new patterns (the text is not stored); removed or narrowed patterns are dropped automatically because stored
  snippets are re-checked. After changing a framing, read a fresh sample of its matches and update its `checked`
  entry (see `docs/lexicon-audit.md`).
* **Translation glossary** — `config/glossary.yaml`: a Russian name or term, what the model writes instead, and
  the right English. Applied at the next build; check with `python -m woland mtcheck`.
* **Countries** — `config/countries.yaml`: the words that count as naming each country on the Analysis page
  (names, adjectives, peoples, capitals), with the case rules explained at its top. Applied at the next build.
* **People** and **Western press** — `config/people.yaml`, `config/western_press.yaml`: who has a page and which
  outlets count as Western, with every spelling. Applied at the next build.
* **Events** — `config/events.yaml`: date, kind, wording in English, Finnish and Swedish, and a source. Keep it
  short; add an event when it is plainly large enough to move the charts.
* **Outlet notes** — the optional `note` of an outlet in `config/outlets.yaml` (in English, Finnish and Swedish)
  is shown on the Outlets page: what readers should know about its coverage.
* **Start date** — `WOLAND_START` (default `2026-09-01`).
* **Search window** — GitHub Pages sites must stay under 1 GB. The search index is published for the latest
  `WOLAND_SEARCH_MONTHS` months (default 18, roughly 40 MB a month); daily digests and charts always cover
  everything, and all articles remain in `data/`.

## Data

`data/articles/YYYY/MM/DD/<outlet>.jsonl`, one article per line:

| field | meaning |
|---|---|
| `id` | stable id, `<outlet>:<hash of URL>` |
| `o`, `u` | outlet id, URL |
| `p`, `m` | published / modified (ISO 8601, Moscow time) |
| `t`, `te` | headline as published; English machine translation (Russian outlets) |
| `d`, `de` | lead: the outlet's own summary or, where it gives none (or only a "read more" stub), the article's opening paragraph; at most 240 characters; its English machine translation (Russian outlets) |
| `s`, `g`, `a` | section, tags (≤ 8), author |
| `w` | words in the body text (0 = the body could not be read) |
| `h` | content fingerprint: first 16 hex digits of SHA-256 over the normalised text |
| `r` | when Woland retrieved it (UTC) |
| `kb`, `kbe` | framings found **only** in the body text, each with a snippet of ≤ ~170 characters; the snippets' English machine translations, by framing (Russian outlets) |
| `mt` | the machine-translation model that made the record's translations (`argos-ru_en-1.9`); records translated before 27 November 2026 lack it (the same model, as far as the repository's history shows) |
| `via` | `page` (article page read) or `feed` (from the outlet's own feed, sitemap or listing only: for feed-only outlets always; for the others a *headline-only* record, kept when the page could not be read and completed by a later run) |
| `ar` | only when the page was read from the Internet Archive's copy because the outlet did not answer Woland: the time of that capture, `YYYYMMDDhhmmss` UTC (the copy is at `https://web.archive.org/web/<ar>/<u>`) |
| `ls`, `rv` | headline rewrites seen in the listings: per listing (`rss`, `sitemap`, `html`) the headline it first showed (`""` where it is `t`), and each rewrite `{at, via, t, te}`, oldest first; `t` stays as first published |
| `va`, `vs` | only when the outlet took the page down: when it was first found missing (UTC) and the status it answered (404 or 410) two nights in a row (`python -m woland recheck`, a sample of the last week's pages each night) |

**Parquet.** Each month is also built into `data/parquet/woland-YYYY-MM.parquet` on the site (`woland/parquet.py`):
one row per stored article, with its outlet and group, times, headline and its translation, section, tags,
author, whether the page was read, whether the outlet labels it machine-written, the framings, topics and countries
matched, the speaker its headline quotes, and the Internet Archive capture read, if any (leads stay in the JSONL
files: they would make the snapshots two and a half times larger). `data/parquet/manifest.json`
lists the files (rows, size, SHA-256) and documents the columns; unknown values are null. The Query Lab
(`lab.html`) runs SQL over them in the browser with DuckDB-Wasm, fetched from jsDelivr only when a query is run;
locally, `duckdb.sql("SELECT outlet, count(*) FROM 'woland-2026-11.parquet' GROUP BY 1")` does the same.

`data/state/coverage.json` records, for every outlet and day, how many articles were stored, how many the
outlet's own listings announced, how many are still headline only (`h`), and whether the day is complete.
`data/state/runs.json` keeps the latest run summaries (`rolled_over` lists a polled outlet's feeds none of whose
articles had been stored before: the feed may have moved past articles published since the last reading, and
the run shows a warning), `data/state/check.json` the latest outlet check. `data/state/urls/<outlet>.txt` lists every URL stored (a
key and its day), so that an article is stored once even if its site re-dates it months later. An article is always filed under the Moscow day it was published, even when it turned up
while another day was being collected. The repository grows by roughly 2–3 MB of compressed history a day; after a year or two,
consider moving older years to a release archive: `python tools/export_quarter.py 2026-Q4` packs a quarter's day
files, with the lexicon, the glossary and the audit, into a reproducible `.tar.gz` with SHA-256 checksums.

The published site is limited by GitHub Pages to 1 GB, and each month's search index takes about 90–100 MB of it
(autumn 2026). `python -m woland budget _site` lists what takes the room and how many more months fit; the deploy
workflow runs it after every build, warns above 700 MB and stops above 920 MB, before Pages would refuse the site.
`WOLAND_SEARCH_MONTHS` (18 by default) sets how many months stay searchable.

## Limitations

* Framing detection is lexical: the site reports *pattern matches*. Articles quoting, reporting or rebutting a
  claim are counted too — every number links to the articles, and each article shows the words that matched. In a
  check of 25 random matches per framing (three rounds, the last on 28 September 2026), 545 of 600 fit the
  definitions, from 14 of 25 ("Western fakes") to 25 of 25 (`docs/lexicon-audit.md`); that check still needs a
  specialist's review. `python -m woland sample <framing>` draws a fresh sample to read.
* There is no detector of *temniki* (editorial directives) on the site. `python -m woland phrases --day <day>`
  lists, for a researcher to read, rare phrases (3–5 words, stemmed, unseen in the 30 days before) that four or more
  Russian outlets used within six hours in articles of three or more stories (`woland/phrases.py`). Tried on
  October–November 2026 it lists a few hundred a day, nearly all ordinary coverage of one event or one quoted
  statement ("резиденция «Цилинь Шаньчжуан»", "Путин поблагодарил Си Цзиньпина за организацию"): shared wording
  is the norm in this press, so it is a place to start reading, not evidence of a directive.
* The current day, and the previous one until the nightly run has gathered it, are *still being collected*: the
  site leaves them out of comparisons and averages unless asked, and marks them where they are shown.
* TASS's Russian service is read from its own feeds only and starts on the day hourly reading began (24 September
  2026): its pages, sitemaps and even `robots.txt` answer 403, and the Internet Archive's copies are the same 403.
  Until 30 September 2026 only its main feed was read, which holds its latest 100 items (about three hours of a
  weekday); since then also the feed it publishes for news aggregators (its latest ~650 items, about half a day,
  with the full texts: everything but sport and science) and its sport section's, and from 10 October six more
  sections' (world, politics, society, economy, incidents, culture), which reach back further than the main feed.
  GitHub starts the hourly job late or not at all when it is busy (about every six hours in late September 2026),
  and since 8 October the feed for news aggregators has often refused Woland, so hours were lost: the Outlets page
  lists them, found as silences of more than 45 minutes between stored items (`gaps` in `outlets.yaml`). TASS's
  English service (tass.com) is complete.
* Gazeta.ru sends every visitor through an optional Sber ID sign-in first. Woland holds the cookie that the
  page's own script gives every visitor who is not signed in (`cookies` in `outlets.yaml`) — it declines to sign
  in, like any anonymous reader — and reads the pages in full.
* Zvezda and Komsomolskaya Pravda keep only a day or two in their own listings, so early September 2026 was
  filled in from the Internet Archive's captures (about 70% of Zvezda's and 60% of KP's online news).
  AiF's sitemaps are regenerated only now and then; its paged news list covers the days in between.
* Nothing found is thrown away: when a page cannot be read (the site refuses, asks Woland to slow down, or the
  night's time runs out), the article is kept as its listing or feed describes it — headline, lead if any, time —
  marked *headline only* on the site, and its day stays open so that later runs read the page and complete it.
  MK (which allows about 15 pages a minute; a run spends at most 90 minutes on it) and Rossiyskaya Gazeta (whose
  Qrator shield answers bursts with a CAPTCHA, which Woland never solves; it only slows down) are completed this
  way over several nights.
* Regnum's pages answer 403 to automated readers, and the Internet Archive only has error pages for its news; its
  feed refuses Finnish networks but answered GitHub's servers on 29 September 2026, so like TASS it is read from
  its feed only (headlines and leads) since then. Sputnik is blocked from Finnish networks and has not
  answered GitHub's servers either since 27 September 2026. MK, which answers from Finland, did not answer them
  from 27 to 29 September 2026, and has answered on most nights since, though not on every one. A site that does not
  answer is left alone for a quarter of an hour after three failed connections, so that it does not hold up the
  run, and meanwhile the articles the Internet Archive has captured are read from its copies (about 95% of MK's, a
  day or two late; some 15–30 of Sputnik's a day), each marked so in its details and citation. Other sites may
  start blocking; `check.yml` and the Outlets page show it.
* Machine translations are serviceable, not authoritative.

What is still open — data gaps, planned fixes, reviews that need a person — is listed in [`TODO.md`](TODO.md).

## Citing Woland datasets

Cite an article by its page, with the citation the site gives under *Cite*. Cite a body of data by a **quarterly
data release**: on the 2nd of January, April, July and October, `.github/workflows/quarterly-release.yml`
publishes the quarter just over as a GitHub Release tagged `data-YYYY-Q#`, once every one of its days is
collected in full. The release carries the quarter's day files with the lexicon, glossary and audit they were
tagged with (`woland-articles-YYYY-Q#.tar.gz`, reproducible byte for byte), its monthly Parquet snapshots, and
`SHA256SUMS`. A release is never replaced. `python tools/quarterly_release.py 2026-Q4 --site _site` builds the
same files locally; running the workflow by hand defaults to a dry run that only keeps them as an artifact.

For a DOI, the maintainer switches on Zenodo's GitHub integration once (zenodo.org → Account → GitHub → enable
Savvyboi/Woland). Zenodo then archives every published release, as the repository stood at its tag, with the
metadata in `.zenodo.json`, and gives the release a DOI (and the series a concept DOI that always points to
the latest). Then replace this line with the badge Zenodo offers:

<!-- [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX) -->

> Woland: a chronicle of the Russian state press, data release 2026-Q4. https://github.com/Savvyboi/Woland/releases/tag/data-2026-Q4 (or its DOI).

## Reporting a miscount or a mistranslation

Two issue forms take the reports that improve Woland most: **Framing counted wrongly** (an article counted
under a framing it does not fit, or missed) and **Translation correction** (a name or term the machine
translation gets wrong, for `config/glossary.yaml`). Open them from the repository's *Issues → New issue*.

## Legal and ethical notes

Several of these outlets fall under the EU broadcasting ban (Council Regulation (EU) 833/2014, art. 2f).
Woland stores and shows headlines, short leads and short snippets, with links, in order to analyse and
document them; it does not republish articles. This is not legal advice — if you run or reuse Woland in the
EU, check the rules that apply to you. Headlines and excerpts remain the property of their publishers.

## Licences and credits

* Code: MIT (see `LICENSE`). Woland's own data (structure, translations, tagging): CC BY 4.0.
* Epigraphs and chapter titles: Mikhail Bulgakov, *The Master and Margarita*.
* Translation model: [Argos Translate](https://github.com/argosopentech/argos-translate) (MIT), trained on OPUS data.
* Typefaces: Cormorant Garamond, PT Serif, PT Sans and PT Mono (SIL Open Font License), via Google Fonts.
