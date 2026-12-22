// @ts-check
// The Agents tab's Usage (usage.html's Riport): the filters, the summary, each day, a month, the projects, two tables;
// a window's blocks (analysis.html#usage-windows), a chat unfolding to its files. Core's words (report.py).
import { div, PathBuilder } from "gpui-kit";
import { h_flex, v_flex, Input, InputState, Popover, ScrollHandle } from "gpui-base";
import { home, notify, readTextFile, spaces, writeTextFile } from "herdr";
import { FILTER, reopenChat } from "./chats.js";
import { AGENT_STATE, REPORT, TOKENS } from "./helper.js";
import { levelFill, levelInk, toneInk, usageAgents } from "./layers.js";
import { fileIcon, said } from "./logic.js";
import { listNote, panelRow, panelSurface } from "./menus.js";
import { actButton, agentMark, BUTTON, field, fileMark, icon, PAD, savePanel, segmented, spinner, swatch }
  from "./parts.js";
import { showPreview } from "./preview.js";
import { amountTyped, axisLabels, budgetRows, chatCells, chatKey, columns, fileRows, filesArgs, foundWords, indexed,
  listed, markedRow, modelCells, monthLine, PERIOD, previewOf, projectBars, reportArgs, summaryCells, ticks, tipFor,
  windowCells } from "./report.js";
import { format, written } from "./timeline.js";

const POLL = 60000;                // ms between two reads while it shows
const AGENTS_EVERY = 300000;       // ms the agents' plans are kept before they are asked again
const WIDE = 1000;                 // px: the report's column at most, usage.html's .rcol
const APART = 20;                  // px between two of its blocks
const PLOT = 180, GUTTER = 40;     // px: the days' plot's height, its ticks' column (usage.html's .plot, .ytick)
const COLUMN = 24, SLOT = "70%";   // px: a day's column at most; its share of its day's room where that is narrow
const NAMED = 10;                  // days named under their columns at most: past them every few
const HEAD = 20, FOOT = 20;        // px over and under the month's plot: the budget's words, the days' names
const CLEAR = 20;                  // px from the pace's end to its words
const HALF = 320;                  // px: the month and the projects side by side from this much room each
const TIP = 168;                   // px: a day's tip at least
const MONTH = 170;                 // px: the month's plot's height
const DOT = 8, RING = 2;           // px: today's point, the surface's ring round it
const PACE = "66";                 // the pace's line: its model's color at 40%
const NAMES = 90, BAR = 0.7;       // px: the projects' names' column; the longest bar's share of its room
const BUDGET = 300, FIELD = 28;    // px: the budget's popover, a field's line (the Agent panel's add form's)
const SET_BUDGET = "Set a budget…";          // the month card's button while its agent has no budget (core's: Budget…)
const LIST = 240;                  // px: the scope's list
// px: the tables' columns after the first, in core's order (report.py's COLUMNS); the first takes the rest
const CHATS = [96, 48, 40, 52, 44, 96], MODELS = [60, 48, 68, 64, 48, 92];
const WINDOW = [110, 110, 52, 60, 52];   // px: a window's chats' columns after the first (core's COLUMNS.window)
const FILES = [52, 60, 52];        // px: a file's reads, tokens and share, at a table's end
const CHEVRON = 16, INDENT = 22;   // px: a chat's chevron, a file's row's indent from a row's start (16 and its gap)
const LIMIT = 4;                   // px: a window's bar under its block's head
const FIND = 200;                  // px: the chats' filter in the filters' row
const FIRST = 140;                 // px a table's first column keeps at least: every table whole from 592 on
const RIGHT = { chats: [false, false, true, true, true, true], models: [false, true, true, true, true, true],
  window: [false, false, true, true, true], files: [true, true, true] };     // the columns of numbers, right-aligned

/** What draw() takes besides the view's own state: the app's programs (their icons). @typedef {{ programs:
 * Record<string, any> }} Look */

/** PATH (a PathBuilder's) painted over its whole box in COLOR. @param {any} path @param {string} color */
const painted = (path, color) => window.paint_path(path.build(), color).absolute().top_0().left_0().size_full();

export class UsageView {
  /** CORE runs core/'s code (main.js's python: its JSON answer), TEXT the same for what it prints (a CSV).
   * @param {(source: string, args: string[], root: string, on: string | null) => Promise<any>} core
   * @param {(source: string, args: string[], root: string, on: string | null) => Promise<string>} text */
  constructor(core, text) {
    this.core = core;
    this.text = text;
    this.period = PERIOD;
    /** @type {string | null} the account filtered to (its key: claude, claude:<sha12>, codex); null: all */
    this.agent = null;
    /** @type {string | null} the space's folder filtered to; null: all spaces */
    this.folder = null;
    /** @type {string | null} what was asked for last: the period, the agent, the folder and the theme, as JSON */
    this.key = null;
    /** @type {any} core's report; null: not read yet */
    this.report = null;
    /** @type {string | null} why the read failed, while nothing is shown */
    this.error = null;
    this.busy = false; this.again = false; this.readAt = 0;
    /** @type {any[] | null} the agents on this Mac as core tells them (their plans: value or spent) */
    this.agents = null;
    this.agentsAt = 0;
    /** @type {{ left: number | null } | null} the chats being read into the index: the bytes left */
    this.indexing = null;
    this.indexedAt = 0;
    /** @type {{ surface: string, foreground: string } | null} the theme's card and text, as last drawn */
    this.theme = null;
    /** @type {number | null} the day's column the pointer is on: its tip */
    this.tip = null;
    /** @type {string | null} the chat Open in Usage and Usage asked for: its row marked */
    this.marked = null;
    this.widened = false;                         // the period made longer once to find that row
    this.reveal = false; this.revealed = false;   // its table to scroll to at the next draw; done once an ask
    /** @type {{ account: string, rows: { key: string, name: string, input: any }[], error: string | null,
     * busy: boolean } | null} the budget's popover while open, under its account's month card */
    this.budget = null;
    this.listing = false;                         // the scope's list open
    /** @type {number | null} */
    this.cursor = null;
    this.listPlaces = []; this.listScroll = null;
    /** @type {Map<string, string | null>} the chats unfolded to their files (chatKey()), each its window's account */
    this.unfolded = new Map();
    /** @type {Map<string, any>} their files as core read them; absent while read */
    this.files = new Map();
    /** @type {Set<string>} the lists unfolded past their first rows: chats, window <account>, files <chat> */
    this.more = new Set();
    this.typed = "";                              // the chats' filter's words
    this.find = InputState.new({ placeholder: FILTER });
    this.find.on("change", (/** @type {any} */ _e, /** @type {any} */ cx) => {
      this.typed = String(this.find.value()).trim();
      cx.notify();
    });
    this.scroll = ScrollHandle.new();
    this.still = false;                           // the styleguide's: nothing read, nothing pressed
  }

