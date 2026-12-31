// @ts-check
// herdr-fold's own parts, which its views and its styleguide draw with: an icon, a button, a row's button, a chip, a
// choice of a few.
import { div, image, PathBuilder, svg } from "gpui-kit";
import { h_flex, HoverCard, Input, v_flex } from "gpui-base";
import { closeOverlay, exec, layout, settings, run as command } from "herdr";
import { ringArc } from "./agents.js";
import { BRANDS, ICONS } from "./icons.js";
import { tile } from "./layers.js";

/** @typedef {import("./icons.js").IconName} IconName */
import { agentPicture, avatarFill, BADGE, badgeSpot, diffRows, lastLine, LIST, networkLook, NOTE_MS, PAD,
  shortCount } from "./logic.js";
import { filePlace, RHYTHM as R } from "./timeline.js";

export const GAP = 4;              // between two hover backgrounds side by side (tabs, icon buttons) or two icons
// px: a thumb a view draws by hand (a zoomed picture's, a graph's canvas), in from the edge, long at least
export const THUMB = 6, THUMB_IN = 3, THUMB_LEAST = 24;
// fixed-width text's one font, every view's and the styleguide's: the layout's terminals' (herdr-fold's own, which
// fonts/ brings), else the person's
export const CODE_FONT = "herdr-fold Mono";
/** @returns {string} */
export const codeFont = () => /** @type {any} */ (layout())?.font ?? settings().font_family ?? CODE_FONT;
/** Code's size as the terminals': the shown layout's (herdr-fold's 12), else the person's, else 12.
 * @returns {number} */
export const codeSize = () => Number(/** @type {any} */ (layout())?.font_size ?? settings().font_size ?? 12);
/** The app's zoom now: what is set (a place, a size, a path's point) is drawn that many times as large, what is
 * measured (on_size_change's, a pointer's) is the window's own px. */
export const appZoom = () => Number(settings().zoom ?? 1);
// the scales every view keeps to, which the styleguide shows: padding and gaps on a 4 px grid, the type sizes, the
// corners (tests/test_app.py checks each value against them)
export const SPACE = [2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64];
export const TEXT = [10, 11, 12, 13, 15, 20, 28];
export const RADII = [4, 6, 8, 10];
// a card's inside, the same on every side (a row's hover pad halfway in): from logic.js, whose dock sizes need it
export { PAD };

/** The mod's icon NAME (icons.js's, Lucide's), SIZE square, in the text's color.
 * @param {import("./icons.js").IconName} name @param {number} [size] */
export const icon = (name, size = 14) => svg(ICONS[name]).size(size).flex_none();

/** A key as a cap (KEY: 1, esc, ↩), its edge seen on a lit row too; HIGH 18, 16 on a list row's line.
 * @param {string} key @param {number} [high] */
export const keyCap = (t, key, high = 18) => div().h(high).min_w(high).px(4).flex_none().flex().items_center()
  .justify_center().rounded(4).border(1).border_color(t.dim + "80").text_size(11).text_color(t.muted).child(key);

/** The context ring, 16 square: its track, and PERCENT of it from the top clockwise in COLOR, painted as GPUI paints
 * a path. @param {number} percent @param {string} color */
export function ring(t, percent, color) {
  const circle = () => PathBuilder.stroke(2).move_to(8, 2).arc_to(6, 6, 0, false, true, 8, 14)
    .arc_to(6, 6, 0, false, true, 8, 2);
  const arc = ringArc(percent);
  const share = arc === "whole" ? circle().build()
    : arc && PathBuilder.stroke(2).move_to(8, 2).arc_to(6, 6, 0, arc.large, true, arc.x, arc.y).build();
  const layer = (/** @type {any} */ path, /** @type {string} */ tone) => window.paint_path(path, tone).absolute()
    .top_0().left_0().size_full();
  return div().relative().size(16).flex_none().child(layer(circle().build(), t.raised))
    .when(Boolean(share), (e) => e.child(layer(share, color)));
}

/** A connector's mark, SIZE square (.tile.xs): its BRAND's logo (icons.js's BRANDS), a one-color mark in the text's (of
 * INSET INSET_BY smaller, centred); else NAME's letter on a tile in the avatars' colors. @param {string | null |
 * undefined} brand @param {string} name @param {number} [size] */
