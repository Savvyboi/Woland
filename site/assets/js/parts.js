// Pieces of a page that several pages build from: a numbered plate, a group of choices, a plain table.
import { el, t } from "./core.js";

export function plate(no, title, sub, ...body) {
  return el("figure", { class: "plate" },
    el("figcaption", {}, el("span", { class: "plate-no" }, `${t("plate")} ${no}`), el("span", { class: "plate-title" }, title),
      el("span", { class: "plate-tools" }), sub ? el("span", { class: "plate-sub" }, sub) : null), ...body);
}

export function seg(label, options, value, onPick) {
  const box = el("div", { class: "seg", role: "group", "aria-label": label });
  for (const [v, text] of options) {
    const b = el("button", { type: "button", "aria-pressed": String(v === value) }, text);
    b.addEventListener("click", () => onPick(v));
    box.append(b);
  }
  return el("div", { class: "field" }, label, box);
}

export function simpleTable(head, rows) {
  return el("table", { class: "table-view" },
    el("thead", {}, el("tr", {}, head.map((h) => el("th", { scope: "col" }, h)))),
    el("tbody", {}, rows.map((r) => el("tr", {}, el("th", { scope: "row" }, r[0]), r.slice(1).map((c) => el("td", {}, c))))));
}
