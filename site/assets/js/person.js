// The people Russian headlines name (config/people.yaml, woland/people.py): the list, and one person's page
// (?p=…) — how often they are named, how they are introduced when they are quoted, which outlets do it, and what
// the articles that name them are about.
import {
  $, el, t, tl, loadMeta, getJSON, initChrome, fillFooter, fmtInt, fmtPct, fmtDay, fmtRatio, outlet, narrative, groupVar,
  articleCard, textModeToggle, fromExample, addDays, countryName, showError, debounce, downloadBlob, sourceStamp, archiveSearch,
} from "./core.js";
import { lineChart, barList, sparkline, withTable, tableOf, withExport } from "./charts.js";
import { loadEvents, withEvents } from "./events.js";
import { oneOf, permalinkButton, setParam } from "./urlstate.js";
import { plate, seg, simpleTable } from "./parts.js";
import { lang, LOCALES } from "./i18n.js";

initChrome("person");
const root = $("#person");
const params = new URLSearchParams(location.search);
const KIND_COLOR = { quotes: "var(--s1)", says: "var(--muted-series)", judges: "var(--g-mass)", warns: "var(--g-foreign)",
  reveals: "var(--g-hardline)", advises: "var(--g-official)" };
const sum = (a) => a.reduce((x, y) => x + y, 0);

function change(n, prev) {
  if (!prev) return null;
  const r = n / prev - 1;
  if (Math.abs(r) < 0.1) return el("span", { class: "delta flat" }, "≈");
  return el("span", { class: `delta ${r > 0 ? "up" : "down"}`, title: t("person.change") },
    `${r > 0 ? "▲" : "▼"} ${new Intl.NumberFormat(LOCALES[lang] || "en-GB", { style: "percent", maximumFractionDigits: 0, signDisplay: "always" }).format(r)}`);
}

// ── The list ────────────────────────────────────────────────────────────────
async function renderIndex(missing) {
  const data = await getJSON("people/index.json");
  const state = { order: oneOf(params.get("order"), ["n", "quoted", "change"], "n"), q: "" };
  const max = Math.max(1, ...data.rows.map((r) => r.last30));
  const list = el("ol", { class: "country-list people-list" });
  const bar = el("div", { class: "filters" });
  const find = el("input", { type: "search", id: "person-find" });
  const refresh = () => {
    const q = state.q.trim().toLowerCase();
    const rows = data.rows.filter((r) => !q || Object.values(r.label).concat(countryName(r.country)).some((x) => x.toLowerCase().includes(q)));
    const key = { n: (r) => r.last30, quoted: (r) => r.quoted, change: (r) => (r.prev30 >= 30 ? r.last30 / r.prev30 : -1) }[state.order];
    rows.sort((a, b) => key(b) - key(a) || b.n - a.n);
    list.replaceChildren(...rows.map((r) => el("li", {},
      el("a", { class: "lab", href: `person.html?p=${r.id}` }, tl(r.label), el("small", {}, ` ${countryName(r.country)}`)),
      el("span", { class: "track", "aria-hidden": "true" }, el("span", { class: "fill", style: { width: `${(r.last30 / max) * 100}%` } })),
      el("span", { class: "val" }, fmtInt(r.last30), el("small", {}, ` ${t("person.quoted.n", { n: fmtInt(r.quoted) })}`)),
      sparkline(r.d, { width: 80, height: 20, label: t("person.perday") }), change(r.last30, r.prev30) || el("span"))));
    if (!rows.length) list.append(el("li", { class: "empty" }, "—"));
  };
  find.addEventListener("input", debounce(() => { state.q = find.value; refresh(); }, 150));
  const controls = () => bar.replaceChildren(
    seg(t("story.order"), [["n", t("person.order.n")], ["quoted", t("person.order.quoted")], ["change", t("person.order.change")]], state.order,
      (v) => { state.order = v; setParam("order", v === "n" ? null : v); controls(); refresh(); }),
    el("label", { class: "field", for: "person-find" }, t("story.find"), find));
  controls();
  root.replaceChildren(...[
    missing ? el("p", { class: "notice" }, t("person.missing")) : null,
    el("p", { class: "lede-small" }, t("person.lede", { n: fmtInt(data.rows.length) })), bar,
    plate("I", t("person.list"), t("person.list.sub"), list),
    el("p", { class: "syntax" }, t("person.method"), " ", el("a", { href: "method.html#people" }, `${t("nav.method")} →`), " · ",
      el("a", { href: "analysis.html#voices" }, `${t("analysis.tab.voices")} →`))].filter(Boolean));
  refresh();
}

// ── One person ──────────────────────────────────────────────────────────────
function ranked(rows, empty) {
  const known = rows.filter(([id]) => narrative(id));
  if (!known.length) return el("p", { class: "empty" }, empty);
  return el("ol", { class: "brief-list" }, known.map(([id, n, x]) => el("li", {},
    el("a", { class: `tag ${narrative(id).family}`, href: `narratives.html#${id}` }, tl(narrative(id).label)), " ",
    el("small", {}, t("person.articles", { n: fmtInt(n) })), " ",
    x === null ? null : el("span", { class: `delta ${x >= 1.1 ? "up" : x <= 0.9 ? "down" : "flat"}`, title: t("person.lift") }, `×${fmtRatio(x)}`))));
}