export function brandMark(t, brand, name, size = 14) {
  const known = /** @type {Record<string, { logo: string | null, mono: boolean }>} */ (BRANDS)[brand ?? ""];
  if (known?.logo && INSET.has(brand ?? "")) {
    return div().size(size).flex_none().flex().items_center().justify_center()
      .child(svg(known.logo).size(size - INSET_BY).flex_none().text_color(t.foreground));
  }
  if (known?.logo) {
    return known.mono ? svg(known.logo).size(size).flex_none().text_color(t.foreground)
      : image(known.logo).size(size).flex_none();
  }
  const { letter, color } = tile(name);
  return div().size(size).flex_none().flex().items_center().justify_center().rounded(4).bg(avatarFill(color, t))
    .text_size(10).line_height(`${size}px`).font_bold().text_color("#ffffff").child(letter);
}

/** A network's mark, SIZE square, as brandMark draws a connector's: its brand's logo with no tile (one-color in its
 * color or the text's), else a plain icon in muted; none for none known.
 * @param {string | null | undefined} network @param {number} [size] */
export function networkMark(t, network, size = 16) {
  const look = networkLook(network);
  if (!look) return null;
  const tone = String(look.tint);
  return look.image ? image(look.path).size(size).flex_none()
    : svg(look.path).size(size).flex_none().text_color(tone.startsWith("#") ? tone : t[tone]);
}

/** A sign-in's spinner (connectors.html's .spin): 12, in the accent, a turn in 0.9 s. */
export const spinner = (t) => icon("loader-circle", 12).text_color(t.accent).spin(900);

export const MARK = 16;            // a file's icon's square, a folder's chevron in the middle of one
/** A file's icon (logic.js's fileIcon, a path), MARK square, in its own colors. @param {string} path */
export const fileMark = (path) => image(path).size(MARK).flex_none();
const INSET = new Set(["elevenlabs"]);    // brands whose tall mark at full size outgrows the text (two bars)
const INSET_BY = 4;                       // px such a mark is drawn smaller, centred in its square

export const BUTTON = 26;          // an icon button's square
export const INDENT = 6 + 14 + 6;  // a row's content under its section's name: the head's padding, chevron and gap

/** An icon (NAME) button, 26 square, TIP its tip (LEFT: to its left, as the bar's end has them; null: none); its press
 * (PRESS gets it) never drags what it sits on; LIT in the accent, OFF dim and not pressed (an end reached).
 * @param {IconName} name @param {any} act */
export const iconButton = (t, id, name, tip, act, { size = 14, color = t.muted, left = false, lit = false, off = false,
  press = /** @type {((e: any) => void) | null} */ (null) } = {}) => {
  const button = div().id(id).size(BUTTON).flex_none().flex().items_center().justify_center().rounded(6)
    .text_color(off ? t.dim : lit ? t.accent : color).when(!left && tip !== null, (e) => e.tooltip(String(tip)))
    .when(!off, (e) => e.cursor_pointer().hover((s) => s.bg(t.hover).text_color(lit ? t.accent : t.foreground))
      .on_click((_e, cx) => act(cx)))
    .on_mouse_down("left", (e, cx) => {
      cx.stop_propagation();
      press?.(e);
    }).child(icon(name, size));
  return left && tip !== null ? HoverCard.new(`${id}-tip`).anchor("top_right").open_delay(500).close_delay(0)
    .trigger(button).content(div().mt(4).px(8).py(2).rounded(6).border_1().border_color(t.border)
      .bg(t.popover ?? t.raised).text_size(12).text_color(t.foreground).child(tip)) : button;
};

/** A list's or a floating panel's NAME, as the app's lists: 11, medium, muted. @param {string} name */
export const listName = (t, name) => div().text_size(11).font_medium().text_color(t.muted).child(name);

/** A sidebar list's head, as Spaces has it: its NAME and its BUTTONS at the end.
 * @param {string} name @param {...any} buttons */
export const listHead = (t, name, ...buttons) => h_flex().h(LIST.head).flex_none().pl(16).pr(8).items_center()
  .justify_between().child(listName(t, name)).children(buttons);

