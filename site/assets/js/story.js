// Stories followed across days (woland/storylines.py): the list, and one story's page (?id=…) — how many articles
// each day, which outlets picked it up when, how its framings shifted, and the headline of each day.
import {
  $, el, t, tl, loadMeta, getJSON, initChrome, fillFooter, fmtInt, fmtPct, fmtDay, fmtDayShort, outlet, narrative, groupVar,
  articleCard, textModeToggle, fromExample, archiveSearch, addDays, showError, debounce, downloadBlob, sourceStamp,
} from "./core.js";
import { columnChart, heatmap, sparkline, withTable, tableOf, withExport } from "./charts.js";
import { loadEvents, withEvents } from "./events.js";
import { oneOf, permalinkButton, setParam } from "./urlstate.js";
import { plate, seg, simpleTable } from "./parts.js";

initChrome("story");
const root = $("#story");
const params = new URLSearchParams(location.search);
const SHOWN = 40;

const headline = (x, attrs = {}) => {
  const en = outlet(x.o).lang !== "en" && x.te;
  return el("span", { class: "story-title", lang: en ? "en" : outlet(x.o).lang, ...attrs }, en || x.t);
};
const mtMark = (x) => (outlet(x.o).lang !== "en" && x.te ? el("abbr", { class: "mt", title: t("article.mt.title") }, t("article.mt")) : null);
const span = (r) => (r.from === r.to ? fmtDay(r.from) : `${fmtDayShort(r.from)} – ${fmtDay(r.to)}`);
const status = (r) => el("span", { class: `state-pill ${r.running ? "on" : "off"}` }, t(r.running ? "story.running" : "story.ended"));

// ── The list ────────────────────────────────────────────────────────────────
async function renderIndex(missing) {
  const data = await getJSON("threads/index.json");
  const state = { show: oneOf(params.get("s"), ["running", "all"], "running"), order: oneOf(params.get("order"), ["size", "new"], "size"),
    routine: params.get("routine") === "1", q: "" };
  const list = el("ol", { class: "thread-list" });
  const more = el("button", { class: "btn", type: "button" }, t("voices.more"));
  const note = el("p", { class: "syntax", role: "status" });
  let rows = [], shown = 0;
  const draw = () => {
    for (const r of rows.slice(shown, shown + SHOWN)) list.append(el("li", {},
      el("a", { href: `story.html?id=${r.id}` }, headline(r.title)), " ", mtMark(r.title),
      el("span", { class: "thread-meta" }, `${span(r)} · ${t("story.size", { a: fmtInt(r.a), n: fmtInt(r.n) })} `, status(r),
        r.routine ? el("span", { class: "state-pill" }, t("story.routine")) : null),
      sparkline(r.days, { width: 120, height: 24, label: t("story.perday") })));
    shown = Math.min(rows.length, shown + SHOWN);
    more.hidden = shown >= rows.length;
  };
  const refresh = () => {
    const words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
    rows = data.rows.filter((r) => (state.show === "all" || r.running) && (state.routine || !r.routine)
      && words.every((w) => `${r.title.te || ""} ${r.title.t}`.toLowerCase().includes(w)));
    rows.sort((a, b) => (state.order === "size" ? b.a - a.a : b.from.localeCompare(a.from) || b.a - a.a));
    list.replaceChildren();
    shown = 0;
    note.textContent = t("story.count", { n: fmtInt(rows.length), all: fmtInt(data.rows.length) });
    if (!rows.length) list.append(el("li", { class: "empty" }, t("story.none")));
    draw();
  };
  more.addEventListener("click", draw);
  const pick = (k, dflt) => (v) => { state[k] = v; setParam(k === "show" ? "s" : k, v === dflt ? null : v); controls(); refresh(); };
  const bar = el("div", { class: "filters" });
  const find = el("input", { type: "search", id: "story-find", placeholder: t("story.find.hint") });
  find.addEventListener("input", debounce(() => { state.q = find.value; refresh(); }, 200));
  const routine = el("input", { type: "checkbox", id: "story-routine", checked: state.routine });
  routine.addEventListener("change", () => { state.routine = routine.checked; setParam("routine", routine.checked ? "1" : null); refresh(); });
  const controls = () => bar.replaceChildren(
    seg(t("story.show"), [["running", t("story.show.running")], ["all", t("range.all")]], state.show, pick("show", "running")),
    seg(t("story.order"), [["size", t("story.order.size")], ["new", t("story.order.new")]], state.order, pick("order", "size")),
    el("label", { class: "field", for: "story-find" }, t("story.find"), find),
    el("label", { class: "field check", for: "story-routine" }, routine, t("story.routine.show")));
  controls();
  root.replaceChildren(...[
    missing ? el("p", { class: "notice" }, t("story.missing")) : null,
    el("p", { class: "lede-small" }, t("story.lede", { days: fmtInt(data.min_days), n: fmtInt(data.min_articles) })),
    bar, note, list, more,
    el("p", { class: "syntax" }, t("story.method"), " ", el("a", { href: "method.html#storylines" }, `${t("nav.method")} →`), " · ",
      el("a", { href: "analysis.html#stories" }, `${t("analysis.tab.stories")} →`))].filter(Boolean));
  refresh();
}

