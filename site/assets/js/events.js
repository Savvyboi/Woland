// The dated events marked on the charts (config/events.yaml → data/events.json), and the numbered list below a chart
// that says what each mark is and where it was reported. A reader can turn the marks off; the choice stays in
// this browser.
import { el, t, tl, getJSON, fmtDay, fmtDayShort } from "./core.js";

const KEY = "woland.events";
let shown = (() => { try { return localStorage.getItem(KEY) !== "off"; } catch (_) { return true; } })();

export const loadEvents = () => getJSON("events.json").catch(() => []);

/** The events that fall within `days` (consecutive ISO days), numbered in order, as places in `days`. */
export function marksOf(events, days) {
  if (!days.length) return [];
  const first = days[0], last = days[days.length - 1];
  return (events || []).filter((e) => e.date <= last && (e.to || e.date) >= first).map((e, i) => {
    const from = Math.max(0, days.findIndex((d) => d >= e.date));
    let to = from;
    while (to + 1 < days.length && days[to + 1] <= (e.to || e.date)) to++;
    return { ...e, end: e.to, no: i + 1, from, to };
  });
}

/** Draw a chart with the events of its days marked, their list below it, and a switch in the plate's tools.
 *  `draw(box, events)` draws into a fresh element each time; `box` stays, for the table and the download. Returns
 *  a function that draws again. */
export function withEvents(plate, box, days, events, draw) {
  const marks = marksOf(events, days).map((e) => ({ ...e, label: tl(e.label) }));
  const list = el("details", { class: "event-list" }, el("summary", {}, t("events.list", { n: marks.length })),
    el("ol", {}, marks.map((e) => el("li", {},
      el("time", { datetime: e.date }, e.end ? `${fmtDayShort(e.date)} – ${fmtDay(e.end)}` : fmtDay(e.date)), " ", e.label, " ",
      el("a", { href: e.url, target: "_blank", rel: "noopener noreferrer" }, `${t("events.source")} ↗`)))),
    el("p", { class: "syntax" }, t("events.note")));
  const paint = () => {
    // a chart puts its legend before its own element, so each drawing gets a wrapper of its own
    const fresh = el("div");
    box.replaceChildren(fresh);
    draw(fresh, shown ? marks : []);
    list.hidden = !shown;
  };
  if (marks.length) {
    box.after(list);
    const btn = el("button", { class: "linkish", type: "button", "aria-pressed": String(shown) }, t("events.toggle"));
    btn.addEventListener("click", () => {
      shown = !shown;
      try { localStorage.setItem(KEY, shown ? "on" : "off"); } catch (_) { /* this page only */ }
      btn.setAttribute("aria-pressed", String(shown));
      paint();
    });
    plate.querySelector(".plate-tools")?.append(btn);
  }
  paint();
  return paint;
}