/** A menu choice's mark: a check while it is ON, else its room. @param {boolean} on */
export const checked = (t, on) => div().size(14).flex_none().text_color(t.accent)
  .when(on, (e) => e.child(icon("check")));

/** A button, its words bold as the TUI's: SOLID in the accent, as the TUI's Commit and its arrow, even while it
 * cannot be pressed; the others faint then. */
export function button(t, id, label, enabled, solid, onClick) {
  return div().id(id).h(32).px(12).flex().items_center().rounded(8).text_size(12).font_bold()
    .bg(solid ? t.solid : t.raised).text_color(solid ? t.solid_foreground : enabled ? t.foreground : t.dim)
    .when(enabled, (e) => e.cursor_pointer().on_click((_e, cx) => onClick(cx))).child(label);
}

/** @typedef {{ text: string, error: boolean, done?: boolean }} Note what was done (ERROR: what went wrong; DONE: a
 * change made, its check before it) */

/** NOTE under a list, on the card's foot, as the TUI's last row and Files' and Changes' problems: never over the rows,
 * so none moves; PAD in, PAD / 2 over it, 11, muted (an error ansi1), wrapping; a change DONE in the text's color,
 * after the check in ansi2 (12, centred on the words' line). @param {Note} note */
export const footNote = (t, note) => note.done && !note.error
  ? h_flex().flex_none().px(PAD).pt(PAD / 2).pb(PAD).gap(6).items_center().text_size(11).text_color(t.foreground)
    .child(icon("check", 12).text_color(t.accent)).child(div().min_w(0).child(note.text))
  : div().flex_none().px(PAD).pt(PAD / 2).pb(PAD).text_size(11).text_color(note.error ? t.ansi1 : t.muted)
    .child(note.text);

/** NOTE (or none) on HOLDER's line, a done thing's gone after NOTE_MS unless another came meanwhile, an error's kept.
 * @param {{ note: Note | null }} holder @param {Note | null} note */
export function keepNote(holder, note, cx) {
  holder.note = note;
  if (note && !note.error) {
    cx.timer.after(NOTE_MS, (/** @type {any} */ cx) => {
      if (holder.note !== note) return;
      holder.note = null;
      cx.notify();
    });
  }
  cx.notify();
}

// views drawn: each one's measured elements an id of its own, as the app keeps an element's last size by its id and
// tells a second one of that id and size none (two chats or previews side by side, the styleguide's specimens)
let views = 0;
/** VIEW's own number, taken on its first draw (a specimen is made without its constructor). @param {any} view */
export const viewId = (view) => (view.uid ??= views++);

export const SPINNER = [..."⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"];     // a request under way, as the TUI's: ✦ writing, Issues loading
export const SPRING = { response: 240, damping: 1 };   // a fold opening or shutting, sprung by the app, no overshoot

/** A fold's chevron, SIZE square in COLOR: SHUT's icon while shut, OPEN's while open, the one fading into the other as
 * the app springs its section (GPUI turns nothing once, so the two cross). @param {string} id @param {boolean} open
 * @param {number} [size] @param {string} [color] @param {[IconName, IconName]} [names] */
export const fold = (id, open, size = 14, color = undefined, names = ["chevron-right", "chevron-down"]) =>
  div().id(id).relative().size(size).flex_none().when(Boolean(color), (e) => e.text_color(String(color)))
    .children(names.map((name, n) => icon(name, size).id(`${id}-${n}`).absolute().top_0().left_0()
      .opacity(Number(open) === n ? 1 : 0).spring("opacity", SPRING)));

/** COUNT in a round badge on an icon INSET in from its relative box's top and right (logic.js's badgeSpot), short when
 * large (1.2k), in the accent, BADGE high and at least as wide, its number 10 semibold, as VS Code's; none at 0, out
 * of the flow, so nothing moves as it comes, goes or grows. @param {number} count @param {number} inset */
export const countBadge = (t, count, inset, at = badgeSpot(inset)) => div().absolute().top(at).right(at)
  .when(count > 0, (e) => e.child(div().h(BADGE).min_w(BADGE).px(4).flex().items_center().justify_center()
    .rounded_full().bg(t.accent).text_color(t.accent_foreground ?? t.background).text_size(10)
    .line_height(`${BADGE}px`).font_semibold().child(shortCount(count))));

