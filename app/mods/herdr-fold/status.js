// @ts-check
// The window's status bar, where the app's own was, as the mockups' .status: the machine and its network's mark, the
// branch, the agents (a press: Waiting for you), the runs working, at its end the one update; the networks' look too.
import { div } from "gpui-kit";
import { h_flex } from "gpui-base";
import { agents, hc, home, machines, readTextFile, settings, setShared, shared, spaces, terminals, updates,
  run as command } from "herdr";
import { chatWaits } from "./chat.js";
import { NETWORKS, RUNS, THIS_COMPUTER, WAITING } from "./helper.js";
import { agentsSaid, appMachines, barStatuses, CENTRED, lookFlags, machinesKept, networkOf, networksSeen,
  NETWORKS_SEEN, SETUP_FILE, setupFolder, STATUS, updateReady } from "./logic.js";
import { openAgents, openMachines, tellMachines } from "./panel.js";
import { networkMark, SPINNER } from "./parts.js";
import { runsWorking } from "./runs.js";
import { openSettings, UPDATES } from "./settings.js";
import { LEAD, toggleWaiting, waitingNow, waitingOpen } from "./waiting.js";

const RUNS_EVERY = 30000;          // ms between two counts of the runs working (core keeps Claude's list as long)
const NETWORKS_EVERY = 60000;      // ms between two looks at the networks while a remote machine shows (no login)
const NETWORKS_SOON = 5000;        // ms: a machine come or gone is looked at this soon
let working = 0;                   // the runs working, as core counted them last (runs.py's working)

/** @typedef {{ machine: string | null, network?: string | null, branch: string | null,
 * agents: ReturnType<typeof agentsSaid>, update: ReturnType<typeof updateReady>, runs?: number, open?: boolean }}
 * Status what the bar says, OPEN while Waiting for you is (the agents item lit) */

/** The runs working counted now and every RUNS_EVERY (CORE: main.js's python), the bar drawn anew when that changes.
 * @param {(source: string, args: string[], root: string, on: string | null) => Promise<any>} core */
export function watchRuns(core, cx) {
  const count = (/** @type {any} */ cx) => cx.spawn(async (/** @type {any} */ cx) => {
    try {
      const n = Number((await core(RUNS, ["working"], home(), null))?.working) || 0;
      if (n === working) return;
      working = n;
      cx.notify();
    } catch {
      // counted again next time
    }
  });
  count(cx);
  cx.timer.every(RUNS_EVERY, count);
}

/** The networks looked at while the app shows a remote machine, every NETWORKS_EVERY and soon after one comes or goes:
 * networks.py's here (CORE: main.js's python) with the app's machines and lookFlags(), checked, shared with the folder,
 * its notices said. @param {(source: string, args: string[], root: string, on: string | null) => Promise<any>} core */
export function watchNetworks(core, cx) {
  let asked = 0, names = "", asking = false, folder = /** @type {string | null} */ (null), runs = false;
  const look = (/** @type {any} */ cx) => {
    const remote = JSON.stringify(machines().filter((m) => m.name).map((m) => m.name).sort());
    if (asking || remote === "[]" || (remote === names && Date.now() - asked < NETWORKS_EVERY)) return;
    asking = true;
    asked = Date.now();
    names = remote;
    cx.spawn(async (/** @type {any} */ cx) => {
      try {
        const listed = await hc(["machine", "ls", "--json"]);
        const app = listed.code === 0 ? JSON.parse(listed.stdout) : null;
        const said = await core(NETWORKS, ["here", `${home()}/.config/herdr-fold/machines.txt`,
          ...lookFlags(machinesKept(app)), ...appMachines(app).flat()], home(), null);
        const found = setupFolder(await readTextFile(`${home()}/${SETUP_FILE}`));
        if (found !== folder) {                   // its machines.sh looked for once a folder
          runs = Boolean(found && await readTextFile(`${found}/machines.sh`));
          folder = found;
        }
        setShared(NETWORKS_SEEN, { ...networksSeen(said), at: Date.now(), setup: runs ? folder : null });
        tellMachines(said);
      } catch {
        // the networks as they were: looked at again next time
      } finally {
        asking = false;
      }
    });
  };
  look(cx);
  cx.timer.every(NETWORKS_SOON, look);
}