  /** Whether the last read is old. */
  due() {
    return Date.now() - this.readAt > POLL;
  }

  /** From render, while the view shows: the report read once another period, agent, folder or theme is asked for;
   * the chats read into the index and the report read again every POLL. */
  follow(t, cx) {
    const theme = { surface: t.surface, foreground: t.foreground };
    const key = JSON.stringify([this.period, this.agent, this.folder, theme]);
    this.theme = theme;
    if (key !== this.key) {
      Object.assign(this, { key, tip: null, unfolded: new Map(), files: new Map(), more: new Set() });
      this.read(cx);
    }
    if (Date.now() - this.indexedAt > POLL) this.bringUp(cx);
  }

  /** SESSION's row asked for (Open in Usage, Usage ›): every space shown, every account (ACCOUNT's alone where given:
   * an account's Open Usage), its row marked once read; on WINDOW's period where given (a window's figure pressed).
   * @param {string | null} session @param {string | null} [account] @param {string | null} [window] */
  ask(session, account = null, window = null) {
    Object.assign(this, { marked: session, widened: false, agent: account, folder: null, revealed: false,
      ...(window ? { period: window } : {}) });
  }

  /** The agents' plans asked of core where they are not known or old: an agent on an API key reads "spent". */
  async plans() {
    if (this.agents && Date.now() - this.agentsAt < AGENTS_EVERY) return;
    try {
      const agents = await this.core(AGENT_STATE, ["agents"], home(), null);
      Object.assign(this, { agents: Array.isArray(agents) ? agents : [], agentsAt: Date.now() });
    } catch {
      this.agents = this.agents ?? [];            // not told: every cost reads "API value", never "spent"
    }
  }

  /** The report read (one read at a time, once more after it when asked meanwhile): drawn anew where it changed,
   * kept where a read fails. The row asked for and not in it: the 30 days tried once. */
  read(cx) {
    if (this.busy) return void (this.again = true);
    const key = this.key;
    Object.assign(this, { busy: true, readAt: Date.now() });
    cx.spawn(async (/** @type {any} */ cx) => {
      try {
        await this.plans();
        const report = await this.core(REPORT, reportArgs("report", { period: this.period, agent: this.agent,
          folder: this.folder, agents: usageAgents(this.agents), theme: this.theme }), home(), null);
        if (key !== this.key) return;
        if (this.marked && !this.widened && markedRow(report.chats, this.marked) < 0
          && this.period !== "30d") {
          Object.assign(this, { widened: true, period: "30d" });
          return void cx.notify();                // render asks for the longer period
        }
        if (report.period?.id && report.period.id !== this.period) {    // a window no account in scope tells
          this.period = String(report.period.id);                       // core answered its opening period
          this.key = JSON.stringify([this.period, this.agent, this.folder, this.theme]);
        }
        const same = !this.error && JSON.stringify(report) === JSON.stringify(this.report);
        Object.assign(this, { report, error: null });
        for (const chat of this.unfolded.keys()) this.readFiles(chat, cx);
        const found = Boolean(this.marked) && markedRow(report.chats, this.marked) >= 0;
        if (found && markedRow(report.chats, this.marked) >= (report.cut?.after ?? Infinity)) this.more.add("chats");
        if (found && !this.revealed) this.reveal = true;         // its table scrolled to, once
        if (!same || this.reveal) cx.notify();
      } catch (e) {
        if (key !== this.key || this.report) return;
        this.error = said(e);
        cx.notify();
      } finally {
        this.busy = false;
        if (this.again) {
          this.again = false;
          this.read(cx);
        }
      }
    });
  }

  /** The chats read into core's token index (tokens.py's; a look reads so much and says what is left), the
   * report read again once it read anything. Until then a cost is what was read so far. */
  bringUp(cx) {
    if (this.indexing) return;
    Object.assign(this, { indexing: { left: null }, indexedAt: Date.now() });
    cx.spawn(async (/** @type {any} */ cx) => {
      try {
        const done = await indexed(() => this.core(TOKENS, ["index"], home(), null), undefined, (left) => {
          const was = this.indexing?.left;
          this.indexing = { left };
          if (Boolean(was) !== Boolean(left)) cx.notify();
        });
        if (done.read > 0) this.read(cx);
      } catch {
        // not read now: the report shows what the index held, the next look tries again
      } finally {
        Object.assign(this, { indexing: null, indexedAt: Date.now() });
        if (this.due()) this.read(cx);
        cx.notify();
      }
    });
  }

  /** VALUE of FILTER picked (the period, the account): render reads the report for it. @param {"period" | "agent"}
   * filter @param {string | null} value */
  pick(filter, value, cx) {
    if (filter === "period") this.period = String(value);
    else this.agent = value;
    cx.notify();
  }

  /** The scope's list shown or shut. @param {boolean} open */
  list(open, cx) {
    Object.assign(this, { listing: open, cursor: null, listPlaces: [] });
    cx.notify();
  }

  /** ACCOUNT's budget's popover shown under its month card (its field filled with what core keeps, the report's) or
   * shut. @param {boolean} open @param {string} account */
  budgets(open, account, cx) {
    if (!open) {
      this.budget = null;
      return void cx.notify();
    }
    if (this.budget?.account === account) return;
    const rows = budgetRows(this.report?.budgets).filter((row) => row.key === account).map((row) => ({ key: row.key,
      name: row.name, input: InputState.new({ placeholder: "none", value: row.value }) }));
    this.budget = { account, rows, error: null, busy: false };
    for (const row of rows) row.input.on("submit", (/** @type {any} */ _e, /** @type {any} */ cx) => this.save(cx));
    cx.timer.after(0, () => rows[0]?.input.focus());
    cx.notify();
  }

