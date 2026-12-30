// @ts-check
// Cmd+V in the app by the TUI's rule (logic.js's pasteVerdict), and the locks and the switch both clients keep
// (core/locks.py). A paste's text stays in this module's memory: the app writes shared values and props to its files.
import { div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { agents, closeOverlay, exec, focused, home, openOverlay, panes, readTextFile, run as command, setShared, shared,
  spaces } from "herdr";
import { LOCKS } from "./helper.js";
import { isLocked, pastedPart, pastePlace, pasteStart, pasteVerdict } from "./logic.js";
import { actButton, codeFont, iconButton, keyCap } from "./parts.js";

/** @typedef {import("./logic.js").Lock} Lock */
/** @typedef {import("./logic.js").Written} Written */
const KEPT = "herdr-fold.locks";              // shared: core/locks.py's answer, whether it asks and the locks
const WRITTEN = "herdr-fold.written";         // shared: where something was last written, its space the current one
const LOOK = 2000, AWAY = 60000;              // ms between two looks at the locks' file (the TUI's), after a failed one
const HELD = 400;                             // ms: a Cmd+V this soon after another is a held key's, never an answer
const BACK = 60;                              // ms: the question gone, the terminal has the keys again
const PAD = 12, LINE = 18, LINES = 3, HEAD = 26, SAID = 16, GAP = 8;                   // px, and the text's lines shown
/** The dialog's size, by what a paste there does. @param {"ask" | "locked"} verdict */
export const pasteSize = (verdict) => ({ width: 440, height: 2 * PAD + HEAD + GAP + SAID
  + (verdict === "ask" ? 2 * GAP + LINES * LINE + 2 + GAP : 0) + GAP + 4 + HEAD + 2 });
const SETTLER = ".config/herdr-fold/fold_spaces.py";      // the TUI's own part, where it is installed (settle)

/** @type {((source: string, args: string[], root: string, on: string | null) => Promise<any>) | null} main.js's */
let core = null;
/** @type {Record<string, string>} each folder on this computer → its real path, as core/locks.py keeps it */
const real = {};
/** @type {Map<string, PastedField>} the spaces' own text fields, each by its tab: a chat's prompt, an editor */
const fields = new Map();
/** @typedef {{ verdict: "ask" | "locked", space: string, back: Written | null, last: string | null, text: string,
 *   field: PastedField | null, drop: () => void, overlay: string }} Question */
/** @type {Question | null} the question open now */
let question = null;
let pressed = 0;                              // when Cmd+V last came

/** Whether a paste into another space asks, and the locks (none where it does not: they would refuse nothing).
 * @returns {{ ask: boolean, locked: Lock[] }} */
export function guard() {
  const kept = /** @type {any} */ (shared(KEPT)), ask = kept?.ask !== false;
  return { ask, locked: ask && Array.isArray(kept?.locked) ? kept.locked : [] };
}

/** Whether SPACE is locked, itself or with its machine. @param {any} space */
export const spaceLocked = (space) => isLocked(guard().locked, space.machine ?? null,
  space.machine ? space.folder : real[space.folder] ?? space.folder);

/** Whether MACHINE is locked as a whole. @param {string | null} machine */
export const machineLocked = (machine) => Boolean(machine) && isLocked(guard().locked, machine, null);

const keep = (/** @type {any} */ { ask, locked }) => setShared(KEPT, { ask, locked });

/** FOLDER on MACHINE (null: this computer; no FOLDER: the whole machine) locked, or not ON, in both clients.
 * @param {string | null} machine @param {string | null} folder @param {boolean} on */
export async function lock(machine, folder, on) {
  if (core) keep(await core(LOCKS, ["lock", machine ?? "", folder ?? "", on ? "on" : "off"], home(), null));
}

/** A paste into another space asks from now on, or not (ON): the TUI's key follows, where it is installed.
 * @param {boolean} on */
export async function askFirst(on) {
  if (!core) return;
  keep(await core(LOCKS, ["ask", on ? "on" : "off"], home(), null));
  if (await readTextFile(`${home()}/${SETTLER}`)) await exec("python3", [`${home()}/${SETTLER}`, "settle"]);
}

/** What is kept followed, changed here or in the TUI, and the spaces' folders' real paths learnt, from the tab bar's
 * copy: PYTHON reads it (main.js's), only when the file or a folder is another. @param {any} python */
export function followLocks(python, cx) {
  core = python;
  let file = "", was = /** @type {string | null | undefined} */ (undefined), next = 0;
  const look = async () => {
    const now = file ? await readTextFile(file) : undefined;
    const fresh = spaces().filter((s) => !s.machine && s.folder && !(s.folder in real)).map((s) => s.folder);
    if (file && now === was && !fresh.length) return;
    const found = await python(LOCKS, ["read", ...fresh], home(), null);
    [file, was] = [found.file, now];
    Object.assign(real, found.real);
    keep(found);
  };
  const again = () => {
    if (Date.now() < next) return;
    next = Infinity;                          // one look at a time
    look().then(() => (next = 0), () => (next = Date.now() + AWAY));
  };
  again();
  cx.timer.every(LOOK, again);
}

/** Something was written at PLACE: its space is the current one. @param {Written} place */
export function wrote(place) {
  if (JSON.stringify(place) !== JSON.stringify(shared(WRITTEN))) setShared(WRITTEN, place);
}

/** @type {Set<string> | null} the agents at work at the last look */
let working = null;
/** An agent gone to work in the space in front was written to: from the tab bar's copy, each second. */
export function followWork() {
  const now = agents().filter((a) => a.status === "working"), was = working;
  const begun = was && now.find((a) => !was.has(a.address) && a.space === focused()?.space);
  if (begun) wrote({ space: begun.space, tab: begun.tab, pane: begun.pane });
  working = new Set(now.map((a) => a.address));
}

/** The clipboard's text as a field takes it; "" for a picture, a file or nothing. */
const clipboard = (/** @type {any} */ cx) => (cx.read_from_clipboard() ?? "").replace(/\r\n?/g, "\n");

/** What a paste where the keys are does, HERE its place: the verdict, the space last written in while it is open, and
 * where a paste would go there (none where that is locked). */
function look() {
  const at = focused(), space = spaces().find((s) => (at ? s.id === at.space : s.active));
  if (!space) return null;
  const written = /** @type {Written | null} */ (shared(WRITTEN) ?? null);
  const last = spaces().find((s) => s.id === written?.space) ?? null;
  const verdict = pasteVerdict(space.id, last?.id ?? null, spaceLocked(space), guard().ask);
  return { verdict, last: last && last.id !== space.id ? last.id : null,
    here: { space: space.id, tab: at?.tab ?? null, pane: at?.pane ?? null },
    back: last && written && last.id !== space.id && !spaceLocked(last)
      ? pastePlace(last, written, panes(), [...fields.keys()]) : null };
}

/** Cmd+V where the app's own paste would be, a terminal's: pasted, or asked about first; with the question open, its
 * answer. */
export function pasteAsked(cx) {
  const held = Date.now() - pressed < HELD;
  pressed = Date.now();
  if (question) return void (held || pasteAnswer("here", cx));
  pasteTerminal(cx);
}

function pasteTerminal(cx) {
  const seen = focused()?.terminal ? look() : null;         // none there: the app's paste goes nowhere
  if (seen && seen.verdict !== "paste") {
    return ask({ ...seen, verdict: seen.verdict, space: seen.here.space, text: clipboard(cx), field: null,
      drop: () => {} });
  }
  if (seen) wrote(seen.here);
  command("terminal.paste");
}

/** A text field of a space's own (a chat's prompt, an editor), which the app pastes into by itself: a paste noticed as
 * its text changes and asked about with the text in it, as nothing is sent by that. */
export class PastedField {
  /** @param {any} state its Input's, Textarea's or Editor's */
  constructor(state) {
    this.state = state;
    this.had = String(state.value());
  }

  /** It is TAB's: a paste may go back to it. @param {string | null | undefined} tab */
  stands(tab) {
    if (tab) fields.set(tab, this);
  }

  /** From its change. */
  changed(cx) {
    const before = this.had, now = (this.had = String(this.state.value()));
    this.stands(focused()?.tab);
    if (!guard().ask) return;                               // off, no paste reads the clipboard
    const part = pastedPart(before, now, this.state.selected_range().end, () => clipboard(cx));
    if (part) cx.timer.after(0, (/** @type {any} */ cx) => this.pasted(before, part, clipboard(cx), cx));
  }

  /** TEXT pasted over PART of what it held BEFORE. @param {string} before @param {{ at: number, was: string }} part
   * @param {string} text */
  pasted(before, part, text, cx) {
    const seen = look();
    if (!seen || question) return;
    if (seen.verdict === "paste") return wrote(seen.here);
    const drop = () => {
      this.state.set_value(this.had = before);
      this.state.set_selected_range({ start: part.at, end: part.at + part.was.length });
    };
    if (seen.verdict === "locked") drop();
    pressed = Date.now();
    ask({ ...seen, verdict: seen.verdict, space: seen.here.space, text, field: this,
      drop: seen.verdict === "locked" ? () => {} : drop });
    cx.notify();
  }

  /** TEXT put in at its cursor, asked about already. @param {string} text */
  take(text) {
    this.state.focus();
    this.state.replace(text);
    this.had = String(this.state.value());
  }
}

/** @param {Omit<Question, "overlay">} asked */
function ask(asked) {
  question = { ...asked, overlay: "" };
  question.overlay = openOverlay({ mod: "herdr-fold", kind: "dialog", ...pasteSize(asked.verdict),
    props: { part: "paste" } });
}

/** The open question answered HOW: "here", the space current from then on; "back", in the one last written in; "drop";
 * "unlock". A terminal takes the clipboard alone: with another text on it by now, or another space in front, it is
 * asked anew. CX the tab bar's: what the dialog itself starts ends with it. @param {string} how */
export function pasteAnswer(how, cx) {
  if (how === "unlock") return unlock(cx);
  const asked = question;
  if (!asked || (how === "here" && asked.verdict === "locked") || (how === "back" && !asked.back)) return;
  const place = how === "back" ? asked.back : null, into = place && fields.get(String(place.tab));
  const other = clipboard(cx) !== asked.text, moved = focused()?.space !== asked.space;
  if (other && place && !into && asked.field) return;
  question = null;
  closeOverlay(asked.overlay);
  if (how === "drop") {
    asked.drop();
    asked.field?.state.focus();
  } else if ((other || moved) && !asked.field) cx.timer.after(BACK, pasteTerminal);
  else if (place) {
    asked.drop();
    command("space.select", { id: place.space });
    command("tab.select", { id: place.tab });
    if (place.pane) command("pane.focus", { pane: place.pane });
    wrote(place);
    cx.timer.after(BACK, () => void (into ? into.take(asked.text) : command("terminal.paste")));
  } else if (asked.field) {
    asked.field.state.focus();
    wrote({ space: asked.space, tab: focused()?.tab ?? null, pane: null });
  } else {
    cx.timer.after(BACK, (/** @type {any} */ cx) => {
      const seen = look();
      if (seen) wrote(seen.here);
      command("terminal.paste");
    });
  }
}

/** The locked space unlocked, itself and its machine; nothing pasted. */
function unlock(cx) {
  const asked = question, space = spaces().find((s) => s.id === asked?.space);
  if (!asked || asked.verdict !== "locked" || !space) return;
  pasteAnswer("drop", cx);
  cx.spawn(async () => {
    if (machineLocked(space.machine)) await lock(space.machine, null, false);
    if (spaceLocked(space)) await lock(space.machine, space.folder, false);
  });
}

/** The dialog's answer HOW, handed to the tab bar (pasteAnswer). @param {string} how */
const say = (how) => command(`herdr-fold.paste-${how}`);

/** The question (its dialog, OVERLAY): the space it would go into, the one last written in, the text's start, and its
 * keys on its buttons, none lit: Enter answers nothing. FACE: a space's mark and name (spaces.js's). */
export class PasteQuestion {
  /** @param {string} overlay @param {(t: any, id: string, locked?: boolean) => { name: string, mark: any }} face */
  constructor(overlay, face, cx) {
    this.overlay = overlay;
    this.face = face;
    this.focus = cx.focus_handle();
    cx.timer.after(0, () => (question?.overlay === overlay ? this.focus.focus() : closeOverlay(overlay)));
  }

  /** Its keys but Cmd+V, which the layout's binding hands to pasteAsked here too. */
  key(e, cx) {
    const how = { tab: "back", u: "unlock", escape: "drop" }[String(e.key)];
    if (!how) return;
    say(how);
    cx.stop_propagation();
  }

  render(t) {
    return !question ? div() : this.draw(t, question).track_focus(this.focus)
      .on_key_down((/** @type {any} */ e, /** @type {any} */ cx) => this.key(e, cx));
  }

  /** The question ASKED, as it stands in its dialog. @param {Omit<Question, "overlay" | "field" | "drop">} asked */
  draw(t, asked) {
    const locked = asked.verdict === "locked", { name, mark } = this.face(t, asked.space, locked);
    const last = asked.last ? this.face(t, asked.last).name : null;
    const act = (/** @type {string} */ id, /** @type {string} */ words, /** @type {string} */ key,
      look = "raised") => actButton(t, `paste-${id}`, words, look, true, () => say(id)).flex_none().text_size(12)
      .gap(6).child(keyCap(t, key, 16));
    return v_flex().id("paste").size_full().p(PAD).gap(GAP).text_size(13).text_color(t.foreground)
      .child(h_flex().h(HEAD).flex_none().gap(8).items_center().child(mark)
        .child(div().flex_1().min_w(0).truncate().font_semibold().child(locked ? `${name} is locked`
          : `Paste into ${name}?`))
        .child(iconButton(t, "paste-close", "x", "Cancel", () => say("drop"))))
      .child(h_flex().h(SAID).flex_none().items_center().text_size(12).text_color(t.muted)
        .when(locked, (e) => e.child("Nothing was pasted."))
        .when(Boolean(last), (e) => e.child(div().flex_none().when(locked, (s) => s.ml(4)).child("You last wrote in"))
          .child(div().min_w(0).ml(4).truncate().text_color(t.foreground).child(String(last)))))
      .when(!locked, (e) => e.child(div().h(2 * GAP + LINES * LINE + 2).flex_none().px(PAD).py(GAP).rounded(8).border(1)
        .border_color(t.border).bg(t.background).child(div().h(LINES * LINE).overflow_hidden().font_family(codeFont())
          .text_size(12).line_height(`${LINE}px`).when(!asked.text, (s) => s.text_color(t.muted))
          .child(asked.text ? pasteStart(asked.text) : "A picture, or a file"))))
      .child(h_flex().mt(4).h(HEAD).flex_none().gap(6).items_center()
        .child(act("drop", "Cancel", "esc", "plain"))
        .child(div().flex_1())
        .when(locked, (e) => e.child(act("unlock", "Unlock", "U")))
        .when(Boolean(asked.back), (e) => e.child(act("back", `Paste in ${last}`, "tab").flex_shrink_1()))
        .when(!locked, (e) => e.child(act("here", "Paste here", "⌘V"))));
  }

  /** Its dialog gone some other way (the app's own Esc, a press beside): cancelled. */
  closed() {
    if (question?.overlay !== this.overlay) return;
    question.drop();
    question = null;
  }
}