const DOT = 9;                       // px: a tab's state dot, ringed 2

/** A state's DOT (a color), ringed in RING (the color behind it): at a square tab's top-right corner (the rail's), or
 * centred on its icon's, INSET in (the dock's flat tabs), as a count's badge. @param {string} dot @param {string} ring
 * @param {number | null} [inset] */
export const cornerDot = (dot, ring, inset = null, at = inset === null ? -3 : inset - DOT / 2) => div().absolute()
  .top(at).right(at).size(DOT).rounded_full().bg(dot).border_2().border_color(ring);

/** A square tab, as a folded side shows its panels: CONTENT (a GLYPH square icon), SIZE square, the shown one (ACTIVE)
 * on the selection, a state's DOT at its corner or a COUNT's badge on the icon's; the mouse on it names it (TIP).
 * @param {any} content @param {any} how */
export function iconTab(t, id, content, { size = 30, glyph = 15, active = false, dot = null, count = 0, tip, act }) {
  return div().id(id).relative().size(size).flex_none().flex().items_center().justify_center().rounded(6)
    .cursor_pointer().tooltip(tip).text_size(15).bg(active ? t.selected : t.raised)
    .text_color(active ? t.foreground : t.muted).hover((s) => s.bg(t.hover)).on_click((_e, cx) => act(cx))
    .child(content)
    .when(Boolean(dot), (e) => e.child(cornerDot(/** @type {string} */ (dot), t.chrome)))
    .child(countBadge(t, count, (size - glyph) / 2));
}

/** A state's mark, as herdr marks an agent's: a disc in its color (working, blocked, done), a ring when idle, a faint
 * dot when closed or none (STATE empty). @param {string | null | undefined} state */
export function stateMark(t, state) {
  const color = state ? t[state] ?? t.dim : t.dim;
  const mark = state === "idle" ? div().size(7).rounded_full().border_1().border_color(color)
    : div().size(state ? 7 : 5).rounded_full().bg(color);
  return div().w(STATE_MARK).flex_none().flex().items_center().justify_center().child(mark);
}
export const STATE_MARK = 10;      // px: a state mark's room

/** The lock's mark, in a state mark's room: a locked space's (in its state's place), machine's or question's. */
export const lockMark = (t) => div().w(STATE_MARK).flex_none().flex().items_center().justify_center()
  .child(icon("lock", 12).text_color(t.dim));

/** The same at a square tab's top-right corner, on the folded sidebar, in the state's dot's place. */
export const cornerLock = (t) => div().absolute().top(0).right(0).child(icon("lock", 12).text_color(t.muted));

/** A text field, as each of the mod's: bordered, no fill of its own, 32 high; INPUT, then MORE (switches) inside it.
 * @param {any} input @param {...any} more */
export function field(t, id, input, ...more) {
  return h_flex().id(id).h(32).pl(12).pr(more.length ? 4 : 12).gap(2).items_center().rounded(8).border_1()
    .border_color(t.border).cursor_text()
    .child(Input.new(input).flex_1().h_full().text_size(12).text_color(t.foreground)).children(more);
}

/** A row's own small button, saying what it does when the mouse rests on it. */
export function small(t, id, label, tip, enabled, onClick) {
  return div().id(id).h(20).min_w(20).px(6).flex().items_center().justify_center().rounded(4).text_size(12)
    .font_semibold().text_color(enabled ? t.foreground : t.dim).tooltip(tip)
    .when(enabled, (e) => e.cursor_pointer().hover((s) => s.bg(t.raised).text_color(t.foreground))
      .on_click((_e, cx) => {
        cx.stop_propagation();                          // the row's own click (its diff) stays out of it
        onClick(cx);
      }))
    .child(label);
}

export const END = 24;             // a row's last column, git's letter in its middle

/** A choice of a few, as GitHub's Open and Closed: LIST's [value, label] side by side, the CHOSEN one raised and bold
 * (a chosen chip, never the accent: that is a button's); a click on another gives PICK its value.
 * @param {[string, string][]} list @param {(value: string, cx: any) => void} pick */
