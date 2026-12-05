// @ts-check
// Waiting for you (navigation.html's): every agent waiting on you, here and on the machines, one list upward from the
// status bar's agents item, which opens it, as the palette's Waiting for you… and Cmd+Shift+A do; a row goes there.
import { div } from "gpui-kit";
import { ScrollHandle, v_flex } from "gpui-base";
import { agents, closeOverlay, layout, openOverlay, setShared, shared, spaces, terminals, run as command }
  from "herdr";
import { panelStep } from "./agents.js";
import { chatWaits } from "./chat.js";
import { WAIT, WAITING } from "./helper.js";
import { NAMES } from "./layers.js";
import { waited, waitingList, waitingPlace, waitWords } from "./logic.js";
import { groupHead, keepInView, LINE, LISTED, listNote, listWords, panelList, panelRow, panelSurface }
  from "./menus.js";
import { agentMark, icon, stateMark } from "./parts.js";
import { agentWaits } from "./spaces.js";
import { RHYTHM as R } from "./timeline.js";

// shared: the list's popup while it is open (the agents item lit meanwhile), else when it closed last
const OPEN = "herdr-fold.waiting-open";
export const LEAD = "herdr-fold.status-lead";    // shared: the status bar's machine and branch, px, before the item
const WIDE = 560, LEAST = 240;                   // px: the list as wide as its rows, between these
const HEAD = 28;                                 // px: its name over its rows
const REPRESS = 400;                             // ms: the item's press that closed the list opens it no more
const SHADE = 16;                                // px: the popup's room at the list's left for its shadow
const EVERY = 60000;                             // ms: the waits said anew, a minute on

/** Every agent waiting on you now (logic.js's waitingList): the chat tabs', the agents' in panes, every machine's. */
export const waitingNow = () => waitingList(agents(), agentWaits(), chatWaits().list, terminals(), spaces());

/** Whether the list is open now (the agents item lit). */
export const waitingOpen = () => typeof shared(OPEN) === "string";

/** The list opened upward from the status bar's agents item (its press, the palette's, Cmd+Shift+A), or closed; the
 * press on the item that just closed it (a press beside it) leaves it closed. */
export function toggleWaiting() {
  const open = shared(OPEN);
  if (typeof open === "string") {
    closeOverlay(open);
    return void setShared(OPEN, Date.now());
  }
  if (typeof open === "number" && Date.now() - open < REPRESS) return;
  const at = waitingPlace(layout(), window.viewport_size(), Number(shared(LEAD)) || 0, 2 + 2 * R.pad + HEAD + LISTED,
    WIDE), shade = Math.min(SHADE, at.x);        // its shadow's room inside the window (the app moves nothing), GAP's
  setShared(OPEN, openOverlay({ mod: "herdr-fold", kind: "popup", frame: "none", props: { part: "waiting",
    most: Math.max(0, at.height - 2 - 2 * R.pad - HEAD), shade, gap: at.gap, high: at.height + at.gap },
  at: { x: at.x - shade, y: at.y },
  width: shade + Math.max(LEAST, at.width), height: at.height + at.gap }));
}

/** A list the app's last run left open is gone (the tab bar's copy says so once, as it starts). */
export const forgetWaiting = () => void (waitingOpen() && setShared(OPEN, null));

/** The list (its popup, OVERLAY): its name, a row an agent (its state's mark, its icon, its chat's name or the agent's,
 * why it waits, its space and machine muted, how long in yellow at its end), the first lit; ↑ ↓ move it, Enter or a
 * press goes there and closes it, Esc or a press beside closes it. Its rows as the agents are now, a minute on too. */
export class WaitingList {
  /** @param {string} overlay @param {{ most: number, shade: number, gap: number, high: number }} how its rows' px
   * at MOST (scrolled past them), its room at the list's left (SHADE), under it (GAP, over the item) and in all (HIGH:
   * the popup's own, its foot on the bar whatever its rows) */
  constructor(overlay, { most, shade, gap, high }, cx) {
    this.overlay = overlay;
    Object.assign(this, { most, shade, gap, high });
    /** @type {number | null} the row the keys are on */
    this.cursor = 0;
    /** @type {number[]} each row's place in the list */
    this.listPlaces = [];
    this.listScroll = ScrollHandle.new();
    /** @type {import("./logic.js").Waiting[]} the rows as last drawn */
    this.rows = [];
    this.focus = cx.focus_handle();
    cx.timer.after(0, () => this.focus.focus());
    cx.timer.every(EVERY, (/** @type {any} */ cx) => cx.notify());
  }

  render(t) {
    const was = this.rows[this.cursor ?? -1]?.key, rows = waitingNow(), now = Date.now();
    const kept = rows.findIndex((row) => row.key === was);        // the keys stay on their agent; gone, the next
    this.cursor = rows.length ? (kept >= 0 ? kept : Math.min(this.cursor ?? 0, rows.length - 1)) : null;
    this.rows = rows;
    const drawn = rows.map((row, n) => panelRow(t, this, n, true).cursor_pointer().on_click(() => this.go(row))
      .child(stateMark(t, row.state))
      .child(agentMark(row.program, LINE) ?? icon("bot", LINE).text_color(t.muted))
      .children(listWords(t, null, row.title ?? NAMES[row.program?.key] ?? row.program?.name ?? "Agent",
        waitWords(row), null))
      .child(div().flex_none().ml(R.gap).text_size(12).text_color(t.ansi3)
        .child(row.since === null ? WAIT.word : waited(now - row.since))));
    return v_flex().id("waiting").w_full().h(this.high).pl(this.shade).pb(this.gap).justify_end().items_start()
      .track_focus(this.focus)
      .on_mouse_down("left", () => this.close())                    // its room round the list: a press beside it
      .on_key_down((/** @type {any} */ e, /** @type {any} */ cx) => {
        if (e.key === "escape") this.close();
        else if (e.key === "enter" && this.cursor !== null) this.go(rows[this.cursor]);
        else if ((e.key === "up" || e.key === "down") && rows.length) {
          this.cursor = panelStep(rows.length, this.cursor, e.key === "down" ? 1 : -1, () => false, 0);
          keepInView(this);
        } else return;
        cx.stop_propagation();
        cx.notify();
      })
      .child(panelSurface(t, "waiting-surface", LEAST).w_auto().min_w(LEAST).max_w_full().p(R.pad).gap(2)
        .on_mouse_down("left", (/** @type {any} */ _e, /** @type {any} */ cx) => cx.stop_propagation())
        .child(groupHead(t, WAITING.title))
        .child(rows.length ? panelList(this, "waiting-list", drawn, drawn.map((_, n) => n), this.most)
          : listNote(t, WAITING.none, false, R.inset).py(R.gap).line_height(`${LINE}px`)));
  }

  /** ROW's agent shown, the list closed: a chat tab its tab (its space first), else the agent's pane on its space and
   * tab (agent.focus), which makes a done one seen. @param {import("./logic.js").Waiting} row */
  go(row) {
    this.close();
    if (!row.tab) return void command("agent.focus", { terminal: row.key });
    const space = spaces().find((s) => (s.tabs ?? []).some((c) => c.id === row.tab));
    if (space && !space.active) command("space.select", { id: space.id });
    command("tab.select", { id: row.tab });
  }

  close() {
    closeOverlay(this.overlay);
    this.closed();
  }

  /** Once its popup is gone, however it went: the item no longer lit, its press now opening it no more. */
  closed() {
    if (shared(OPEN) === this.overlay) setShared(OPEN, Date.now());
  }
}