// ── One story ───────────────────────────────────────────────────────────────
async function renderStory(s) {
  const events = await loadEvents();
  const days = s.days.map((_, i) => addDays(s.from, i));
  document.title = `Woland — ${s.title.te || s.title.t}`;
  const search = archiveSearch({ q: s.words.slice(0, 2).join(" "), from: s.from, to: s.to });
  const kids = [
    el("p", { class: "crumb" }, el("a", { href: "story.html" }, `← ${t("story.all")}`), " ", permalinkButton(el, t)),
    el("h2", { class: "story-head" }, headline(s.title), " ", mtMark(s.title)),
    el("p", { class: "story-orig", lang: outlet(s.title.o).lang }, outlet(s.title.o).lang !== "en" && s.title.te ? s.title.t : null),
    el("p", { class: "lede-small" }, t("story.summary", { from: fmtDay(s.from), to: fmtDay(s.to), a: fmtInt(s.a), n: fmtInt(s.n) }), " ", status(s)),
    s.routine ? el("p", { class: "syntax" }, t("story.routine.note")) : null,
    !s.routine && s.days.length >= 21 ? el("p", { class: "syntax" }, t("story.long")) : null,
    s.first_day ? el("p", { class: "syntax" }, t("story.edge")) : null,
  ];
  const c1 = el("div");
  const p1 = plate("I", t("story.perday"), t("story.perday.sub"), c1);
  const c2 = el("div", { class: "table-wrap tall" });
  const p2 = plate("II", t("story.outlets"), t("story.outlets.sub"), c2);
  const c3 = el("div");
  const p3 = plate("III", t("story.framings"), t("story.framings.sub"), c3);
  const heads = el("ul", { class: "articles" });
  kids.push(p1, el("div", { class: "section" }, p2), el("div", { class: "section" }, p3),
    el("section", { class: "section" }, el("div", { class: "section-head" }, el("h2", {}, t("story.daybyday")),
      el("span", { class: "hint" }, t("story.daybyday.hint"))), textModeToggle(), heads),
    el("p", { class: "syntax" }, el("a", { href: search }, `${t("story.search")} →`)),
    el("p", { class: "syntax" }, t("story.method"), " ", el("a", { href: "method.html#storylines" }, `${t("nav.method")} →`)));
  root.replaceChildren(...kids.filter(Boolean));

  withEvents(p1, c1, days, events, (box, marks) => columnChart(box, { days, values: s.days, format: fmtInt, label: t("unit.articles"), events: marks }));
  withTable(p1, c1, () => tableOf(days, [{ label: t("col.articles"), values: s.days }], fmtInt));
  withExport(p1, c1, `story-${s.id}`, downloadBlob, sourceStamp, () => s.title.te || s.title.t);

  c2.replaceChildren(simpleTable([t("col.outlet"), t("story.firstat"), t("col.articles"), t("story.perday")], s.outlets.map((o) => [
    el("span", {}, el("span", { class: "swatch", style: { background: groupVar(outlet(o.o).group) }, "aria-hidden": "true" }), outlet(o.o).name),
    `${fmtDayShort(o.d)}, ${o.p}`, fmtInt(o.days.reduce((x, y) => x + y, 0)), sparkline(o.days, { width: 110, height: 20, label: t("story.perday") })])));

  const marks = s.framings.filter(([id]) => narrative(id));
  if (marks.length) {
    // a day of a story often has a handful of articles: how many matched, and of how many, rather than a bare share
    heatmap(c3, { days, format: fmtInt, rows: marks.map(([id, v]) => ({ label: tl(narrative(id).label),
      values: v.map((n, i) => (s.days[i] ? n : null)), sub: v.map((n, i) => t("story.of", { n: fmtInt(s.days[i]), share: fmtPct(s.days[i] ? n / s.days[i] : 0, 0) })) })) });
    withTable(p3, c3, () => tableOf(days, [...marks.map(([id, v]) => ({ label: tl(narrative(id).label), values: v })),
      { label: t("col.all"), values: s.days }], fmtInt));
  } else c3.replaceChildren(el("p", { class: "empty" }, t("story.framings.none")));
  const topics = s.topics.filter(([id]) => narrative(id));
  if (topics.length) p3.append(el("p", { class: "tags story-topics" }, el("span", { class: "syntax" }, `${t("narratives.topics")}: `),
    topics.map(([id, v]) => el("a", { class: "tag topic", href: `narratives.html#${id}` }, `${tl(narrative(id).label)} ${fmtInt(v.reduce((x, y) => x + y, 0))}`))));
  const moreDays = el("button", { class: "btn", type: "button" });
  heads.after(moreDays);
  let shown = 0;
  const draw = (upTo) => {
    for (const h of s.heads.slice(shown, upTo)) {
      const card = articleCard(fromExample(h, h.d), { noTags: true });
      card.prepend(el("p", { class: "day-label" }, fmtDay(h.d, true), " ", el("small", {}, t("story.size", { a: fmtInt(h.a), n: fmtInt(h.n) }))));
      heads.append(card);
    }
    shown = Math.min(upTo, s.heads.length);
    moreDays.hidden = shown >= s.heads.length;
    moreDays.textContent = t("story.moredays", { n: fmtInt(s.heads.length - shown) });
  };
  moreDays.addEventListener("click", () => draw(s.heads.length));
  draw(s.heads.length > 14 ? 10 : 14);
}

async function start() {
  try {
    await loadMeta();
    fillFooter();
    const id = params.get("id") || "";
    if (!/^\d{4}-\d{2}-\d{2}-[0-9a-f]{6}$/.test(id)) { await renderIndex(!!id); return; }
    let s = null;
    try { s = await getJSON(`threads/${id}.json`); } catch (_) { /* told on the list */ }
    await (s ? renderStory(s) : renderIndex(true));
  } catch (e) {
    showError(root, e);
  }
}
start();