export function choices(t, id, list, chosen, pick) {
  return h_flex().flex_none().gap(6).children(list.map(([value, label]) => div().id(`${id}-${value}`).h(24).px(8)
    .flex().items_center().rounded(6).text_size(12).cursor_pointer()
    .when(value === chosen, (e) => e.bg(t.raised).text_color(t.foreground).font_bold())   // a chosen chip: no accent
    .when(value !== chosen, (e) => e.text_color(t.muted).hover((s) => s.bg(t.hover))
      .on_click((_e, cx) => pick(value, cx)))
    .child(label)));
}

// a switch's pill, its knob and the knob's inset: center-chat.html's Ultracode's, and connectors.html's .sw on a
// list's 16 line (the + menu's connectors)
const SWITCH = { row: { wide: 34, high: 20, knob: 14, inset: 3 }, line: { wide: 28, high: 16, knob: 12, inset: 2 } };

/** A switch: a pill (34 × 20, its 14 px knob 3 in; on a list's LINE 28 × 16, the knob 12, 2 in), the knob at the left
 * while off, at the right on the accent while ON; while it cannot be pressed (ENABLED false), faint.
 * @param {boolean} [line] */
export const toggle = (t, id, on, enabled, act, line = false, { wide, high, knob, inset } = SWITCH[line ? "line"
  : "row"]) => div().id(id).w(wide).h(high).flex_none().relative().rounded_full()
  .bg(on ? t.accent : t.raised).when(!enabled, (e) => e.opacity(0.5))
  .when(enabled, (e) => e.cursor_pointer().on_click((_e, cx) => act(cx)))
  .child(div().absolute().top(inset).left(on ? wide - knob - inset : inset).size(knob).rounded_full()
    .bg(on ? t.accent_foreground ?? t.background : t.muted));

/** A source's tag (connectors.html's .tagb), never in a hue: its WORD, 11, 16 high, muted on a raised chip.
 * @param {string} word */
export const scopeTag = (t, word) => div().h(16).flex_none().px(6).flex().items_center().rounded(4).bg(t.raised)
  .text_size(11).line_height("16px").text_color(t.muted).child(word);

export const ACTION = 26;          // px: a properties button, center-chat.html's .btn

/** A properties button (connectors.html's .btn, .go2, .ghost), ACTION high: LOOK "solid" on the accent, "raised",
 * or "plain" in muted; one that cannot be pressed now (USABLE false) faint, a TIP saying why. @param {string} id
 * @param {string} label @param {string} look @param {(cx: any) => void} press @param {string | null} [tip] */
export function actButton(t, id, label, look, usable, press, tip = null) {
  const solid = look === "solid", raised = look === "raised";
  return div().id(id).h(ACTION).min_w(0).px(PAD).flex().items_center().rounded(8)
    .when(solid, (e) => e.bg(t.solid).font_bold()).when(raised, (e) => e.bg(t.raised))
    .text_color(solid ? t.solid_foreground : !usable ? t.dim : raised ? t.foreground : t.muted)
    .when(usable, (e) => e.cursor_pointer().on_click((/** @type {any} */ _e, /** @type {any} */ cx) => press(cx)))
    .when(usable && !solid, (e) => e.hover((/** @type {any} */ s) => s.bg(t.hover).text_color(t.foreground)))
    .when(Boolean(tip), (e) => e.tooltip(tip ?? ""))
    .child(div().min_w(0).truncate().child(label));
}

/** A properties LINE ([label, value, a third or null]), 20 high: its label muted in a column LABEL px wide, its value
 * in the CODE font 11 (null: a phrase, in the text's), the third muted at the end. @param {string} id
 * @param {[string, string, string | null]} line @param {number} label @param {string | null} code */
export const propertyLine = (t, id, [name, value, third], label, code) => h_flex().id(id).h(20).flex_none().gap(8)
  .items_center().tooltip(value).child(div().w(label).flex_none().truncate().text_color(t.muted).child(name))
  .child(code ? div().flex_1().min_w(0).truncate().font_family(code).text_size(11).child(value)
    : div().flex_1().min_w(0).truncate().child(value))
  .when(Boolean(third), (e) => e.child(div().flex_none().text_color(t.muted).child(third ?? "")));

