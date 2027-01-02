# Woland — to do

Open work for future sessions, most urgent first. State of the archive when this list was last updated
(10 October 2026, night): 262,268 articles from 23 outlets, 1 September – 9 October 2026.

| Outlet | Articles | Note |
|---|---:|---|
| RIA, RT (both), Izvestia, Vesti, Lenta, Life, Gazeta.ru, AiF, Parlamentskaya Gazeta, TASS English, Tsargrad, Ukraina.ru, InoSMI, Rossiyskaya Gazeta, the Kremlin (both) | | complete from their own sitemaps and listings |
| MK | 21,269 | did not answer GitHub 27–29 September and on 2, 3, 6 and 9 October: read from the Internet Archive's copies those nights (4,608 records); answers on the other nights; no headline-only records left |
| KP | 11,013 | early September: only what the Internet Archive captured (~60% of online news) |
| Zvezda | 3,367 | early September and 21–23 September from the Internet Archive (~70% of early September) |
| TASS (Russian) | 13,483 | feeds only, from 24 September; hours lost are listed on the Outlets page; its fullest feed refuses GitHub more often than not since 8 October (§1) |
| Sputnik | 791 | answers neither Finland nor GitHub: some 15–30 a day from the Internet Archive's copies |
| Regnum | 2,387 | feed only since 29 September, ~210 a day; its pages answered GitHub in the check of 5 October (§2) |

## 1. Collection on GitHub (watch the next runs)

- [ ] **Tsargrad refuses GitHub's servers after a few pages** (from 17 November 2026): its article pages answer
      403 after 4–280 pages a night ("refused after … pages (403)" in `runs.json`), and once (22 November) its
      sitemap did too. Stored a day: ~1,000 until 15 November, 140–250 on 16–20 November, 0–55 since. A check
      of two pages (23 November) still succeeded. On 25 November it was slowed down like MK (`rate: 3.0`,
      `parallel: 1`, `budget: 60`), and, decided by the user (its news is public), pages it refuses are read
      from the Internet Archive's copy nearest the listed time (`archive_if_refused`; after three refusals in
      a row only the Archive is asked that night); its note says so. Not yet known: how much of tsargrad.tv the
      Archive captures (its CDX index timed out on a prefix query for a day of /news/). Watch `ar` records
      and the daily counts for 16 November onwards.
- [ ] **Izvestia's sitemap index answers GitHub 403 every other night or so** (16, 18–20, 22 and 25 November
      2026); the nights it answers, the week is read back (21 November: 2,049 articles), so no day is lost yet.
      If it stops answering for a week, look for another listing.
- [ ] **Komsomolskaya Pravda shows GitHub a bot check since 8 December 2026** (also on 5 December): every address,
      robots.txt included, answers 200 with a spinner and a script (read from GitHub on 22 December). Woland took
      it for an empty sitemap, so two weeks without KP went unreported; now it is reported ("bot check"). No way
      round it is tried (ground rules). Reading the Internet Archive's copies instead (agreed by the user on 23
      December) was tried from GitHub that night and gives nothing: its index lists 33 KP news items captured
      from 8 to 22 December (22 on the 14th), and none of the 18 copies opened was an article (KP's CAPTCHA page,
      its bot check, or no copy); a copy of 6 December was a normal page. So the Archive is shut out as well.
      Check again now and then whether KP, or the Archive's new copies, answer with articles.
- [ ] The weekly outlet check failed nearly every week because Sputnik never answers. Since 22 December 2026 outlets
      marked `known_unreachable` (Sputnik, KP) are tried and listed but do not fail it: a failure is news again.
      Take the mark off when one answers.

Done on 18 October – 25 November:
- **RT English** from its new address (rt-english.com): 13–17 October were filled by the next nightly runs
  (20–41 articles a day, as before).