  /** The budget's fields kept by core (an empty one: no budget), the report read again; a field that is no amount
   * said under them. */
  save(cx) {
    const budget = this.budget;
    if (!budget || budget.busy) return;
    const typed = budget.rows.map((row) => ({ ...row, text: String(row.input.value()).trim() }));
    const odd = typed.find((row) => !amountTyped(row.text));
    if (odd) {
      budget.error = `${odd.name}'s budget is not an amount`;
      return void cx.notify();
    }
    budget.busy = true;
    cx.spawn(async (/** @type {any} */ cx) => {
      try {
        for (const row of typed) await this.core(REPORT, ["budget", row.key, row.text], home(), null);
        this.budget = null;
        this.read(cx);
      } catch (e) {
        Object.assign(budget, { busy: false, error: `Couldn't keep it: ${said(e)}` });
      }
      cx.notify();
    });
  }

  /** The period's usage as CSV (core's csv: a row a day, agent, model and chat), saved where macOS's save
   * panel says, a file there replaced only as the panel asks; a failure said in a notice. */
  exportCsv(cx) {
    const name = String(this.report?.csv_name ?? "herdr-fold usage.csv");
    cx.spawn(async () => {
      try {
        const csv = await this.text(REPORT, reportArgs("csv", { period: this.period, agent: this.agent,
          folder: this.folder, agents: usageAgents(this.agents), theme: null }), home(), null);
        const path = await savePanel("Export usage", name, home());
        if (path) await writeTextFile(path, csv, await readTextFile(path));
      } catch (e) {
        notify({ title: "Couldn't export the usage", body: said(e), level: "error" });
      }
    });
  }

  /** CHAT's files (an unfolded chat's, chatKey()) read by core in the period: drawn once read, a failure said in
   * their place. @param {string} chat */
  readFiles(chat, cx) {
    const [agent, session] = chat.split(" "), period = this.period, account = this.unfolded.get(chat) ?? null;
    cx.spawn(async (/** @type {any} */ cx) => {
      let found;
      try {
        found = await this.core(REPORT, filesArgs(period, agent, session, account), home(), null);
      } catch (e) {
        found = { error: said(e) };
      }
      if (!this.unfolded.has(chat) || period !== this.period) return;
      this.files.set(chat, found);
      cx.notify();
    });
  }

  /** A chat's ROW unfolded to its files (its window's ACCOUNT's), or folded. @param {any} row
   * @param {string | null} account */
  unfold(row, account, cx) {
    const chat = chatKey(row);
    if (this.unfolded.delete(chat)) this.files.delete(chat);
    else {
      this.unfolded.set(chat, account);
      this.readFiles(chat, cx);
    }
    cx.notify();
  }

  /** The list FOLD unfolded past its first rows, or folded back. @param {string} fold */
  fold(fold, cx) {
    if (!this.more.delete(fold)) this.more.add(fold);
    cx.notify();
  }

  /** A list's fold's row: its chevron, core's WORDS, a press unfolding or folding FOLD, IN from the row's start.
   * @param {string} words @param {string} fold @param {string} id @param {number} [into] */
  foldLine(t, words, fold, id, into = 0) {
    return h_flex().id(id).h(28).flex_none().pl(PAD + into).pr(PAD).gap(6).items_center().text_size(12)
      .text_color(t.muted).border_t_1().border_color(`${t.foreground}0d`)
      .child(div().size(CHEVRON).flex_none().flex().items_center().justify_center()
        .child(icon(this.more.has(fold) ? "chevron-down" : "chevron-right", 12)))
      .child(div().min_w(0).truncate().child(words))
      .when(!this.still, (e) => e.cursor_pointer().hover((/** @type {any} */ s) => s.bg(t.hover)
        .text_color(t.foreground)).on_click((/** @type {any} */ _e, /** @type {any} */ cx) => this.fold(fold, cx)));
  }

  /** A chat's ROW pressed: its chat shown as Chats shows one. @param {any} row */
  open(row, cx) {
    cx.spawn(async () => {
      try {
        const failed = await reopenChat(this.core, String(row.agent), String(row.session));
        if (failed) notify({ title: "Couldn't open the chat", body: failed, level: "error" });
      } catch (e) {
        notify({ title: "Couldn't open the chat", body: said(e), level: "error" });
      }
    });
  }

  /** The spaces the scope's list offers: this Mac's, each with its folder, by name. */
  scopes() {
    return spaces().filter((s) => s.machine === null && s.folder).map((s) => ({ name: String(s.name),
      folder: String(s.folder) }));
  }

  /** The head's scope (usage.html's .ahdr .scope): core's "All spaces", or the space filtered to, ⌄; a press lists
   * the spaces under it. @param {{ name: string, folder: string }[]} scopes */
  scope(t, scopes) {
    const all = String(this.report?.filters?.spaces ?? "All spaces"), open = this.listing, clear = `${t.accent}00`;
    const shown = scopes.find((one) => one.folder === this.folder)?.name ?? all;
    const rows = [{ name: all, folder: /** @type {string | null} */ (null) }, ...scopes];
    const chip = h_flex().id("usage-scope").h(BUTTON).min_w(0).px(6).gap(6).items_center().rounded(6).border_1()
      .border_color(open ? t.accent : clear).cursor_pointer().text_size(15).font_semibold()
      .when(open, (e) => e.bg(t.raised)).hover((/** @type {any} */ s) => s.bg(open ? t.raised : t.hover))
      .child(div().min_w(0).truncate().child(shown)).child(icon("chevron-down", 14).text_color(t.dim));
    return Popover.new("usage-scopes").anchor("top_left").open(open)
      .on_open_change((/** @type {boolean} */ opened, /** @type {any} */ cx) => this.list(opened, cx))
      .trigger(chip).when(open && !this.still, (/** @type {any} */ e) => e.content(
        panelSurface(t, "usage-scopes-surface", LIST).mt(4).p(4).gap(2)
          .children(rows.map((row, n) => panelRow(t, this, n, true, row.folder === this.folder)
            .id(`usage-scope-${n}`).line_height("16px").cursor_pointer()
            .on_click((/** @type {any} */ _e, /** @type {any} */ cx) => {
              this.folder = row.folder;
              this.list(false, cx);
            })
            .child(div().flex_1().min_w(0).truncate().child(row.name))
            .when(row.folder === this.folder, (e) => e.child(icon("check", 14).text_color(t.accent)))))));
  }