/** A view's thumbs where it moves itself (zoom.js's thumbs(): V down its right edge, H along its foot, null where it
 * fits), the app's bars in the dim text at 85%; a press on one hands GRAB its axis and length. @param {string} id
 * @param {{ v: any, h: any }} bars @param {(bar: { axis: string, length: number }, e: any, cx: any) => void} grab */
export function thumbBars(t, id, { v, h }, grab) {
  const bar = (/** @type {string} */ axis, /** @type {{ from: number, length: number }} */ one) => (axis === "v"
    ? div().right(THUMB_IN).top(one.from).w(THUMB).h(one.length)
    : div().bottom(THUMB_IN).left(one.from).h(THUMB).w(one.length)).id(`${id}-thumb-${axis}`).absolute()
    .rounded_full().bg(`${t.dim}d9`)
    .on_mouse_down("left", (/** @type {any} */ e, /** @type {any} */ cx) => grab({ axis, length: one.length }, e, cx));
  return [...(v ? [bar("v", v)] : []), ...(h ? [bar("h", h)] : [])];
}

/** A count on a chip, as the TUI sidebar's sections show theirs. */
export function chip(t, text) {
  return div().flex_none().px(6).rounded(4).text_size(11).font_semibold().bg(t.raised).text_color(t.foreground)
    .child(text);
}

/** A choice of a few as one control (usage.html's .seg): LIST's [value, label] on the window's level, BUTTON high;
 * the CHOSEN one raised, a press on another gives PICK its value, OFF's greyed. @param {string} id @param {any[]} [off]
 * @param {[string, string][]} list @param {string | null} chosen @param {(value: string, cx: any) => void} pick */
export function segmented(t, id, list, chosen, pick, off = []) {
  return h_flex().id(id).h(BUTTON).flex_none().p(2).gap(2).items_center().rounded(8).border_1()
    .border_color(t.border).bg(t.canvas).children(list.map(([value, label]) => div().id(`${id}-${value}`).h_full()
      .px(8).flex().items_center().rounded(6).text_size(12).whitespace_nowrap()
      .when(value === chosen, (e) => e.bg(t.raised).text_color(t.foreground))
      .when(off.includes(value) && value !== chosen, (e) => e.text_color(t.dim))
      .when(value !== chosen && !off.includes(value), (e) => e.text_color(t.muted).cursor_pointer()
        .hover((/** @type {any} */ s) => s.bg(t.hover).text_color(t.foreground))
        .on_click((/** @type {any} */ _e, /** @type {any} */ cx) => pick(value, cx)))
      .child(label)));
}

/** A model's or a part's swatch (usage.html's .sw2): SIZE square, its corners 2, in COLOR. @param {string} color
 * @param {number} [size] */
export const swatch = (color, size = 8) => div().size(size).flex_none().rounded_xs().bg(color);

export const SAVING = 600000;         // ms macOS's save panel or chooser waits: the most exec() waits
// macOS's save panel (osascript's): ARGV its prompt, the file's name and the folder it opens on; "" for none
// (cancelled)
const SAVE = "function run(argv) { const app = Application.currentApplication(); app.includeStandardAdditions = true; "
  + "app.activate(); try { return app.chooseFileName({ withPrompt: argv[0], defaultName: argv[1], "
  + "defaultLocation: Path(argv[2]) }).toString(); } catch (e) { if (e.errorNumber === -128) return ''; throw e; } }";

/** The file macOS's save panel names (PROMPT its words, NAME the file's at first, in FOLDER at first; a file there
 * replaced only as the panel asks); "" when cancelled. Throws why it could not ask. @param {string} prompt
 * @param {string} name @param {string} folder */
export async function savePanel(prompt, name, folder) {
  const done = await exec("osascript", ["-l", "JavaScript", "-e", SAVE, prompt, name, folder], { timeout: SAVING });
  if (done.code !== 0) throw new Error(lastLine(done));
  return done.stdout.trim();
}

// how this Mac's user has a time written (Language & Region): macOS's own pattern for each template, asked once a run
const FORMS = "ObjC.import('Foundation'); const f = (t) => $.NSDateFormatter.dateFormatFromTemplateOptionsLocale(t, 0, "
  + "$.NSLocale.currentLocale).js; JSON.stringify({ time: f('jmm'), day: f('MMMdjmm'), year: f('yMMMdjmm'), "
  + "weekday: f('EEEMMMdjmm') })";