- **Argumenty i Fakty's times** were checked on 25 November against its own feed: the stored times match its
  feed to the second (`pubDate`, Moscow time), so its articles that look 1–3 hours early in "Who goes first"
  are early by AiF's own clock, not by a time-zone error in Woland. (Its night output is unusually large:
  5–6 a.m. Moscow time is one of its busiest hours.)
- [ ] **TASS's feed for news aggregators refuses GitHub more often than not** (since 8 October). It failed
      unreported on 7–8 October (readings found ~170 items in TASS's feeds instead of ~800, because a source
      only reported an error when *all* its feeds failed; fixed on 9 October, `SourcePartial` in `discover.py`).
      Reported since: `rss/yandex.xml` answered 403 in 3 of the 5 readings of 9 October (the nightly run, 16:31
      and 21:12 UTC) while the main and sport feeds answered, and ~7 hours were lost (12:32–17:57 and
      20:08–21:40 Moscow time: 818 articles that day against ~1,200; from 12:30 to 18:00 only 46, 35 of them
      sport, against 447 on 7 October). On 10 October every TASS feed answered 403 to Finland. From 10 October
      six section feeds are read as well (world, politics, society, economy, incidents, culture: 87% of what
      was lost on 9 October). The first reading with them (00:59 UTC on 10 October; every feed answered GitHub)
      recovered 324 articles of 9 October back to 12:46 Moscow time, fifteen hours before it, 236 of them in
      the hours lost: 9 October now has 1,142 articles and no hours listed as lost. Watch the next runs: how
      far back do the section feeds reach, and do they keep answering? Their items come without the full text
      unless the aggregator feed answers within about twelve hours (framings in headline and lead only). The
      army, space and regional sections have no feed of their own that Woland knows of (an unknown
      `sections=` id gives the main feed).
- [ ] **Hourly feeds run every three to seven hours** (4–6 polls a day, 30 September – 9 October). Decided on 28
      September: no outside trigger; reconsider now that TASS's fullest feed refuses (above): with only the main
      feed's three hours, TASS loses hours at every longer interval. The decision is the user's.
- [ ] **Sputnik: the Internet Archive stopped capturing it on 13 October** (CDX for October: 27–52 articles a
      day on 1–12 October, 11 on the 13th, 0–4 since), so Woland, which reads only the Archive's copies, has
      next to nothing from then on; its note says so. Checked from GitHub on 18 October: sputnikglobe.com
      answered a runner's first two or three requests (feed, sitemap) and then timed out on every connection
      from it, curl and Python alike. That is a site shutting out automated readers, so no way round it is
      tried (ground rules). Watch whether the Archive resumes.
- [ ] MK did not answer GitHub on the night of 17 October (16 October: 121 articles of ~550); it answered
      again at 01:00 UTC on 18 October, and the next nightly run reads the week back.
- [ ] The nightly run (01:17 UTC) starts at 06:30–07:35 UTC and takes 70–100 minutes when MK answers (its
      90-minute cap dominates; 18 minutes on 9 October, when MK did not answer), the site build ~10 more: late
      runs cost nothing but a later site. Translating leads as well (from 9 October) made each outlet's reading
      ~40–70% longer (the runner's four processors are shared with the translation: Gazeta.ru 16 minutes
      instead of 10, RIA 18 instead of 15), which only matters on a night MK does not fill.

Done on 30 September – 9 October:
- **The changes of 29 September worked**: every nightly run and poll since has succeeded, the site was rebuilt
  after each nightly run, and `tests/test_data.py` passed each time.
- **MK answers GitHub** on most nights (not on 29 September, 2, 3 or 6 October, when its pages were read from the
  Internet Archive's copies): its note (en/fi/sv), the README and the Method page say so now. Its 5,253
  headline-only records were all completed by 8 October.
- AiF's feed, sitemap and news listing all answered 404 one night (30 September; nothing new from AiF that
  night) and its sitemap once answered 502 (5 October); the next nights caught up.

## 2. Data gaps