  /** The view: HEAD (the tab's own) and the report's blocks in one column WIDE at most, scrolled together; what it
   * says instead in their place (loading, a failure, nothing used); a row asked for scrolled to. PROGRAMS: their icons.
   * @param {any} head @param {Record<string, any>} [programs] */
  draw(t, head, programs = {}) {
    const report = this.report;
    const say = (/** @type {string} */ words, bad = false) => div().flex_none().text_size(12)
      .text_color(bad ? toneInk(t, "bad") : t.muted).child(words);
    const blocks = [head, ...(!report ? [this.error ? say(`Couldn't read the usage: ${this.error}`, true)
      : say("Loading usage…")] : [this.filters(t, report), ...(report.none ? [say(this.indexing?.left
      ? "Reading chats…" : report.none)] : report.windows ? report.windows.map((/** @type {any} */ block,
        /** @type {number} */ n) => this.window(t, report, block, n, programs)) : this.blocks(t, report)),
      this.foot(t, report)])];
    if (this.reveal && report && !report.none) {
      this.scroll.scroll_to_item(blocks.length - 3);          // the chats' table: before Models and the foot
      Object.assign(this, { reveal: false, revealed: true });
    }
    return v_flex().id("usage").flex_1().min_h(0).overflow_y_scroll().track_scroll(this.scroll).items_center()
      .px(PAD).pb(PAD).children(blocks.map((block, n) => div().id(`usage-block-${n}`).w_full().max_w(WIDE)
        .flex_none().when(n > 1, (e) => e.mt(APART)).child(block)));
  }

  /** REPORT's blocks under the filters: the summary row, each day by model (where a model has a price), each
   * API-key agent's month beside the projects (under one another where the tab is narrow), the two tables.
   * @param {any} report */
  blocks(t, report) {
    const months = /** @type {any[]} */ (report.months ?? []);
    const pair = [...months.map((month, n) => this.month(t, month, report, n)), this.projects(t, report)];
    return [this.summary(t, report.summary),
      ...(report.legend.length ? [this.daily(t, report)] : []),
      h_flex().id("usage-pair").w_full().items_start().flex_wrap().gap(APART)
        .children(pair.map((one) => div().flex_1().flex_basis(HALF).min_w(0).child(one))),
      this.chats(t, report), this.models(t, report)];
  }

  /** The filters in one row (usage.html's .rtitle): the four periods, the accounts, then what is being read and Export
   * CSV at the right. @param {any} report */
  filters(t, report) {
    const periods = report.filters.periods.map((/** @type {any} */ one) => [one.id, one.label]);
    const agents = report.filters.agents.map((/** @type {any} */ one) => [one.id ?? "", one.label]);
    return h_flex().id("usage-filters").flex_none().gap(PAD).items_center().flex_wrap()
      .child(segmented(t, "usage-period", periods, report.period.id, (value, cx) => this.pick("period", value, cx)))
      .child(segmented(t, "usage-agent", agents, this.agent ?? "", (value, cx) => this.pick("agent", value || null,
        cx)))
      .child(field(t, "usage-filter", this.find).w(FIND).h(BUTTON))
      .child(div().flex_1())
      .when(Boolean(this.indexing?.left) && !report.none, (e) => e.child(h_flex().flex_none().gap(6).items_center()
        .text_size(11).text_color(t.muted).child(spinner(t)).child("Reading chats…")))
      .child(actButton(t, "usage-export", report.words.export, "plain", true,
        (/** @type {any} */ cx) => this.exportCsv(cx)));
  }

  /** The budget's popover (usage.html's .budget): its account's field, dollars a month, an empty one no budget; Enter
   * or Save keeps it, Esc or Cancel puts it away; a field that is no amount said under it. */
  budgetForm(t) {
    const budget = this.budget, ground = t.popover ?? t.raised, bad = toneInk(t, "bad", ground);
    return v_flex().id("usage-budget-form").w(BUDGET).p(PAD).gap(8).rounded(10).border_1().border_color(t.border)
      .bg(ground).shadow_lg().text_size(12)
      .on_key_down((/** @type {any} */ e, /** @type {any} */ cx) => {
        if (e.key !== "escape") return;
        cx.stop_propagation();
        this.budgets(false, "", cx);
      })
      .child(div().flex_none().font_semibold().child("Monthly budget"))
      .children((budget?.rows ?? []).map((row) => h_flex().h(FIELD).flex_none().gap(8).items_center()
        .child(div().w(72).flex_none().truncate().text_color(t.muted).child(row.name))
        .child(h_flex().id(`usage-budget-${row.key}`).flex_1().min_w(0).h_full().px(8).gap(4).items_center()
          .rounded(8).border_1().border_color(t.border).bg(t.canvas).cursor_text()
          .child(div().flex_none().text_color(t.muted).child("$"))
          .child(Input.new(row.input).flex_1().h_full().text_size(12).text_color(t.foreground)))
        .child(div().flex_none().text_color(t.muted).child("a month"))))
      .when(Boolean(budget?.error), (e) => e.child(div().flex_none().text_size(11).text_color(bad)
        .child(budget?.error ?? "")))
      .child(h_flex().flex_none().pt(2).gap(6)
        .child(actButton(t, "usage-budget-save", budget?.busy ? "Saving…" : "Save", "solid", !budget?.busy,
          (/** @type {any} */ cx) => this.save(cx)))
        .child(actButton(t, "usage-budget-cancel", "Cancel", "plain", true,
          (/** @type {any} */ cx) => this.budgets(false, "", cx))));
  }