async function renderPerson(p) {
  const [events, verbs] = await Promise.all([loadEvents(), getJSON("analysis/verbs.json").catch(() => ({ verbs: {}, kinds: [] }))]);
  const name = tl(p.label);
  document.title = `Woland — ${name}`;
  const all = p.days.ru.map((n, i) => n + p.days.en[i]);
  const days = all.map((_, i) => addDays(p.from, i));
  const quoted = sum(p.quoted);
  const last = days[days.length - 1];
  const kids = [
    el("p", { class: "crumb" }, el("a", { href: "person.html" }, `← ${t("person.all")}`), " ", permalinkButton(el, t)),
    el("h2", { class: "story-head" }, name, " ", el("small", {}, countryName(p.country))),
  ];
  if (!p.n) { root.replaceChildren(...kids, el("p", { class: "empty" }, t("person.nothing"))); return; }
  kids.push(el("p", { class: "lede-small" }, t("person.summary", { name, n: fmtInt(p.n), q: fmtInt(quoted), from: fmtDay(days[0]), to: fmtDay(last) })));
  const c1 = el("div");
  const p1 = plate("I", t("person.mentions"), t("person.mentions.sub"), c1);
  const c2 = el("div");
  const p2 = plate("II", t("person.verbs"), t("person.verbs.sub"), c2);
  const c3 = el("div", { class: "table-wrap tall" });
  const p3 = plate("III", t("person.outlets"), t("person.outlets.sub"), c3);
  const about = plate("IV", t("person.about"), t("person.about.sub"), el("div", { class: "grid-2" },
    el("div", {}, el("h3", {}, t("narratives.framings")), ranked(p.framings, "—")),
    el("div", {}, el("h3", {}, t("narratives.topics")), ranked(p.topics, "—"))));
  const ex = el("ul", { class: "articles" }, p.ex.map((x) => articleCard(fromExample(x, x.d), { noTags: true })));
  kids.push(p1, el("div", { class: "section grid-2" }, p2, p3), el("div", { class: "section" }, about),
    el("section", { class: "section" }, el("div", { class: "section-head" }, el("h2", {}, t("person.latest")), el("span", { class: "hint" }, t("person.latest.hint"))),
      textModeToggle(), ex),
    el("p", { class: "syntax" }, el("a", { href: archiveSearch({ q: p.q || name, from: days[0], to: last }) }, `${t("voices.search")} →`)),
    el("p", { class: "syntax" }, t("person.method"), " ", el("a", { href: "method.html#people" }, `${t("nav.method")} →`)));
  root.replaceChildren(...kids);

  withEvents(p1, c1, days, events, (box, marks) => lineChart(box, { days, yFormat: fmtInt, events: marks, series: [
    { label: t("person.named"), color: "var(--gilt)", values: all, area: true },
    { label: t("person.quoted"), color: "var(--s2)", values: p.quoted }] }));
  withTable(p1, c1, () => tableOf(days, [{ label: t("person.named"), values: all }, { label: t("person.quoted"), values: p.quoted }], fmtInt));
  withExport(p1, c1, `person-${p.id}`, downloadBlob, sourceStamp, () => `${name}: ${t("person.mentions")}`);

  const kindOf = (v) => (v === ":" ? "quotes" : verbs.verbs[v] || "says");
  const said = ["ru", "en"].filter((l) => p.v[l]);
  c2.replaceChildren(...(said.length ? said.flatMap((l) => {
    const n = sum(Object.values(p.v[l]));
    const box = el("div", { lang: l });
    barList(box, Object.entries(p.v[l]).map(([v, k]) => ({ label: v === ":" ? t("voices.colon") : v, value: k, color: KIND_COLOR[kindOf(v)],
      title: `${t(`voices.verb.${kindOf(v)}`)}: ${fmtPct(k / n, 0)}` })), fmtInt);
    return [el("h3", {}, t(`lang.${l}`)), box];
  }) : [el("p", { class: "empty" }, t("person.verbs.none"))]),
    el("p", { class: "kind-legend" }, ...verbs.kinds.map((k) => el("span", {}, el("i", { style: { background: KIND_COLOR[k] }, "aria-hidden": "true" }), t(`voices.verb.${k}`)))));
  c3.replaceChildren(simpleTable([t("col.outlet"), t("person.named"), t("person.ofall"), t("person.quoted")], Object.entries(p.o).map(([o, n]) => [
    el("span", {}, el("span", { class: "swatch", style: { background: groupVar(outlet(o).group) }, "aria-hidden": "true" }), outlet(o).name),
    fmtInt(n), fmtPct(p.totals[o] ? n / p.totals[o] : null), fmtInt(p.vo[o] || 0)])));
}

async function start() {
  try {
    await loadMeta();
    fillFooter();
    const id = params.get("p") || "";
    if (!/^[a-z0-9-]{1,40}$/.test(id)) { await renderIndex(!!id); return; }
    let p = null;
    try { p = await getJSON(`people/${id}.json`); } catch (_) { /* told on the list */ }
    await (p ? renderPerson(p) : renderIndex(true));
  } catch (e) {
    showError(root, e);
  }
}
start();