- [ ] **Regnum's pages answered GitHub** in the check of 5 October (article page, `robots.txt` and sitemap: 200;
      on 29 September all 403; from Finland still 403). If the next checks (Mondays) confirm it, decide whether
      to read its pages from GitHub as for the other outlets (`fetch: true`, `article`, a sitemap source): full
      texts, so framings in the body too, and a backfill of its sitemaps for September. Not decided: a site that
      answers is not refusing, but Finland is still refused.
- [ ] Regnum's feed holds ~250 items (about a day) and its leads end with "..." where the feed cuts them: they
      read well enough. A few items of 24 and 28 September came with the first reading; the Outlets page now
      says "since" the first of three days in a row with articles, and "a day" as the median of complete days.

## 3. Engineering

- [ ] **Repository size.** 1 September – 8 October is ~214 MB of JSONL on disk, ~50 MB packed in git; the lead
      translations of 9 October add about a fifth. At ~2 GB of JSONL a year, plan to move older years into
      release assets and keep `WOLAND_SEARCH_MONTHS` (default 18) under the Pages 1 GB limit.
- [ ] **Two runs writing at once** can merge (`woland/merge.py`), but all data-writing workflows share the
      `woland-data` concurrency group, so GitHub's own runs never do. If the polls are ever moved to a group of
      their own, one rare case is not handled: the same new article filed under two different days by the two
      runs (feed time and page time on either side of midnight) would be stored twice, and
      `tests/test_data.py` would say so after the nightly commit.