/** @type {Promise<any> | null} */
let forms = null;

/** This Mac's forms of a time (timeline.js's setForms), asked of macOS once; null where it cannot say. */
export function systemForms() {
  forms = forms ?? exec("osascript", ["-l", "JavaScript", "-e", FORMS])
    .then((done) => (done.code === 0 ? JSON.parse(done.stdout) : null)).catch(() => null);
  return forms;
}

const NOTE_DOT = { error: "ansi1", warning: "ansi3" };   // a note's level's color: an error red, a warning yellow

/** A NOTE (a toast's props) as the app's own toast draws it, while An agent waits on you is off: its icon (else its
 * level's dot), the title and the body's first line; a click runs its action and closes it. @param {{ title?: string,
 * body?: string, level?: string, icon?: string, overlay?: string, action?: { name: string, args?: any } }} note */
export const noteToast = (t, note) => h_flex().id("note").size_full().px(16).gap(12).items_center().bg(t.popover)
  .cursor_pointer().hover((s) => s.bg(t.hover)).on_click(() => {
    if (note.action?.name) command(note.action.name, note.action.args ?? {});
    if (note.overlay) closeOverlay(note.overlay);
  })
  .child(note.icon ? image(note.icon).w(18).h(18).flex_none()
    : div().size(8).rounded(4).flex_none().bg(t[NOTE_DOT[/** @type {"error" | "warning"} */ (note.level)] ?? "accent"]))
  .child(div().flex_1().min_w(0).flex().flex_col()
    .child(div().truncate().font_semibold().text_size(13).text_color(t.foreground).child(note.title ?? ""))
    .when(Boolean(note.body), (e) => e.child(div().truncate().text_size(12).text_color(t.muted)
      .child(String(note.body).split("\n", 1)[0]))));

/** A file's change in the timeline and in the card Claude waits on: its name, folder from ROOT and counts over a
 * hairline, its numbered lines, a long one wrapped; MAX px high at most (the card's), scrolled past it.
 * @param {{ path: string, lines: string[] }} change @param {string} root @param {number | null} [max] */
export function diffBox(t, code, change, root, max = null) {
  const added = change.lines.filter((l) => l.startsWith("+")).length;
  const removed = change.lines.filter((l) => l.startsWith("-")).length;
  const { name, folder } = filePlace(change.path, root);
  const line = (/** @type {{ kind: string, number?: number, text?: string }} */ { kind, number, text }) =>
    kind === "gap" ? div().h(8) : h_flex().w_full().items_start().gap(R.inset).px(R.gap)
      .when(kind === "+", (e) => e.bg(t.ansi2 + "18")).when(kind === "-", (e) => e.bg(t.ansi1 + "18"))
      .child(div().w(32).flex_none().text_right().text_color(t.dim).child(number === undefined ? "" : String(number)))
      .child(div().w(10).flex_none().text_color(kind === "+" ? t.ansi2 : kind === "-" ? t.ansi1 : t.dim)
        .child(kind === "+" || kind === "-" ? kind : ""))
      .child(div().flex_1().min_w(0).child(text ?? ""));
  const rows = v_flex().py(R.pad).font_family(code).text_size(12).children(diffRows(change.lines).map(line));
  return v_flex().rounded(6).border(1).border_color(t.border).bg(t.chrome).overflow_hidden()
    .child(h_flex().px(R.gap).py(R.pad).gap(R.gap).border_b(1).border_color(t.border).text_size(12)
      .child(div().flex_none().font_family(code).child(name))
      .child(div().flex_1().min_w(0).truncate().text_color(t.muted).child(folder))
      .child(div().text_color(t.ansi2).child(`+${added}`)).child(div().text_color(t.ansi1).child(`−${removed}`)))
    .child(max ? div().id("change").max_h(max).overflow_y_scrollbar().child(rows) : rows);
}

/** PROGRAM's icon (agentPicture's), SIZE square, a one-color one in the text's color; null while not known.
 * @param {any} program @param {number} size */
export function agentMark(program, size) {
  const picture = agentPicture(program);
  return !picture ? null : picture.tint ? svg(picture.path).size(size).flex_none()
    : image(picture.path).size(size).flex_none();
}