  /** The summary row (usage.html's .summary): one frame on the side's level, a cell an account, then the tokens; a
   * cell's key 12 muted, its value 20 semibold with its unit, its line 12 muted, all in core's words.
   * @param {any[]} summary */
  summary(t, summary) {
    return h_flex().id("usage-summary").flex_none().items_stretch().rounded(10).border_1().border_color(t.border)
      .bg(t.chrome).overflow_hidden().children(summaryCells(summary).map((cell, n) => v_flex().flex_basis(0)
        .flex_grow(cell.grow).min_w(0).overflow_hidden().px(16).py(PAD).gap(2)
        .when(n > 0, (e) => e.border_l_1().border_color(t.border))
        .child(div().truncate().text_size(12).text_color(t.muted).child(cell.key))
        .child(h_flex().flex_wrap().gap_x(6).items_baseline().child(div().flex_none().text_size(20)
          .line_height("28px").font_semibold().child(cell.text))     // a narrow tab: its unit whole, under it
          .when(Boolean(cell.unit), (e) => e.child(div().whitespace_nowrap().text_size(12).text_color(t.muted)
            .child(cell.unit))))
        .child(div().min_h(16).min_w(0).truncate().text_size(12).line_height("16px").text_color(t.muted)
          .child(cell.line))));
  }

  /** A chart's or a table's card (usage.html's .chart, .tbl): a hairline frame on the tab's level, rounded 10.
   * @param {string} id */
  card(t, id) {
    return v_flex().id(id).w_full().flex_none().rounded(10).border_1().border_color(t.border).bg(t.surface);
  }

  /** A card's head: its TITLE 13 semibold, then its NOTE 12 muted. @param {string} title @param {any} [note] */
  title(t, title, note = null) {
    return h_flex().flex_none().gap(16).items_center().flex_wrap().text_size(12).text_color(t.muted)
      .child(div().flex_none().text_size(13).font_semibold().text_color(t.foreground).child(title))
      .when(Boolean(note), (e) => e.children([note].flat()));
  }

  /** Each day by model (usage.html's #daily): the legend beside the title, the plot with its ticks and hairlines, a
   * column a day (its models stacked from the baseline, the surface between two, the top one's corners 4), the days'
   * names under them; the pointer on a day shows its tip. @param {any} report */
  daily(t, report) {
    const days = /** @type {import("./report.js").Day[]} */ (report.daily);
    const marks = ticks(Math.max(...days.map((day) => day.total))), top = marks[marks.length - 1];
    const drawn = columns(days, PLOT, top), names = axisLabels(days, NAMED);
    const at = (/** @type {number} */ value) => Math.round(PLOT - value / top * PLOT);
    const word = (/** @type {number} */ value) => (marks[1] < 1 ? `$${value.toFixed(2)}` : `$${value}`);
    const legend = report.legend.map((/** @type {any} */ one) => h_flex().flex_none().gap(6).items_center()
      .child(swatch(one.color)).child(one.name));
    return this.card(t, "usage-daily").px(16).py(PAD).gap(PAD)
      .child(this.title(t, report.words.daily, legend))
      .child(h_flex().flex_none().items_start()
        .child(div().relative().w(GUTTER).h(PLOT).flex_none().children(marks.map((value) => div().absolute()
          .right(6).top(at(value) - 8).text_size(11).line_height("16px").text_color(t.muted).child(word(value)))))
        .child(div().id("usage-plot").relative().flex_1().min_w(0).h(PLOT + 1).border_b_1().border_color(t.border)
          .children(marks.slice(1).map((value) => div().absolute().left_0().right_0().top(at(value)).h(1)
            .bg(`${t.border}80`)))
          .child(h_flex().absolute().top_0().left_0().w_full().h(PLOT).items_end()
            .children(drawn.map((day, n) => v_flex().id(`usage-day-${n}`).flex_1().flex_basis(0).h_full()
              .justify_end().items_center().gap(2)
              .on_hover((/** @type {boolean} */ over, /** @type {any} */ cx) => {
                if (over ? this.tip === n : this.tip !== n) return;
                this.tip = over ? n : null;
                cx.notify();
              })
              .children([...day.segments].reverse().map((part) => div().w(SLOT).max_w(COLUMN).h(part.h)
                .flex_none().bg(part.color).when(part.top, (e) => e.rounded_t(4)))))))
          .when(this.tip !== null && Boolean(days[this.tip ?? 0]), (e) => e.child(this.dayTip(t, days,
            this.tip ?? 0)))))
      .child(h_flex().flex_none().pl(GUTTER).children(names.map((name) => div().flex_1().flex_basis(0).min_w(0)
        .flex().justify_center().text_size(11).line_height("16px").text_color(t.muted).whitespace_nowrap()
        .child(name))));
  }

  /** Day N's tip beside its column (usage.html's .tip): its date and sum, then each model's swatch, name and cost;
   * right of a column in the plot's left half, left of one in its right. @param {import("./report.js").Day[]} days
   * @param {number} n */
  dayTip(t, days, n) {
    const tip = tipFor(days[n]), middle = (n + 0.5) / days.length, right = middle > 0.5;
    const card = v_flex().absolute().top(8).min_w(TIP).px(PAD).py(8).gap(2).rounded(8).border_1()
      .border_color(t.border).bg(t.popover ?? t.raised).shadow_lg().text_size(12)
      .when(right, (e) => e.right(20)).when(!right, (e) => e.left(20))
      .child(div().pb(2).font_semibold().whitespace_nowrap().child(tip.title))
      .children(tip.rows.map((row) => h_flex().gap(8).items_center().text_color(t.muted).whitespace_nowrap()
        .child(swatch(row.color)).child(div().flex_1().child(row.name))
        .child(div().flex_none().font_medium().text_color(t.foreground).child(row.text))));
    return div().absolute().top_0().left(`${(middle * 100).toFixed(2)}%`).w(0).h_full().child(card);
  }