Done on 9 October: **leads and snippets are translated too** (`de`, `kbe`; the user's request): sentence by
sentence (whole leads lost a sentence in 36 of 180 two-sentence leads), with the little words left dangling
where a lead was cut off dropped and an ellipsis instead (the model otherwise finished such sentences itself:
"рассказал президент…" → "said the President of Russia"); in batches side by side (2.5 times faster). The
archive's 245,530 leads and 34,890 snippets were translated locally the same night; new records are
translated as they are collected, and `woland translate` (the nightly step) fills in what is missing.

## 4. Analysis and content (needs a person with the expertise)

- [ ] **Lexicon review.** Three rounds of reading 25 random matches per framing (27–28 September 2026, by an AI
      assistant): 545 of 600 fit — see `docs/lexicon-audit.md`, every excerpt and verdict in
      `docs/lexicon-audit-sample.csv`. It needs a specialist's second reading, and decisions on its "still to
      do" list: Trump's "fake news" and debunked domestic rumours under "Western fakes" (14 of 25), removals
      from the foreign-agent register, opposite and mirror claims under "Nuclear threats", whether the
      "genocide of the Soviet people" campaign is its own framing. `python -m woland sample <framing> --seed N`
      draws a fresh sample; after changing a framing, read one and update its `checked` entry. TASS's texts are
      matched since 30 September: its body matches were not part of the audited samples.
- [ ] **Translation glossary** (`config/glossary.yaml`, 26 entries): it now corrects leads and snippets too, and
      `python -m woland mtcheck` counts them. Run it now and then; names missing from the glossary have to be
      spotted in the translations. Added on 9 October: СФ, the Federation Council ("SF" in 28 of 40 headlines,
      once "FSB" in a snippet); and the model's "Previous article", which it writes now and then in place of a
      sentence's first words (113 headlines, 32 leads: "Сальдо: Киеву…" → "Previous articleKiev…"), is left out
      at build time — the words it replaced stay lost. Not added: "SC" for СК (it can be a sports complex,
      "СК «ЦСКА Арена»"); "В СФ России" rendered "In the Russian Federation" (2 headlines).
- [ ] **Finnish and Swedish** need a native speaker's check: `site/assets/js/i18n.js` and the FI/SV halves of
      `site/method.html` — including the paragraphs added on 25–26 September (sites that refuse automated
      readers, the Internet Archive, *headline only* records, where leads come from), the strings
      `article.listed` / `article.listed.title`, everything added on 27 September (the Method sections on
      matching, measures, machine translation, searching and citing; the strings for article details,
      citations, completed days, coverage, rising words, archive filters and the collection log; the outlet
      notes (`note` in `config/outlets.yaml`) and the context labels in `config/lexicon.yaml`), on 28
      September: `narratives.patterns.note` (the `~`), the Method page's sentence on the chance test for rising
      words, and the MK, Sputnik and TASS notes; on 29 September: TASS's new note, the Method page's TASS
      paragraph and coverage item, and the strings `today.cov.gaps`, `outlets.gaps`, `outlets.gaps.hint`,
      `outlets.gaps.day`; `article.video` and `article.video.title`; the notes of Izvestia, Tsargrad, KP and
      Regnum (and Regnum's shorter `about`); the Method page's sentence on Regnum; and on 9 October: MK's note,
      the sentence in TASS's note on its failing feed, the Method page's sentences on MK, on what is stored, machine translation and searching, the strings
      `archive.syntax`, `archive.scope.words`, `today.lede.rising.one`, `outlets.perday.hint`, `problem.*`,
      `title.*`, `nav.contents`, `nav.days`; "narratiiveja" and "narrativ" for "kehystyksiä" and "inramningar"
      in TASS's note and Method paragraph (the words the rest of the site uses); and on 10 October: the end of
      TASS's note (its section feeds) and the Method page's sentence on how rising words are grouped; and on 18
      October: the last sentence of Sputnik's note.
- [ ] **Legal**: most of these outlets fall under the EU broadcasting ban. Woland shows headlines, leads
      (≤ 240 characters) and snippets (≤ ~170) for analysis, and now their machine translations; the README
      flags this, but it is not legal advice.

## 5. Site

- [ ] **Stories, People, Western press, events, alerts and reading lists** (added 22 December 2026):
      - The Finnish and Swedish strings, the event texts in `config/events.yaml` and the new Method sections need a
        native speaker's review.
      - `config/events.yaml` is kept by hand and ends on 17 December 2026: add large events as they happen, each
        with a source.
      - The thresholds in `woland/alerts.py` were set on September and October 2026 (37 alerts in two months).
        Look at them again after a quarter.
      - Stories running for weeks (Merz, Bryansk, Hormuz) are recurring subjects joined by shared words; the page
        says so. A stricter rule split real stories too (tried on 22 December).
- [ ] **Analysis page (added 18 October 2026, the user's request).** Who speaks, stories and who goes first,
      countries, the outlets' own tags (`woland/analysis.py`, `site/assets/js/analysis.js`). Still to do:
      - **Keep the previous headline when an outlet rewrites one** (the user said yes on 18 October): a collection
        change (`store.py` keeps only the latest headline when a record is read again), so it waits until the
        RT English, Sputnik and MK work on collection is merged. Then a "rewritten headlines" view.
      - **Speakers** are found by patterns at the start of a headline (the end, in English): a quotation in the
        middle, in the lead, or after "по словам" is missed; two people with one surname are one (Dmitry and Daniil
        Medvedev); pymorphy3 takes some foreign surnames for common nouns ("Мадьяр", listed in `PERSON_RU`).
        A random sample of 50 speaking headlines should be read, as for the framings, before the figures are quoted.
      - **Stories** use tf-idf over English headlines and leads (`STORY_SIM` 0.3, read on 15 October: 354 stories
        in 5+ outlets, one wrong pair in the sample of four). The user agreed to heavier methods (sentence
        embeddings): try them if stories split or merge too often. Stories are found within one Moscow day.
      - **Argumenty i Fakty's times look early**: it "goes first" in 54% of its stories, yet for the 55 October
        headlines it shares word for word with TASS (which it copies) its time is earlier by a median 1.7 hours
        (mostly 1-3 h). Its listing dates (`text_box__date` in `outlets.yaml`) may not be Moscow time. Check one
        article's page against its listing before trusting "who goes first" for AiF (a collection fix).
      - **Build time**: the analyses add ~4 minutes to a month's build (September: 645 s against ~415 s), mostly the
        story grouping (~5 s a day); a daily build redoes only the current month.
      - **Size**: `analysis/voices/all.json` and `countries/all.json` keep a count per day for every speaker and
        country listed; after a year switch the "all" period to weekly counts.
      - The Finnish and Swedish strings and Method sections of the Analysis page need a native speaker's review.

- [ ] **Week page, feeds and machine-written items (added 25 November 2026, the user's request).**
      `write_brief` and `write_feeds` in `woland/build.py`, `woland/feeds.py`, `config/feeds.yaml`,
      `site/brief.html`, `site/assets/js/brief.js`; `machine` in `outlets.yaml` (Tsargrad's "Регионы Нейросеть").
      Still to do:
      - The Finnish and Swedish strings (`brief.*`, `article.machine*`, `outlets.machine`, `outlets.feed`,
        `narratives.feed`, `nav.brief`, `title.brief`, `jump.brief`), Tsargrad's new note and the Method page's
        sections on machine-written items and on the brief and feeds need a native speaker's review.
      - Other outlets may publish machine-written items without labelling them (template weather, exchange
        rates, road accidents): only a labelled byline is recognised.
      - Saved searches are a short list; add readers' requests to `config/feeds.yaml`.
      - The feeds are rebuilt with the site after the nightly run only, not after the hourly feed readings.

- [ ] **Load time** (measured 28 September from Finland on the live site; sizes compressed): Today ~104 KB and
      loaded in ~1.2 s, Narratives ~145 KB, Outlets ~70 KB. (Narratives read two or three whole day digests,
      ~57 KB each, for its dozen examples; since 10 October one file per framing, ~10 KB: ~60 KB in all. Today's
      digest was ~57 KB, three quarters of it the examples behind its rows: since 10 October they are a file of
      their own, read when a row first opens, and the digest ~12 KB.) Fonts come on top on a first visit: the site asks
      Google Fonts for 10 styles (20 files in Cyrillic and Latin, 585 KB), a page uses about seven (~430 KB) —
      four times the page itself, though `display=swap` shows the text at once. Fewer faces per page would mean
      design changes (translations not in italic, no bold sans in tiles and badges, the epigraphs' Russian lines
      in another face): the user's decision.
      An archive search for "Finland" over September and October downloaded ~785 KB after the lead translations
      (one index shard and one month file per month, and a block of 100 documents, ~30 KB, for nearly every
      result shown); since 10 October, with blocks of 25 documents and 256 shards, 336 KB (blocks 157 KB, month
      files 136 KB, shards 43 KB). The month files (one outlet code per document, ~100 KB a month) are now the
      biggest part, and every month searched adds one: a year on, a search over everything would download
      ~1.2 MB of them. Ordering a day's documents by outlet would shrink them to almost nothing, but results
      are shown in the documents' (time) order. A way out: carry each document's outlet in the postings (five
      bits more per posting), keep per-outlet and per-day counts in the month file, and give searches without
      words (an outlet or a language alone) per-outlet document lists of their own. The site is 111 MB, 11,000
      files.
- [ ] **Rising words** sometimes list one event twice ("Устуу Хурээ · буддийский" and "монастырский" on 7
      October): a word joins an event only if 60% of its headlines share the event's *first* word (9 of 16
      there). Since 10 October a word also joins an event whose first word was first used in the same headline:
      over 4–8 October that joined three such pairs and nothing unrelated. Comparing with every word of the
      event would join more, at some risk of chaining unrelated events.

Done on 9 October: page titles and the labels of the page's landmarks in Finnish and Swedish; the run log says
in words what went wrong (with the messages as a tooltip) instead of Python's exceptions; an outlet's "a day" is
the median of its complete days and its "since" ignores stray early items (Regnum showed "166 a day since 24
September"); ratios and the chart axis in the reader's number format; the Today summary in the singular when
one framing rose; on a phone the list of framings and topics is a short box above the charts, not four screens.
