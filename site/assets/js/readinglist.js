// The reading list: the articles saved with "Save" on any article (reading.js), with notes, and downloads with
// citations. Everything on this page is in the reader's browser; nothing is sent anywhere.
import {
  $, el, t, loadMeta, initChrome, fillFooter, fmtInt, fmtDay, articleCard, fromKept, citations, recordId, recordOf,
  downloadBlob, downloadCSV, showError, debounce,
} from "./core.js";
import * as R from "./reading.js";
import { toast } from "./urlstate.js";

initChrome("reading");
const root = $("#reading");
let state = R.load();
const nameOf = (l) => l.name || t("reading.default");

function store(next, redraw = true) {
  if (!R.save(next)) { toast(el, t("reading.full")); return false; }
  state = next;
  document.dispatchEvent(new CustomEvent("readingchange"));
  if (redraw) render();
  return true;
}

function item(it, i, n) {
  const card = articleCard(fromKept(it.doc), { noSave: true });
  const id = `note-${i}`;
  const area = el("textarea", { id, rows: "2", placeholder: t("reading.note.hint") });
  area.value = it.note;
  const keep = () => { if (area.value !== (R.current(state).items.find((x) => x.u === it.u)?.note ?? area.value)) store(R.setNote(state, it.u, area.value), false); };
  area.addEventListener("input", debounce(keep, 400));
  area.addEventListener("change", keep);
  const mover = (by, sign, label) => el("button", { class: "linkish", type: "button", disabled: i + by < 0 || i + by >= n || null,
    "aria-label": label, title: label, onclick: () => store(R.move(state, it.u, by)) }, sign);
  card.append(el("div", { class: "note-box" }, el("label", { for: id }, t("reading.note")), area,
    el("div", { class: "note-tools" }, mover(-1, "↑", t("reading.up")), mover(1, "↓", t("reading.down")),
      el("button", { class: "linkish", type: "button", onclick: () => store(R.remove(state, it.u)) }, t("reading.remove")),
      it.at ? el("small", {}, t("reading.savedat", { date: fmtDay(it.at.slice(0, 10)) })) : null)));
  return card;
}

const fileName = (list, ext) => `woland-${(nameOf(list).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "") || "list").slice(0, 40)}-${new Date().toISOString().slice(0, 10)}.${ext}`;

async function download(kind) {
  const list = R.current(state);
  const text = (body, type) => downloadBlob(fileName(list, kind), new Blob([body], { type: `${type};charset=utf-8` }));
  if (kind === "json") return text(JSON.stringify({ woland: "reading-list", ...state }, null, 2), "application/json");
  const docs = await Promise.all(list.items.map(async (it) => ({ it, doc: fromKept(it.doc), id: await recordId(it.doc) })));
  if (kind === "bib") return text(`${docs.map(({ doc, id }) => citations(doc, id).BibTeX).join("\n\n")}\n`, "application/x-bibtex");
  if (kind === "md") {
    const apa = new Map(docs.map(({ it, doc, id }) => [it.doc, citations(doc, id).APA]));
    return text(R.markdown(list, nameOf(list), (d) => apa.get(d)), "text/markdown");
  }
  const rows = docs.map(({ it, doc, id }) => ({ ...recordOf(doc, id), note: it.note, saved: it.at }));
  const cols = ["note", "saved", ...Object.keys(rows[0]).filter((k) => k !== "note" && k !== "saved")];
  // a cell that starts like a formula would be run by a spreadsheet: a quote mark in front keeps it text
  const cell = (v) => { const x = Array.isArray(v) ? v.join(" ") : v; return typeof x === "string" && /^[=+\-@\t]/.test(x) ? `'${x}` : x; };
  return downloadCSV(fileName(list, "csv"), cols, rows.map((r) => cols.map((c) => cell(r[c]))));
}

function importer() {
  const input = el("input", { type: "file", accept: ".json,application/json", id: "import-file", class: "sr-only" });
  input.addEventListener("change", async () => {
    const f = input.files[0];
    input.value = "";
    if (!f) return;
    let raw = null;
    try { raw = JSON.parse(await f.text()); } catch (_) { /* told below */ }
    if (!Array.isArray(raw?.lists)) { toast(el, t("reading.import.bad")); return; }
    const { state: next, added } = R.merge(state, raw);
    if (store(next)) toast(el, t("reading.import.done", { n: fmtInt(added) }));
  });
  return [el("button", { class: "btn", type: "button", onclick: () => input.click() }, t("reading.import")), input];
}

/** A small form in place of a browser prompt: name a new list, or rename this one. */
function nameForm(label, value, done) {
  const input = el("input", { type: "text", maxlength: "200", id: "list-name" });
  input.value = value;
  const form = el("form", { class: "name-form" }, el("label", { for: "list-name" }, label), input,
    el("button", { class: "btn btn-gilt" }, t("reading.ok")),
    el("button", { class: "btn", type: "button", onclick: () => render() }, t("reading.cancel")));
  form.addEventListener("submit", (e) => { e.preventDefault(); if (input.value.trim()) done(input.value.trim()); });
  $("#list-tools").replaceChildren(form);
  input.focus();
}

function confirmDrop(list) {
  $("#list-tools").replaceChildren(el("p", { role: "alert" }, t("reading.drop.sure", { list: nameOf(list), n: fmtInt(list.items.length) }), " ",
    el("button", { class: "btn", type: "button", onclick: () => store(R.dropList(state, list.id)) }, t("reading.drop")), " ",
    el("button", { class: "btn btn-gilt", type: "button", onclick: () => render() }, t("reading.cancel"))));
}

function render() {
  const list = R.current(state);
  const sel = el("select", { id: "list" }, state.lists.map((l) => el("option", { value: l.id, selected: l.id === list.id }, `${nameOf(l)} (${fmtInt(l.items.length)})`)));
  sel.addEventListener("change", () => store(R.pickList(state, sel.value)));
  const button = (label, onclick) => el("button", { class: "btn", type: "button", onclick }, label);
  root.replaceChildren(
    el("p", { class: "lede-small" }, t("reading.lede")),
    el("div", { class: "filters", id: "list-tools" }, el("label", { class: "field", for: "list" }, t("reading.list"), sel),
      button(t("reading.new"), () => nameForm(t("reading.new"), "", (v) => store(R.addList(state, v)))),
      button(t("reading.rename"), () => nameForm(t("reading.rename"), nameOf(list), (v) => store(R.renameList(state, list.id, v)))),
      button(t("reading.drop"), () => confirmDrop(list))),
    el("div", { class: "filters downloads" }, el("span", { class: "syntax" }, t("reading.download")),
      ...(list.items.length ? [["md", "Markdown"], ["csv", "CSV"], ["bib", "BibTeX"]].map(([k, label]) => button(label, () => download(k))) : []),
      button(t("reading.backup"), () => download("json")), ...importer()),
    list.items.length ? el("ul", { class: "articles saved" }, list.items.map((it, i) => item(it, i, list.items.length)))
      : el("p", { class: "empty" }, t("reading.empty")),
    el("p", { class: "syntax" }, t("reading.private")));
}

async function start() {
  try {
    await loadMeta();
    fillFooter();
    render();
    addEventListener("storage", (e) => { if (e.key === R.KEY) { state = R.load(); render(); } });
  } catch (e) {
    showError(root, e);
  }
}
start();