  /** An API-key account's MONTH (usage.html's #month): its head with Budget… (Set a budget… with none) at its end; the
   * budget a muted hairline, the spent a 2 px line in its model's color, the pace at 40%, today ringed; nothing
   * measured. @param {any} month @param {any} report @param {number} n */
  month(t, month, report, n) {
    const drawn = monthLine(month), color = String(month.color ?? t.muted), high = MONTH - HEAD - FOOT;
    const words = (/** @type {string} */ text, /** @type {string} */ ink, size = 11) => div().absolute()
      .text_size(size).line_height("16px").text_color(ink).whitespace_nowrap().child(text);
    const open = this.budget?.account === month.account;
    const press = actButton(t, `usage-budget-${n}`, month.budget ? report.words.budget : SET_BUDGET,
      open ? "raised" : "plain", true, (/** @type {any} */ cx) => this.budgets(!open, String(month.account), cx));
    const card = this.card(t, `usage-month-${n}`).px(16).py(PAD).gap(PAD)
      .child(h_flex().flex_none().gap(PAD).items_center()
        .child(div().flex_1().min_w(0).child(this.title(t, month.budget ? report.words.month : month.label,
          div().child(month.key))))
        .when(budgetRows(report.budgets).some((row) => row.key === month.account), (e) => e.child(Popover
          .new(`usage-budget-popover-${n}`).anchor("top_right").open(open)
          .on_open_change((/** @type {boolean} */ opened, /** @type {any} */ cx) => this.budgets(opened,
            String(month.account), cx))
          .trigger(press).when(open && !this.still, (/** @type {any} */ e) => e.content(this.budgetForm(t)
            .mt(4))))));
    if (!drawn) return card;
    const { today, pace, budget } = drawn, late = today.x > 0.5;
    const x = (/** @type {number} */ share) => /** @type {`${number}%`} */ (`${(share * 100).toFixed(2)}%`);
    const y = (/** @type {number} */ share) => Math.round(share * high);
    // the pace's words clear of its rising line: under its end, over it where the plot's foot is near
    const end = y(pace?.to[1] ?? 0), under = end + CLEAR + 16 <= high;
    let spent = PathBuilder.stroke(2).move_to(x(drawn.spent[0][0]), y(drawn.spent[0][1]));
    for (const [px, py] of drawn.spent.slice(1)) spent = spent.line_to(x(px), y(py));
    return card.child(h_flex().id(`usage-month-plot-${n}`).w_full().h(MONTH).flex_none().items_start()
      .child(div().relative().w(GUTTER).h_full().flex_none().children(drawn.ticks.map((tick) => words(tick.label,
        t.muted).right(6).top(HEAD + y(tick.y) - 8))))
      .child(div().relative().flex_1().min_w(0).h_full().child(div().absolute().left_0().right(8).top(HEAD).h(high)
        .children(drawn.ticks.map((tick) => div().absolute().left_0().right_0().top(y(tick.y)).h(1)
          .bg(`${t.border}80`)))
        .when(Boolean(budget), (e) => e.child(div().absolute().left_0().right_0().top(y(budget?.y ?? 0)).h(1)
          .bg(t.muted)).child(words(budget?.label ?? "", t.muted).left_0().top(y(budget?.y ?? 0) - 18)))
        .when(Boolean(pace), (e) => e.child(painted(PathBuilder.stroke(2).move_to(x(pace?.from[0] ?? 0),
          y(pace?.from[1] ?? 0)).line_to(x(pace?.to[0] ?? 0), y(pace?.to[1] ?? 0)), `${color}${PACE}`))
          .child(words(pace?.label ?? "", t.muted).right_0().top(under ? end + CLEAR : end - CLEAR)))
        .child(painted(spent, color))
        .child(div().absolute().left(x(today.x)).top(y(today.y)).w(0).h(0)
          .child(div().absolute().left(-DOT / 2 - RING).top(-DOT / 2 - RING).size(DOT + 2 * RING).rounded_full()
            .bg(color).border_2().border_color(t.surface))
          .child(late ? words(today.label, t.foreground, 12).right(8).top(-22)
            : words(today.label, t.foreground, 12).left(8).top(4)))
        .child(words(drawn.first, t.muted).left_0().top(high + 4))
        .child(words(drawn.last, t.muted).right_0().top(high + 4)))));
  }

  /** By project (usage.html's #projects): core's note beside its title, as the TUI's (the period is the chips'); a
   * row a project, the most first, its name in NAMES px, its bar 16 high in muted as long as its share of the
   * largest, its value at the bar's tip. @param {any} report */
  projects(t, report) {
    return this.card(t, "usage-projects").px(16).py(PAD).gap(PAD)
      .child(this.title(t, report.words.projects, div().child(report.words.projects_note)))
      .child(v_flex().flex_none().children(projectBars(report.projects).map((row) => h_flex().h(32).flex_none()
        .gap(PAD).items_center().child(div().w(NAMES).flex_none().truncate().child(row.name))
        .child(h_flex().flex_1().min_w(0).gap(8).items_center()
          .when(row.share > 0, (e) => e.child(div().h(16).min_w(2).w(`${(row.share * BAR * 100).toFixed(2)}%`)
            .rounded_r(4).bg(t.muted)))
          .child(div().flex_none().whitespace_nowrap().child(row.text))))));
  }

  /** A table: TITLE, NOTE, HEADS (WIDTHS after the first, numbers RIGHT, the first INDENT in), ROWS; scrolled sideways
   * when narrow. @param {string} id @param {string} title @param {string} note @param {string[]} heads
   * @param {number[]} widths @param {boolean[]} right @param {any[]} rows @param {number} [indent] */
  table(t, id, title, note, heads, widths, right, rows, indent = 0) {
    const least = FIRST + widths.reduce((sum, w) => sum + w, 0) + 2 * PAD + widths.length * 8;
    return this.card(t, id).overflow_hidden()
      .child(h_flex().h(36).flex_none().px(PAD).gap(PAD).items_center().border_b_1().border_color(t.border)
        .child(div().flex_1().min_w(0).truncate().font_semibold().child(title))
        .child(div().flex_none().text_size(12).text_color(t.muted).child(note)))
      .child(div().id(`${id}-columns`).w_full().overflow_x_scrollbar().child(v_flex().w_full().min_w(least)
        .child(this.line(t, heads.map((head, n) => div().truncate().when(n === 0, (e) => e.pl(indent)).child(head)),
          widths, right).h(28).text_size(11)
          .text_color(t.muted).border_b_1().border_color(t.border))
        .children(rows)));
  }

  /** A table's line: CELLS in its columns (the first takes the rest, WIDTHS the others, the numbers' right-aligned),
   * 8 apart, 12 in. @param {any[]} cells @param {number[]} widths @param {boolean[]} right */
  line(t, cells, widths, right) {
    return h_flex().flex_none().px(PAD).gap(8).items_center().text_size(12)
      // the first asks for no room of its own: a long title is cut, never the numbers pushed off the table
      .children(cells.map((cell, n) => (n === 0 ? div().w(0).flex_grow(1).child(cell)
        : h_flex().w(widths[n - 1]).flex_none().min_w(0).gap(6).items_center().overflow_hidden()
          .when(right[n - 1], (e) => e.justify_end()).child(cell))));
  }

