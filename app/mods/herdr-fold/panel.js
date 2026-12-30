// @ts-check
// The right panel as the TUI's sidebar: its views' icon tabs and the ✦, then one view at a time, or the ✦'s Chats
// list in its place, and the tab's terminal at its foot; folded, a rail of icons, the ✦ too. More is the tab bar's.
import { div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { home, layout, notify, openOverlay, panes, setShared, shared, spaces, watchFolder, run as command }
  from "herdr";
import { UPDATE } from "./helper.js";
import { BOTTOM_PX, bottomPx, bottomShown, bottomToggle, chatsListed, chatsToggle, chosenFor, columnToggle, dockRest,
  dragPx, fitFloatPx, FLOAT_GRIP, floatMax, floatMin, foldCommands, floating, floatTop, floatX, keepFloat,
  railFloatPx, hideCommands, keepChosen, NO_TERMINAL, openIssues, panelChoices, PANEL_PX, panelOpen, panelPx,
  panelRailed, panelShown, pickCommands, repoTold, restAt, SETTLE, shortCount, shownPanels, shownView, starShown,
  TAB_GAP, TAB_H, TAB_ICON, TAB_IN, tabFit, TABS_PAD, TABS_SIDE, machineNotices, noticedNode, NOTICED,
  restoreCommands, terminalChoice, updateNotice }
  from "./logic.js";
import { cornerDot, countBadge, icon, iconButton, iconTab } from "./parts.js";
import { agentHere, problemsHere, programs } from "./agent.js";
import { AGENTS_ASK, AGENTS_TAB, agentsTab, askAgents, askMachines, MACHINES_ASK, MACHINES_TAB, machinesTab }
  from "./graph.js";
import { AGENT_ASK, AGENT_CHOSEN, keepAgent, toneColor } from "./layers.js";
import { OPENED, waiting } from "./chats.js";
import { ISSUE_COUNTS, recount } from "./issues.js";
import { openSettings, UPDATES } from "./settings.js";
import { floatPanel, RAIL_FLOAT, shutFloat } from "./sidebar.js";

export const TABS = "herdr-fold.tabs";        // the repository the row and the rail show: { github: its name, changed }
export const SUMMON = "herdr-fold.summon";    // a key's ask for a view: { view, command, at }, the tab bar's
const KEPT = "herdr-fold.panel-width";        // the right panel's width while open, which its rail opens to again
const CHOSEN = "herdr-fold.dock-view";        // each space's view, by its id, shown again once it can (Issues)
const BOTTOM_KEPT = "herdr-fold.terminal-px";  // the terminal's height under the centre, as last dragged
const BOTTOM_SHOWN = "herdr-fold.terminal-shown";      // whether it shows, there and at the dock's foot (bottomToggle)
const FLOAT_KEPT = "herdr-fold.float-heights";        // each view's float beside the rail, as high as last dragged
const RAIL_PX = "herdr-fold.rail-px";         // the folded rail's height, which a float's tallest follows
const DRAG_SLACK = 48;                        // px under the grip while it is dragged: the pointer stays on the float
const STAR = "chats";                         // the ✦'s id, after the views in the dock's row and on its rail
/** @type {[string, import("./icons.js").IconName, string][]} each panel's mark, on the dock's row and on its rail: its
 * id, its icon, its name */
const MARKS = [["files", "files", "Files"], ["search", "search", "Search"], ["changes", "git-branch", "Changes"],
  ["issues", "circle-dot", "Issues"], ["agent", "bot", "Agent"], [STAR, "sparkle", "Chats"],
  ["terminal", "square-terminal", "Terminal"]];
/** @type {Record<string, { px: number | null, from: number | null, pending: number | null }>} each side's width as
 * the tab bar last saw it, the width it last came to rest at (null: none yet), the one it was last set to (restAt) */
const RESTS = { dock: { px: null, from: null, pending: null }, side: { px: null, from: null, pending: null } };

/** The space shown's id, or null. */
const spaceShown = () => spaces().find((s) => s.active)?.id ?? null;

/** The view the space shown chose last, Files while it chose none; shown again once it can (Issues off GitHub
 * meanwhile). @returns {string} */
export const chosenView = () => chosenFor(shared(CHOSEN), spaceShown());

/** PANEL picked, by its button or its key: the space's choice from now on (the spaces gone forgotten), shown, the
 * dock opened. @param {string} panel */
function pickPanel(panel) {
  const space = spaceShown();
  if (space && chosenFor(shared(CHOSEN), space) !== panel) {
    setShared(CHOSEN, keepChosen(shared(CHOSEN), space, panel, new Set(spaces().map((s) => s.id))));
  }
  runPanel(pickCommands(layout(), panel, { github: tabsState().github, kept: keptWidth(), bottom: bottomChoice() }));
}

/** Whether the Chats list shows in the open dock, in the view's place. */
export const chatsShown = () => chatsListed(layout());

/** The ✦ (the dock's row, its rail), Cmd+Shift+R, Esc in its list, a chat opened: the list in the view's place, the
 * dock opened; again, the view back, as the TUI's. SPACE (a chat's clock: its folder's group): shown, never put away,
 * that group open and scrolled to, FIND in its filter. @param {{ space?: string | null, find?: string | null }} [to] */
export function toggleChats({ space = null, find = null } = {}) {
  const shown = chatsShown();
  if (!shown || space) setShared(OPENED, { at: Date.now(), space, find });
  if (!shown || !space) runPanel(chatsToggle(layout(), tabsState().github, chosenView(), keptWidth(), bottomChoice()));
}

/** @typedef {{ changed?: number, issues?: number, waiting?: number, problems?: { tone: string, said: string } | null }}
 * Signals */

/** PANEL's signals, on the dock's row and on its rail alike: Agent's dot (PROBLEMS), the ✦'s (chats WAITING), Changes'
 * count (CHANGED), Issues' (ISSUES, the open ones); its NAME in its tip with what they say, as the TUI's.
 * @param {string} panel @param {string} name @param {Signals} state */
function signals(t, panel, name, { changed = 0, issues = 0, waiting = 0, problems = null }) {
  const dot = panel === "agent" && problems ? toneColor(t, problems.tone) : panel === STAR && waiting ? t.ansi3 : null;
  const count = panel === "changes" ? changed : panel === "issues" ? issues : 0;
  const said = count ? shortCount(count) : panel === STAR && waiting ? `${waiting} waiting` : dot ? problems?.said
    : null;
  return { dot, count, tip: said ? `${name} · ${said}` : name };
}

/** The shown space's Agents tab (usage.html's, one a space) shown, made where it has none, and told what to show
 * (ASK): a NODE chosen in its graph (an Agent panel's row), the conversation it is read with (SESSION).
 * @param {{ node?: string, session?: string | null }} [ask] */
export function openAgents(ask = {}) {
  const all = spaces(), space = all.find((s) => s.active);
  if (!space) return;
  setShared(AGENTS_ASK, askAgents(shared(AGENTS_ASK), space.id, ask, new Set(all.map((s) => s.id)), Date.now()));
  const tab = agentsTab(space, panes());
  if (tab) return void command("tab.select", { id: tab.id });
  command("tab.new", { name: AGENTS_TAB, mod: "herdr-fold", props: { part: "agents", space: space.id } });
}

/** The window's Machines tab (graph.html's, one a window) shown wherever it is, made in the shown space where there is
 * none, and told which NODE to choose (core's id: "machine:lumen-api"; null: none). @param {string | null} [node] */
export function openMachines(node = null) {
  const all = spaces(), found = machinesTab(all, panes());
  setShared(MACHINES_ASK, askMachines(node, Date.now()));
  if (found && !found.space.active) command("space.select", { id: found.space.id });
  if (found) return void command("tab.select", { id: found.tab.id });
  if (all.some((s) => s.active)) {
    command("tab.new", { name: MACHINES_TAB, mod: "herdr-fold", props: { part: "machines" } });
  }
}

/** The notices a look of the machines claimed (SAID: logic.js's machineNotices()), each a toast; a press opens the
 * Machines tab at the machine the last one names (a mod's command takes no arguments). @param {any} said */
export function tellMachines(said) {
  for (const { machine, note } of machineNotices(said)) {
    setShared(NOTICED, machine);
    notify(note);
  }
}

/** A machine's notice pressed (main.js's route): the Machines tab at the machine the last one named. */
export const openNoticed = () => openMachines(noticedNode(shared(NOTICED)));

/** @typedef {{ shown: string | null, views: string[], changed: number, issues?: number, opened?: boolean,
 * waiting?: number, px?: number, hovered?: string | null, agent?: any, star?: boolean,
 * problems?: { tone: string, said: string } | null }} Tabs */

/** Tab ID, a TAB_H square: its MARK alone, its TIP naming it; SHOWN on the raised pill in the text's color, else
 * muted, the hover's under the pointer (HOVERED: drawn so); a state's DOT or a COUNT on its icon's corner, the rail's
 * signals. @param {string} id */
const viewTab = (t, id, { shown, hovered, pick, mark, dot, count, tip }) => div().id(`dock-${id}`).relative()
  .size(TAB_H).flex_none().flex().items_center().justify_center().rounded(8).cursor_pointer().tooltip(tip)
  .text_color(shown || hovered ? t.foreground : t.muted).when(shown || hovered, (e) => e.bg(hovered ? t.hover
    : t.raised)).hover((s) => s.bg(t.hover).text_color(t.foreground)).on_click(() => pick(id))
  .child(mark).when(Boolean(dot), (e) => e.child(cornerDot(String(dot), t.surface, TAB_IN)))
  .child(countBadge(t, count, TAB_IN));

/** The dock's tabs, icons as on its rail and the TUI's row (Agent Lucide's bot, its tip naming AGENT), SHOWN's raised,
 * then the ✦ unless hidden (STAR), raised while its list is OPENED; the rail's signals (signals()).
 * As many as a card PX wide holds (tabFit), the shown one and the ✦ always. @param {Tabs} r @param {any} acts */
export function dockTabs(t, { shown, views, changed, issues = 0, opened = false, waiting = 0, px = PANEL_PX,
  hovered = null, agent = null, problems = null, star = true }, acts) {
  const lit = opened ? STAR : shown, tabs = tabFit(px, [...views, ...(star ? [STAR] : [])], [lit, STAR]);
  return h_flex().id("dock-head").size_full().py(TABS_PAD).px(TABS_SIDE).gap(TAB_GAP).items_center()
    .overflow_hidden().border_b(1).border_color(t.border)
    .children(MARKS.filter(([id]) => tabs.includes(id)).map(([id, name, word]) => viewTab(t, id, {
      shown: id === lit, hovered: id === hovered, pick: id === STAR ? acts.chats : acts.pick,
      mark: icon(name, TAB_ICON), ...signals(t, id, id === "agent" && typeof agent?.name === "string"
        ? `${word} · ${agent.name}` : word, { changed, issues, waiting, problems }) })));
}

/** The dock's tabs as the layout shows them now: the view the space chose, the Chats list over it while it shows,
 * Agent's tip with the name of the agent its panel shows here, the ✦ (unless hidden) with the chats waiting on you. */
export function liveDockTabs(t, cx) {
  const root = layout(), { github, changed, issues } = tabsState();
  return dockTabs(t, { shown: shownView(root, github, chosenView()), views: shownPanels(root, github), changed, issues,
    opened: chatsShown(), waiting: waiting(), px: panelPx(root) ?? PANEL_PX, star: starShown(root),
    agent: programs(cx)[agentHere().agent] ?? null, problems: problemsHere() },
  { pick: (/** @type {string} */ panel) => pickPanel(panel), chats: () => toggleChats() });
}

/** More's menu in MENUS under BOUNDS: CHATS' own first while Chats shows (Show archived), the views and Chats with
 * their ✓, Close or Show terminal (the rail's toggle), About herdr-fold (Settings at About; Settings: sidebar, Cmd+,).
 * @param {import("./menus.js").Menus} menus @param {any} bounds @param {import("./menus.js").Item | null} [chats] */
export function openMore(menus, bounds, chats = null) {
  const root = layout(), { github } = tabsState();
  const panels = panelChoices(root, github).map(({ panel, label, on, off }) => ({ label, on, off,
    act: () => runPanel(hideCommands(layout(), panel, on, tabsState().github, chosenView())) }));
  menus.open([...(chats ? [chats, null] : []), ...panels, null, { ...terminalChoice(root), act: toggleBottom }, null,
    { label: "About herdr-fold", act: () => openSettings("about") }], bounds);
}

/** What the row and the rail show (TABS): whether the repository is on GitHub, its changed files' count, its open
 * issues' (ISSUE_COUNTS). */
export function tabsState() {
  const told = /** @type {{ github?: string | null, changed?: number } | null} */ (shared(TABS)) ?? {};
  return { github: Boolean(told.github), changed: told.changed ?? 0,
    issues: openIssues(/** @type {any} */ (shared(ISSUE_COUNTS)), told.github ?? null) };
}

/** TOLD (a repository looked at) as the row and the rail show it, written only when it changed.
 * @param {{ github: string | null, changed: number }} told */
export function tell(told) {
  if (JSON.stringify(shared(TABS)) !== JSON.stringify(told)) setShared(TABS, told);
}

/** The focused folder's repository as the row and the rail show it, looked at by the tab bar, which always shows: a
 * view copy starts only once it first shows, so with Files shown no other would tell Changes' count nor Issues.
 * ASK: main.js's git, core/git.py and core/github.py there (logic.js's repoTold, issues.js's recount). */
export class RepoLook {
  constructor(ask) {
    this.ask = ask;
    /** @type {Map<string, string | null>} each repository's name on GitHub */
    this.known = new Map();
    /** @type {{ cwd: string | null, on: string | null } | null} the place looked at, and followFolder's holder */
    this.here = null;
    this.key = null; this.root = null; this.on = null; this.watched = null; this.busy = false; this.again = false;
  }

  /** From the tab bar's render: HERE looked at once it is another place than the last. */
  follow(here, cx) {
    if (JSON.stringify(here) !== this.key) this.look(here, cx);
  }

  /** HERE looked at (one look at a time, the latest place after it), told, and its folder followed. */
  look(here, cx) {
    Object.assign(this, { here, key: JSON.stringify(here) });
    if (this.busy) return void (this.again = true);
    const key = this.key;
    this.busy = true;
    cx.spawn(async (cx) => {
      try {
        const told = await repoTold(here, this.ask, this.known);
        if (key !== this.key) return;
        Object.assign(this, { root: told.root, on: here.on, watched: told.root ? this.watched : null });
        tell({ github: told.github, changed: told.changed });
        if (told.github) void recount(told.github, (repo) => this.ask.count(repo, told.root, here.on));
        if (told.root) followFolder(this, (cx) => this.here && this.look(this.here, cx), cx);
      } catch {
        // git or core/git.py failed there: the row as it was, the next look tries again
      } finally {
        this.busy = false;
        if (this.again && this.here) {
          this.again = false;
          this.look(this.here, cx);
        }
      }
    });
  }
}

/** herdr-fold's version and newest release (core/update.py), kept for Settings' About and the status bar's item;
 * after an update, once for every client (the copy that marks it seen), "Updated to herdr-fold X" with What's new.
 * @param {(source: string, args: string[], root: string, on: string | null) => Promise<any>} core */
export async function checkUpdates(core) {
  try {
    const found = await core(UPDATE, ["check"], home(), null);
    setShared(UPDATES, found);
    if (!found.updated) return;
    const notice = updateNotice(found, (await core(UPDATE, ["seen", found.updated], home(), null)).said);
    if (notice) notify(notice);
  } catch {
    // no Python, or core/update.py failed: no version to show, nothing to tell
  }
}

/** HOLDER's folder (its root, on this computer) followed while it is the one watched: AGAIN once it changes; another
 * machine's has no watch (its view looks again on a timer). */
export function followFolder(holder, again, cx) {
  if (holder.on || holder.watched === holder.root) return;
  const root = (holder.watched = holder.root);
  cx.spawn(async (cx) => {
    try {
      while (holder.watched === root) {
        await watchFolder(root);
        if (holder.watched === root) again(cx);
      }
    } catch {
      holder.watched = null;
    }
  });
}

/** The width the right panel had open, which its rail opens to again. */
export const keptWidth = () => /** @type {number | undefined} */ (shared(KEPT) ?? undefined);

/** The right panel's COMMANDS run (the tab bar's » or «, a key's), its width kept first while it is open, its
 * terminal's height while it is under the centre. @param {[string, any][]} commands */
export function runPanel(commands) {
  const root = layout();
  if (panelOpen(root)) setShared(KEPT, panelPx(root));
  keepBottom(root);
  for (const [name, args] of commands) command(name, args);
}

/** The tab's terminal as kept: shown unless the rail's Terminal or More's hid it, as high under the centre as last
 * dragged. @returns {import("./logic.js").Bottom} */
export const bottomChoice = () => ({ shown: shared(BOTTOM_SHOWN) !== false,
  px: /** @type {number} */ (shared(BOTTOM_KEPT) ?? BOTTOM_PX) });

/** Layout ROOT's terminal's height under the centre kept, as dragged. @param {any} root */
export function keepBottom(root) {
  const px = bottomPx(root);
  if (px !== null && px !== shared(BOTTOM_KEPT)) setShared(BOTTOM_KEPT, px);
}

/** The rail's Terminal and More's: the tab's terminal shown or hidden where it stands, as the TUI's rail raises and
 * lowers its terminal and its More closes or shows it back; the choice kept for the next fold and the open dock. */
export function toggleBottom() {
  const { commands, shown } = bottomToggle(layout());
  if (shown !== null) setShared(BOTTOM_SHOWN, shown);
  for (const [name, args] of commands) command(name, args);
}

/** Cmd+Shift+E, as the TUI's: the dock hidden entirely, or shown again as it was. */
export const toggleColumn = () => runPanel(columnToggle(layout(), bottomChoice()));

/** Cmd+Shift+O, as the TUI's Restore panels: the views More hid, the dock and the tab's terminal back. */
export function restorePanels() {
  setShared(BOTTOM_SHOWN, true);
  runPanel(restoreCommands(layout(), tabsState().github, bottomChoice()));
}

/** Whether the dock is open: neither its rail nor hidden. */
export const dockOpen = () => panelOpen(layout());

/** », « and Cmd+Option+B: the open dock folded to its rail (the Chats list in it closed first), a rail (or a panel an
 * earlier version's × hid) opened again. */
export const foldDock = () => runPanel(foldCommands(layout(), tabsState().github, chosenView(), keptWidth(),
  bottomChoice()));

/** The rail's Terminal pressed: a float beside the rail closed, the terminal under the centre shown or hidden. */
export function terminalPress() {
  shutFloat(RAIL_FLOAT);
  toggleBottom();
}

/** From the tab bar's render: SIDE's width PX (a drag's, its toggle's) looked at again once unchanged for SETTLE ms,
 * let go then, not on the way: REST puts it where it comes to rest, given where it rested last (restAt).
 * @param {string} side @param {number | null} px @param {(from: number | null) => number | null} rest */
export function restFollow(side, px, rest, cx) {
  const seen = RESTS[side];
  if (px === seen.px) return;
  seen.px = px;
  cx.timer.after(SETTLE, () => {
    if (seen.px === px) restAt(seen, px, rest);
  });
}

/** The dock let go of after a drag, rested FROM px wide last: a rail widened past UNFOLD opened as « opens it, else
 * narrower than a rail starts its rail; open, its width kept for «. @param {number | null} from */
export function restDock(from) {
  const { to, open, commands } = dockRest(layout(), from, keptWidth(), bottomChoice());
  for (const [name, args] of commands) command(name, args);
  if (open && !commands.length && to !== shared(KEPT)) setShared(KEPT, to);
  return to;
}

/** The tab bar's end, the row of the left sidebar's own toggle: » while the dock is OPEN, else «, ACT (foldDock); in
 * the same place in every state. @param {boolean} open @param {() => void} act */
export function panelToggle(t, open, act) {
  return iconButton(t, "panel-toggle", open ? "chevrons-right" : "chevrons-left", open ? "Collapse to icons"
    : "Expand panels", () => act(), { size: 15, left: true });
}

/** A key's VIEW (changes, search, issues, agent) shown, as the TUI's: opened; floating beside the rail while the dock
 * is one; then COMMAND (the key's: write, commit-push…; else the view's own) run by that view's copy, once.
 * @param {string} view @param {string} [asked] */
export function summon(view, asked = view) {
  const root = layout(), { github } = tabsState();
  if (view === "issues" && !github) return;                           // off GitHub: left as it is, as the TUI's
  if (panelShown(root) && panelRailed(root)) return void openRail(view, null, asked);
  pickPanel(view);
  setShared(SUMMON, { view, command: asked, at: Date.now() });
}

/** The Agent panel shown in the dock, beside the rail while it is one: AGENT's (kept for the space, as a pick in its
 * list), SECTION opened, ROW chosen, LOOK only looked at (how it installs), as a dim one picked there (agent.js).
 * @param {{ section?: string | null, row?: string | null, agent?: string | null, look?: string | null }} [what] */
export function openAgentPanel({ section = null, row = null, agent = null, look = null } = {}) {
  const space = spaceShown();
  if (agent && space) {
    setShared(AGENT_CHOSEN, keepAgent(shared(AGENT_CHOSEN), space, agent, new Set(spaces().map((s) => s.id))));
  }
  setShared(AGENT_ASK, { space, section, row, look, at: Date.now() });
  summon("agent");
}

/** The dock's rail: the SHOWN views (else all, Issues on GITHUB only; signals()), a named square each, a press floating
 * it, lit while FLOATING; the ✦ if STAR, opening its list; the TERMINAL (none: off) lit while under the centre
 * (BOTTOM). @param {any} tabs @param {string | null} terminal */
export function rail(t, { github, changed, issues = 0, waiting = 0, star = true }, terminal,
  shown = /** @type {any} */ (null), bottom = false, problems = null, floating = null) {
  const on = (/** @type {string} */ panel) => panel === "terminal" || (panel === STAR ? star : shown
    ? shown.includes(panel) : panel !== "issues" || github);
  return v_flex().id("panel-rail").size_full().items_center().pt(8).gap(12)
    .children(MARKS.filter(([panel]) => on(panel)).map(([panel, name, word]) => {
      const off = panel === "terminal" && !terminal, lit = panel === "terminal" ? !off && bottom : panel === floating;
      const { dot, count, tip } = signals(t, panel, word, { changed, issues, waiting, problems });
      return v_flex().id(`rail-${panel}`).flex_none().items_center().gap(4)
        .when(!off, (e) => e.on_mouse_down("left", (e, cx) => {
          cx.stop_propagation();
          panel === "terminal" ? terminalPress() : panel === STAR ? toggleChats() : railPress(panel, e.bounds);
        }))
        .child(iconTab(t, `rail-${panel}-tab`, icon(name, 15).when(lit, (e) => e.text_color(t.accent)),
          { count, active: lit, dot, tip: off ? NO_TERMINAL : lit && panel === "terminal" ? `${word} · shown` : tip,
            act: () => {} }))
        .child(div().text_size(10).text_color(off ? t.border : lit ? t.accent : t.dim).child(word));
    }));
}

/** The rail as the layout shows it now: the panels shown (the ✦ unless hidden), the chats waiting, the tab's TERMINAL
 * and whether it shows under the centre, the view floating beside it. @param {string | null} terminal */
export const liveRail = (t, terminal) => rail(t, { ...tabsState(), waiting: waiting(), star: starShown(layout()) },
  terminal, shownPanels(layout(), tabsState().github), bottomShown(layout()), problemsHere(), floatingView())
  .on_size_change((size) => {                 // the rail's height, a float's tallest (floatMax)
    if (Math.round(size.height) !== shared(RAIL_PX)) setShared(RAIL_PX, Math.round(size.height));
  });

/** The view floating beside the rail now, or null. */
const floatingView = () => floating(shared(RAIL_FLOAT))?.panel ?? null;

/** A rail's view pressed (BOUNDS: its button): floating beside the rail, or closed while it is the one floating, as
 * Adobe's lit icon closes its panel. @param {string} panel @param {any} bounds */
export function railPress(panel, bounds) {
  const open = floating(shared(RAIL_FLOAT));
  if (open?.panel === panel) return void shutFloat(RAIL_FLOAT);
  openRail(panel, bounds);
}

/** View PANEL floating beside the rail every time, under the tab bar, pressed there or by a key, THEN its
 * command run first; one at a time, the one before closed first, as the left rail's; marked, so its icon is lit.
 * @param {string} panel @param {any} _bounds its button's, pressed @param {string} [then] */
export function openRail(panel, _bounds, then) {
  const root = layout();
  shutFloat(RAIL_FLOAT);
  setShared(RAIL_FLOAT, { panel, overlay: openOverlay({ kind: "window", width: PANEL_PX,       // as tall as its content
    at: { x: floatX(panel, root, window.viewport_size().width, PANEL_PX), y: floatTop(root) },
    mod: "herdr-fold", props: { part: "float", panel, then } }) });
}

/** A view's float's height (VIEW's): as kept, dragged by its foot's grip (shrinking and growing as the pointer goes,
 * the window following its content), a double click there its tallest or back to the height dragged last. */
export class FloatSize {
  /** VIEW's; FIT (its rows, Spaces') its height until dragged, MOST its tallest (the window's room under it), else
   * the rail's. @param {string} view @param {{ fit?: number | null, most?: number | null }} [how] */
  constructor(view, { fit = null, most = null } = {}) {
    this.view = view;
    this.fit = fit;
    this.most = most;
    /** @type {number | null} its height now; null: as kept */
    this.px = null;
    /** @type {{ y: number, px: number } | null} a drag under way: where it started */
    this.drag = null;
    this.over = false;                          // the pointer on the grip
  }

  /** Its bounds now: the view's least, MOST or the rail's height (from under the tab bar to the card's foot). */
  get bounds() {
    const rail = /** @type {number | null} */ (shared(RAIL_PX) ?? null), min = floatMin(this.view);
    if (this.most !== null) return { min, max: Math.max(min, this.most) };
    return { min, max: Math.max(min, rail ? floatMax(rail, layout()) : railFloatPx(this.view, {}, null, layout())) };
  }

  /** Its height until dragged now: as kept for the view, else as it fits (FIT) or the rail's tallest. */
  kept() {
    return this.fit !== null ? fitFloatPx(this.view, shared(FLOAT_KEPT), this.fit, this.bounds.max)
      : railFloatPx(this.view, shared(FLOAT_KEPT), /** @type {any} */ (shared(RAIL_PX)), layout());
  }

  /** Its height now, inside its bounds (the window resized meanwhile). */
  height() {
    const { min, max } = this.bounds;
    return Math.min(Math.max(this.px ?? this.kept(), min), max);
  }

  /** The grip pressed at E: a drag starts. */
  press(e) {
    this.drag = { y: e.position.y, px: this.height() };
  }

  /** The pointer at E while dragging: the height follows it. */
  move(e, cx) {
    if (!this.drag) return;
    const { min, max } = this.bounds, px = dragPx(this.drag, e.position.y, min, max);
    if (px === this.px) return;
    this.px = px;
    cx.notify();
  }

  /** The drag over (released, or the pointer gone off the float): its height kept for the view's next float. */
  end(cx) {
    if (!this.drag) return;
    this.drag = null;
    setShared(FLOAT_KEPT, keepFloat(shared(FLOAT_KEPT), this.view, this.height()));
    cx.notify();
  }

  /** A double click on the grip: the tallest, or from there back to the height dragged last. */
  toggle(cx) {
    const { max } = this.bounds;
    this.px = this.height() < max ? max : this.kept();
    cx.notify();
  }
}

/** The grip at a float's foot, FLOAT_GRIP high: a short bar faint, lit under the pointer, the resize cursor; a press
 * drags SIZE, a double click toggles it. @param {FloatSize} size */
export const floatGrip = (t, size) => div().id("float-grip").w_full().h(FLOAT_GRIP).flex_none().flex().items_center()
  .justify_center().cursor_row_resize()
  .on_hover((over, cx) => void ((size.over = over), cx.notify()))
  .on_mouse_down("left", (e, cx) => {
    cx.stop_propagation();                      // not the window's own drag
    e.click_count === 2 ? size.toggle(cx) : size.press(e);
  })
  .child(div().w(24).h(4).rounded_full().bg(size.drag ? t.accent : size.over ? t.muted : t.border));

/** View NAME floating beside a rail (OVERLAY), BODY under its head (BUTTONS), as tall as SIZE says, its grip at its
 * foot, FOCUS, PANEL and OWNS as floatPanel's; the pointer followed while it drags, a band under it meanwhile so it
 * stays on the float. @param {FloatSize} size @param {string} name @param {string} overlay @param {any} [how] */
export function sizedFloat(t, size, name, overlay, body,
  { focus = null, panel = null, buttons = [], owns = null } = {}) {
  return v_flex().id("float-sized").w_full()
    .on_mouse_move((e, cx) => size.move(e, cx)).on_mouse_up("left", (_e, cx) => size.end(cx))
    .on_hover((over, cx) => void (!over && size.end(cx)))
    .child(floatPanel(t, name, overlay, size.height(), buttons, body, { foot: floatGrip(t, size), focus, panel, owns }))
    .when(Boolean(size.drag), (e) => e.child(div().h(DRAG_SLACK).flex_none()));
}

