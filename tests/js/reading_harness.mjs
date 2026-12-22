// Runs the reading list (site/assets/js/reading.js, core.js) and the chart events (events.js) in Node against a
// built site. usage: node reading_harness.mjs <built site dir>
import { readFile } from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";

const [site] = process.argv.slice(2);
globalThis.location = { search: "", origin: "https://example.org", pathname: "/woland/" };
if (typeof navigator === "undefined") globalThis.navigator = { languages: ["en"], language: "en" };
globalThis.fetch = async (url) => new Response(await readFile(path.join(site, decodeURIComponent(String(url)))), { status: 200 });
const box = new Map();
globalThis.localStorage = { getItem: (k) => box.get(k) ?? null, setItem: (k, v) => { box.set(k, String(v)); } };
const mod = (f) => import(pathToFileURL(path.join(site, "assets/js", f)));
const R = await mod("reading.js"), core = await mod("core.js"), { marksOf } = await mod("events.js");
await core.loadMeta();

const doc = (i, extra = {}) => ({ o: "ria", ts: 1788000000 + i, t: `Заголовок ${i}`, te: `Headline ${i}`, u: `https://ria.ru/${i}`, ...extra });
// save, order, notes, remove
let s = R.load();
assert.equal(R.count(s), 0);
s = R.add(R.add(s, doc(1), "2026-12-01T10:00:00Z"), doc(2), "2026-12-02T10:00:00Z");
assert.equal(R.add(s, doc(1), "x"), s, "saving twice changes nothing");
assert.deepEqual(R.current(s).items.map((it) => it.u), ["https://ria.ru/2", "https://ria.ru/1"]);
s = R.setNote(R.move(s, "https://ria.ru/1", -1), "https://ria.ru/1", "check *this*\nsecond line");
assert.equal(R.current(s).items[0].u, "https://ria.ru/1");
assert.ok(R.save(s));
assert.deepEqual(R.load(), s);
// several lists: "saved" is about the current one
let two = R.addList(s, "Estonia");
assert.ok(!R.isSaved(two, "https://ria.ru/1") && R.isSaved(R.pickList(two, "1"), "https://ria.ru/1"));
two = R.add(two, doc(1), "2026-12-03T10:00:00Z");
assert.equal(R.count(two), 2, "an article in two lists counts once");
assert.equal(R.dropList(two, two.cur).cur, "1");
assert.deepEqual(R.dropList(s, "1"), R.empty());
// merging a backup: no duplicates, notes written here stay, unknown lists come in
const other = R.setNote(R.add(R.add(R.empty(), doc(1), ""), doc(3), ""), "https://ria.ru/1", "theirs");
const { state, added } = R.merge(s, { ...other, lists: [...other.lists, { id: "9", name: "New", items: [{ doc: doc(4) }] }] });
assert.equal(added, 2);
assert.deepEqual(state.lists.map((l) => [l.name, l.items.length]), [["", 3], ["New", 1]]);
assert.equal(state.lists[0].items.find((it) => it.u.endsWith("/1")).note, "check *this*\nsecond line");
// a file is not trusted: what cannot be linked safely or shown is dropped
const bad = R.clean({ lists: [{ name: 5, items: [{ doc: doc(1, { u: "javascript:alert(1)" }) }, { doc: null }, { doc: doc(2, { ar: "../x", evil: 1, n: [1, "a"] }) }] }, 7] });
assert.deepEqual(bad.lists.map((l) => l.items.length), [1]);
assert.deepEqual(bad.lists[0].items[0].doc, { ...doc(2), n: ["a"] });
for (const junk of [null, 3, "x", { lists: "x" }, { lists: [] }]) assert.deepEqual(R.clean(junk), R.empty());
box.set(R.KEY, "{broken");
assert.deepEqual(R.load(), R.empty());
// Markdown with the citation, the note as a quotation
const md = R.markdown(R.current(s), "My list", (d) => core.citations(core.fromKept(d), null).APA);
assert.match(md, /^# My list\n\n1\. RIA Novosti\. \(2026/);
assert.ok(md.includes("   > check \\*this\\*\n   > second line"));
// a kept article keeps its framings by id
const n = core.narrativeAt(2);
const back = core.fromKept({ ...doc(1), n: [n.id, "gone"], sn: { [n.id]: "…" } });
assert.deepEqual([back.ks, back.sn], [[2], { 2: "…" }]);
assert.deepEqual(core.recordOf(back, null).framings.concat(core.recordOf(back, null).topics), [n.id]);

// events: numbered in order, clipped to the days shown
const days = ["2026-09-18", "2026-09-19", "2026-09-20", "2026-09-21"];
const ev = (date, to) => ({ date, ...(to ? { to } : {}), label: { en: date }, url: "https://a.org" });
const marks = marksOf([ev("2026-09-05"), ev("2026-09-17", "2026-09-19"), ev("2026-09-21"), ev("2026-10-01")], days);
assert.deepEqual(marks.map((m) => [m.no, m.from, m.to]), [[1, 0, 1], [2, 3, 3]]);
assert.deepEqual(marksOf([], days), []);
console.log("ok");