/** The bar as the shown space, the agents (in panes and chat tabs; those waiting on you Waiting for you's rows), the
 * runs, Herdr's updates and herdr-fold's own check have it now, its machine and branch measured (LEAD, unzoomed:
 * where Waiting for you opens from a key too). */
export function liveStatus(t) {
  const space = spaces().find((s) => s.active), machine = space?.machine ?? null;
  const lead = (/** @type {{ width: number }} */ size) => {
    const px = size.width / Number(settings().zoom ?? 1);
    if (shared(LEAD) !== px) setShared(LEAD, px);
  };
  return statusBar(t, { machine, network: machine ? networkOf(shared(NETWORKS_SEEN), machine) : null,
    branch: space?.branch ?? null,
    agents: agentsSaid(barStatuses(agents(), terminals(), chatWaits().agents), waitingNow().length),
    update: updateReady(updates(), shared(UPDATES)), runs: working, open: waitingOpen() }, lead);
}

/** The status bar (STATUS) on the side's level under a hairline, 12 muted: the machine (its network's mark; a press:
 * the Machines tab) and the branch (LEAD measures them), the agents (a press: Waiting for you, lit while OPEN), the
 * runs, the update. @param {Status} status @param {((size: { width: number }) => void) | null} [lead] */
export function statusBar(t, { machine, network = null, branch, agents: said, update, runs = 0, open = false },
  lead = null) {
  const dot = (/** @type {string} */ color) => div().size(6).flex_none().rounded_full().bg(color);
  const role = said.role === "waiting" ? t.ansi3 : said.role === "working" ? t.accent : t.dim;
  const mark = network ? networkMark(t, network, CENTRED.barMark[1]) : null;
  const press = (/** @type {string} */ id) => h_flex().id(id).h(STATUS.item).flex_none().mx(-STATUS.press)
    .px(STATUS.press).gap(6).items_center().rounded(4).cursor_pointer()
    .hover((/** @type {any} */ s) => s.bg(t.hover).text_color(t.foreground));
  return h_flex().id("status").size_full().min_w(0).px(STATUS.pad).gap(STATUS.gap).items_center().bg(t.chrome)
    .border_t(1).border_color(t.border).text_size(12).text_color(t.muted).whitespace_nowrap()
    .child(h_flex().id("status-lead").flex_none().gap(STATUS.gap).items_center()      // as wide as it says, never less
      .when(Boolean(lead), (e) => e.on_size_change((/** @type {any} */ size) => lead?.(size)))
      .child(press("status-machine").tooltip("Show it in the Machines tab")
        .on_click(() => openMachines(machine ? `machine:${machine}` : "mac"))
        .when(Boolean(mark), (e) => e.child(mark)).child(machine ?? THIS_COMPUTER))
      .when(Boolean(branch), (e) => e.child(div().max_w(STATUS.branch).truncate().child(String(branch)))))
    .child(press("status-agents").tooltip(WAITING.title).on_click(toggleWaiting)
      .when(open, (e) => e.bg(t.hover).text_color(t.foreground)).child(dot(role)).child(said.words))
    .when(runs > 0, (e) => e.child(h_flex().id("status-runs").h(20).flex_none().px(6).items_center().rounded(4)
      .text_color(t.foreground).cursor_pointer().hover((/** @type {any} */ s) => s.bg(t.hover))
      .tooltip("Show them in the Agents tab's Runs").on_click(() => openAgents({ view: "runs" }))
      .child(runsWorking(runs))))
    .child(div().flex_1())
    .when(Boolean(update), (e) => e.child(updateItem(t, /** @type {any} */ (update), dot)));
}

/** The update, quiet: an accent dot (the TUI's More dot's) and its words, a press updating herdr-core, restarting
 * Herdr or opening Settings at About (a newer herdr-fold), its tip saying which; while herdr-core updates, a spinner.
 * @param {NonNullable<ReturnType<typeof updateReady>>} update @param {(color: string) => any} dot */
function updateItem(t, update, dot) {
  const item = h_flex().id("status-update").h(20).flex_none().px(6).gap(6).items_center().rounded(4)
    .tooltip(update.tip)
    .child(update.busy ? div().flex_none().text_color(t.accent).frames(SPINNER, 100) : dot(t.accent))
    .child(update.words);
  return update.busy ? item : item.cursor_pointer().hover((s) => s.bg(t.hover).text_color(t.foreground))
    .on_click(() => (update.opens ? openSettings(update.opens) : command(String(update.command))));
}