  /** A figure with its short word after it, muted (a cost's "value" or "spent"). @param {string} figure
   * @param {string} word */
  figure(t, figure, word) {
    return h_flex().gap(6).items_baseline().whitespace_nowrap().child(figure)
      .when(Boolean(word), (e) => e.child(div().text_color(t.muted).child(word)));
  }

  /** Chats (usage.html's): a row a chat, the costliest first, its chevron unfolding its files under it, its models
   * as their colors' marks; the row asked for on the chosen fill; a press opens its chat, its tip its cost and cache
   * share a turn. @param {any} report */
  chats(t, report) {
    const marked = markedRow(report.chats, this.marked), words = report.words;
    const shown = listed(report.chats, report.cut, this.typed, this.more.has("chats"));
    const rows = shown.flatMap((/** @type {any} */ row, /** @type {number} */ n) => {
      if (row === null) return [this.foldLine(t, report.cut.words, "chats", "usage-chats-more")];
      const cell = chatCells(row, words), none = (/** @type {string} */ text) => div().text_color(t.muted)
        .child(text);
      return [this.line(t, [this.titled(t, row, cell.title, null), div().truncate().child(cell.space),
        h_flex().gap(2).children(cell.models.map((/** @type {string} */ color) => div().w(6).h(12).rounded_xs()
          .bg(color))),
        cell.turns, cell.tokens, cell.cache,
        cell.kind ? this.figure(t, cell.cost, cell.kind) : none(cell.cost)], CHATS, RIGHT.chats)
        .id(`usage-chat-${n}`).h(32).when(n > 0, (e) => e.border_t_1().border_color(`${t.foreground}0d`))
        .when(row === report.chats[marked], (e) => e.bg(t.selected))
        .tooltip(row.tip || cell.title)
        .when(!this.still, (e) => e.cursor_pointer().hover((/** @type {any} */ s) => s.bg(t.hover))
          .on_click((/** @type {any} */ _e, /** @type {any} */ cx) => this.open(row, cx))),
      ...this.fileLines(t, row, words, `usage-chat-${n}`)];
    });
    const note = this.typed ? `${words.chats_note} · ${foundWords(words, shown.length, report.count)}`
      : words.chats_note;
    return this.table(t, "usage-chats", words.chats, note, report.columns.chats, CHATS, RIGHT.chats,
      [...rows, ...(report.more > 0 && (this.more.has("chats") || !report.cut)
        ? [listNote(t, `${report.more} more`, false, PAD).pt(8)] : [])], CHEVRON + 6);
  }

  /** A chat's first cell: its chevron (a press unfolds its files, or folds them; ACCOUNT its window's), its TITLE.
   * @param {any} row @param {string} title @param {string | null} account */
  titled(t, row, title, account) {
    const open = this.unfolded.has(chatKey(row));
    return h_flex().min_w(0).gap(6).items_center()
      .child(div().id(`usage-fold-${chatKey(row)}`).size(CHEVRON).flex_none().flex().items_center().justify_center()
        .rounded(4).text_color(t.muted).child(icon(open ? "chevron-down" : "chevron-right", 12))
        .when(!this.still, (e) => e.cursor_pointer().hover((/** @type {any} */ s) => s.bg(t.raised)
          .text_color(t.foreground)).on_click((/** @type {any} */ _e, /** @type {any} */ cx) => {
          cx.stop_propagation();
          this.unfold(row, account, cx);
        })))
      .child(div().min_w(0).truncate().child(title));
  }

  /** The rows under the chat ROW while unfolded (fileRows()): each file its kind's icon and path, its reads, ~ its
   * tokens and its share at the table's end, a press its preview; then Other; a chat that keeps no tool output says
   * so; while read, a spinner; its read's failure in red. @param {any} row @param {any} words @param {string} id */
  fileLines(t, row, words, id) {
    const chat = chatKey(row);
    if (!this.unfolded.has(chat)) return [];
    const answer = this.files.get(chat), lead = h_flex().h(28).flex_none().pl(PAD + INDENT).pr(PAD).gap(8)
      .items_center().text_size(12);
    if (!answer || answer.error) {
      return [lead.id(`${id}-files`).text_color(answer ? toneInk(t, "bad") : t.muted)
        .when(!answer, (e) => e.child(spinner(t))).child(answer ? `Couldn't read its files: ${answer.error}`
          : "Reading files…")];
    }
    const fold = `files ${chat}`;
    return fileRows(answer, words, this.more.has(fold)).map((one, n) => (one.kind === "more"
      ? this.foldLine(t, one.path, fold, `${id}-file-${n}`, INDENT)
      : one.kind === "none" ? lead.id(`${id}-file-${n}`).text_color(t.muted).child(one.path)
      : this.line(t, [h_flex().min_w(0).gap(6).items_center().pl(INDENT)
        .when(one.kind === "file", (e) => e.child(fileMark(fileIcon(one.path.split("/").pop() ?? ""))))
        .child(div().min_w(0).truncate().text_color(one.kind === "file" ? t.foreground : t.muted).child(one.path))
        .when(Boolean(one.note), (e) => e.child(div().min_w(0).truncate().text_color(t.muted).child(one.note))),
      div().text_color(one.dim ? t.muted : t.foreground).child(one.reads), one.tokens, one.share], FILES,
      RIGHT.files).id(`${id}-file-${n}`).h(28)
        .when(one.kind === "file" && !this.still, (e) => e.cursor_pointer().hover((/** @type {any} */ s) => s
          .bg(t.hover)).tooltip(one.open).on_click(() => showPreview({ kind: "file", ...previewOf(one.open,
          String(row.folder ?? "")), on: null })))));
  }

