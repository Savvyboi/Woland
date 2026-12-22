// Reading lists: articles a reader saves, with notes, kept in this browser (localStorage) and nowhere else. Pure
// functions over one state object, so that the tests can run them in Node; the page is readinglist.js.
//
//   {v: 1, cur: "<id of the list that Save adds to>", lists: [{id, name, items: [{u, doc, note, at}]}]}
//
// `doc` is the article as core.js keepable() keeps it: headline, translation, lead, outlet, time, archive copy.

export const KEY = "woland.reading";
const FIELDS = ["o", "ts", "t", "te", "d", "de", "u", "id", "h", "r", "ar", "a", "w", "f", "m", "n", "sn", "sne"];
const str = (v, max) => (typeof v === "string" ? v.slice(0, max) : "");

export const empty = () => ({ v: 1, cur: "1", lists: [{ id: "1", name: "", items: [] }] });

/** An article read from storage or a file: only known fields, and only if it can be shown and linked safely. */
function cleanDoc(d) {
  if (!d || typeof d !== "object" || !/^https?:\/\//.test(d.u || "") || typeof d.t !== "string" || typeof d.o !== "string"
    || !Number.isFinite(d.ts)) return null;
  const out = {};
  for (const k of FIELDS) {
    const v = d[k];
    if (v === undefined || v === null || v === "") continue;
    if (k === "n") { if (Array.isArray(v)) out.n = v.filter((x) => typeof x === "string").slice(0, 100); }
    else if (k === "sn" || k === "sne") {
      if (typeof v === "object") out[k] = Object.fromEntries(Object.entries(v).filter(([, x]) => typeof x === "string"));
    } else if (["ts", "w", "f", "m"].includes(k)) { if (Number.isFinite(v)) out[k] = v; }
    else if (typeof v === "string") out[k] = v.slice(0, 2000);
  }
  if (out.ar && !/^\d{4,14}$/.test(out.ar)) delete out.ar;
  return out;
}

/** Any value (storage, an imported file) as a valid state; what does not fit is dropped. */
export function clean(raw) {
  const lists = [];
  for (const l of Array.isArray(raw?.lists) ? raw.lists : []) {
    if (!l || typeof l !== "object") continue;
    const seen = new Set(), items = [];
    for (const it of Array.isArray(l.items) ? l.items : []) {
      const doc = cleanDoc(it?.doc);
      if (!doc || seen.has(doc.u)) continue;
      seen.add(doc.u);
      items.push({ u: doc.u, doc, note: str(it.note, 20000), at: str(it.at, 30) });
    }
    let id = str(l.id, 40) || String(lists.length + 1);
    while (lists.some((x) => x.id === id)) id += "x";
    lists.push({ id, name: str(l.name, 200), items });
  }
  if (!lists.length) return empty();
  return { v: 1, cur: lists.some((l) => l.id === raw.cur) ? raw.cur : lists[0].id, lists };
}

export const current = (s) => s.lists.find((l) => l.id === s.cur) || s.lists[0];
export const count = (s) => new Set(s.lists.flatMap((l) => l.items.map((it) => it.u))).size;
export const isSaved = (s, u) => current(s).items.some((it) => it.u === u);

const withList = (s, id, fn) => ({ ...s, lists: s.lists.map((l) => (l.id === id ? fn(l) : l)) });
const inCurrent = (s, fn) => withList(s, current(s).id, (l) => ({ ...l, items: fn(l.items) }));

/** Saved articles go to the current list, the newest saved first. */
export function add(s, doc, at) {
  const d = cleanDoc(doc);
  if (!d || isSaved(s, d.u)) return s;
  return inCurrent(s, (items) => [{ u: d.u, doc: d, note: "", at }, ...items]);
}
export const remove = (s, u) => inCurrent(s, (items) => items.filter((it) => it.u !== u));
export const setNote = (s, u, note) => inCurrent(s, (items) => items.map((it) => (it.u === u ? { ...it, note } : it)));
export function move(s, u, by) {
  return inCurrent(s, (items) => {
    const i = items.findIndex((it) => it.u === u), j = i + by;
    if (i < 0 || j < 0 || j >= items.length) return items;
    const out = [...items];
    [out[i], out[j]] = [out[j], out[i]];
    return out;
  });
}

const freeId = (s) => String(Math.max(0, ...s.lists.map((l) => parseInt(l.id, 10) || 0)) + 1);
export function addList(s, name) {
  const id = freeId(s);
  return { ...s, cur: id, lists: [...s.lists, { id, name, items: [] }] };
}
export const pickList = (s, id) => (s.lists.some((l) => l.id === id) ? { ...s, cur: id } : s);
export const renameList = (s, id, name) => withList(s, id, (l) => ({ ...l, name }));
export function dropList(s, id) {
  const lists = s.lists.filter((l) => l.id !== id);
  if (!lists.length) return empty();
  return { ...s, lists, cur: s.cur === id ? lists[0].id : s.cur };
}

/** The lists of an imported file added to those here: one of the same name takes the articles it lacks (a note
 *  written here stays), any other comes in as a list of its own. */
export function merge(s, raw) {
  let out = s, added = 0;
  for (const l of clean(raw).lists) {
    if (!l.items.length) continue;
    const same = out.lists.find((x) => x.name === l.name);
    if (same) {
      const have = new Map(same.items.map((it) => [it.u, it]));
      const fresh = l.items.filter((it) => !have.has(it.u));
      const notes = new Map(l.items.map((it) => [it.u, it.note]));
      added += fresh.length;
      out = withList(out, same.id, (x) => ({ ...x,
        items: [...x.items.map((it) => (it.note ? it : { ...it, note: notes.get(it.u) || "" })), ...fresh] }));
    } else {
      added += l.items.length;
      out = { ...out, lists: [...out.lists, { ...l, id: freeId(out) }] };
    }
  }
  return { state: out, added };
}

/** A list as Markdown: each article's citation, its note, and the links. `cite(doc)` gives the citation. */
export function markdown(list, title, cite) {
  const esc = (x) => String(x).replace(/([\\`*_[\]<>#|])/g, "\\$1");
  const lines = [`# ${esc(title)}`, ""];
  list.items.forEach((it, i) => {
    lines.push(`${i + 1}. ${esc(cite(it.doc))}`);
    if (it.note.trim()) lines.push("", ...it.note.trim().split(/\r?\n/).map((x) => `   > ${esc(x)}`));
    lines.push("");
  });
  return lines.join("\n");
}

// ── Storage ─────────────────────────────────────────────────────────────────
export function load() {
  try { return clean(JSON.parse(localStorage.getItem(KEY) || "null")); } catch (_) { return empty(); }
}
/** False when the browser keeps nothing (private window, full storage). */
export function save(s) {
  try { localStorage.setItem(KEY, JSON.stringify(s)); return true; } catch (_) { return false; }
}