  /** An account's window (core's windows()): its icon, name, plan, the percent its agent tells and the models' weeks,
   * its bar, start, reset, tokens, value, its chats by share; one that tells no window a line. @param {any} report
   * @param {any} block @param {number} n @param {Record<string, any>} programs */
  window(t, report, block, n, programs) {
    const mark = agentMark(programs[block.agent], 16) ?? icon("bot", 16).text_color(t.muted);
    const named = h_flex().min_w(0).gap(8).items_center().child(mark)
      .child(div().flex_none().font_semibold().child(block.name))
      .when(Boolean(block.plan), (e) => e.child(div().min_w(0).truncate().text_size(12).text_color(t.muted)
        .child(block.plan)));
    if (block.none) {
      return h_flex().id(`usage-window-${n}`).w_full().h(44).flex_none().px(16).gap(PAD).items_center()
        .rounded(10).border_1().border_color(t.border).bg(t.surface).child(named).child(div().flex_1())
        .child(div().flex_none().text_size(12).text_color(t.muted).child(block.none));
    }
    const figure = (/** @type {any} */ one, /** @type {string} */ label, after = "") => h_flex().flex_none().gap(4)
      .items_baseline().text_size(12).text_color(t.muted).child(label)
      .child(div().font_semibold().when(Boolean(one.level), (e) => e.text_color(levelInk(t, one.level, t.surface)))
        .child(one.text)).when(Boolean(after), (e) => e.child(after));
    const used = Math.max(0, Math.min(100, block.meter.used ?? 0)), when = (/** @type {any} */ one) => {
      const at = new Date(one.at * 1000);
      return String(one.words).replace("{time}", written(at, "time")).replace("{day}", format(at, "EEE"));
    };
    const words = report.words, widths = WINDOW, right = RIGHT.window, fold = `window ${block.account}`;
    const shown = listed(block.chats, block.cut, this.typed, this.more.has(fold));
    const rows = shown.flatMap((/** @type {any} */ row, /** @type {number} */ m) => {
      if (row === null) return [this.foldLine(t, block.cut.words, fold, `usage-window-${n}-more`)];
      const cell = windowCells(row);
      return [this.line(t, [this.titled(t, row, cell.title, block.account), div().truncate().child(cell.space),
        h_flex().min_w(0).gap(6).items_center().when(Boolean(cell.color), (e) => e.child(swatch(cell.color)))
          .child(div().min_w(0).truncate().child(cell.model)),
        cell.turns, cell.tokens, div().font_medium().child(cell.share)], widths, right)
        .id(`usage-window-${n}-chat-${m}`).h(32).border_t_1().border_color(`${t.foreground}0d`)
        .tooltip(cell.title).when(!this.still, (e) => e.cursor_pointer().hover((/** @type {any} */ s) => s
          .bg(t.hover)).on_click((/** @type {any} */ _e, /** @type {any} */ cx) => this.open(row, cx))),
      ...this.fileLines(t, row, words, `usage-window-${n}-chat-${m}`)];
    });
    return this.card(t, `usage-window-${n}`).overflow_hidden()
      .child(v_flex().flex_none().px(16).pt(PAD).pb(PAD).gap(8)
        .child(h_flex().gap(PAD).items_center().child(named).child(div().flex_1())
          .child(figure(block.meter, report.period.label, words.used))
          .children((block.models ?? []).map((/** @type {any} */ one) => figure(one, one.label))))
        .child(h_flex().h(LIMIT).w_full().flex_none().rounded_full().overflow_hidden().bg(t.raised)
          .child(div().h_full().flex_basis(0).flex_grow(used).rounded_full().bg(levelFill(t, block.meter.level)))
          .child(div().h_full().flex_basis(0).flex_grow(100 - used)))
        .child(h_flex().gap(PAD).items_center().text_size(12).text_color(t.muted)
          .child(div().min_w(0).truncate().child(`${when(block.since)} · ${when(block.resets)}`))
          .child(div().flex_1()).child(div().flex_none().child(block.line))))
      .child(block.chats.length ? div().id(`usage-window-${n}-columns`).w_full().overflow_x_scrollbar()
        .child(v_flex().w_full().min_w(FIRST + widths.reduce((sum, w) => sum + w, 0) + 2 * PAD + widths.length * 8)
          .child(this.line(t, report.columns.window.map((/** @type {string} */ name, /** @type {number} */ k) => div()
            .truncate().when(k === 0, (e) => e.pl(CHEVRON + 6)).child(k === 0 && this.typed
              ? `${name} · ${foundWords(words, shown.length, block.count)}` : name)), widths, right).h(28)
            .text_size(11).text_color(t.muted).border_t_1().border_color(t.border))
          .children(rows).when(block.more > 0 && (this.more.has(fold) || !block.cut), (e) => e.child(listNote(t,
            `${block.more} more`, false, PAD).pt(8).pb(8))))
        : div().flex_none().px(16).pb(PAD).text_size(12).text_color(t.muted).child(words.nothing));
  }

  /** Models (usage.html's): a row a model and agent, each kind of token, its cost with value or spent; one with no
   * price in muted, its tokens alone. @param {any} report */
  models(t, report) {
    const rows = report.models.map((/** @type {any} */ row, /** @type {number} */ n) => {
      const cell = modelCells(row), ink = cell.priced ? t.foreground : t.muted;
      return this.line(t, [h_flex().gap(8).items_center().min_w(0).when(cell.priced, (e) => e.child(swatch(
        cell.color))).child(div().min_w(0).truncate().text_color(ink).child(cell.name)),
      div().truncate().text_color(ink).child(cell.agent), cell.input, cell.write, cell.read, cell.output,
      cell.priced ? this.figure(t, cell.cost, cell.kind) : div().text_color(t.muted).child(cell.cost)], MODELS,
      RIGHT.models).id(`usage-model-${n}`).h(32).when(n > 0, (e) => e.border_t_1()
        .border_color(`${t.foreground}0d`));
    });
    return this.table(t, "usage-models", report.words.models, "", report.columns.models, MODELS, RIGHT.models, rows);
  }

  /** The foot (usage.html's .rfoot2): where the prices are from (in a window, what Share is of), then how a file's
   * tokens are estimated, 12 muted. @param {any} report */
  foot(t, report) {
    return v_flex().flex_none().gap(4).text_size(12).text_color(t.muted).child(report.words.foot)
      .when(Boolean(report.words.method), (e) => e.child(report.words.method));
  }
}
