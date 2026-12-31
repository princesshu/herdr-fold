// @ts-check
// What the mod works out without the window: a diff's rows, the sync button's words, a long job run in the background
// on the space's machine (exec stops a program after 30 s; an AI may take minutes), the commit message writer's answer.

import { AGENT_BRANDS, CHATS_NOT_DELETED, GENERIC_TITLES, GITHUB_FILTERS, JOB, MACHINE_WORDS, MEDIA_KINDS, MEDIA_WEB,
  THIS_COMPUTER, WAIT, WAITING, WAITS_ON_YOU } from "./helper.js";
import { BRANDS, BY_EXTENSION, BY_NAME, FILE, FOLDER, LETTER, MARK, NETWORKS } from "./icons.js";
import { format, written as timeIn } from "./timeline.js";

/** @typedef {{ kind: string, number?: number, text: string }} Row */

/** A diff's lines as rows, each numbered once: removed ones by the old file, the others by the new one; no hunk
 * header (the numbers say where), a gap between two hunks instead. @param {string[]} lines @returns {Row[]} */
export function diffRows(lines) {
  let old = 0, next = 0, hunks = 0;
  return lines.flatMap((line) => {
    const hunk = /^@@ -(\d+)(?:,\d+)? \+(\d+)/.exec(line);
    if (hunk) {
      old = Number(hunk[1]);
      next = Number(hunk[2]);
      return hunks++ ? [{ kind: "gap", text: "" }] : [];
    }
    const kind = line[0], text = line.slice(1) || " ";
    if (kind === "-") return { kind, number: old++, text };
    if (kind === "+") return { kind, number: next++, text };
    if (kind === " ") {
      old++;
      return { kind, number: next++, text };
    }
    return { kind: "", text: line };
  });
}

/** The row a changed file (its ROWS, whole) opens at: its first change. @param {Row[]} rows */
export const firstChange = (rows) => Math.max(0, rows.findIndex(({ kind }) => kind === "+" || kind === "-"));

/** A commit's message and diff (core/git.py's show) as rows: its header as it is, each file's name a heading, its
 * hunks numbered; a file's own lines (index, ---, +++) left out, what git says instead of a hunk kept.
 * @param {string} text @returns {Row[]} */
export function commitRows(text) {
  /** @type {Row[]} */
  const rows = [];
  /** @type {string[] | null} the file's hunk lines; null before the first file */
  let hunks = null;
  const flush = () => hunks && rows.push(...diffRows(hunks));
  for (const line of text.replace(/\n$/, "").split("\n")) {
    const file = /^diff --git a\/.* b\/(.*)$/.exec(line);
    if (file) {
      flush();
      hunks = [];
      rows.push({ kind: "@", text: file[1] });
    } else if (!hunks) rows.push({ kind: "", text: line });
    else if (hunks.length || line.startsWith("@@")) hunks.push(line);
    else if (line.startsWith("Binary files")) rows.push({ kind: "", text: line });
  }
  flush();
  return rows;
}

/** A row's buttons, as the TUI sidebar's: a staged file unstages; a change stages and discards (a new file to the
 * Trash, never deleted), but a conflict's, which is settled in the file.
 * @param {"staged" | "changes"} kind @param {string} code @returns {string[]} */
export function rowActions(kind, code) {
  if (kind === "staged") return ["unstage"];
  return code === "U" ? ["stage"] : ["discard", "stage"];
}

/** @typedef {{ path: string, code: string }} Changed a changed file
 * @typedef {{ folder: string, code: string, files: Changed[] }} Folder a folder's files changed alike, one row */

/** A section's FILES as its rows, the TUI's: those core/git.py's together() names (FOLDERS) one in the first's place,
 * under it while OPENED. @param {Changed[]} files @param {[string, string][]} folders @param {(folder: string,
 * code: string) => boolean} opened @returns {({ file: Changed, inside: boolean } | Folder)[]} */
export function changeRows(files, folders, opened) {
  const named = (/** @type {Changed} */ { path, code }) => `${code} ${splitPath(path).folder}`;
  const together = new Map(folders.map(([folder, code]) => [`${code} ${folder}`, /** @type {Changed[]} */ ([])]));
  for (const file of files) together.get(named(file))?.push(file);
  return files.flatMap((file) => {
    const all = together.get(named(file)), { folder } = splitPath(file.path);
    if (!all) return [{ file, inside: false }];
    if (all[0] !== file) return [];
    return [{ folder, code: file.code, files: all },
      ...(opened(folder, file.code) ? all.map((one) => ({ file: one, inside: true })) : [])];
  });
}

/** A changed file's PATH as its row says it: its name and its folder; a repository inside ("inner/") by its own.
 * @param {string} path */
export function splitPath(path) {
  const parts = path.replace(/\/$/, "").split("/"), name = parts.pop() ?? "";
  return { name, folder: parts.join("/") };
}

/** A row's on_hover: HOLDER.hovered is KEY while the pointer is over it, so its buttons show only then.
 * @param {{ hovered: string | null }} holder @param {string} key */
export const hovering = (holder, key) => (/** @type {boolean} */ over, /** @type {any} */ cx) => {
  if (over) holder.hovered = key;
  else if (holder.hovered === key) holder.hovered = null;
  cx.notify();
};

/** The folded sections as KEPT, as the TUI sidebar keeps them (staged, changes, graph): a set, empty for anything
 * else. @param {unknown} kept @returns {Set<string>} */
export const foldedSections = (kept) => new Set(Array.isArray(kept)
  ? kept.filter((kind) => ["repositories", "staged", "changes", "graph"].includes(kind)) : []);

/** The Commit button's modes, as the TUI sidebar names them. */
export const MODES = { commit: "Commit", push: "Commit & Push", sync: "Commit & Sync" };

/** The mode kept, or Commit for anything else. @param {unknown} kept @returns {keyof MODES} */
export const commitMode = (kept) => (typeof kept === "string" && kept in MODES ? /** @type {any} */ (kept) : "commit");

/** What follows a commit in MODE: a push, a sync, or nothing. @param {string} mode */
export const afterCommit = (mode) => (mode === "push" || mode === "sync" ? mode : null);

/** @typedef {{ path: string, line: number, text: string, spans: number[][] }} Hit */

/** The search's hits (core/search.py) as the list's rows: each file's row, counting its hits, then its hits.
 * @param {Hit[]} hits */
export function searchRows(hits) {
  /** @type {({ kind: "file", path: string, count: number } | ({ kind: "hit" } & Hit))[]} */
  const rows = [];
  for (const hit of hits) {
    const last = rows.findLast((row) => row.kind === "file");
    if (last?.path === hit.path) /** @type {{ count: number }} */ (last).count++;
    else rows.push({ kind: "file", path: hit.path, count: 1 });
    rows.push({ kind: "hit", ...hit });
  }
  return rows;
}

/** TEXT in pieces, the SPANS (where the query matched, from core/search.py) marked.
 * @param {string} text @param {number[][]} spans */
export function marked(text, spans) {
  const pieces = [];
  let at = 0;
  for (const [start, end] of spans) {
    if (start > at) pieces.push({ text: text.slice(at, start), hit: false });
    pieces.push({ text: text.slice(start, end), hit: true });
    at = end;
  }
  if (at < text.length || !pieces.length) pieces.push({ text: text.slice(at), hit: false });
  return pieces;
}

/** COUNT lines of TEXT from BEFORE lines above line LINE (counted from 1, never before the first): where they start,
 * and the lines, each ending at its newline as the search counts them. @param {string} text @param {number} line
 * @param {number} before @param {number} count */
export function excerpt(text, line, before, count) {
  const start = Math.max(1, line - before), all = text.split("\n");
  if (all.at(-1) === "") all.pop();
  return { start, lines: all.slice(start - 1, start - 1 + count).map((l) => l.replace(/\r$/, "")) };
}

/** The line above the hits, as the TUI sidebar says it.
 * @param {{ total: number, files: number, hits: unknown[], error: string | null }} found */
export function searchSummary(found) {
  if (found.error) return found.error;
  if (!found.total) return "No results found";
  if (found.hits.length < found.total) return `${found.hits.length} of ${found.total} results shown`;
  const s = (n) => (n === 1 ? "" : "s");
  return `${found.total} result${s(found.total)} in ${found.files} file${s(found.files)}`;
}

/** What a program that failed said last (its error, else its output), or its exit code.
 * @param {{ code: number, stdout: string, stderr: string }} out */
export const lastLine = (out) => (out.stderr || out.stdout).trim().split("\n").pop() || `exit ${out.code}`;

/** An error's message, or the thrown value as text. @param {unknown} e */
export const said = (e) => String(e instanceof Error ? e.message : e);

/** A folder's icon, Catppuccin Icons' closed or OPEN. @param {boolean} open */
export const folderIcon = (open) => (open ? FOLDER.open : FOLDER.closed);

/** A change's color, as the TUI's: new green, deleted or in conflict red, any other change yellow.
 * @param {any} t @param {string} code */
export const changeColor = (t, code) => (code === "A" || code === "?" ? t.ansi2
  : code === "D" || code === "U" ? t.ansi1 : t.ansi3);

/** An entry of a folder, as core/tree.py lists it. @typedef {{ name: string, dir: boolean, mark: string | null,
 *   ignored: boolean }} Entry */
/** A row of the Files tree: an entry, its path from the root, how deep and whether open; or a full folder's rest.
 * @typedef {(Entry & { path: string, depth: number, open: boolean }) | { path: null, more: number, depth: number }}
 *   FileRow */

/** The Files tree's rows as the TUI's: each read folder's entries in order, an open folder's under it, a very full
 * one's count of the rest last. @param {Record<string, { entries: Entry[], more: number }>} folders
 * @param {Set<string>} open @param {string} [folder] @param {number} [depth] @returns {FileRow[]} */
export function fileRows(folders, open, folder = "", depth = 0) {
  const read = folders[folder];
  if (!read) return [];
  /** @type {FileRow[]} */
  const rows = [];
  for (const entry of read.entries) {
    const path = folder ? `${folder}/${entry.name}` : entry.name, opened = entry.dir && open.has(path);
    rows.push({ ...entry, path, depth, open: opened });
    if (opened) rows.push(...fileRows(folders, open, path, depth + 1));
  }
  if (read.more) rows.push({ path: null, more: read.more, depth });
  return rows;
}

/** A file's icon, Catppuccin Icons' by the path the app loads it, as core/icons.py's file_type(): by the name's
 * start, else its extension. @param {string} name */
export function fileIcon(name) {
  const lower = name.toLowerCase(), dot = lower.lastIndexOf(".");
  const named = BY_NAME.find(([, starts]) => starts.some((start) => lower.startsWith(start)));
  if (named) return named[0];
  /** @type {Record<string, string>} */
  const byExtension = BY_EXTENSION, ext = dot > 0 ? lower.slice(dot + 1) : "";
  return Object.hasOwn(byExtension, ext) ? byExtension[ext] : FILE;       // never an object's own property
}

/** A change's letter as the TUI sidebar shows git's CODE (an untracked file U, a conflict !). @param {string} code */
export const letter = (code) => /** @type {Record<string, string>} */ (LETTER)[code] ?? code;

/** How networkMark draws NETWORK's mark (icons.js's NETWORKS): its brand's logo as an IMAGE in its own colors or in
 * TINT (its color, else the text's: a theme's token or a color), else a plain icon in muted; null for none known (one
 * behind another: its indent says it). @param {string | null | undefined} network */
export function networkLook(network) {
  const marks = /** @type {Record<string, any>} */ (NETWORKS);
  const mark = Object.hasOwn(marks, network ?? "") ? marks[network ?? ""] : null;
  if (!mark) return null;
  if (mark.logo) return { path: mark.logo, image: !mark.mono, tint: mark.mono ? mark.color ?? "foreground" : null };
  return mark.icon ? { path: mark.icon, image: false, tint: "muted" } : null;
}

const CHANGES = { M: "Modified", A: "Added", D: "Deleted", "?": "Untracked", U: "Conflict", R: "Renamed", C: "Copied",
  T: "Type changed" };

/** What git's CODE says of a change, as the mouse resting on its letter says it. @param {string} code */
export const changeName = (code) => /** @type {Record<string, string>} */ (CHANGES)[code] ?? code;

/** MARKDOWN with an unseen word joiner in each "![", in code or not (no guess at where code is): an image is a link,
 * never fetched, which would tell its host the viewer's address. @param {string} markdown */
export const unpictured = (markdown) => markdown.replace(/!\[/g, "!⁠[");

/** An issue's MARKDOWN as its preview shows it. Anyone may write an issue: no image is fetched (unpictured), and HTML
 * shows as text, each tag's "<" split the same way. @param {string} markdown */
export const safeMarkdown = (markdown) => unpictured(markdown).replace(/<(?=[A-Za-z/!?])/g, "<⁠");

/** A priority's color by its rank (LEVEL, core/github.py's: Urgent 0 to Low 3), as the TUI sidebar's traffic light;
 * the accent without one. @param {Record<string, string>} t @param {number | null | undefined} level */
export const priorityColor = (t, level) => (level === null || level === undefined ? t.foreground
  : [t.ansi1, t.ansi1, t.ansi3, t.ansi2][level]);
/** LEVEL's bar (and its menu dot): its priority's color, an issue with none a quiet one all the same ("not sorted
 * yet", never a gap), the field frame's tone as the TUI's guide. @param {any} t @param {number | null} level */
export const priorityBar = (t, level) => (level === null || level === undefined ? t.input : priorityColor(t, level));

/** The focused TAB's own Claude, Codex, OpenCode or Copilot to hand an issue to: one in a pane among AGENTS (agents()),
 * else a chat tab's agent among TERMINALS; or null. @param {{ tab: string, program?: { key: string } }[]} agents
 * @param {string | undefined} tab @param {any[]} [terminals] @returns {any} */
export const issueAgent = (agents, tab, terminals = []) =>
  agents.find((a) => a.tab === tab && ["claude", "codex", "opencode", "copilot"].includes(a.program?.key ?? ""))
  ?? (tab ? terminals.filter((c) => c.state === "live" && c.labels?.[CHAT_TAB] === tab)
    .map((c) => ({ ...c, chat: true }))[0] : null) ?? null;

/** A chat as core/chats.py lists it: a running one's STATE and PANE, another Claude account's name and folder (ACCOUNT,
 * CONFIG), its SPACE's id (none: no space). @typedef {{ agent: string, id: string, title: string, folder: string,
 * time: number, state: string, pane: string, account?: string, config?: string, space?: string | null }} Chat */

/** The app's AGENTS as core/chats.py takes herdr's: those whose chats it lists (RESUME's) in this Mac's spaces
 * (LOCAL, their ids), each with its pane's folder (from PANES), its terminal for its pane.
 * @param {any[]} agents @param {any[]} panes @param {Set<string>} local */
export const coreAgents = (agents, panes, local) => agents
  .filter((a) => local.has(a.space) && Object.hasOwn(RESUME, a.program?.key ?? ""))
  .map((a) => ({ agent: a.program.key, agent_status: a.status, pane_id: a.address,
    cwd: panes.find((p) => p.pane === a.pane)?.cwd ?? null }));

/** This Mac's SPACES as core's Chats rule takes them (chats.places'), in the Spaces list's order: each its id, its own
 * folder, the folders its panes (PANES) are in. @param {any[]} spaces @param {any[]} panes
 * @returns {[string, string | null, string[]][]} */
export function coreSpaces(spaces, panes) {
  return spaces.filter((s) => s.machine === null).map((s) => {
    const tabs = new Set((s.tabs ?? []).map((/** @type {any} */ tab) => tab.id));
    return [String(s.id), typeof s.folder === "string" && s.folder ? s.folder : null,
      panes.filter((p) => tabs.has(p.tab) && p.cwd).map((p) => String(p.cwd))];
  });
}

/** ITEM's key among the archived, as the TUI's column keeps it. @param {Chat} item */
export const archiveKey = (item) => `${item.agent}:${item.id}`;

/** SPACES' groups ({ id, name }: this Mac's in the Spaces list's order, one a name) with their ITEMS (by their SPACE,
 * core's) matching TYPED, FRONT's first, then the newest; none shown: left out; archived ones typed or shown; HERE
 * open unless CLOSED, others OPENED or typed. @param {Chat[]} items @param {any[]} spaces @param {any} how */
export function chatRows(items, spaces, how) {
  const { typed = "", archived = new Set(), showArchived = false, opened = new Set(), closed = new Set(), here = null,
    front = new Set() } = how;
  const word = typed.toLowerCase(), named = new Map(spaces.map((s) => [s.id, s.name]));
  const matches = (item) => !word || [item.title, named.get(item.space ?? "") ?? "", item.folder,
    archived.has(archiveKey(item)) ? "archived" : ""].some((part) => part.toLowerCase().includes(word));
  const open = (name) => Boolean(word) || opened.has(name) || (!closed.has(name) && name === here);
  return [...new Set(named.values())].flatMap((name) => {
    const found = items.filter((item) => named.get(item.space ?? "") === name && matches(item)
      && (!archived.has(archiveKey(item)) || Boolean(word) || showArchived))
      .sort((a, b) => Number(front.has(b.pane)) - Number(front.has(a.pane)) || b.time - a.time);
    if (!found.length) return [];
    const group = { kind: "group", name, items: found, open: open(name), here: name === here };
    const under = group.open ? found.map((item, n) => ({ kind: "item", item, last: n === found.length - 1 })) : [];
    return [group, ...under];
  });
}

/** The list's opening as KEPT (herdr-fold.chats-opened): when, the group a chat's clock asked for and what to FIND (a
 * chat's /resume; none: the dock's ✦ or Cmd+Shift+R).
 * @param {unknown} kept @returns {{ at: number | null, space: string | null, find: string | null }} */
export function chatsAsked(kept) {
  const one = /** @type {any} */ (kept && typeof kept === "object" ? kept : { at: kept });
  return { at: typeof one.at === "number" ? one.at : null, space: typeof one.space === "string" ? one.space : null,
    find: typeof one.find === "string" ? one.find : null };
}

/** Where the group NAME stands among the list's children as drawn from ROWS (chatRows': a group is its head, then
 * its chats' block): its head's place and the list's last, which it is scrolled back from, so it comes first in view;
 * null for no such group. @param {{ kind: string, name?: string }[]} rows @param {string} name */
export function groupPlace(rows, name) {
  const groups = rows.filter((row) => row.kind === "group"), at = groups.findIndex((row) => row.name === name);
  return at < 0 ? null : { head: at * 2, last: groups.length * 2 - 1 };
}

/** A chat's id as each agent's CLI takes it to reopen: from a file's content, so never an option, a space or a
 * control code. */
const SESSION = /^[0-9A-Za-z][0-9A-Za-z._-]*$/;
/** The agents whose chats core lists, each with the word its CLI takes before the id it reopens (core's RESUME). */
const RESUME = /** @type {Record<string, string>} */ ({ claude: "--resume", codex: "resume", opencode: "--session",
  copilot: "--resume" });

/** What a command that runs Claude starts with for another account's chat (CONFIG: its folder, a Chat's): that
 * account's CLAUDE_CONFIG_DIR through env, as neither a tab nor hc run takes an environment; nothing for the default
 * account's. @param {string | undefined} config */
export function accountEnv(config) {
  if (!config) return [];
  if (typeof config !== "string" || !config.startsWith("/")) throw new Error("not an account's folder");
  return ["env", `CLAUDE_CONFIG_DIR=${config}`];
}

/** The command that reopens ITEM, a closed chat: its agent resuming it, in its account. @param {Chat} item */
export function resumeArgv(item) {
  if (!SESSION.test(item.id) || !Object.hasOwn(RESUME, item.agent)) throw new Error("not a chat's id");
  return [...accountEnv(item.config), item.agent, RESUME[item.agent], item.id];
}

const CHOICES = ["Open", "Copy chat", "Rename"];

/** The right click's menu on ITEM: Archive for a closed one, Unarchive for an archived one, then Delete… (off for a
 * running one: deleteOff); on none (null), Show or Hide archived while any is. @param {Chat | null} item
 * @param {Set<string>} archived @param {boolean} showArchived */
export function chatChoices(item, archived, showArchived) {
  if (!item) return archived.size ? [showArchived ? "Hide archived" : "Show archived"] : [];
  const tidy = archived.has(archiveKey(item)) ? ["Unarchive"] : item.state ? [] : ["Archive"];
  return [...CHOICES, ...tidy, "Delete…"];
}

/** Why ITEM's Delete… is off, its tip, in core's words (chats.py NOT_DELETED, the TUI's note): a running chat's file
 * is its agent's, an OpenCode or Copilot chat is no file of its own; null for a closed one. @param {Chat} item */
export const deleteOff = (item) => (item.state ? CHATS_NOT_DELETED.running
  : Object.hasOwn(CHATS_NOT_DELETED, item.agent) ? CHATS_NOT_DELETED[item.agent] : null);

/** ITEMS without the chats on their way to the Trash (LEAVING: archiveKey's): a deleted one's row leaves at once.
 * @template {Chat} T @param {T[]} items @param {Set<string>} leaving */
export const withoutLeaving = (items, leaving) => (leaving.size ? items.filter((c) => !leaving.has(archiveKey(c)))
  : items);

/** LEAVING still to hide once ITEMS were read again: those the list still holds (a read begun before the file left).
 * @param {Set<string>} leaving @param {Chat[]} items */
export const stillLeaving = (leaving, items) => new Set(items.map(archiveKey).filter((key) => leaving.has(key)));

const TAB_NAME = 24;          // a chat's name on its tab, as the TUI's column (AI Sessions') puts it there

/** TITLE as a reopened chat's tab name: printable characters only, no leading dash, cut with "…".
 * @param {string} title */
export function tabLabel(title) {
  const name = [...title].filter((ch) => ch === " " || !/[\p{C}\p{Z}]/u.test(ch)).join("").replace(/^[- ]+/, "");
  return name.length <= TAB_NAME ? name : `${name.slice(0, TAB_NAME - 1)}…`;
}

/** An issue as its preview shows it, with its priority as the list ranked it; a pull request's review.
 * @typedef {{ kind: "issue" | "pull", github: string, number: number, title: string, level?: number | null,
 *   ranked_by?: string | null }} ShownIssue */
/** What a preview shows, where (ROOT on ON): a change's diff (a new file's as all added), a file (from its LINE), a
 * commit, an issue or a pull request. @typedef {{ root: string, on: string | null } & ({ kind: "diff" | "file",
 *   path: string, line?: number } | { kind: "commit", hash: string } | ShownIssue)} Shown */

/** A preview tab's name starts so, as the TUI sidebar's: what it shows follows. */
const PREVIEWED = "preview: ";
const TAB_TITLE = 20;              // characters of an issue's title in its preview tab's name, as the TUI sidebar's

/** WHAT's preview tab name, as the TUI sidebar's: the file, the commit, or the issue's number and its title's start.
 * @param {Shown} what */
export function previewName(what) {
  if (what.kind === "diff" || what.kind === "file") return PREVIEWED + what.path;
  if (what.kind === "commit") return PREVIEWED + what.hash;
  const title = what.title.length > TAB_TITLE ? `${what.title.slice(0, TAB_TITLE - 1).trimEnd()}…` : what.title;
  return `${PREVIEWED}#${what.number} ${title}`;
}

/** Whether TAB (an id) holds a herdr-fold view among PANES (the app's panes()): a chat, a preview, an editor; never a
 * terminal's tab. @param {unknown} tab @param {{ tab: string, mod?: string }[]} panes */
const holdsView = (tab, panes) => typeof tab === "string" && panes.some((p) => p.tab === tab && p.mod === "herdr-fold");

/** SPACE's preview tab: a tab named as one with herdr-fold as its pane (PANES, the app's panes()); or null.
 * @param {{ tabs?: { id: string, name: string }[] } | undefined} space
 * @param {{ tab: string, mod?: string }[]} panes */
export const previewTab = (space, panes) => space?.tabs?.find((t) => t.name.startsWith(PREVIEWED) &&
  holdsView(t.id, panes)) ?? null;

/** The sync button's words after its icon: how far the branch is from its upstream, as the TUI sidebar says it.
 * @param {{ upstream: string | null, ahead: number, behind: number } | null} status */
export function syncLabel(status) {
  return status?.upstream && (status.behind || status.ahead) ? `${status.behind}↓ ${status.ahead}↑` : "";
}

/** Cmd + Shift + C's question with nothing to commit and commits ahead of the upstream, as the TUI's asks; else null.
 * @param {any} status @returns {string | null} */
export function pushOffer(status) {
  if (!status?.upstream || !status.ahead || status.staged.length || status.changes.length) return null;
  return `Nothing to commit. Push ${status.ahead} commit${status.ahead === 1 ? "" : "s"}?`;
}

/** The repository row's branch, as the TUI sidebar's footer names it: * after it with changes; detached without one.
 * @param {any} status */
export function branchLabel(status) {
  if (!status) return "";
  return `${status.branch ?? "detached"}${status.staged.length || status.changes.length ? "*" : ""}`;
}

/** Changes with no repository to show, its empty line alone then, as the TUI's: none found (NOTE says why) or no
 * folder to look in; a first look under way keeps its parts. @param {{ root: string | null, note?: string | null,
 * loading?: boolean }} view */
export const noRepository = ({ root, note, loading }) => !root && Boolean(note || !loading);

/** The node of the layout tree NODE named ID, or null. @param {any} node @param {string} id @returns {any} */
export function find(node, id) {
  if (!node || node.id === id) return node ?? null;
  for (const child of node.children ?? []) {
    const found = find(child, id);
    if (found) return found;
  }
  return null;
}

export const RAIL_BELOW = 160;    // px: a sidebar narrower draws its mods as a rail, as the app's own mods do

/** Layout ROOT's sidebar's width in px, or null. @param {any} root @returns {number | null} */
export const sidebarPx = (root) => find(root, "sidebar")?.size?.px ?? null;

/** Whether layout ROOT's sidebar is folded to a rail. @param {any} root */
export const railed = (root) => (sidebarPx(root) ?? Infinity) < RAIL_BELOW;

export const SIDEBAR_PX = 268;               // px: the left sidebar open, unless it kept another width

/** The left sidebar's rail, as the app's own toggle folds it: as wide as the traffic lights on macOS (MACOS), RAIL,
 * else 44. @param {boolean} macos */
export const sidebarRail = (macos) => (macos ? RAIL : 44);

/** The width layout ROOT's sidebar takes when its toggle is pressed, as the app's own toggle has it: folded, its rail
 * (MACOS's); opened, KEPT, the width it had, else SIDEBAR_PX.
 * @param {any} root @param {boolean} macos @param {number | undefined} kept */
export const foldedWidth = (root, macos, kept) => (railed(root) ? kept ?? SIDEBAR_PX : sidebarRail(macos));

// a side's width once a drag lets go of it, as the TUI's: SETTLE ms unchanged is let go, not on the way; a rail
// widened more than UNFOLD px (the TUI's 3 cells) opens as its toggle does
export const UNFOLD = 24, SETTLE = 300;

/** Where a side dragged PX wide comes to rest (null: as it is), having rested FROM px wide last (null: not seen yet):
 * a rail widened past UNFOLD at KEPT, its toggle's width, however far; else under RAIL_BELOW at its RAIL.
 * @param {number | null} px @param {number | null} from @param {number} rail @param {number} kept */
export function restWidth(px, from, rail, kept) {
  if (px === null) return null;
  const to = from !== null && from < RAIL_BELOW && px - rail > UNFOLD ? kept : px < RAIL_BELOW ? rail : px;
  return to === px ? null : to;
}

/** A side's width PX unchanged for SETTLE ms, as its follower SEEN ({ from, pending }) had it: its own last setting
 * (PENDING) held, rested there; else REST(from) sets where it comes to rest, which counts once it holds (a pause in a
 * drag, the drag going on, never moves FROM). @param {any} seen @param {number | null} px @param {any} rest */
export function restAt(seen, px, rest) {
  if (px !== null && px === seen.pending) return void Object.assign(seen, { from: px, pending: null });
  const to = rest(seen.from);
  Object.assign(seen, to === px ? { from: px, pending: null } : { pending: to });
}

/** Where ROOT's left sidebar comes to rest once let go (restWidth: FROM px last, KEPT its open width, its rail MACOS's
 * but never under the layout's least): its width, whether open, the command putting it there; hidden, as it is.
 * @param {any} root @param {number | null} from @param {number | undefined} kept @param {boolean} macos */
export function sidebarRest(root, from, kept, macos) {
  const side = find(root, "sidebar"), px = sidebarPx(root), rail = Math.max(sidebarRail(macos), side?.min ?? 0);
  const to = side && !side.hidden ? restWidth(px, from, rail, kept ?? SIDEBAR_PX) : null, at = to ?? px;
  return { to: at, open: at !== null && at >= RAIL_BELOW,
    commands: /** @type {[string, any][]} */ (to === null ? [] : [["layout.resize", { id: "sidebar", px: to }]]) };
}

export const SIDE_FOOT = "sidebar-footer";         // the sidebar's footer under Spaces, while the sidebar is open

/** The commands that show layout ROOT's left side as its width says: open or a rail, never hidden (anything that hid
 * it, shown again at once: its toggle is in it), its footer while it is open. @param {any} root
 * @returns {[string, any][]} */
export function sidebarFollow(root) {
  const side = find(root, "sidebar"), foot = find(root, SIDE_FOOT);
  if (!side) return [];
  if (side.hidden) return [["layout.show", { id: "sidebar" }]];
  const open = !railed(root);
  return foot && Boolean(foot.hidden) === open ? [[open ? "layout.show" : "layout.hide", { id: SIDE_FOOT }]] : [];
}

/** The commands of the sidebar's toggle (in its head; Cmd+B) in layout ROOT: open, folded to its rail
 * (MACOS's); a rail, opened KEPT wide (else SIDEBAR_PX); hidden by the app's own key, shown open.
 * @param {any} root @param {boolean} macos @param {number | undefined} kept @returns {[string, any][]} */
export function sidebarToggle(root, macos, kept) {
  const side = find(root, "sidebar");
  if (!side) return [];
  const resize = (/** @type {number} */ px) => /** @type {[string, any]} */ (["layout.resize", { id: "sidebar", px }]);
  if (side.hidden) return [["layout.show", { id: "sidebar" }], ...(railed(root) ? [resize(kept ?? SIDEBAR_PX)] : [])];
  return [resize(foldedWidth(root, macos, kept))];
}

/** Whether a press AT ({ x, y }, the window's) outside a float of PANEL closes it, in layout ROOT a window WIDTH wide,
 * the tab bar's end END px from its edge: never while a menu or window of the mod is UP (a press there is the float's
 * own), nor on its side's own controls (its rail, the toggle over it; More, «), which open and close floats. */
export function pressCloses(panel, { x, y }, root, width, end, up) {
  const title = find(root, "title")?.size?.px ?? 0, bar = title + (find(root, "top")?.size?.px ?? 0);
  if (up) return false;
  if (y < title) return true;
  if (panel === "spaces") return x > (sidebarPx(root) ?? RAIL) + (find(root, "workspace")?.divider?.width ?? 0);
  if (y < bar) return x < width - end;
  return x < width - (find(root, "work-body")?.padding ?? 0) - (panelPx(root) ?? RAIL);
}

/** Whether a float of PANEL beside its rail has outlived it in layout ROOT: Spaces once the sidebar opens or hides, a
 * view once the dock does; its side shows it then. @param {string} panel @param {any} root */
export const floatStale = (panel, root) => (panel === "spaces" ? !railed(root) || Boolean(find(root, "sidebar")?.hidden)
  : !panelRailed(root) || !panelShown(root));

/** A side's float as its shared value KEPT names it ({ panel, overlay } while one shows), else null. @param {any} kept
 * @returns {{ panel: string, overlay: string } | null} */
export const floating = (kept) => (kept && typeof kept === "object" && typeof kept.panel === "string"
  && typeof kept.overlay === "string" ? { panel: kept.panel, overlay: kept.overlay } : null);

/** PROGRAM's picture, as every view draws an agent (agentMark, the tab bar): its own mark where the app's icon is a
 * stand-in (core's AGENT_BRANDS, a BRANDS key), else the app's own (knownAgents'); TINT a one-color one, in the text's
 * color; null while not known. @param {any} program @returns {{ path: string, tint: boolean } | null} */
export function agentPicture(program) {
  const key = /** @type {Record<string, string>} */ (AGENT_BRANDS)[program?.key ?? ""] ?? "";
  const brand = /** @type {Record<string, { logo: string | null, mono: boolean }>} */ (BRANDS)[key];
  const [path, tint] = brand?.logo ? [brand.logo, brand.mono] : [program?.icon, program?.tint];
  return path ? { path: String(path), tint: Boolean(tint) } : null;
}

/** SPACE's tabs as the tab bar draws them: one nobody named takes the space's name on the first, else its program's
 * (a chat tab's: CHATS), else Terminal; an agent's icon (TINT: the text's color), its state (a chat WAITING on you
 * blocked), zoomed marked Z, an editor's UNSAVED changes. @param {any} space @param {any[]} panes */
export function tabRows(space, panes, /** @type {Record<string, any>} */ chats = {},
  /** @type {Set<string>} */ waiting = new Set(), /** @type {Set<string>} */ unsaved = new Set()) {
  return (space?.tabs ?? []).map((/** @type {any} */ c, /** @type {number} */ i) => {
    const program = chats[c.id]?.program ?? panes.find((p) => p.tab === c.id && p.program?.agent)?.program
      ?? panes.find((p) => p.tab === c.id)?.program;
    const given = !c.named, first = i === 0 && space.name;
    const name = !given ? c.name : first ? space.name : program?.name ?? "Terminal";
    const picture = program?.agent ? agentPicture(program) : null;
    return { id: c.id, name: c.zoomed ? `${name} Z` : name, active: Boolean(c.active),
      status: waiting.has(c.id) ? "blocked" : c.status ?? chats[c.id]?.status ?? null,
      icon: picture?.path ?? null, tint: Boolean(picture?.tint), unsaved: unsaved.has(c.id) };
  });
}

/** Whether an SVG's or a page's code goes above its picture: as CHOSEN, else where the ROOM (logical px) is taller
 * than wide, as the TUI's. @param {boolean | null} chosen @param {{ width: number, height: number } | null} room */
export function stacks(chosen, room) {
  return chosen ?? Boolean(room && room.height > room.width);
}

const MENU_EDGE = 8, MENU_OFF = 4;       // px a menu keeps from the window's edges, and from its button

/** Where a menu HIGH and WIDE opens for BUTTON in a window ROOM: under it, right edges in line (LEFT: left edges),
 * where it fits; else above it; else as far in as the window lets it. @param {{ x: number, y: number, width: number,
 * height: number }} button @param {number} high @param {{ width: number, height: number }} room @param {number} wide */
export function menuPlace(button, high, room, wide, left = false) {
  const x = Math.max(MENU_EDGE, Math.min(left ? button.x : button.x + button.width - wide,
    room.width - MENU_EDGE - wide));
  const under = button.y + button.height + MENU_OFF, over = button.y - MENU_OFF - high;
  if (under + high <= room.height - MENU_EDGE) return { x, y: under };
  return { x, y: over >= MENU_EDGE ? over : Math.max(MENU_EDGE, room.height - MENU_EDGE - high) };
}

/** A list a key opens (Cmd+Shift+L's files, Cmd+K Cmd+T's themes), WIDE px: under a button ROOM's top centre, so
 * menuPlace sets it where the palette stands (palettePlace). @param {{ width: number }} room @param {number} wide */
export const keyMenuBounds = (room, wide) => ({ x: Math.round((room.width - wide) / 2), y: 0, width: wide,
  height: MENU_EDGE - MENU_OFF });

const MENU_ROW = 28, MENU_RULE = 9, MENU_GAP = 2, MENU_PAD = 4;      // px: a menu's row, its rule, between, round
const MENU_FIND = 32;              // px: a menu's filter on top, a field (parts.js's)
export const MENU_GROUP = 22;      // px: a group's name in a menu, 6 over its 14 px line and 2 under it

/** The height of a menu of ITEMS (null: a rule between its parts; GROUP: a group's name; HIDDEN: none until its filter
 * is typed in) under its HEAD, under a filter (FIND). @param {({ group?: boolean, hidden?: boolean } | null)[]} items
 * @param {object} [head] @param {boolean} [find] */
export const menuHeight = (items, head, find = false) => items.filter((item) => !item?.hidden).reduce((h, item) =>
  h + (item ? (item.group ? MENU_GROUP : MENU_ROW) : MENU_RULE) + MENU_GAP,
(head ? MENU_ROW + MENU_GAP : 0) + (find ? MENU_FIND + MENU_GAP : 0)) + 2 * MENU_PAD;

// the one Settings (settings.html): the sidebar's Settings and ⌘, open it, one window of one size, its sections at its
// left (a row ROW high), the Herdr app's under its title APART below them
export const SETTINGS = { wide: 600, high: 380, head: 44, side: 160, pad: 24, row: 28, apart: 10 };
/** Its sections in order, each [id, name]. @type {[string, string][]} */
export const SECTIONS = [["general", "General"], ["notifications", "Notifications"], ["about", "About"]];
/** The app's own sections under Application, each [id, name]: each opens the app's Settings there (app.settings); its
 * Alerts is Notifications' last row. @type {[string, string][]} */
export const APP_SECTIONS = [["look", "Look"], ["machines", "Machines"], ["updates", "Updates"],
  ["privacy", "Privacy"]];

/** The section shown for the one KEPT (the one last looked at; General at first). @param {unknown} kept */
export const settingsSection = (kept) => (SECTIONS.some(([id]) => id === kept) ? String(kept) : SECTIONS[0][0]);

/** The section STEP (↑ -1, ↓ 1) from SECTION, staying at the list's ends. @param {string} section
 * @param {number} step */
export function sectionStep(section, step) {
  const at = SECTIONS.findIndex(([id]) => id === section);
  return SECTIONS[Math.max(0, Math.min(SECTIONS.length - 1, at + step))][0];
}

/** Notifications' yes or no settings in their order, by Tab's id: each one's label, its note, where it is kept
 * (shared) and whether it is on until it is set. @type {Record<string, { label: string, note: string, key: string,
 * by: boolean }>} */
export const NOTE_SWITCHES = {
  notes: { label: "An agent waits on you", key: "herdr-fold.agent-notes", by: true,
    note: "A note at the window's corner when an agent in another tab asks or finishes. Errors always show." },
  sound: { label: "Sound", key: "herdr-fold.sound", by: false,
    note: "A sound with each note: the app's own and a chat's." } };

/** Whether switch ID (NOTE_SWITCHES') is on, KEPT as it was left (unset: its default).
 * @param {string} id @param {unknown} kept */
export const switchOn = (id, kept) => (typeof kept === "boolean" ? kept : NOTE_SWITCHES[id].by);

/** What Tab steps through in SECTION: General's one choice, Notifications' switches and its Herdr app alerts, About's
 * links and buttons (ABOUT: aboutState's). @param {string} section @param {ReturnType<typeof aboutState>} about */
export const settingsTargets = (section, about) => (section === "about" ? aboutTargets(about)
  : section === "notifications" ? [...Object.keys(NOTE_SWITCHES), "alerts"] : ["opens", "asks"]);

/** herdr-fold's layout file's TEXT with its root's toast as An agent waits on you (ON) says: off, MOD's (its part
 * closes each note at once); on, none (the app's own); null when so already, or another mod's.
 * @param {string} text @param {boolean} on @param {string} mod */
export function layoutToast(text, on, mod) {
  const root = JSON.parse(text);
  if (on ? root.toast !== mod : root.toast !== undefined) return null;
  if (on) delete root.toast;
  else root.toast = mod;
  return `${JSON.stringify(root, null, 2)}\n`;
}

/** Whether a note of LEVEL (notify()'s: info, success, warning, error) shows while An agent waits on you is off:
 * an error or a warning always does. @param {unknown} level */
export const noteShown = (level) => level === "error" || level === "warning";

/** The app's settings.json TEXT (null: none yet) with its sounds ON (Sound, and the note) or not, the person's own
 * value KEPT to give back: off, none, theirs kept; on, theirs again (none kept: on); null when so already (a change in
 * the app's own Alerts stays). @param {string | null} text @param {boolean} on @param {boolean | null} kept */
export function soundsFor(text, on, kept) {
  if (on === (kept === null)) return null;
  const settings = text ? JSON.parse(text) : {}, now = settings.sounds?.enabled !== false;
  const sounds = { ...(settings.sounds ?? {}), enabled: on ? kept !== false : false };
  return { text: `${JSON.stringify({ ...settings, sounds }, null, 2)}\n`, kept: on ? null : now };
}

// its About section, in the TUI's words

/** The license TEXT (the mod's own LICENSE) says: its kind (its first line), the year, the holder's name and page.
 * @param {string} text @returns {{ kind: string, year: string, name: string, url: string | null } | null} */
export function licenseOf(text) {
  const held = /^Copyright \(c\) (\d{4}) (.+?)(?: \((https?:\/\/[^)\s]+)\))?\s*$/m.exec(text);
  return held ? { kind: text.split("\n")[0].trim(), year: held[1], name: held[2], url: held[3] ?? null } : null;
}

/** When a look was (SECONDS, epoch), as About says it: at its time today (this Mac's form), else on its day (Nov 12).
 * @param {number} seconds @param {number} now ms */
const lookedWhen = (seconds, now) => {
  const when = new Date(seconds * 1000), today = new Date(now);
  return when.toDateString() === today.toDateString() ? `at ${timeIn(when, "time")}` : `on ${format(when, "MMM d")}`;
};

/** About's rows from FOUND (core/update.py's check; null before it answers), CHECKING, at NOW (ms), LICENSE: the
 * version line's groups (the holder's name a link), the state (a mark, words, when it looked, tone, a spinner), how
 * to update, its buttons (none without an install), the box (null: none). @param {any} found @param {any} [how] */
export function aboutState(found, { checking = false, now = Date.now(), license = null } = {}) {
  const version = found?.version ?? null, latest = found?.latest, checked = found?.checked ?? null;
  const state = (/** @type {string | null} */ mark, /** @type {string} */ title, note = "", tone = "foreground",
    spin = false) => ({ mark, title, note, tone, spin });
  const shown = checking || !found ? state(null, "Checking for updates…", "", "muted", true)
    : !version ? state(null, String(found.said ?? ""), "", "muted")              // core's words: no install here
      : found.error ? state(null, "Couldn't check", checked ? `Last checked ${lookedWhen(checked, now)}` : found.error,
        "ansi1")
        : found.newer ? state("up", `${latest} is out`, `Checked ${lookedWhen(checked ?? now / 1000, now)}`)
          : checked ? state("ok", "Up to date", `Checked ${lookedWhen(checked, now)}`)
            : state(null, "Checked by hand only", "", "muted");
  const newer = Boolean(found?.newer) && Boolean(version);
  const held = /** @type {{ kind: string, year: string, name: string, url: string | null } | null} */ (license);
  const credits = [...(version ? [[{ text: `Version ${version}` }]] : []), ...(held ? [[{ text: `© ${held.year}` },
    held.url ? { text: held.name, url: held.url } : { text: held.name }], [{ text: held.kind }]] : [])];
  return { credits, state: shown,
    how: !newer || checking ? null : found.error ? `${latest} is out: ${found.how}` : found.how,
    buttons: version ? [newer ? { id: "first", label: "Release notes ↗", url: found.releases }
      : { id: "first", label: "What's new" }, { id: "check", label: "Check now" }] : [],
    box: version ? found.on !== false : null };
}

/** What About's keys step through (Tab, Shift+Tab), in order: the author's link, its buttons, the box, the notices.
 * @param {ReturnType<typeof aboutState>} state */
export const aboutTargets = (state) => [...(state.credits.flat().some((part) => "url" in part) ? ["author"] : []),
  ...state.buttons.map((b) => b.id), ...(state.box === null ? [] : ["box"]), "notices"];

/** About's sizes, px: its head (the name and the version line), between its parts, the state's row, the how line and
 * its gap over it, the box's row, the notices' line. */
export const ABOUT = { head: 52, gap: 20, state: 36, howGap: 8, how: 32, box: 20, legal: 16 };

/** The height About's rows take for STATE (aboutState's): the window keeps its one size, so its tallest (a newer one's
 * how line) fills the section's room and no other moves. @param {ReturnType<typeof aboutState>} state */
export const aboutHeight = (state) => ABOUT.head + ABOUT.gap + ABOUT.state
  + (state.how ? ABOUT.howGap + ABOUT.how : 0) + (state.box === null ? 0 : ABOUT.gap + ABOUT.box) + ABOUT.gap
  + ABOUT.legal;

/** The status bar's agents (AGENTS' statuses) in words, as the mockups' bar says them, and their dot's role: those
 * WAITING on you first (Waiting for you's rows), else those working, else how many.
 * @param {(string | null)[]} statuses @param {number} [waiting] */
export function agentsSaid(statuses, waiting = 0) {
  const all = Math.max(statuses.length, waiting);
  const count = (/** @type {number} */ n) => `${n} agent${n === 1 ? "" : "s"}`;
  const some = (/** @type {number} */ n, /** @type {string} */ doing) => n === all ? `${count(n)} ${doing}`
    : `${n} of ${count(all)} ${doing}`;
  const working = statuses.filter((s) => s === "working").length;
  if (waiting) return { words: some(waiting, "waiting for you"), role: "waiting" };
  if (working) return { words: some(working, "working"), role: "working" };
  return { words: all ? count(all) : "No agents", role: null };
}

/** @typedef {{ words: string, tip: string, busy: boolean, command?: string, opens?: string }} Update the status
 * bar's item: a press runs COMMAND, or OPENS Settings at that section */
/** The status bar's one update item from U (updates()) and FOUND (core/update.py's check): Herdr's own ready first
 * (herdr-core with it), else herdr-core's unless a package manager owns it, else a newer herdr-fold, which a press
 * only shows how to get; null with none. @param {any} u @param {any} [found] @returns {Update | null} */
export function updateReady(u, found = null) {
  const core = u?.core?.ready && !u.core.managed ? u.core : null, also = core ? ` and herdr-core ${core.ready}` : "";
  if (u?.app?.ready) return { words: `Update ready: Herdr ${u.app.ready}`, command: "app.update", busy: false,
    tip: `Restart into Herdr ${u.app.ready}${also}; your terminals keep running` };
  if (!core) {
    return found?.version && found.newer ? { words: `herdr-fold ${found.latest} is out`, opens: "about", busy: false,
      tip: "Open herdr-fold's Settings at About" } : null;
  }
  return { words: core.updating ? `Updating herdr-core to ${core.ready}…` : `Update ready: herdr-core ${core.ready}`,
    command: "app.update_core", busy: Boolean(core.updating),
    tip: `Update herdr-core to ${core.ready} now; your terminals keep running` };
}

/** The toast after an update, said by the one copy that marked FOUND's update seen (SAID, core/update.py's seen), its
 * What's new opening this version's CHANGELOG section. @param {any} found @param {boolean} said */
export const updateNotice = (found, said) => (found?.updated && said
  ? { title: `Updated to herdr-fold ${found.updated}`, body: "What's new", level: "success",
    action: { name: "herdr-fold.whats-new" } }
  : null);

// the title row's command field as commands.html's B draws it, on the window's centre (where the app opens its
// palette); narrower than its mark, a name and its key need, its mark alone
export const FIELD = 300, FIELD_LEAST = 160;

/** The room the title row keeps at each end: BUTTONS where window W has no system buttons, else on macOS (no title
 * bar, not full screen) as far as ROOT's traffic lights reach at ZOOM (the lights do not zoom), else PAD.
 * @param {any} root @param {any} w @param {number} zoom @param {number} buttons */
export function titleSide(root, w, zoom, buttons) {
  if (w?.buttons) return buttons;
  if (w?.platform !== "macos" || w.titlebar !== "none" || w.fullscreen || !root?.traffic_lights) return PAD;
  return (root.traffic_lights[0] + 64) / zoom;
}

/** The command field's width in a title row WIDE px (null: not measured yet) that keeps SIDE clear at each end: as
 * drawn, else the room between them, else 0 (its mark alone). @param {number | null} wide @param {number} side */
export function fieldWidth(wide, side) {
  const room = wide === null ? FIELD : Math.min(FIELD, wide - 2 * side);
  return room < FIELD_LEAST ? 0 : room;
}

// a key's parts as the platform names them: macOS's signs, elsewhere words (joined by +); the rest as its key cap reads
const KEY_NAMES = { mac: { cmd: "⌘", ctrl: "⌃", shift: "⇧", alt: "⌥", option: "⌥", enter: "↩", backspace: "⌫",
  tab: "⇥", escape: "Esc", left: "←", right: "→", up: "↑", down: "↓", space: "Space", pageup: "PgUp",
  pagedown: "PgDn" },
other: { cmd: "Ctrl", ctrl: "Ctrl", shift: "Shift", alt: "Alt", option: "Alt", enter: "Enter",
  backspace: "Backspace", tab: "Tab", escape: "Esc", left: "←", right: "→", up: "↑", down: "↓", space: "Space",
  pageup: "PgUp", pagedown: "PgDn" } };

/** KEYS as keys.json writes them ("cmd-shift-p", "cmd--", "cmd-k cmd-p"), each chord's parts in the platform's
 * names (MAC: ⌘ ⇧ P; else Ctrl Shift P), as their key caps read. @param {string} keys @param {boolean} mac */
export const keyNames = (keys, mac) => keys.split(" ").map((chord) => (chord.endsWith("--")
  ? [...chord.slice(0, -2).split("-"), "-"] : chord.split("-")).map((part) => /** @type {Record<string, string>} */
  (mac ? KEY_NAMES.mac : KEY_NAMES.other)[part.toLowerCase()] ?? part.toUpperCase()));

/** KEYS as one word, as a field's or a tip's end says it: ⌘⇧P on macOS (MAC), Ctrl+Shift+P elsewhere.
 * @param {string} keys @param {boolean} mac */
export const keyWord = (keys, mac) => keyNames(keys, mac).map((chord) => chord.join(mac ? "" : "+")).join(" ");

/** The palette's key, herdr-fold's own (`herdr-fold.palette`), as LIST (keys()'s) binds it where layout NAME shows
 * (its own section over global), in the platform's words (MAC); unbound, null.
 * @param {{ section: string, keys: string, action: string }[]} list @param {boolean} mac @param {unknown} name */
export function paletteKey(list, mac, name) {
  const bound = (/** @type {string} */ section) => list.find((k) => k.section === section
    && k.action === PALETTE_COMMAND);
  const key = (bound(`layout:${name}`) ?? bound("global"))?.keys;
  return key ? keyWord(key, mac) : null;
}

// the command palette, herdr-fold's own in place of the app's (commands.html's Nyitva): the app's commands named as
// the app's palette names them (its frame's NAMED, the words a search finds besides), in its groups, and a few it only
// titles from their name named here; a key's binding its action. After them herdr-fold's own, in a group of its name
export const PALETTE_COMMAND = "herdr-fold.palette";
export const PALETTE_OWN = "herdr-fold";
const CLOSE_TAB = "herdr-fold.close-tab";          // in tab.close's place, which ends a space with its last tab
export const PALETTE_GROUPS = ["Tab", "Pane", "Space", "Layout", "Terminal", "Agent", "Window", "App", PALETTE_OWN];
const WAYS = ["left", "right", "up", "down"];
/** @typedef {[string, Record<string, unknown>, string, string, string]} Named [command, args, group, title, words] */
/** @param {string} command @param {Record<string, unknown>} args @param {string} group @param {string} title
 * @param {string} words @returns {Named} */
const named = (command, args, group, title, words) => [command, args, group, title, words];
/** @type {Named[]} */
export const PALETTE_NAMED = [
  ["tab.new", {}, "Tab", "New tab", "tab agent new task"],
  ["mod.open", { name: "picker" }, "Tab", "Go to space or tab…", "switch jump find"],
  ["tab.rename", {}, "Tab", "Rename tab", "tab"],
  [CLOSE_TAB, {}, "Tab", "Close tab", "tab kill"],
  ["tab.next", {}, "Tab", "Next tab", "tab"],
  ["tab.prev", {}, "Tab", "Previous tab", "tab"],
  ["pane.split", { direction: "right" }, "Pane", "Split right", "vertical"],
  ["pane.split", { direction: "down" }, "Pane", "Split down", "horizontal"],
  ["pane.close", {}, "Pane", "Close pane", "kill"],
  ["pane.zoom", {}, "Pane", "Zoom pane", "maximize fullscreen"],
  ...WAYS.map((way) => named("pane.go", { direction: way }, "Pane", `Focus pane ${way}`, "move go")),
  ...WAYS.map((way) => named("pane.swap", { direction: way }, "Pane", `Swap pane ${way}`, "move")),
  ["space.new", {}, "Space", "New space", "workspace"],
  ["space.rename", {}, "Space", "Rename space", "workspace"],
  ["space.close", {}, "Space", "Close space", "workspace kill"],
  ["space.next", {}, "Space", "Next space", "workspace"],
  ["space.prev", {}, "Space", "Previous space", "workspace"],
  ["layout.switch", {}, "Layout", "Next layout", "look switch"],
  ["layout.reset", {}, "Layout", "Reset layout", "new version default restore herdr's"],
  ["layout.clone", {}, "Layout", "Duplicate layout", "clone copy customize"],
  ["mod.clone", {}, "Layout", "Duplicate mod", "clone copy customize"],
  ["terminal.open", {}, "Terminal", "New terminal", "shell"],
  ["terminal.copy", {}, "Terminal", "Copy", "clipboard"],
  ["terminal.paste", {}, "Terminal", "Paste", "clipboard"],
  ["terminal.paste_image", {}, "Terminal", "Paste image", "clipboard picture screenshot"],
  ["terminal.search", {}, "Terminal", "Find in terminal", "search scrollback"],
  ["terminal.scroll", { to: "top" }, "Terminal", "Scroll to top", "history start"],
  ["terminal.scroll", { to: "bottom" }, "Terminal", "Scroll to bottom", "history end latest"],
  ["agent.next", {}, "Agent", "Next agent", ""],
  ["agent.prev", {}, "Agent", "Previous agent", ""],
  ["window.minimize", {}, "Window", "Minimize window", ""],
  ["window.maximize", {}, "Window", "Maximize window", "restore"],
  ["window.close", {}, "Window", "Close window", "quit"],
  ["app.help", {}, "App", "Keys", "keybindings shortcuts help"],
  ["app.welcome", {}, "App", "Welcome", "intro start onboarding"],
  ["app.whats_new", {}, "App", "What's new", "release changes news update"],
  ["app.check_updates", {}, "App", "Check for updates", "update version"],
  ["app.update_core", {}, "App", "Update herdr-core", "core version"],
  ["app.update", {}, "App", "Restart to update", "update version"],
  ["app.feedback", {}, "App", "Send feedback…", "bug report idea"],
  ["app.reset", {}, "App", "Reset to the default screen", "escape hatch broken restore"],
  ["app.zoom_in", {}, "App", "Zoom in", "bigger font size"],
  ["app.zoom_out", {}, "App", "Zoom out", "smaller font size"],
  ["app.zoom_reset", {}, "App", "Reset zoom", "font size"],
  ["app.quit", {}, "App", "Quit Herdr", "exit"],
  ...["graphite", "ink", "moss", "atom-one-dark"].map((name) => named("app.theme", { name }, "App",
    `Theme: ${name.replace(/-/g, " ")}`, "colors look"))];
// herdr-fold's own commands (main.js's route and dispatch), those that work wherever the keys are: [command, title,
// words]. Not the palette itself, Commit (it needs the message typed in Changes) or a toast's press (What's new, a
// machine's notice)
/** @type {[string, string, string][]} */
export const PALETTE_OWNED = [
  ["herdr-fold.settings", "Settings…", "herdr-fold preferences options config agents about update look font theme "
    + "sound machines alerts privacy"],
  ["herdr-fold.files", "Files", "view dock panel explorer tree folder show"],
  ["herdr-fold.search", "Search", "view dock panel find grep show"],
  ["herdr-fold.changes", "Changes", "view dock panel git diff show"],
  ["herdr-fold.issues", "Issues", "view dock panel github pull requests show"],
  ["herdr-fold.agent", "Agent", "view dock panel setup rules permissions skills connectors mcp show"],
  ["herdr-fold.agents", "Agents", "tab graph wiring rules skills subagents tools connectors gates show"],
  ["herdr-fold.usage", "Usage", "tab agents cost tokens spent value budget models conversations report show"],
  ["herdr-fold.runs", "Runs", "tab agents background headless cloud exec runs tasks schedule new run show"],
  ["herdr-fold.chats", "Chats", "view dock panel conversations sessions history show"],
  ["herdr-fold.sidebar", "Collapse or expand sidebar", "left dock rail icons spaces toggle fold show hide"],
  ["herdr-fold.panels", "Collapse or expand panels", "right dock rail icons views toggle fold show hide"],
  ["herdr-fold.column", "Show or hide the dock", "right column panel views terminal toggle"],
  ["herdr-fold.restore", "Restore panels", "views dock terminal hidden back show"],
  ["herdr-fold.new-agent", "New chat", "agent start"],
  ["herdr-fold.new-space", "New space in a folder…", "workspace folder picker open"],
  ["herdr-fold.add-machine", "Add machine…", "remote ssh server"],
  ["herdr-fold.open-file", "Open file from output…", "path line traceback terminal preview"],
  ["herdr-fold.theme", "Color theme…", "colors look picker"],
  ["herdr-fold.styleguide", "Styleguide", "parts components design"],
  ["herdr-fold.waiting", "Waiting for you…", "agents blocked done unread needs attention list machines"],
  ["herdr-fold.unread", "Mark agent unread", "waiting"],
  ["herdr-fold.commit-push", "Commit and push", "git changes"],
  ["herdr-fold.write", "Write commit message", "git changes"]];
/** Cmd+K Cmd+T's list: herdr-fold's THEMES (themes()') by the TUI's NAMES (THEME_NAMES) in its order, the one in use
 * (CURRENT; the layout's own herdr-fold too) checked by its colors. @param {{ name: string, colors: Record<string,
 * string> }[]} themes @param {Record<string, string>} names @param {string} current */
export function themeChoices(themes, names, current) {
  const colors = JSON.stringify(themes.find((theme) => theme.name === current)?.colors ?? null);
  const known = new Map(themes.map((theme) => [theme.name, JSON.stringify(theme.colors)]));
  return Object.entries(names).filter(([name]) => known.has(name))
    .map(([name, label]) => ({ name, label, on: known.get(name) === colors }));
}
// what acts on something pointed at (an id, a terminal), or is the palette itself: not for a list
const PALETTE_HIDDEN = new Set(["space.move", "tab.move", "tab.close", "space.select", "tab.select", "pane.focus",
  "terminal.keep", "terminal.park", "terminal.kill", "terminal.show", "agent.focus", "layout.set", "layout.toggle",
  "layout.show", "layout.hide", "layout.resize", "layout.select", "mod.open", "overlay.close", "tab.settle",
  "tab.unsettle", "app.palette", "app.hide", "app.hide_others", "app.show_all", "app.theme", "app.settings"]);
const LAYOUT_TITLES = /** @type {Record<string, string>} */ ({ main: "Herdr", terminals: "Terminals",
  win98: "Herdr 98", "herdr-fold": "herdr-fold" });

/** A palette's entry: the COMMAND it runs with its ARGS, its GROUP, its TITLE, the WORDS a search finds it by besides,
 * its ID. @typedef {{ name: string, args: Record<string, unknown>, group: string, title: string, words: string,
 * id: string }} PaletteEntry */

/** An app's command, as commands() lists it. @typedef {{ name: string, args: { name: string, required: boolean }[],
 * about: string }} AppCommand */
/** A key bound, as keys() lists it. @typedef {{ section: string, keys: string, action: string }} Binding */

/** How herdr-fold's own commands list: Issues on GITHUB only, the new agent named as + names it (PLUS).
 * @typedef {{ github: boolean, plus: string }} Own */

/** The palette's entries for the app's COMMANDS and LAYOUTS in the groups' order: those named (the window's off macOS,
 * MAC), a layout each, any other needing no argument but a name, titled from it; with OWN, herdr-fold's own after the
 * app's. @param {AppCommand[]} commands @param {string[]} layouts @param {boolean} mac @param {Own | null} [own] */
export function paletteEntries(commands, layouts, mac, own = null) {
  const known = new Set(commands.map((c) => c.name)), titled = new Set(PALETTE_NAMED.map(([name]) => name));
  const list = PALETTE_NAMED.filter(([name]) => known.has(name === CLOSE_TAB ? "tab.close" : name)
    && !(mac && name.startsWith("window.")))
    .map(([name, args, group, title, words]) => ({ name, args, group, title, words }));
  if (known.has("layout.switch")) {
    for (const name of layouts) {
      list.push({ name: "layout.switch", args: { name }, group: "Layout", words: `look ${name}`,
        title: `Layout: ${LAYOUT_TITLES[name] ?? name.charAt(0).toUpperCase() + name.slice(1)}` });
    }
  }
  for (const c of commands) {
    if (titled.has(c.name) || PALETTE_HIDDEN.has(c.name) || c.args.some((a) => a.required && a.name !== "name")) {
      continue;
    }
    const [noun, verb = ""] = c.name.split(".");
    list.push({ name: c.name, args: {}, group: noun.charAt(0).toUpperCase() + noun.slice(1), words: c.about,
      title: `${verb.replace(/_/g, " ")} ${noun}`.replace(/^./, (first) => first.toUpperCase()) });
  }
  for (const [name, title, words] of own ? PALETTE_OWNED : []) {
    if (name === "herdr-fold.issues" && !own?.github) continue;
    list.push({ name, args: {}, group: PALETTE_OWN, words,
      title: name === "herdr-fold.new-agent" ? own?.plus ?? title : title });
  }
  const order = (/** @type {string} */ group) => (PALETTE_GROUPS.includes(group) ? PALETTE_GROUPS.indexOf(group)
    : PALETTE_GROUPS.length);
  return list.map((entry, n) => ({ entry, n })).sort((a, b) => order(a.entry.group) - order(b.entry.group) || a.n - b.n)
    .map(({ entry }) => ({ ...entry, id: `${entry.name}:${JSON.stringify(entry.args)}` }));
}

/** ENTRY's key where layout NAME shows, as LIST binds its action (`name`, `name:value` its first argument's): its own,
 * else a global one it leaves (Cmd first: the TUI's Cmd + Shift + ], not Ctrl + Tab), else a terminal's; null.
 * @param {Binding[]} list @param {{ name: string, args: Record<string, unknown> }} entry @param {unknown} name */
export function entryKey(entry, list, name) {
  const value = Object.values(entry.args)[0];
  const action = value === undefined ? entry.name : `${entry.name}:${value}`;
  const own = list.filter((k) => k.section === `layout:${name}`);
  const globals = list.filter((k) => k.section === "global" && k.action === action
    && !own.some((o) => o.keys === k.keys));
  const global = globals.find((k) => k.keys.startsWith("cmd-")) ?? globals[0];
  return (own.find((k) => k.action === action) ?? global
    ?? list.find((k) => k.section === "terminal" && k.action === action))?.keys ?? null;
}

/** Where the palette opens in a window ROOM: WIDE (or the window less 8 at each side) on its centre, 8 under its top
 * (the nearest the app lets a popup come: measured), its field over the title row's; HIGH, or as the window leaves.
 * @param {{ width: number, height: number }} room @param {number} wide @param {number} high */
export function palettePlace(room, wide, high) {
  const width = Math.min(wide, room.width - 2 * MENU_EDGE);
  return { x: Math.round((room.width - width) / 2), y: MENU_EDGE, width,
    height: Math.min(high, room.height - 2 * MENU_EDGE) };
}

/** The room the tab bar leaves at its end so its panel toggle, BUTTON px wide, sits over the middle of the rail,
 * inside the work body's padding (layout ROOT's). @param {any} root @param {number} button */
export const toggleRoom = (root, button) => (find(root, "work-body")?.padding ?? 0) + (RAIL - button) / 2;

// the layout's right panel and its card, the stack of the views under the row (the stack's header): herdr-fold's own
// ids, so the app's Settings, which shows and hides a panel under the app's ids, leaves them alone
export const PANEL = "fold-panel", DOCK = "fold-views";
export const RAIL_BLOCK = "panel-rail";      // the right panel's block while it is folded to its rail
export const RAIL = 76;                      // px: the right panel folded to its rail, as the left sidebar folds
export const PANEL_PX = 368;                 // px: the right panel open, unless it kept another width

export const TALL = 440;          // Spaces floating beside the folded sidebar, at most

/** Spaces floating beside the folded sidebar, as tall as its head and its list (LIST px, the open list's: floatFit),
 * up to TALL and the ROOM the window has under its top, a row at least (it scrolls then).
 * @param {number} list @param {number} [room] */
export const floatHeight = (list, room = Infinity) => Math.min(TALL, FLOAT_HEAD + list,
  Math.max(FLOAT_HEAD + LIST.row + LIST.foot, room));

/** The ✦'s count, as the TUI's: the chats waiting on you, this computer's (LOCAL spaces') agents whose chats core lists
 * blocked and the chat tabs waiting (CHATS: their agents), each agent once (a chat's terminal in a pane is in AGENTS).
 * @param {any[]} agents @param {Set<string>} local @param {Set<string>} [chats] */
export const waitingChats = (agents, local, chats = new Set()) => new Set([...coreAgents(agents, [], local)
  .filter((a) => a.agent_status === "blocked").map((a) => a.pane_id), ...chats]).size;

const UNITS = /** @type {[number, string][]} */ ([[1e6, "m"], [1e3, "k"]]);     // the largest first, as the TUI's

// The filters of Issues and its pull requests, core/github.py's: each group's values a list (Assigned to me, Created by
// me: [true] while on), any of a group's values (OR), every group (AND); counted on the latest LIMIT
export const LEVELS = ["Urgent", "High", "Medium", "Low"];
export const TYPES = GITHUB_FILTERS.types;                 // GitHub's own issue types, each with its icon (TYPE_ICON)
export const TYPE_ICON = /** @type {const} */ ({ Bug: "bug", Feature: "lightbulb", Task: "clipboard-list" });
const TYPE_LABELS = /** @type {Record<string, string>} */ (GITHUB_FILTERS.type_labels);
export const ME = ["assigned", "authored"];
export const ISSUE_GROUPS = [...ME, "level", "type", "label"];
export const PULL_GROUPS = [...ME, "review", "checks", "label"];
export const ORDERS = { review: GITHUB_FILTERS.reviews, checks: GITHUB_FILTERS.checks };     // core's
export const TOP_LABELS = GITHUB_FILTERS.top_labels;     // core's: the labels a menu shows at first, the rest "N more"
// px: the parts centred in what holds them, each [the room, the part], differing by an even number: the room over a
// part is the room under it to the pixel (the filters' field 30, a menu's row 28, the title's line 18, a chip 22, the
// checks' column 14; a Spaces head's 28, LIST.machine: its mark, chevron, corner, dot, +; the status bar's 28)
export const CENTRED = { funnel: [30, 24], funnelIcon: [24, 14], chip: [22, 16], chipX: [16, 12], chipMark: [22, 14],
  menuMark: [28, 14], typeIcon: [18, 16], checksMark: [14, 12], checksDot: [14, 6], headMark: [28, 14],
  headChevron: [28, 12], headCorner: [28, 12], headDot: [28, 6], headAdd: [28, 18], headAddIcon: [18, 12],
  barMark: [28, 14] };

/** @typedef {Record<string, any[]>} Chosen each group's values on */

/** An issue's type and the label it was read from (core/github.py's kind): GitHub's issue type, else its first of
 * the bug, enhancement and feature labels. @param {string} type @param {string[]} labels */
export function issueKind(type, labels) {
  if (type) return { type, by: null };
  const by = labels.find((label) => Object.hasOwn(TYPE_LABELS, label.toLowerCase()));
  const named = /** @type {keyof typeof TYPE_LABELS} */ (by?.toLowerCase());
  return by ? { type: TYPE_LABELS[named], by } : { type: "", by: null };
}

/** ISSUE (core/github.py's listed) with its priority (the Priority field's option PRIORITY) or its type (TYPE) set,
 * as the row shows it at once: its rank, type and the labels its row lists read again. @param {any} issue
 * @param {{ priority?: string, issue_type?: string }} set */
export function issueSet(issue, set) {
  const next = { ...issue, ...set };
  if ("priority" in set) {
    const field = LEVELS.findIndex((name) => name.toLowerCase() === String(set.priority).toLowerCase());
    if (field >= 0) Object.assign(next, { level: field, ranked_by: set.priority });
    else if (issue.ranked_by === issue.priority) Object.assign(next, { level: null, ranked_by: null });
  }
  const { type, by } = issueKind(next.issue_type, next.labels);
  const shown = next.labels.filter((/** @type {string} */ label) => label !== next.ranked_by && label !== by);
  return { ...next, type, typed_by: by, shown };
}

/** An issue's values in each group (core/github.py's issue_facets): whether it is ME's, its priority, its type, its
 * row's labels. @param {any} issue @param {string} me @returns {Chosen} */
export const issueFacets = (issue, me) => ({ assigned: me && issue.assignees.includes(me) ? [true] : [],
  authored: me && issue.author === me ? [true] : [], level: issue.level === null ? [] : [issue.level],
  type: issue.type ? [issue.type] : [], label: issue.shown ?? [] });

/** A pull request's (core/github.py's pull_facets): whether it is ME's (core's pull_listed names your own "you"),
 * every review state it is in, its checks, its labels. @param {any} pull @param {string} me @returns {Chosen} */
export const pullFacets = (pull, me) => ({ assigned: me && (pull.assignees ?? []).includes(me) ? [true] : [],
  authored: pull.author === "you" ? [true] : [],
  review: (pull.reviews ?? []).filter((/** @type {string} */ state) => ORDERS.review.includes(state)),
  checks: pull.mark ? [pull.mark] : [], label: pull.labels ?? [] });

/** Whether an item of FACETS stays with CHOSEN on: one of each group's values (but SKIP's). @param {Chosen} facets
 * @param {Chosen} chosen @param {string | null} [skip] */
export const passes = (facets, chosen, skip = null) => Object.entries(chosen).every(([group, values]) =>
  group === skip || !values.length || (facets[group] ?? []).some((value) => values.includes(value)));

/** GROUP's VALUES in its order (core/github.py's ordered): priority by rank, review and checks as their groups list
 * them, types as TYPES (an organization's own after them, by name), labels by name. @param {string} group
 * @param {any[]} values */
export function ordered(group, values) {
  const name = (/** @type {any} */ a, /** @type {any} */ b) => String(a).toLowerCase()
    .localeCompare(String(b).toLowerCase());
  if (group === "level") return [...values].sort((a, b) => a - b);
  if (group in ORDERS) return ORDERS[/** @type {keyof typeof ORDERS} */ (group)].filter((v) => values.includes(v));
  if (group === "type") {
    const at = (/** @type {string} */ v) => (TYPES.includes(v) ? TYPES.indexOf(v) : TYPES.length);
    return [...values].sort((a, b) => at(a) - at(b) || name(a, b));
  }
  return [...values].sort(name);
}

/** GROUP's values a menu offers for ITEMS (their facets), core's offered: held or CHOSEN, each with how many would stay
 * with it on (the other groups' filters counted, not its own) and how many hold it; labels by use, then name.
 * @param {Chosen[]} items @param {Chosen} chosen @param {string} group @returns {any[]} */
export function offered(items, chosen, group) {
  const uses = new Map(), counts = new Map();
  for (const facets of items) {
    const held = new Set(facets[group] ?? []), stays = passes(facets, chosen, group);
    for (const value of held) {
      uses.set(value, (uses.get(value) ?? 0) + 1);
      if (stays) counts.set(value, (counts.get(value) ?? 0) + 1);
    }
  }
  const values = [...new Set([...uses.keys(), ...(chosen[group] ?? [])])];
  const order = group === "label" ? values.sort((a, b) => (uses.get(b) ?? 0) - (uses.get(a) ?? 0)
    || String(a).toLowerCase().localeCompare(String(b).toLowerCase())) : ordered(group, values);
  return order.map((value) => ({ value, count: counts.get(value) ?? 0, uses: uses.get(value) ?? 0 }));
}

/** The groups a filter menu shows for ITEMS, CHOSEN on: each one's values (count, on), labels past TOP_LABELS HIDDEN
 * unless MORE or on; the two of yours first (MINE), no count; FIND where the labels are many.
 * @param {Chosen[]} items @param {Chosen} chosen @param {string[]} groups @param {boolean} [more] */
export function filterGroups(items, chosen, groups, more = false) {
  const mine = ME.filter((group) => groups.includes(group))
    .map((group) => ({ group, on: Boolean(chosen[group]?.length) }));
  const many = offered(items, {}, "label").length > TOP_LABELS;
  const shown = groups.filter((group) => !ME.includes(group)).map((group) => {
    const values = offered(items, chosen, group).map(({ value, count }, n) => ({ value, count,
      on: (chosen[group] ?? []).includes(value), hidden: false, n }));
    if (group === "label" && many && !more) {
      for (const one of values) one.hidden = one.n >= TOP_LABELS && !one.on;
    }
    return { group, values, hidden: values.filter((one) => one.hidden).length };
  }).filter(({ values }) => values.length);
  return { mine, groups: shown, find: many };
}

/** What is on, a chip a group (core/github.py's order): [{ group, values }]. @param {Chosen} chosen
 * @param {string[]} groups */
export const chipGroups = (chosen, groups) => groups.filter((group) => chosen[group]?.length)
  .map((group) => ({ group, values: ME.includes(group) ? [true] : ordered(group, chosen[group]) }));

/** VALUES as GitHub's search names them, in quotes; null when one holds a quote. @param {any[]} values */
const quoted = (values) => (values.some((v) => String(v).includes('"')) ? null : values.map((v) => `"${v}"`));

/** GitHub's search for CHOSEN's filters (core/github.py's issue_search), wider than they are; asked once the list
 * fills LIMIT, the list narrowed by them exactly. @param {Chosen} chosen */
export function issueSearch(chosen) {
  const parts = searchedMe(chosen), types = quoted(chosen.type ?? []), labels = quoted(chosen.label ?? []);
  if (types?.length) {
    const named = Object.entries(TYPE_LABELS).filter(([, type]) => chosen.type.includes(type))
      .map(([label]) => `label:"${label}"`);
    parts.push(`(${[...types.map((type) => `type:${type}`), ...named].join(" OR ")})`);
  }
  if (labels?.length) parts.push(`label:${labels.join(",")}`);
  return parts.join(" ");
}

/** The pull requests' (core/github.py's pull_search): each review state by its qualifier, the labels; the checks are
 * the loaded list's. @param {Chosen} chosen */
export function pullSearch(chosen) {
  const qualifier = /** @type {Record<string, string>} */ (GITHUB_FILTERS.search_review);
  const parts = searchedMe(chosen), labels = quoted(chosen.label ?? []);
  const reviews = ORDERS.review.filter((state) => (chosen.review ?? []).includes(state))
    .map((state) => qualifier[state]);
  if (reviews.length) parts.push(`(${reviews.join(" OR ")})`);
  if (labels?.length) parts.push(`label:${labels.join(",")}`);
  return parts.join(" ");
}

/** @param {Chosen} chosen */
const searchedMe = (chosen) => Object.entries(GITHUB_FILTERS.search_me).filter(([group]) => chosen[group]?.length)
  .map(([, term]) => term);

/** CHOSEN with GROUP's VALUE turned on, or off when on. @param {Chosen} chosen @param {string} group @param {any} value
 * @returns {Chosen} */
export const toggled = (chosen, group, value) => ({ ...chosen, [group]: (chosen[group] ?? []).includes(value)
  ? chosen[group].filter((v) => v !== value) : [...(chosen[group] ?? []), value] });

/** Open and Closed as the switch of Issues and Pull requests shows them, each with the repository's count from TOTALS
 * (Open 2; core/github.py's totals, not narrowed by the filters), the word alone while it is not known, never a 0
 * that is no count. @param {any} totals @returns {[string, string][]} */
export const counted = (totals) => [["open", "Open"], ["closed", "Closed"]].map(([state, label]) => [state,
  Number.isInteger(totals?.[state]) ? `${label} ${totals[state]}` : label]);

/** Whether a list answered AT (ms; null: never) is asked again NOW: its answer older than STALE seconds (core's, the
 * TUI's rule too), none on its way (ASKED). @param {number | null} at @param {number} now @param {boolean} asked
 * @param {number} stale */
export const listStale = (at, now, asked, stale) => !asked && at !== null && now - at >= stale * 1000;

/** Whether TOTALS, a list's open and closed issues, are not those TOLD since (one made, closed, reopened): it is asked
 * again at once, as the TUI's; not where either is unknown. @typedef {{ open: number, closed: number }} Totals
 * @param {Totals | null | undefined} totals @param {Totals | null | undefined} told */
export const listOther = (totals, told) => Boolean(totals && told)
  && (totals?.open !== told?.open || totals?.closed !== told?.closed);

/** @typedef {Record<string, { totals: { open: number, closed: number }, at: number }> | null | undefined} Counts each
 * repository's issues as GitHub last told their number, AT ms: only one whose issues were shown is in it */

/** REPO's open issues in COUNTS, the number by Issues' icon; 0 where they were never shown.
 * @param {Counts} counts @param {string | null} repo */
export const openIssues = (counts, repo) => (repo && counts?.[repo]?.totals.open) || 0;

/** Whether REPO's number is asked of GitHub again at NOW, COUNTED seconds after the last; never for one whose issues
 * were never shown, a stranger's clone (SECURITY.md).
 * @param {Counts} counts @param {string} repo @param {number} now @param {number} counted */
export const countDue = (counts, repo, now, counted) => listStale(counts?.[repo]?.at ?? null, now, false, counted);

/** Where a menu HIGH and WIDE opens, its corner at POINT (a right click's, window px; a chained one's, the first's):
 * there where it fits, else above, kept inside ROOM. @param {{ x: number, y: number }} point @param {number} high
 * @param {{ width: number, height: number }} room @param {number} wide */
export function menuAt(point, high, room, wide) {
  const x = Math.max(MENU_EDGE, Math.min(point.x, room.width - MENU_EDGE - wide));
  const y = point.y + high <= room.height - MENU_EDGE ? point.y : point.y - high;
  return { x, y: Math.max(MENU_EDGE, Math.min(y, room.height - MENU_EDGE - high)) };
}

/** Issues (NOUN's: pull requests too) loading, moving nothing: in the list's first row's place the first load, a
 * failure or none found (faint as the TUI's), else rows; the head's refresh a spinner while a list is ASKED again.
 * @param {any} s @returns {{ refresh: string, say: [string, string] | null }} */
export function issuesParts({ asked, listing, shown, filtered, state, noun = "issues" }) {
  const say = !listing ? (asked ? [`Loading ${noun}…`, "dim"] : null) : listing.error ? [listing.error, "ansi1"]
    : shown ? null : [filtered ? `No ${noun} match` : `No ${state} ${noun}`, "dim"];
  return { refresh: asked && listing ? "spinner" : "button", say: /** @type {[string, string] | null} */ (say) };
}

// a view floating beside the folded rail (a window as tall as its content): as tall as dragged by the grip at its
// foot, its head and 3 rows at least (each view's head and rows below), the rail's height at most; FLOAT_GAP from it
export const FLOAT_GRIP = 12, FLOAT_HEAD = 36, FLOAT_FALLBACK = 560, FLOAT_GAP = 8;
const FLOAT_PARTS = {           // px: each view's own head, then 3 of its rows
  files: [38, 3 * 26],                          // the toolbar (PAD + an icon button)
  search: [81, 3 * 24],                         // the field and its status line, PAD round them, the rule
  issues: [38 + 84, 3 * 48],                    // the switch (PAD, a choice), the field's row and Open and Closed
  changes: [58 + 97, 3 * 26 + 12],              // the repository and the composer; the list's rows and its pads
  agent: [44 + 37, 4 + 28 + 2 * 26],            // the head and the health line; a section's head and two rows
};

/** The least a float of VIEW may be: its head, the view's own head, 3 rows (Spaces': a row of the open list and its
 * foot), the grip. @param {string} view */
export function floatMin(view) {
  const [head, rows] = view === "spaces" ? [0, LIST.row + LIST.foot]
    : FLOAT_PARTS[/** @type {keyof typeof FLOAT_PARTS} */ (view)] ?? FLOAT_PARTS.files;
  return FLOAT_HEAD + head + rows + FLOAT_GRIP;
}

/** The most: the rail's height (RAIL_PX), from the centre card's top (floatTop) to its foot, so the float stays in the
 * window and off the tab bar. @param {number} railPx @param {any} _root */
export const floatMax = (railPx, _root) => railPx;

/** Where a float beside a rail starts in layout ROOT: at the centre card's top, under the title row and the tab bar,
 * so their buttons (More, ») stay in reach. @param {any} root */
export const floatTop = (root) => (find(root, "title")?.size?.px ?? 0) + (find(root, "top")?.size?.px ?? 0)
  + (find(root, "work-body")?.padding ?? 0);

/** Where a float of PANEL, WIDE px wide, starts across a window WIDTH px wide (layout ROOT): Spaces FLOAT_GAP right of
 * the sidebar's rail and divider, a view FLOAT_GAP left of the dock's rail, whichever icon was pressed: on the centre
 * card's edges. @param {string} panel @param {any} root @param {number} width @param {number} wide */
export function floatX(panel, root, width, wide) {
  if (panel === "spaces") return workLeft(root) + FLOAT_GAP;
  const rail = (find(root, "work-body")?.padding ?? 0) + (panelPx(root) ?? RAIL);      // the rail, from the edge
  return Math.max(FLOAT_GAP, width - rail - FLOAT_GAP - wide);
}

/** Where layout ROOT's work column starts, the tab bar's and the status bar's left: past the sidebar (its rail) and
 * the divider. @param {any} root */
const workLeft = (root) => (sidebarPx(root) ?? RAIL) + (find(root, "workspace")?.divider?.width ?? 0);

// the status bar (status.js's): its height, its sides' padding, between its items, an item's press fill (its height,
// past its words at each side)
export const STATUS = { high: CENTRED.barMark[0], pad: 16, gap: 16, item: 20, press: 6, branch: 240 };
const WAITING_OFF = 8;             // px: Waiting for you over the status bar's agents item

/** Where Waiting for you opens in window ROOM (layout ROOT's), HIGH and WIDE at most: up from the status bar's agents
 * item, GAP over it, its left on the item's fill (LEAD px: the machine and branch before it). @param {any} root
 * @param {{ width: number, height: number }} room @param {number} lead @param {number} high @param {number} wide */
export function waitingPlace(root, room, lead, high, wide) {
  const x = Math.max(MENU_EDGE, workLeft(root) + STATUS.pad + lead + STATUS.gap - STATUS.press);
  const top = room.height - STATUS.high + (STATUS.high - STATUS.item) / 2 - WAITING_OFF;
  const height = Math.max(0, Math.min(high, top - MENU_EDGE));
  return { x, y: top - height, width: Math.max(0, Math.min(wide, room.width - MENU_EDGE - x)), height,
    gap: WAITING_OFF };
}

/** A height clamped to MIN..MAX (MAX never under MIN). @param {number} px @param {number} min @param {number} max */
const clampPx = (px, min, max) => Math.min(Math.max(px, min), Math.max(min, max));

/** VIEW's float's height: as KEPT for it ({view: px}), else the most, inside its bounds (RAIL_PX unknown yet:
 * FLOAT_FALLBACK at most). @param {string} view @param {any} kept @param {number | null} railPx @param {any} root */
export function railFloatPx(view, kept, railPx, root) {
  const max = railPx ? floatMax(railPx, root) : FLOAT_FALLBACK, want = kept?.[view];
  return clampPx(typeof want === "number" ? want : max, floatMin(view), max);
}

/** VIEW's float's height where it fits FIT px (its rows, Spaces'): as KEPT for it ({view: px}), else FIT, its least
 * to MOST (the window's room under it). @param {string} view @param {any} kept @param {number} fit
 * @param {number} most */
export function fitFloatPx(view, kept, fit, most) {
  const want = kept?.[view];
  return clampPx(typeof want === "number" ? want : fit, floatMin(view), most);
}

/** KEPT with VIEW's float PX high, only heights kept. @param {any} kept @param {string} view @param {number} px */
export function keepFloat(kept, view, px) {
  const was = kept && typeof kept === "object" && !Array.isArray(kept) ? kept : {};
  return { ...Object.fromEntries(Object.entries(was).filter(([, v]) => typeof v === "number")), [view]: px };
}

/** The height a drag that started at DRAG ({y, px}) gives with the pointer at Y, inside MIN..MAX.
 * @param {{ y: number, px: number }} drag @param {number} y @param {number} min @param {number} max */
export const dragPx = (drag, y, min, max) => clampPx(drag.px + y - drag.y, min, max);

export const NOTE_MS = 4000;      // ms a done thing's line stays under a list, as the TUI's last row; an error stays
export const BADGE = 14;          // px: a count's badge, as VS Code's activity bar's: this high, at least as wide

/** A count's badge's top and right in a box whose icon stands INSET in from its sides: a one-digit badge's centre on
 * the icon's top-right corner; a longer count grows to the left, as VS Code's, never into a neighbour. @param {number}
 * inset */
export const badgeSpot = (inset) => inset - BADGE / 2;

/** The section whose HEAD px head sticks at the top, scrolled SCROLLED px: its rows under the top, its head gone (the
 * TUI's stuck_head()); null where none. @param {number[]} heights each section's, head and open rows
 * @param {number} top px above the first @param {number} scrolled @param {number} head @returns {number | null} */
export function stuckSection(heights, top, scrolled, head) {
  let at = top;
  for (const [n, height] of heights.entries()) {
    if (scrolled > at && scrolled < at + height - head) return n;
    at += height;
  }
  return null;
}

/** COUNT short when large, 4 characters at most, as the TUI's: as it is to 999; under ten of a unit one decimal,
 * floored, none for .0 (1.2k, 1k); from ten whole (18k, 111k); 999m at most. @param {number} count */
export function shortCount(count) {
  const n = Math.min(count, 999999999), found = UNITS.find(([unit]) => n >= unit);
  if (!found) return String(n);
  const [unit, name] = found, tenths = Math.floor((n * 10) / unit), whole = Math.floor(tenths / 10);
  return `${whole}${whole < 10 && tenths % 10 ? `.${tenths % 10}` : ""}${name}`;
}

// herdr-fold's Spaces list, where the app's own was: the same rows, and how long an agent there waits on you, as the
// TUI's Space rows say it

/** A wait as a Space row says it, core/words.py's WAIT, the TUI's: under a minute, then minutes, hours or days.
 * @param {number} ms */
export function waited(ms) {
  const minutes = Math.floor(ms / 60000);
  const unit = /** @type {[string, number][]} */ (WAIT.units).find(([, size]) => minutes >= size);
  return `${WAIT.word} ${unit ? `${Math.floor(minutes / unit[1])}${unit[0]}` : WAIT.under}`;
}

/** @typedef {{ address: string, pane: string, space: string, status: string, seq: number }} Waiter */

/** The waits after a look at AGENTS at NOW, FOCUSED the pane in focus, KNOWN the ones before: each agent blocked
 * or done since its last change, or marked unread till its pane is left and come back to, as the TUI keeps them.
 * @param {Record<string, any>} known @param {Waiter[]} agents @param {number} now @param {string | null} focused */
export function nextWaits(known, agents, now, focused) {
  /** @type {Record<string, any>} */
  const waits = {};
  for (const { address, pane, status, seq } of agents) {
    let was = known[address];
    if (was?.unread) {
      if (focused !== pane) waits[address] = { ...was, left: true };
      else if (!was.left) waits[address] = was;
      if (waits[address]) continue;
      was = null;                                 // read: back on it after leaving it
    }
    if (WAITS_ON_YOU.includes(status)) waits[address] = { seq, since: was?.seq === seq ? was.since : now };
  }
  return waits;
}

/** WAITS with AGENT marked unread (Cmd + Shift + U) from NOW, or from when it began to wait; marked already, unmarked.
 * @param {Record<string, any>} waits @param {Waiter} agent @param {number} now */
export function toggleUnread(waits, agent, now) {
  const was = waits[agent.address], next = { ...waits };
  if (was?.unread) delete next[agent.address];
  else next[agent.address] = { seq: agent.seq, since: was?.since ?? now, unread: true, left: false };
  return next;
}

/** Each space's longest wait: since when the first of its AGENTS in WAITS waits, or a chat there (CHATS: each space's,
 * logic.js's waiting). @param {Record<string, any>} waits @param {{ address: string, space: string }[]} agents
 * @param {Record<string, number>} [chats] */
export function spaceWaits(waits, agents, chats = {}) {
  /** @type {Record<string, number>} */
  const first = { ...chats };
  for (const { address, space } of agents) {
    if (waits[address]) first[space] = Math.min(first[space] ?? Infinity, waits[address].since);
  }
  return first;
}

// Waiting for you (navigation.html's): every agent waiting on you, here and on the machines, one list; the status
// bar's agents item opens it upward, the palette's Waiting for you… and Cmd+Shift+A too

/** Why an agent in herdr's STATUS waits on you (a WAITING why, core/words.py's why_waits): blocked, done (not seen
 * yet), else unread where a wait is kept for it (SINCE: Cmd+Shift+U's mark); null for one that does not wait.
 * @param {string | null | undefined} status @param {unknown} since @returns {string | null} */
export const whyWaits = (status, since) => (status && WAITS_ON_YOU.includes(status) ? status
  : since !== null && since !== undefined ? "unread" : null);

/** AGENT's chat's name (the app's): its pane's name, else its terminal's title without the mark before it; null for
 * a fresh agent's (GENERIC_TITLES, its program's own name), whose agent's name stands there. @param {any} agent */
export function agentTitle(agent) {
  const named = String(agent?.pane_name ?? "").trim();
  if (named && named.toLowerCase() !== agent?.program?.key) return named;
  const title = String(agent?.title ?? "").replace(/^[^\p{L}\p{N}]+/u, "").trim();
  return [...GENERIC_TITLES, String(agent?.program?.name ?? "").toLowerCase()].includes(title.toLowerCase()) ? null
    : title;
}

/** @typedef {{ key: string, why: string, state: string, since: number | null, program: any, title: string | null,
 *   space: string, machine: string | null, tab: string | null }} Waiting a row of Waiting for you: KEY its agent's
 *   address, STATE herdr's (its mark), TAB a chat tab's (the row goes there), SINCE in ms or null */

/** Waiting for you's rows: the chat tabs waiting (CHATS: waiting()'s list, TERMINALS their agents), then AGENTS in
 * panes as WAITS keeps them, each once, by SPACES; blocked first, the oldest first (core's wait_order). @param {any[]}
 * agents @param {Record<string, any>} waits @param {any[]} chats @param {any[]} terminals @param {any[]} spaces */
export function waitingList(agents, waits, chats, terminals, spaces) {
  const of = new Map(spaces.map((s) => [s.id, s]));
  const place = (/** @type {string} */ id) => ({ space: String(of.get(id)?.name ?? ""),
    machine: of.get(id)?.machine ?? null });
  /** @type {Waiting[]} */
  const rows = chats.map((w) => ({ key: w.address, why: w.done ? "done" : "blocked",
    state: w.done ? "done" : "blocked", since: w.since ?? null,
    program: terminals.find((t) => t.address === w.address)?.program ?? null,
    title: of.get(w.space)?.tabs?.find((/** @type {any} */ c) => c.id === w.tab)?.name ?? null, ...place(w.space),
    tab: w.tab }));
  for (const one of agents) {
    const since = waits[one.address]?.since ?? null, why = whyWaits(one.status, since);
    if (why && !rows.some((row) => row.key === one.address)) rows.push({ key: one.address, why, state: one.status,
      since, program: one.program ?? null, title: agentTitle(one), ...place(one.space), tab: null });
  }
  const rank = (/** @type {Waiting} */ row) => (row.why === "blocked" ? 0 : 1);
  return rows.sort((a, b) => rank(a) - rank(b) || (a.since ?? Infinity) - (b.since ?? Infinity) || 0);
}

/** What ROW of Waiting for you says under its title (core/words.py's why_words): why it waits, its space, its
 * machine. @param {Waiting} row */
export const waitWords = (row) => [WAITING.why[/** @type {"blocked"} */ (row.why)], row.space,
  row.machine ?? THIS_COMPUTER].join(" · ");

/** What a Space row says after its NAME: its PLACE's branch, main too, as the TUI's, and its repository where that
 * is not the name; neither when it is the name again; a worktree's (TREE, under its checkout) never its repository.
 * @param {{ name: string, branch: string | null }} place @param {boolean} tree @param {string} name */
export function placeLabel(place, tree, name) {
  const same = (text) => text.toLowerCase() === name.toLowerCase(), raw = place.branch ?? "detached";
  return [tree || same(place.name) ? "" : place.name, same(raw) ? "" : raw].filter(Boolean).join(" · ");
}

/** ROWS ({ w: a space, g: its place }) in order, each worktree under the first space of its checkout, TREE marking it;
 * one whose checkout has no space stays where it is, and so does one showing the repository inside its folder (its
 * folder neither that checkout nor its worktree). @template {{ g: any }} R @param {R[]} rows */
export function nested(rows) {
  const own = (/** @type {R} */ r) => (r.g?.inside ? null : r.g);
  const checkouts = new Set(rows.filter((r) => own(r) && !r.g.linked).map((r) => r.g.repo));
  const under = (/** @type {R} */ r) => Boolean(own(r)?.linked && checkouts.has(r.g.repo));
  const out = [], placed = new Set();
  for (const row of rows) {
    if (under(row)) continue;
    out.push({ ...row, tree: false });
    if (!own(row) || row.g.linked || placed.has(row.g.repo)) continue;
    placed.add(row.g.repo);
    out.push(...rows.filter((r) => under(r) && r.g.repo === row.g.repo).map((r) => ({ ...r, tree: true })));
  }
  return out;
}

/** The tab a close is for in LIST (spaces()): ID's, else the shown space's shown one; its space, and whether it is that
 * space's LAST. Null: none. @param {any[]} list @param {string | null} id */
export function tabToClose(list, id) {
  for (const space of list) {
    const tab = id || space.active ? (space.tabs ?? []).find((/** @type {any} */ t) => (id ? t.id === id : t.active))
      : null;
    if (tab) return { space, tab: String(tab.id), last: space.tabs.length === 1 };
  }
  return null;
}

/** Where space S is (PS: the app's panes()): its own folder, where it was made (a new tab of its starts there; a tab
 * moved in from home keeps home), else its first terminal's live folder, on its machine. @param {any} s
 * @param {any[]} ps */
export function folderKey(s, ps) {
  const tabs = new Set((s.tabs ?? []).map((/** @type {any} */ tab) => tab.id));
  return JSON.stringify([s.machine ?? null, s.folder || ps.find((p) => tabs.has(p.tab) && p.cwd)?.cwd]);
}

/** Space S's place's key: its folderKey, and where PLACES says that folder is no repository, its active pane's folder
 * (its shown tab's focused pane) too, core/git.py's place showing the repository inside that pane is in (no pane's
 * past is kept: never the one last in). @param {any} s @param {any[]} ps @param {Record<string, any>} places */
export function placeKey(s, ps, places) {
  const key = folderKey(s, ps), known = places[key], [on, folder] = JSON.parse(key);
  const tab = (s.tabs ?? []).find((/** @type {any} */ t) => t.active)?.id;
  const active = ps.find((p) => p.tab === tab && p.focused && p.cwd)?.cwd;
  return known === undefined || (known && !known.inside) || !active || active === folder ? key
    : JSON.stringify([on, folder, active]);
}

// A machine's home folder is always a row in Spaces, first among its machine's: a space there, or with none (the app
// ends a space with its last tab) a stand-in saying nothing is open, a click opening a terminal there.
export const HOME_NAME = "~";
// the app names a root's space by its path, as herdr does: / or a drive's (C:\), its letter and colon kept
const ROOT_PATH = /^([A-Za-z]:)?[\\/]$/;
/** A space's NAME as shown, as the TUI names its workspace: the app's "~" reads home, a root's root, a drive's its
 * letter (C:); its avatar keeps the path's first character. @param {string | null | undefined} name */
export function spaceLabel(name) {
  const root = name?.match(ROOT_PATH);
  return name === HOME_NAME ? "home" : root ? root[1] ?? "root" : name ?? "";
}
export const NOTHING_OPEN = "Nothing open in the home folder. Click to open a terminal there.";
/** Row R's tip on the folded sidebar, where its mark alone shows: its name (locked), its line in the list, its wait.
 * @param {{ name: string, label: string, wait: string | null, empty?: boolean, locked?: boolean }} r */
export const spaceTip = (r) => [`${spaceLabel(r.name)}${r.locked ? " · locked" : ""}`, r.empty ? NOTHING_OPEN : r.label,
  r.wait].filter(Boolean).join("\n");
/** Whether NAME is the app's for a machine's own place, its home or a root, not a project. @param {string} name */
const ownPlace = (name) => name === HOME_NAME || ROOT_PATH.test(name);
/** Space S's name as shown, as the TUI names its space: its own folder's last part (a name given by hand gives way),
 * its own name at a machine's home (HOME), a root or with no folder known (spaceLabel words it). @param {any} s
 * @param {boolean} [home] */
export function folderName(s, home = false) {
  const parts = typeof s.folder === "string" ? s.folder.split(/[\\/]+/).filter(Boolean) : [];
  return home || ownPlace(s.name) || !parts.length ? s.name : parts[parts.length - 1];
}
/** Space S's avatar color, COLORS the kept ones: OWN for a machine's own place, else its own, never OWN.
 * @param {{ id: string, name: string }} s @param {Record<string, string>} colors */
export const spaceColor = (s, colors) => (ownPlace(s.name) ? OWN : colors[s.id] ?? PROJECTS[0]);
/** The stand-in's id for MACHINE's home (null: this computer). @param {string | null} machine */
export const homeId = (machine) => `home:${machine ?? ""}`;
/** space.new's arguments for MACHINE's home row (null: this computer) at FOLDER, its home as that machine tells it;
 * none told, as the app starts one. @param {string | null} machine @param {string | null} folder */
export const homeSpace = (machine, folder) => ({ machine: machine ?? "", ...(folder ? { folder } : {}) });
/** The machine whose home, as it tells it, a new space at WHERE (space.new's) opens in, where the app would pick that
 * home itself (another machine, no folder, the shown space's ACTIVE machine elsewhere), which can be its core's root.
 * @param {{ machine?: string, folder?: string }} where @param {string | null} active @returns {string | null} */
export const homeAsked = (where, active) => (where.machine && !where.folder && where.machine !== active ? where.machine
  : null);
const folderOnly = (/** @type {string} */ path) => path.replace(/[\\/]+$/, "");

/** Whether space S is at its machine's home (PS: the app's panes()): one the app itself calls "~" (nobody named it, its
 * first terminal there), or one whose folderKey is HOMES' for its machine ("": this computer).
 * @param {any} s @param {any[]} ps @param {Record<string, string>} homes */
export function atHome(s, ps, homes) {
  if (!s.named && s.name === HOME_NAME) return true;
  const [on, folder] = JSON.parse(folderKey(s, ps)), home = homes[on ?? ""];
  return Boolean(home && folder) && folderOnly(folder) === folderOnly(home);
}

/** KNOWN with the home folder of each machine a space of LIST shows it for: the folder of one the app calls "~" (a
 * named space there is known by it afterwards). @param {Record<string, string>} known @param {any[]} list
 * @param {any[]} ps */
export function homesSeen(known, list, ps) {
  const homes = { ...known };
  for (const s of list) {
    const folder = !s.named && s.name === HOME_NAME && JSON.parse(folderKey(s, ps))[1];
    if (folder) homes[s.machine ?? ""] ??= folder;
  }
  return homes;
}

/** ROWS with each machine's rows at HOME first among that machine's, a checkout's worktrees (nested()'s TREE) staying
 * under it; MACHINE: a row's. @template R @param {R[]} rows @param {(row: R) => boolean} home
 * @param {(row: R) => string | null} [machine] */
export function homeFirst(rows, home, machine = (/** @type {any} */ r) => r.w.machine ?? null) {
  let lifted = false;
  const marked = rows.map((row) => {
    if (!(/** @type {any} */ (row)).tree) lifted = home(row);
    return { row, lifted };
  });
  return [...new Set(rows.map(machine))].flatMap((m) => {
    const mine = marked.filter((r) => machine(r.row) === m);
    return [...mine.filter((r) => r.lifted), ...mine.filter((r) => !r.lifted)].map((r) => r.row);
  });
}

/** The machines of OPEN (where a terminal can start now; null: this computer) with no space of LIST at HOME: their
 * home's row is a stand-in. @param {(string | null)[]} open @param {any[]} list @param {(s: any) => boolean} home */
export const homesEmpty = (open, list, home) => open.filter((m) => !list.some((s) => (s.machine ?? null) === m &&
  home(s)));

/** LIST (spaces, in the app's order) as a flat list shows it: by machine, this computer first, then by name, each
 * home first and each of EMPTY's a stand-in ({ empty: true }) at its machine's head. @param {any[]} list
 * @param {(string | null)[]} empty @param {(s: any) => boolean} home */
export function withHomes(list, empty, home) {
  const of = (/** @type {any} */ s) => s.machine ?? null;
  const names = [...new Set([...list.map(of), ...empty])].sort((a, b) => (a === null ? -1 : b === null ? 1
    : a < b ? -1 : 1));
  const rows = homeFirst(list, home, of);
  return names.flatMap((m) => [...(empty.includes(m) ? [{ id: homeId(m), name: HOME_NAME, machine: m, active: false,
    status: null, empty: true }] : []), ...rows.filter((s) => of(s) === m)]);
}

/** The line a review comment on ROW (core/github.py's files_of) goes on: its number in the new file and the RIGHT
 * side, a removed line's in the old one and LEFT; null on a hunk's head. @param {{ kind: string, old: number | null,
 * new: number | null }} row @returns {{ line: number, side: "LEFT" | "RIGHT" } | null} */
export function commentAt(row) {
  if (row.kind === "@") return null;
  return row.kind === "-" ? { line: Number(row.old), side: "LEFT" } : { line: Number(row.new), side: "RIGHT" };
}

/** Whether a review of EVENT (comment, approve, request) can go: Approve but on one's own pull request (MINE: GitHub
 * refuses it), Comment and Request changes with a SUMMARY (GitHub's REST API asks for their body).
 * @param {string} event @param {string} summary @param {boolean} mine */
export const reviewReady = (event, summary, mine) => (event === "approve" ? !mine : Boolean(summary.trim()));

/** Whether a primary button is lit: it can be pressed (READY), or its work runs (BUSY, its label says so); else unlit,
 * as Commit with nothing to commit. @param {boolean} ready @param {unknown} busy */
export const primaryLit = (ready, busy) => Boolean(ready || busy);

/** A login's avatar color: one of MARK's, the same for it every time. @param {string} login */
export function loginColor(login) {
  const sum = [...login].reduce((n, ch) => (n * 31 + ch.charCodeAt(0)) % 997, 7);
  return MARK[/** @type {keyof typeof MARK} */ (PALETTE[sum % PALETTE.length])];
}

const PALETTE = Object.keys(MARK);                      // a space's avatar colors, the TUI's marks' too (core/icons.py)
const OWN = PALETTE[0];                                 // a machine's own places (home, root, C:): theirs alone
const PROJECTS = PALETTE.filter((color) => color !== OWN);       // a project's, from ansi3 on

/** The spaces' colors as every app mod keeps them (shared "space.colors"): KEPT's for the spaces of LIST still there,
 * one without given the color fewest use, in LIST's order, home's and a root's none; null when nothing changed.
 * @param {{ id: string, name: string }[]} list @param {Record<string, string>} kept */
export function spaceColors(list, kept) {
  const ids = new Set(list.map((s) => s.id));             // a project kept in OWN, from before: given another
  const colors = Object.fromEntries(Object.entries(kept).filter(([id, color]) => ids.has(id) && color !== OWN));
  let changed = Object.keys(colors).length !== Object.keys(kept).length;
  for (const { id, name } of list) {
    if (colors[id] || ownPlace(name)) continue;
    const uses = (c) => Object.values(colors).filter((v) => v === c).length;
    colors[id] = PROJECTS.reduce((best, c) => (uses(c) < uses(best) ? c : best));
    changed = true;
  }
  return changed ? colors : null;
}

/** An avatar's fill for COLOR (kept): the strong one for a theme color's name, a picked #rrggbb as it is.
 * @param {string} color @param {Record<string, any>} t */
export const avatarFill = (color, t) => (color.startsWith("#") ? color : MARK[color] ?? t[color] ?? MARK.ansi6);

// Cmd+V's rule, the TUI's (core/locks.py's, both held to tests/paste_cases.json): into the space last written in at
// once, into another it asks, into a locked one it does not go
/** @typedef {{ machine: string | null, folder: string | null }} Lock a folder on a machine (null: this computer), or
 * with none the whole machine */
/** @typedef {{ space: string, tab: string | null, pane: string | null }} Written where something was last written */

/** What a paste into space HERE does, LAST the one last written in (null: none open), as core/locks.py's verdict().
 * @param {string} here @param {string | null} last @param {boolean} locked @param {boolean} ask
 * @returns {"paste" | "ask" | "locked"} */
export const pasteVerdict = (here, last, locked, ask) => (!ask ? "paste" : locked ? "locked"
  : last !== null && here !== last ? "ask" : "paste");

/** Whether FOLDER on MACHINE is locked by HELD: its own lock, or its machine's (FOLDER null: the machine itself).
 * @param {Lock[]} held @param {string | null} machine @param {string | null} folder */
export const isLocked = (held, machine, folder) => held.some((lock) => lock.machine === machine
  && (lock.folder === folder || Boolean(machine) && lock.folder === null));

/** The paste that made a text field's text BEFORE into AFTER, the cursor at END: what the clipboard has (CLIP, read
 * only for a change no single key makes) in the place of WAS, from AT; null: typed, deleted, or something else's.
 * @param {string} before @param {string} after @param {number} end @param {() => string | undefined} clip */
export function pastedPart(before, after, end, clip) {
  const rest = after.slice(end);
  if (after === before || !before.endsWith(rest)) return null;
  const typed = before === after.slice(0, Math.max(0, end - 1)) + rest;
  if (typed || (after.length < before.length && before.startsWith(after.slice(0, end)))) return null;
  const text = clip() ?? "", at = end - text.length;
  if (text.length < 2 || at < 0 || after.slice(at, end) !== text || !before.startsWith(after.slice(0, at))
    || before.length < at + rest.length) return null;
  return { at, was: before.slice(at, before.length - rest.length) };
}

/** Where a paste into SPACE goes: the pane or tab WRITTEN names while it is open, else an agent's, else the first that
 * takes text, a terminal's (PS: the app's panes()) or a tab of FIELDS (a chat's prompt, an editor); null: none does.
 * @param {any} space @param {Written} written @param {any[]} ps @param {string[]} fields @returns {Written | null} */
export function pastePlace(space, written, ps, fields) {
  const places = (space.tabs ?? []).flatMap((/** @type {any} */ { id: tab }) => (fields.includes(tab)
    ? [{ tab, pane: null, agent: true }] : ps.filter((p) => p.tab === tab && p.terminal)
      .map((p) => ({ tab, pane: p.pane, agent: Boolean(p.status) }))));
  const rank = (/** @type {any} */ p) => (p.tab === written.tab ? (p.pane === written.pane ? 0 : 1) : p.agent ? 2 : 3);
  const [first] = places.sort((/** @type {any} */ a, /** @type {any} */ b) => rank(a) - rank(b));
  return first ? { space: space.id, tab: first.tab, pane: first.pane } : null;
}

/** TEXT as a question about it shows its start: the empty lines before it left out, no more than its rows can hold.
 * @param {string} text */
export const pasteStart = (text) => text.replace(/^\s*\n/, "").slice(0, 400);

/** A space's right-click menu, the app's own items and Lock, [label, command or act, its arguments, icon] each; GIT as
 * a Row's, LOCKED null where a lock would refuse nothing. @param {string} id @param {string | null} git
 * @param {boolean | null} locked @returns {([string, string, Record<string, string>, string] | null)[]} */
export const spaceMenu = (id, git, locked) => [["Rename…", "space.rename", { id }, "square-pen"],
  ...(git ? [["New worktree…", "worktree", { space: id, action: "new" }, "git-branch"],
    ["Open worktree…", "worktree", { space: id, action: "open" }, "git-branch"]] : []),
  ...(git === "linked" ? [["Remove worktree…", "worktree", { space: id, action: "remove" }, "git-branch"]] : []),
  ...(locked === null ? [] : [lockItem(locked)]), null, ["Close space…", "space.close", { id }, "x"]];
/** Lock, or Unlock where it is LOCKED, as spaceMenu has it: a machine's menu's one item too. @param {boolean} locked
 * @returns {[string, string, Record<string, string>, string]} */
export const lockItem = (locked) => [locked ? "Unlock" : "Lock", "lock", {}, "lock"];

// the Spaces list's, on the grid: its head, its foot, a head's (a machine's, a network's), a row's, a worktree's; over
// a group's head but the first (a network's, else a machine's), a network's machines in, one behind another further
// sub: what a row's line under its name (its repository where named apart, its branch: placeLabel) adds to it
export const LIST = { head: 32, foot: 16, machine: 28, row: 32, tree: 28, sub: 12, gap: 8, grouped: 8, behind: 12 };

/** @typedef {{ machine: string | null, folded: boolean, rebuilt: boolean, loading: boolean,
 *   rows: { tree: boolean, label?: string }[] }} SpaceGroup */

/** A Spaces row's height: a worktree's or a space's, with the line under its name where it has a LABEL.
 * @param {{ tree: boolean, label?: string }} row */
export const rowHeight = (row) => (row.tree ? LIST.tree : LIST.row) + (row.label ? LIST.sub : 0);

/** What a Spaces list's group G shows under its head (HEADED: once another machine is there): its rows, Loading…,
 * New space there, or nothing (folded, or rebuilt: only its head). @param {SpaceGroup} g @param {boolean} headed */
export const listBody = (g, headed) => (headed && (g.folded || g.rebuilt) ? "none" : g.rows.length ? "rows"
  : g.loading ? "loading" : headed ? "empty" : "none");

/** Whether GROUPS get a machine's head each: once a machine other than this computer is there.
 * @param {SpaceGroup[]} groups */
export const headed = (groups) => groups.length > 1 || Boolean(groups[0]?.machine);

/** The Spaces list's height as GROUPS draw it, with what the networks said (SEEN) and the networks FOLDED: each head,
 * its gap, each row (spacesItems'). @param {SpaceGroup[]} groups @param {any} [seen] @param {string[]} [folded] */
export function listHeight(groups, seen = null, folded = []) {
  const high = { machine: LIST.machine, network: LIST.machine, loading: LIST.tree, empty: LIST.tree, add: LIST.tree };
  return LIST.head + LIST.foot + spacesItems(groups, seen, folded).reduce((h, item) => h + (item.gap ? LIST.gap : 0)
    + (item.kind === "row" ? rowHeight(item.row) : high[item.kind]), 0);
}

// --- Spaces by network (remote-machines-mockups/machines.html): what core/networks.py's here said, checked, then the
// remote machines grouped by it once they are many (decision 9), each a head of its own, as before, else

export const NETWORKS_SEEN = "herdr-fold.networks";       // shared: networksSeen's, the look's time, the package
export const NETWORKS_FOLDED = "herdr-fold.networks-folded";     // shared: the networks whose machines are folded away
export const GROUPED_FROM = 5;     // remote machines, on two networks or more: Spaces groups them by network
const SAID_MOST = 256;             // the machines, and a network's names to add, one answer gives at most
const APP_MOST = 64;               // the app's own machines one look gives networks.py (its SHOWN)
const NAME_SHAPE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;                   // a machine's name, core/machines.py's NAME
const HOST_SHAPE = /^(?!-)[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})*$/;   // a host name or an IPv4 address
const IP_SHAPE = /^[0-9A-Fa-f:.]{2,45}$/;                                 // an IPv6 address
const TARGET_SHAPE = /^(?!-)[^\s\u0000-\u001f\u007f-\u009f]{1,300}$/;    // ssh's target: no option, space or control
const CONTROLS = /[\u0000-\u001f\u007f-\u009f]/g;
const STATES = ["on", "off", "signed_out", "expired", "approval", "no_management"];     // a client's, core's
// a network's state as its head says it when it is not on: its tone (off quiet; one to act on in ansi3), its word the
// catalog's machines.state_*, the TUI's too
const STATE_TONES = { off: "dim", signed_out: "ansi3", expired: "ansi3", approval: "ansi3", no_management: "ansi3" };
const WITH_CLIENT = ["tailscale", "netbird", "zerotier"];       // the networks whose client on this Mac has a state
const IN_WORDS = { local: "the local network", public: "the internet", tunnel: "a tunnel" };    // in a sentence
const ADD_NAMED = 3;               // the machines a network offers named in its row's tip, the rest counted

/** TEXT a network or a machine said, safe to show: its control characters dropped, cut at MOST.
 * @param {unknown} text @param {number} [most] */
const cleaned = (text, most = 300) => String(text).replace(CONTROLS, "").slice(0, most);
const isName = (/** @type {unknown} */ name) => typeof name === "string" && NAME_SHAPE.test(name);
const listOf = (/** @type {unknown} */ value) => (Array.isArray(value) ? value.slice(0, SAID_MOST) : []);
const isAddress = (/** @type {unknown} */ text) => typeof text === "string" && text.length <= 253
  && (HOST_SHAPE.test(text) || IP_SHAPE.test(text));
/** A network's word (icons.js's NETWORKS, in the routes' order), or through for one behind another; else null.
 * @param {unknown} word @returns {string | null} */
const kindOf = (word) => (typeof word === "string" && (Object.hasOwn(NETWORKS, word) || word === "through") ? word
  : null);
const isWhy = (/** @type {unknown} */ key) => typeof key === "string" && key.startsWith("machines.why_")
  && Object.hasOwn(MACHINE_WORDS, key);
const argsOf = (/** @type {unknown} */ args) => (Array.isArray(args) ? args.slice(0, 8) : [])
  .map((one) => cleaned(one));

/** A ladder's sentence (core/networks.py's why()), checked: its catalog key, its arguments cleaned, what to do, what
 * caused it (three deep at most); null for anything else. @param {any} said @returns {any} */
function whyOf(said, depth = 0) {
  if (!said || typeof said !== "object" || depth > 3 || !isWhy(said.key)) return null;
  const todo = said.action && typeof said.action === "object" && isWhy(said.action.key) ? { key: said.action.key,
    args: argsOf(said.action.args), command: typeof said.action.command === "string"
      ? cleaned(said.action.command) : null } : null;
  return { key: said.key, args: argsOf(said.args), action: todo, then: whyOf(said.then, depth + 1) };
}

/** A machine's routes as told, checked: each its network, its address, the machine it goes through; at most 8.
 * @param {unknown} routes */
const routesOf = (routes) => listOf(routes).slice(0, 8).flatMap((one) => {
  const network = kindOf(one?.network);
  return isAddress(one?.address) ? [{ network, address: one.address,
    through: network === "through" && isName(one.through) ? one.through : null }] : [];
});

/** What core/networks.py's here answered (SAID), checked as everything a network or a machine says is: a name, an
 * address, a network and a state of their shapes, a sentence by its catalog key with its arguments cleaned, a restart
 * required a yes alone, each list capped; anything else dropped. @param {any} said */
export function networksSeen(said) {
  /** @type {Record<string, any>} */
  const machines = {}, networks = {};
  for (const one of listOf(said?.machines)) {
    if (!isName(one?.name) || Object.hasOwn(machines, one.name)) continue;
    const network = kindOf(one.network);
    machines[one.name] = { network, through: network === "through" && isName(one.through) ? one.through : null,
      routes: routesOf(one.routes), why: whyOf(one.why), restart: !one.why && one.updates?.restart === true };
  }
  const told = said?.networks && typeof said.networks === "object" ? said.networks : {};
  for (const kind of Object.keys(NETWORKS).filter((kind) => Object.hasOwn(told, kind))) {
    const one = told[kind] ?? {};
    networks[kind] = { installed: one.installed === true, state: STATES.includes(one.state) ? one.state : null,
      why: whyOf(one.why), offered: [...new Set(listOf(one.offered).filter(isName))] };
  }
  return { machines, networks };
}

export const MACHINE_NOTICE = "machine-notice";   // the command a machine's notice runs when pressed (main.js's route)
export const NOTICED = "herdr-fold.machine-noticed";      // shared: the machine the last notice names
const NOTICE_LEVELS = { bad: "error", warn: "warning" };  // core's tone (the graph's mark) as a toast's level

/** The notices a look claimed (SAID: networks.py's here or its graph; machine_updates.tell(): a state turned worse,
 * said once by either client), checked, as toasts: a restart an error, security updates a warning, a press opening the
 * machine in the Machines tab. @param {any} said @returns {{ machine: string, note: any }[]} */
export const machineNotices = (said) => listOf(said?.notices).filter((one) => isName(one?.machine)
  && typeof one.title === "string" && Object.hasOwn(NOTICE_LEVELS, one.tone)).map((one) => ({ machine: one.machine,
  note: { title: cleaned(one.title, 120), body: "Show in Machines",
    level: NOTICE_LEVELS[/** @type {"bad" | "warn"} */ (one.tone)],
    action: { name: `herdr-fold.${MACHINE_NOTICE}` } } }));

/** The Machines tab's node of the machine NAME (NOTICED's) names; null for anything else. @param {unknown} name */
export const noticedNode = (name) => (isName(name) ? `machine:${name}` : null);

/** WHY (a checked sentence) as machines.sh says it, a line each: the sentence, then what caused it or what to do,
 * each one's own after it; null for none. @param {any} why */
export function whyWords(why) {
  if (!why) return null;
  const lines = [machineWord(why.key, ...why.args)];
  for (let next = why.then ?? why.action; next; next = next.then ?? next.action) {
    lines.push(machineWord(next.key, ...next.args, ...(next.command ? [next.command] : [])));
  }
  return lines.join("\n");
}

/** Catalog KEY's words (MACHINE_WORDS', src/lang/en.txt's) with ARGS in its %s, as the TUI's t() fills them.
 * @param {string} key @param {unknown[]} args */
function machineWord(key, ...args) {
  let n = 0;
  return String(/** @type {Record<string, string>} */ (MACHINE_WORDS)[key] ?? "").replace(/%s|%%|\\n/g, (found) =>
    (found === "%s" ? String(args[n++] ?? "") : found === "%%" ? "%" : "\n"));
}

/** NETWORK's name, as machines.sh and the TUI say it (the catalog's). @param {string} network */
const networkName = (network) => /** @type {Record<string, string>} */ (MACHINE_WORDS)[`machines.network_${network}`]
  ?? network;

/** @typedef {{ network: string | null, address: string, through: string | null }} Route */
/** @typedef {{ name: string, network: string | null, mark: string | null, through: string | null,
 *   route: Route | null, also: Route[], behind: Machine[], restart: boolean }} Machine a machine Spaces shows, as the
 *   networks told it (its restart required: its head's word) */
/** @typedef {{ network: string | null, state: string | null, installed: boolean | null, why: any, count: number,
 *   toAdd: string[], machines: Machine[] }} NetworkGroup */

/** The remote machines Spaces shows (NAMES) by what the networks said (SEEN): grouped once MIN are on two networks, in
 * the routes' order, one behind another under its jump host, those none tells last, an empty network that offers
 * some; else one group. @param {string[]} names @param {any} seen @returns {{ grouped: boolean, groups: any[] }} */
export function byNetwork(names, seen = null, { min = GROUPED_FROM } = {}) {
  const told = seen?.machines ?? {}, nets = seen?.networks ?? {}, shown = new Set(names);
  const known = (/** @type {string | null} */ name) => (name !== null && Object.hasOwn(told, name) ? told[name] : null);
  const marked = (/** @type {string | null | undefined} */ network) => (Object.hasOwn(NETWORKS, network ?? "")
    ? /** @type {string} */ (network) : null);
  /** @type {Map<string, Machine>} */
  const entries = new Map(names.map((name) => {
    const one = known(name), [route = null, ...also] = one?.routes ?? [];
    return [name, { name, network: one?.network ?? null, mark: marked(one?.network), through: one?.through ?? null,
      route, also, behind: [], restart: one?.restart === true }];
  }));
  const parentOf = (/** @type {Machine | undefined} */ e) => (e?.network === "through" && e.through !== e.name
    && shown.has(e.through ?? "") ? e.through : null);
  const nests = (/** @type {Machine} */ e) => {           // under its jump host, unless the jump hosts go round
    const passed = new Set([e.name]);
    for (let up = parentOf(e); up; up = parentOf(entries.get(up))) {
      if (passed.has(up)) return false;
      passed.add(up);
    }
    return parentOf(e) !== null;
  };
  /** @type {Machine[]} */
  const top = [];
  for (const e of entries.values()) (nests(e) ? /** @type {Machine} */ (entries.get(String(e.through))).behind : top)
    .push(e);
  const keyOf = (/** @type {Machine} */ e) => e.mark ?? (e.network === "through" ? marked(known(e.through)?.network)
    : null);
  const size = (/** @type {Machine} */ e) => 1 + e.behind.reduce((n, one) => n + size(one), 0);
  /** @param {string | null} network @param {Machine[]} machines @param {any} [net] @returns {NetworkGroup} */
  const group = (network, machines, net = null) => ({ network, state: net?.state ?? null,
    installed: net?.installed ?? null, why: net?.why ?? null, count: machines.reduce((n, e) => n + size(e), 0),
    toAdd: /** @type {string[]} */ ([]), machines });
  const grouped = names.length >= min && new Set(top.map(keyOf).filter(Boolean)).size >= 2;
  if (!grouped) return { grouped, groups: [group(null, top)] };
  const groups = Object.keys(NETWORKS).flatMap((network) => {
    const machines = top.filter((e) => keyOf(e) === network), net = Object.hasOwn(nets, network) ? nets[network] : null;
    const offered = net?.state === "on" && seen?.setup ? net.offered : [];
    return machines.length || offered.length ? [{ ...group(network, machines, net),
      toAdd: machines.length ? [] : offered }] : [];
  });
  const rest = top.filter((e) => !keyOf(e));
  return { grouped, groups: rest.length ? [...groups, group(null, rest)] : groups };
}

/** How a network's head says NET's state while it is not on: off or not installed quietly (dim), one to act on in
 * ansi3; null while on, and for a network with no client of its own. @param {string} network
 * @param {{ state: string | null, installed: boolean | null }} net */
export function networkState(network, { state = null, installed = null } = {}) {
  if (!WITH_CLIENT.includes(network)) return null;
  if (installed === false) return { word: machineWord("machines.state_missing"), tone: "dim" };
  return Object.hasOwn(STATE_TONES, state ?? "") ? { word: machineWord(`machines.state_${state}`),
    tone: STATE_TONES[/** @type {keyof typeof STATE_TONES} */ (state)] } : null;
}

/** WORDS joined as a sentence lists them: "a", "a and b", "a, b and c". @param {string[]} words */
const listed = (words) => (words.length < 2 ? words.join("") : `${words.slice(0, -1).join(", ")} and ${words.at(-1)}`);

/** A machine head's tip: the way it is reached where its group does not say it (one behind another, one on several
 * routes), "Through lumen-api (198.51.100.30)", its other routes on a line under it; null for none.
 * @param {{ route: Route | null, also: Route[] }} machine */
export function machineTip({ route, also }) {
  if (!route || (route.network !== "through" && !also.length)) return null;
  const by = (/** @type {Route} */ one) => (one.network === "through" ? one.through : one.network
    ? IN_WORDS[/** @type {keyof typeof IN_WORDS} */ (one.network)] ?? networkName(one.network) : null);
  const first = by(route) ? `Through ${by(route)} (${route.address})` : `At ${route.address}`;
  return also.length ? `${first}\nAlso ${listed(also.map((one) => (!by(one) ? `at ${one.address}`
    : one.network === "through" ? `through ${by(one)}` : `on ${by(one)}`)))}` : first;
}

/** A network's row of machines to add: its words (Add 3 machines…, the catalog's; its head names the network),
 * its tip naming them (the first ADD_NAMED). @param {string} network @param {string[]} offered */
export function toAddWords(network, offered) {
  const n = offered.length, named = offered.slice(0, ADD_NAMED).join(", ")
    + (n > ADD_NAMED ? ` and ${n - ADD_NAMED} more` : "");
  return { words: machineWord(n === 1 ? "machines.to_add_one" : "machines.to_add", n),
    tip: `Offered by ${networkName(network)}: ${named}\nA click asks about each, in a terminal tab` };
}

/** @typedef {{ kind: "machine" | "network" | "add" | "row" | "loading" | "empty", [key: string]: any }} SpacesItem a
 * line of the Spaces list: a machine's head (its lead, network, indent, gap, tip), a network's head (name, state word,
 * tip, count or null, folded, wait), a network's row of machines to add, a space's row, Loading…, New space there */

/** What the Spaces list draws of GROUPS (its view's model) by what the networks said (SEEN) with those FOLDED: this
 * computer first, then each network's head, its row to add and machines, else each machine with its network's mark.
 * @param {any[]} groups @param {any} [seen] @param {string[]} [folded] @returns {SpacesItem[]} */
export function spacesItems(groups, seen = null, folded = []) {
  const heads = headed(groups), /** @type {SpacesItem[]} */ items = [];
  const body = (/** @type {any} */ g, /** @type {number} */ indent) => {
    const kind = listBody(g, heads);
    if (kind === "rows") for (const row of g.rows) items.push({ kind: "row", group: g, row, indent });
    else if (kind !== "none") items.push({ kind, group: g, indent });
  };
  if (!heads) {
    for (const g of groups) body(g, 0);
    return items;
  }
  const remote = new Map(groups.filter((g) => g.machine).map((g) => [g.machine, g]));
  const { grouped, groups: networks } = byNetwork([...remote.keys()], seen);
  const machine = (/** @type {Machine} */ e, /** @type {number} */ base, depth = 0, gap = false) => {
    const g = remote.get(e.name), indent = base + LIST.behind * depth;
    const lead = depth || e.network === "through" ? "corner" : base ? null : e.mark ? "mark" : "server";
    items.push({ kind: "machine", group: g, lead, network: lead === "mark" ? e.mark : null, indent, gap,
      tip: machineTip(e), restart: e.restart });
    body(g, indent);
    for (const one of e.behind) machine(one, base, depth + 1);
  };
  for (const g of groups.filter((g) => !g.machine)) {
    items.push({ kind: "machine", group: g, lead: "monitor", network: null, indent: 0, gap: false, tip: null });
    body(g, 0);
  }
  for (const n of networks) {
    if (!grouped || !n.network) {
      for (const e of n.machines) machine(e, 0, 0, true);
      continue;
    }
    const all = (/** @type {Machine[]} */ list) => list.flatMap((e) => [remote.get(e.name), ...all(e.behind)]);
    const longest = all(n.machines).filter((g) => g?.since).sort((a, b) => a.since - b.since)[0];
    const open = !folded.includes(n.network);
    items.push({ kind: "network", network: n.network, name: networkName(n.network), said: networkState(n.network, n),
      tip: whyWords(n.why), count: n.count || null, folded: !open, wait: longest?.wait ?? null, gap: true });
    if (!open) continue;
    if (n.toAdd.length) items.push({ kind: "add", network: n.network, offered: n.toAdd, indent: LIST.grouped });
    for (const e of n.machines) machine(e, LIST.grouped);
  }
  return items;
}

/** The app's own machines (hc machine ls's LISTED) networks.py reads with the list, [name, target] each: one reached
 * by a command (--via), a temporary one, or one whose name or target is of no shape left out; APP_MOST at most.
 * @param {any} listed @returns {[string, string][]} */
export const appMachines = (listed) => listOf(listed?.machines).filter((one) => one && !one.temporary && !one.via
  && isName(one.name) && typeof one.target === "string" && TARGET_SHAPE.test(one.target)).slice(0, APP_MOST)
  .map((one) => [one.name, one.target]);

export const SETUP_FILE = ".config/herdr-fold/setup-folder";      // under HOME: install.sh's record of its folder

/** The package's folder SETUP_FILE names (install.sh writes it, the TUI's Add machine reads it): one absolute path;
 * null for none or anything else. @param {string | null} text */
export function setupFolder(text) {
  const folder = typeof text === "string" ? text.trim() : "";
  return folder.startsWith("/") && folder.length <= 1024 && !folder.match(CONTROLS) ? folder : null;
}

/** NETWORK's machines to add asked about, those taken set up (./machines.sh new NETWORK in the package's FOLDER), in a
 * terminal tab on this Mac: the space shown if this Mac's, else this Mac's first in LIST, else a new one here.
 * @param {string} network @param {string} folder @param {any[]} list @returns {[string, Record<string, any>]} */
export const importCommand = (network, folder, list) => onThisMac({ name: networkName(network), folder,
  argv: ["/bin/bash", `${folder}/machines.sh`, "new", network] }, list);

/** TAB ({name, folder, argv}) opened on this Mac: in the space shown if it is this Mac's, else this Mac's first in
 * LIST, else a new space here. @param {Record<string, any>} tab @param {any[]} list
 * @returns {[string, Record<string, any>]} */
function onThisMac(tab, list) {
  const here = list.find((s) => s.active && !s.machine) ?? list.find((s) => !s.machine);
  return here ? ["tab.new", { ...tab, space: here.id }] : ["space.new", { ...tab, machine: "" }];
}

// a machine's actions in the Machines tab: machines.sh's command for each, and its tab's name, the TUI view's
const MACHINE_COMMANDS = { status: "status", again: "add", remove: "remove", through: "through", update: "update",
  login: "login" };
const MACHINE_TABS = { status: "Status", again: "Set up again", remove: "Remove", through: "Look around from",
  update: "Update", login: "Log in to" };
const AGENT_WORD = /^[a-z_]{1,32}$/;              // an agent's key, core/machine_graph.py's WORD

/** Machine NAME's action WHAT (core's id: status, again, remove, through, update, login) by the package's machines.sh
 * (FOLDER) in a terminal tab on this Mac, the name its one argument; null for another action or a name of no shape.
 * @param {string} what @param {string} name @param {string} folder @param {any[]} list @returns {any[] | null} */
export function machineCommand(what, name, folder, list) {
  if (!Object.hasOwn(MACHINE_COMMANDS, what) || !isName(name)) return null;
  const key = /** @type {keyof typeof MACHINE_COMMANDS} */ (what);
  return onThisMac({ name: `${MACHINE_TABS[key]} ${name}`, folder, argv: ["/bin/bash", `${folder}/machines.sh`,
    MACHINE_COMMANDS[key], name] }, list);
}

/** What runs on each remote machine as the app knows it (LIST its spaces, AGENTS herdr's, WAITS Spaces'): {name:
 * {spaces, agents: [[agent, state, since (s) or null]] working or waiting (whyWaits')}}, core/machine_graph.py's runs.
 * @param {any[]} list @param {any[] | null} agents @param {Record<string, any>} waits */
export function machineRuns(list, agents, waits) {
  /** @type {Record<string, { spaces: number, agents: [string, string, number | null][] }>} */
  const runs = {};
  const machineOf = new Map(listOf(list).filter((s) => isName(s?.machine)).map((s) => [s.id, s.machine]));
  for (const name of machineOf.values()) {
    runs[name] = runs[name] ?? { spaces: 0, agents: [] };
    runs[name].spaces += 1;
  }
  for (const one of listOf(agents)) {
    const name = machineOf.get(one?.space), key = one?.program?.key;
    const since = waits[one?.address]?.since, told = typeof since === "number" ? Math.floor(since / 1000) : null;
    if (name && AGENT_WORD.test(key ?? "") && AGENT_WORD.test(one.status ?? "")
      && (one.status === "working" || whyWaits(one.status, told))) runs[name].agents.push([key, one.status, told]);
  }
  return runs;
}

/** The machines herdr keeps (hc machine ls's LISTED): {name: connected now}, a temporary one or one of no shape left
 * out; null where herdr told nothing. @param {any} listed @returns {Record<string, boolean> | null} */
export function machinesKept(listed) {
  if (!Array.isArray(listed?.machines)) return null;
  return Object.fromEntries(listOf(listed.machines).filter((one) => one && !one.temporary && isName(one.name))
    .map((one) => [one.name, one.state === "connected"]));
}

/** networks.py here's flags: LOGIN a login to each, NOW Check now's machine, those herdr is connected to (KEPT:
 * machinesKept()'s: their updates looked at when due); a name of no shape left out. @param {Record<string, boolean> |
 * null} kept @param {boolean} [login] @param {string | null} [now] @returns {string[]} */
export function lookFlags(kept, login = false, now = null) {
  const connected = Object.entries(kept ?? {}).filter(([name, on]) => on && isName(name)).map(([name]) => name);
  return [...(login ? ["--login"] : []), ...(isName(now) ? [`--now=${now}`] : []),
    ...(connected.length ? [`--connected=${connected.join(",")}`] : [])];
}

// core/networks.py's here piped into core/machine_graph.py (LOOK -): the look, a long list, never one argument; every
// value a positional parameter, never in the script; a look that fails ends it with its status and words
const piped = (py = pythonCommand('"$py"').join(" ")) => `py=$1 graph=$2 words=$3 runs=$4 kept=$5 nets=$6; shift 6\n`
  + `look=$(${py} "$nets" here "$@") || exit\nprintf '%s\\n' "$look" | ${py} "$graph" - "$words" "$runs" "$kept"`;

/** The command drawing the machines' graph on this Mac: BINARY (Python) runs NETS (networks.py's source) with HERE (its
 * arguments), piped to GRAPH (machine_graph.py's) with GIVEN (the words, --runs=, --kept=). @param {string} binary
 * @param {string} graph @param {[string, string, string]} given @param {string} nets @param {string[]} here */
export const graphPipe = (binary, graph, given, nets, here) => ["/bin/sh", ["-c", piped(), "sh", binary, graph,
  ...given, nets, ...here]];

/** The network machine NAME is reached on, as the status bar marks it (SEEN: networksSeen's); null for none known,
 * this computer, or one behind another. @param {any} seen @param {string} name */
export function networkOf(seen, name) {
  const one = seen?.machines && Object.hasOwn(seen.machines, name) ? seen.machines[name] : null;
  return Object.hasOwn(NETWORKS, one?.network ?? "") ? one.network : null;
}

/** Whether layout ROOT shows the right panel. @param {any} root */
export function panelShown(root) {
  const panel = find(root, PANEL);
  return Boolean(panel && !panel.hidden);
}

// the right dock's views, as the TUI's row has them: one stack (DOCK) of their blocks under the row of buttons, one
// shown at a time; a view hidden from More's menu is its block hidden. The ✦ after them, not a view: its Chats list
// (CHATS_BLOCK) shows in that stack in a view's place, as the TUI's opens over its sidebar; More hides it as a view
export const VIEWS_APP = ["files", "search", "changes", "issues", "agent"];
export const CHATS_BLOCK = "fold-chats";
export const PANEL_NAMES = { files: "Files", search: "Search", changes: "Changes", issues: "Issues", agent: "Agent",
  [CHATS_BLOCK]: "Chats" };
// px inside a card, on every side: a terminal's text, a view's words and fields; a row's hover pad reaches halfway in
// (PAD / 2). Here, as the dock's sizes need it; parts.js hands it to the views.
export const PAD = 12;

/** Whether PANEL can show here: Issues for a repository on GitHub (GITHUB) only. */
const available = (/** @type {string} */ panel, /** @type {boolean} */ github) => panel !== "issues" || github;

/** Every view layout ROOT shows: its block there and not hidden, Issues only on GitHub (GITHUB).
 * @param {any} root @param {boolean} github @returns {string[]} */
export const shownPanels = (root, github) => VIEWS_APP
  .filter((panel) => available(panel, github) && find(root, panel) && !find(root, panel).hidden);

/** Whether layout ROOT's row and rail have the ✦: its list's block not hidden from More's menu. @param {any} root */
export const starShown = (root) => !find(root, CHATS_BLOCK)?.hidden;

/** The view layout ROOT shows, as the TUI's: CHOSEN (the space's own) while it is on the row, else Files, else the
 * row's first. @param {any} root @param {boolean} github @param {string | null} [chosen] @returns {string | null} */
export function shownView(root, github, chosen = null) {
  const shown = shownPanels(root, github);
  return shown.includes(chosen ?? "") ? chosen : shown.includes(START) ? START : shown[0] ?? null;
}

export const START = "files";                 // the view a space first shows, as the TUI's

/** The view SPACE (its id) chose, as KEPT ({space: view}) holds it; else Files, as a new space starts (an older
 * version's one view for all is no space's). @param {any} kept @param {string | null} space */
export const chosenFor = (kept, space) => (kept && typeof kept === "object" && space !== null &&
  typeof kept[space] === "string" ? kept[space] : START);

/** KEPT with SPACE's view VIEW, the spaces no longer LIVE (their ids) left out, as the TUI's dock.json drops a folder
 * gone. @param {any} kept @param {string} space @param {string} view @param {Set<string>} live
 * @returns {Record<string, string>} */
export function keepChosen(kept, space, view, live) {
  const was = kept && typeof kept === "object" && !Array.isArray(kept) ? kept : {};
  return { ...Object.fromEntries(Object.entries(was).filter(([id, v]) => live.has(id) && typeof v === "string")),
    [space]: view };
}

/** Whether layout ROOT shows the Chats list: in the open dock, in the view's place. @param {any} root */
export const chatsListed = (root) => panelOpen(root) && find(root, DOCK)?.active === CHATS_BLOCK;

/** Whether layout ROOT's dock is open: neither its rail nor hidden. @param {any} root */
export const panelOpen = (root) => panelShown(root) && !panelRailed(root);

/** The ✦, Cmd+Shift+R, Esc in its list (ROOT): listed, the view back (CHOSEN's); else the list, the ✦ back if hidden,
 * the dock opened from its rail or shown (KEPT px, BOTTOM), as the TUI's. @param {any} root @param {boolean} github
 * @param {string | null} chosen @param {number} [kept] @param {Bottom} [bottom] @returns {[string, any][]} */
export function chatsToggle(root, github, chosen, kept = undefined, bottom = undefined) {
  if (!find(root, PANEL)) return [];
  if (chatsListed(root)) {
    const view = shownView(root, github, chosen);
    return view ? [["layout.select", { stack: DOCK, child: view }]] : [];
  }
  return [...(starShown(root) ? [] : [/** @type {[string, any]} */ (["layout.show", { id: CHATS_BLOCK }])]),
    ...(find(root, DOCK)?.active === CHATS_BLOCK ? [] : [/** @type {[string, any]} */ (["layout.select",
      { stack: DOCK, child: CHATS_BLOCK }])]), ...(panelOpen(root) ? [] : railOpen(root, kept, bottom))];
}

// the dock's icon tabs atop its card (its stack's header), center-chat.html's .ptabs: TABS_PAD over and under them,
// TABS_SIDE at the sides, a hairline under; a tab a TAB_H square (the window's tabs' height), its icon TAB_IN in from
// each side (the first one PAD in, as the views' words under it), TAB_GAP from the next (one control)
export const TAB_H = 28, TABS_PAD = 8, TABS_SIDE = 6, TAB_IN = 6, TAB_GAP = 2, TAB_ICON = TAB_H - 2 * TAB_IN;
export const TABS_H = TABS_PAD + TAB_H + TABS_PAD + 1, TABS_IN = 1 + TABS_SIDE;    // in the card's border

/** The tabs of IDS a card PX wide holds, in order: the last left out first, never one KEPT (the shown one, the ✦);
 * all six from 192 px, so only the open dock's narrowest widths leave any out. @param {number} px
 * @param {string[]} ids @param {(string | null)[]} kept @returns {string[]} */
export function tabFit(px, ids, kept) {
  const free = ids.filter((id) => !kept.includes(id));
  const room = Math.floor((px - 2 * TABS_IN + TAB_GAP) / (TAB_H + TAB_GAP));
  const gone = new Set(free.slice(Math.max(0, room - (ids.length - free.length))));
  return ids.filter((id) => !gone.has(id));
}

/** @typedef {{ root: string | null, github: string | null, changed: number }} Told */

/** The repository at HERE ({cwd, on}) as the row and the rail show it: its root, its name on GitHub, its changed files;
 * ASK's top, status, github look there (git, core/git.py), KNOWN keeps each one's GitHub answer.
 * @param {any} here @param {any} ask @param {Map<string, string | null>} known @returns {Promise<Told>} */
export async function repoTold(here, ask, known) {
  const root = here.cwd ? await ask.top(here.cwd, here.on) : null;
  if (!root) return { root: null, github: null, changed: 0 };
  const status = await ask.status(root, here.on), key = `${here.on ?? ""}:${root}`;
  if (!known.has(key)) known.set(key, (await ask.github(root, here.on)) || null);
  return { root, github: known.get(key) ?? null,
    changed: (status?.staged?.length ?? 0) + (status?.changes?.length ?? 0) };
}

/** The commands that put layout ROOT's stack on shownView() (Issues off GitHub: another meanwhile).
 * @param {any} root @param {boolean} github @param {string | null} [chosen] @returns {[string, any][]} */
export function panelsFollow(root, github, chosen = null) {
  const want = shownView(root, github, chosen), active = find(root, DOCK)?.active;
  if (active === CHATS_BLOCK && starShown(root)) return [];  // the Chats list over the view, till it closes or hides
  return want && want !== active ? [["layout.select", { stack: DOCK, child: want }]] : [];
}

/** A view's button or key in layout ROOT: PANEL shown (hidden in More's menu: shown again; the Chats list: in its
 * place), the dock too (KEPT px wide, BOTTOM); none where it can't (GITHUB). @param {any} root @param {string} panel
 * @param {{ github?: boolean, kept?: number, bottom?: Bottom }} [how] @returns {[string, any][]} */
export function pickCommands(root, panel, { github = false, kept = undefined, bottom = undefined } = {}) {
  if (!VIEWS_APP.includes(panel) || !available(panel, github) || !find(root, panel) || !find(root, PANEL)) return [];
  const after = JSON.parse(JSON.stringify(root));
  if (find(after, DOCK)?.active === CHATS_BLOCK) find(after, DOCK).active = null;
  /** @type {[string, any][]} */
  const commands = [];
  if (find(after, panel).hidden) {
    commands.push(["layout.show", { id: panel }]);
    find(after, panel).hidden = false;
  }
  commands.push(...panelsFollow(after, github, panel));
  return find(after, PANEL).hidden || panelRailed(after) ? [...commands, ...railOpen(after, kept, bottom)] : commands;
}

/** More's views, as the TUI's: each with its ✓ while shown (ON), Issues on GitHub only; the last one shown can't be
 * unchecked (OFF); then Chats, its ✓ while the ✦ is on the row, never that last one. @param {any} root
 * @param {boolean} github */
export function panelChoices(root, github) {
  const shown = shownPanels(root, github);
  const views = VIEWS_APP.filter((panel) => available(panel, github) && find(root, panel))
    .map((panel) => ({ panel, label: PANEL_NAMES[panel], on: shown.includes(panel),
      off: shown.length === 1 && shown[0] === panel }));
  return find(root, CHATS_BLOCK) ? [...views, { panel: CHATS_BLOCK, label: PANEL_NAMES[CHATS_BLOCK],
    on: starShown(root), off: false }] : views;
}

/** The commands that hide PANEL (a view, or the ✦'s CHATS_BLOCK) from layout ROOT's dock (HIDE) or show it again;
 * hidden, the stack on CHOSEN or another; never the last view. @param {any} root @param {string} panel
 * @param {boolean} hide @param {boolean} github @param {string | null} [chosen] @returns {[string, any][]} */
export function hideCommands(root, panel, hide, github, chosen = null) {
  const last = VIEWS_APP.includes(panel) && !shownPanels(root, github).some((other) => other !== panel);
  if (!find(root, panel) || (hide && last)) return [];
  const after = JSON.parse(JSON.stringify(root));
  find(after, panel).hidden = hide;
  return [[hide ? "layout.hide" : "layout.show", { id: panel }], ...panelsFollow(after, github, chosen)];
}

/** The popup mod.open made, if this copy (PROPS) is it: the mod's own popups name their part.
 * @param {any} props @returns {string | null} */
export const launcher = (props) => (props?.overlay && !props.part ? props.overlay : null);

/** Layout ROOT's right panel's width in px, or null. @param {any} root @returns {number | null} */
export const panelPx = (root) => find(root, PANEL)?.size?.px ?? null;

/** Whether layout ROOT's right panel is its rail: narrower than a sidebar's rail starts. @param {any} root */
export const panelRailed = (root) => (panelPx(root) ?? Infinity) < RAIL_BELOW;

/** @typedef {{ shown: boolean, px: number }} Bottom the tab's terminal: shown or not (under the centre and at the
 * dock's foot alike), its height under the centre */

/** The commands that make ROOT's right panel show what its width says, a drag's too (its width once let go: dockRest):
 * its rail's block and the tab's terminal under the centre (none in the tab: hidden), or its card and the terminal at
 * its foot, the terminal as BOTTOM says; nothing while hidden. @param {any} root @param {Bottom} [bottom] */
export function railFollow(root, { shown, px } = { shown: true, px: BOTTOM_PX }) {
  const panel = find(root, PANEL);
  if (!panel || panel.hidden) return [];
  const railed = panelRailed(root), room = Boolean(find(root, CENTER)) && activeTerminal(root) !== null;
  const bottom = { shown: shown && (!railed || room), px };        // under the centre, no stand-in taking its room
  const moved = placeTerminals(root, railed ? "bottom" : "dock", bottom);
  /** @type {[string, any][]} */
  const set = moved.changed ? [["layout.set", { layout: moved.tree }],
    ["layout.resize", { id: TERMINALS, ...(railed ? { px: bottom.px } : { weight: TERMINALS_WEIGHT }) }]] : [];
  /** @type {[string, boolean][]} */
  const blocks = [[DOCK, !railed], [TERMINALS, bottom.shown], [RAIL_BLOCK, railed]];
  return [...set, ...blocks.filter(([id, on]) => find(root, id) && (!find(root, id).hidden !== on
    || (moved.changed && id === TERMINALS)))         // moved: said again, over what the app kept of it
    .map(([id, on]) => /** @type {[string, any]} */ ([on ? "layout.show" : "layout.hide", { id }]))];
}

/** Where ROOT's dock comes to rest once let go (restWidth: FROM px last, KEPT «'s width): its width, whether open, the
 * commands that put it there, its blocks and terminal following (BOTTOM); hidden, as it is. @param {any} root
 * @param {number | null} from @param {number | undefined} kept @param {Bottom} [bottom] */
export function dockRest(root, from, kept, bottom = undefined) {
  const px = panelPx(root), to = panelShown(root) ? restWidth(px, from, RAIL, kept ?? PANEL_PX) : null, at = to ?? px;
  return { to: at, open: at !== null && at >= RAIL_BELOW,
    commands: to === null ? [] : panelAt(root, to, [["layout.resize", { id: PANEL, px: to }]], bottom) };
}

// the tab's terminal while the dock is its rail: under the tab, in the centre's column (CENTER), as VS Code's panel,
// BOTTOM_PX high at first, then as dragged; open, back at the dock's foot; the rail's Terminal and More's show and hide
// it (bottomToggle)
export const CENTER = "fold-center", BOTTOM_PX = 240, TERMINALS_WEIGHT = 2;

/** Where layout ROOT has the tab's terminals: under the centre ("bottom") or at the dock's foot. @param {any} root */
export const terminalsAt = (root) => ((find(root, CENTER)?.children ?? []).some((/** @type {any} */ c) =>
  c.id === TERMINALS) ? "bottom" : "dock");

/** The terminal's height under the centre, as dragged; null at the dock's foot. @param {any} root
 * @returns {number | null} */
export const bottomPx = (root) => (terminalsAt(root) === "bottom" ? find(root, TERMINALS)?.size?.px ?? null : null);

/** Whether the tab's terminal shows, under the centre or at the dock's foot. @param {any} root */
export const bottomShown = (root) => Boolean(find(root, TERMINALS)) && !find(root, TERMINALS).hidden;

/** ROOT with its terminals' stack moved WHERE, SHOWN or not: under the tab (PX high) or back after the dock's views (as
 * the layout has it); a copy, and whether it moved. @param {any} root @param {"bottom" | "dock"} where
 * @param {Partial<Bottom>} [bottom] */
export function placeTerminals(root, where, { shown = true, px = BOTTOM_PX } = {}) {
  const there = terminalsAt(root) === where || !find(root, CENTER) || !find(root, TERMINALS);
  if (there) return { tree: root, changed: false };
  const copy = JSON.parse(JSON.stringify(root)), from = find(copy, where === "bottom" ? PANEL : CENTER);
  const stack = from.children.find((/** @type {any} */ c) => c.id === TERMINALS);
  from.children = from.children.filter((/** @type {any} */ c) => c !== stack);
  if (where === "bottom") find(copy, CENTER).children.push(Object.assign(stack, { size: { px }, hidden: !shown }));
  else {
    const panel = find(copy, PANEL), at = panel.children.findIndex((/** @type {any} */ c) => c.id === DOCK) + 1;
    panel.children.splice(at, 0, Object.assign(stack, { size: { weight: TERMINALS_WEIGHT }, hidden: !shown }));
  }
  return { tree: copy, changed: true };
}

/** The rail's Terminal or More's pressed: the tab's terminal hidden or shown where it stands (under the centre, at the
 * dock's foot), and the choice (SHOWN) kept for both; nothing while none can stand under the centre.
 * @param {any} root */
export function bottomToggle(root) {
  if (!find(root, TERMINALS) || (terminalsAt(root) === "bottom" && activeTerminal(root) === null)) {
    return { commands: /** @type {[string, any][]} */ ([]), shown: null };
  }
  const shown = bottomShown(root);
  return { commands: /** @type {[string, any][]} */ ([[shown ? "layout.hide" : "layout.show", { id: TERMINALS }]]),
    shown: !shown };
}

export const NO_TERMINAL = "No terminal in this tab";      // why the rail's Terminal and More's can't, their tip

/** More's line after the views, the TUI's: Close terminal while the tab's terminal shows, else Show terminal, no
 * check (not a view); off while it can't (bottomToggle's). @param {any} root */
export function terminalChoice(root) {
  const off = bottomToggle(root).shown === null;
  return { label: bottomShown(root) ? "Close terminal" : "Show terminal", off, ...(off ? { tip: NO_TERMINAL } : {}) };
}

/** COMMANDS, then what ROOT's right panel, shown PX wide, has to show (BOTTOM: its terminal's).
 * @param {any} root @param {number} px @param {[string, any][]} commands @param {Bottom} [bottom] */
function panelAt(root, px, commands, bottom = undefined) {
  const after = JSON.parse(JSON.stringify(root));
  Object.assign(find(after, PANEL), { hidden: false, size: { px } });
  return [...commands, ...railFollow(after, bottom)];
}

/** ROOT's right panel folded to its rail, its terminal under the centre as BOTTOM says. @param {any} root
 * @param {Bottom} [bottom] */
const railFold = (root, bottom) => panelAt(root, RAIL, [["layout.resize", { id: PANEL, px: RAIL }]], bottom);

/** ROOT's right panel shown open: KEPT px wide (the width it had, else PANEL_PX) when it was a rail, its terminal as
 * BOTTOM says. @param {any} root @param {number | undefined} kept @param {Bottom} [bottom]
 * @returns {[string, any][]} */
function railOpen(root, kept, bottom = undefined) {
  const panel = find(root, PANEL), px = panelRailed(root) ? kept ?? PANEL_PX : panel.size?.px ?? PANEL_PX;
  return panelAt(root, px, [...(panel.hidden ? [/** @type {[string, any]} */ (["layout.show", { id: PANEL }])] : []),
    ["layout.resize", { id: PANEL, px }]], bottom);
}

/** Cmd+Shift+E in layout ROOT, as the TUI's right column: the dock (open or its rail, the terminal at its foot) hidden
 * entirely, or shown again as it was, its blocks following (BOTTOM). @param {any} root @param {Bottom} [bottom]
 * @returns {[string, any][]} */
export function columnToggle(root, bottom = undefined) {
  const panel = find(root, PANEL);
  if (!panel) return [];
  if (!panel.hidden) return [["layout.hide", { id: PANEL }]];
  const after = JSON.parse(JSON.stringify(root));
  find(after, PANEL).hidden = false;
  return [["layout.show", { id: PANEL }], ...railFollow(after, bottom)];
}

/** Cmd+Shift+O in layout ROOT, as the TUI's Restore panels: every view More hid shown again (Issues on GITHUB only),
 * the ✦ too, the dock if hidden, its blocks and terminal following BOTTOM (on its rail, under the tab).
 * @param {any} root @param {boolean} github @param {Bottom} bottom @returns {[string, any][]} */
export function restoreCommands(root, github, bottom) {
  const after = JSON.parse(JSON.stringify(root));
  const ids = [...VIEWS_APP.filter((view) => available(view, github)), CHATS_BLOCK, PANEL]
    .filter((id) => find(after, id)?.hidden);
  for (const id of ids) find(after, id).hidden = false;
  return [...ids.map((id) => /** @type {[string, any]} */ (["layout.show", { id }])), ...railFollow(after, bottom)];
}

/** » / « and Cmd+Option+B in layout ROOT: railToggle's (KEPT, BOTTOM), the Chats list in the open dock closed first,
 * the view CHOSEN back (GITHUB's): a fold never only closes it. @param {any} root @param {boolean} github
 * @param {string | null} chosen @param {number | undefined} kept @param {Bottom} [bottom] @returns {[string, any][]} */
export function foldCommands(root, github, chosen, kept, bottom = undefined) {
  return [...(chatsListed(root) ? chatsToggle(root, github, chosen) : []), ...railToggle(root, kept, bottom)];
}

/** The commands of the tab bar's » / «: an open right panel folded to its rail, else opened (KEPT px wide when it was
 * a rail); its terminal as BOTTOM says. @param {any} root @param {number | undefined} kept @param {Bottom} [bottom] */
export function railToggle(root, kept, bottom = undefined) {
  const panel = find(root, PANEL);
  if (!panel) return [];
  return !panel.hidden && !panelRailed(root) ? railFold(root, bottom) : railOpen(root, kept, bottom);
}

/** The stack under the panel's views showing the focused tab's own terminal, as the TUI's right column does; its
 * stand-in shows until a tab's terminal is there, its header names the one shown. */
export const TERMINALS = "fold-terminals";
const PREFIX = "fold-terminal-", NONE = "fold-terminal-none";

/** The layout id of TAB's terminal in that stack. @param {string} tab */
export const terminalId = (tab) => PREFIX + tab.toLowerCase().replace(/[^a-z0-9-]+/g, "-");

/** The tab's terminal the layout ROOT's stack shows (its address), for the rail's float; null while its stand-in shows.
 * @param {any} root @returns {string | null} */
export function activeTerminal(root) {
  const stack = find(root, TERMINALS), shown = stack?.children?.find((c) => c.id === stack.active);
  return typeof shown?.content?.terminal === "string" ? shown.content.terminal : null;
}

/** A terminal's machine, from its address (`lab/t7`): null for this computer's. @param {string} address */
export const machineOf = (address) => (address.includes("/") ? address.split("/")[0] : null);

/** The space among SPACES (the app's) whose folder is FOLDER on MACHINE ("" or null: this computer), or null: a
 * folder has one space on a machine, so opening it again switches there. @param {any[]} spaces
 * @param {string | null | undefined} machine @param {string} folder */
export function spaceAt(spaces, machine, folder) {
  const bare = (/** @type {string} */ path) => path.replace(/(.)\/+$/, "$1");
  return (folder && spaces.find((s) => (s.machine ?? null) === (machine || null) && s.folder
    && bare(s.folder) === bare(folder))) || null;
}

/** TREE (a layout) with TAB's terminal, at ADDRESS, in the TERMINALS stack (which draws its frame): a copy, and
 * whether it differs from TREE (else nothing to write).
 * @param {any} tree @param {string} tab @param {string} address */
export function withTerminal(tree, tab, address) {
  const copy = JSON.parse(JSON.stringify(tree)), stack = find(copy, TERMINALS), id = terminalId(tab);
  const child = stack?.children?.find((c) => c.id === id);
  if (!stack || child?.content?.terminal === address) return { tree, changed: false };
  if (child) child.content = { terminal: address };
  else stack.children.push({ id, type: "block", content: { terminal: address } });
  return { tree: copy, changed: true };
}

/** TREE without the terminals of tabs not in LIVE (tab ids) whose machine is in REACHABLE (null: this computer): a
 * copy, and the ids taken out. A machine away lists no tabs, so its terminals wait for it.
 * @param {any} tree @param {string[]} live @param {Set<string | null>} reachable */
export function withoutTabs(tree, live, reachable) {
  const keep = new Set(live.map(terminalId)), copy = JSON.parse(JSON.stringify(tree)), stack = find(copy, TERMINALS);
  const gone = (stack?.children ?? []).filter((c) => c.id.startsWith(PREFIX) && c.id !== NONE && !keep.has(c.id) &&
    reachable.has(machineOf(String(c.content?.terminal ?? "")))).map((c) => c.id);
  if (!gone.length) return { tree, gone };
  stack.children = stack.children.filter((c) => !gone.includes(c.id));
  if (gone.includes(stack.active)) stack.active = NONE;
  return { tree: copy, gone };
}

/** The terminals started for a tab beside the one its block shows (the mod reloaded while one started), to end: only
 * while that one is live, as a terminal replacing an ended one is not in the block yet.
 * @param {any} tree @param {{ address: string, tab: string, live: boolean }[]} labelled */
export function strays(tree, labelled) {
  const shows = new Map((find(tree, TERMINALS)?.children ?? []).map((c) => [c.id, c.content?.terminal]));
  const live = new Set(labelled.filter((t) => t.live).map((t) => t.address));
  return labelled.filter((t) => {
    const shown = shows.get(terminalId(t.tab));
    return t.live && shown && shown !== t.address && live.has(shown);
  }).map((t) => t.address);
}

/** A chat's agent's label: its chat tab's id. A tab closing leaves it running (the app quitting closes tabs too, and
 * they come back), so it ends once its tab is gone. */
export const CHAT_TAB = "herdr-fold.chat-tab";
export const CHAT_LABEL = "herdr-fold.chat";       // the session it is in now
export const CHAT_ID = "herdr-fold.chat-id";       // the chat's own id, by which it is found again: its session changes
export const CHAT_TABS = "herdr-fold.chat-tabs";   // shared: each chat's tab by its id, kept from its first draw

/** The id of the chat whose agent has LABELS (one an older version started: its session); null: no chat's.
 * @param {Record<string, string> | undefined} labels @returns {string | null} */
export const chatIdOf = (labels) => labels?.[CHAT_ID] ?? labels?.[CHAT_LABEL] ?? null;

/** The chat ID's tab, a copy drawn anew too (the mod reloaded): KEPT's (CHAT_TABS), its live agent's (TERMINALS'),
 * else FOCUSED (tab.new shows it); a tab with a herdr-fold view (PANES) no other chat holds. @param {string} id
 * @param {unknown} kept @param {any[]} terminals @param {string | null} focused @param {any[]} panes */
export function chatTabOf(id, kept, terminals, focused, panes) {
  const tabs = /** @type {Record<string, string>} */ (kept && typeof kept === "object" ? kept : {});
  const agents = terminals.filter((t) => t.state === "live" && t.labels?.[CHAT_TAB]);
  const labelled = agents.find((t) => chatIdOf(t.labels) === id)?.labels[CHAT_TAB];
  const taken = new Set([...Object.entries(tabs).filter(([chat]) => chat !== id).map(([, tab]) => tab),
    ...agents.filter((t) => chatIdOf(t.labels) !== id).map((t) => t.labels[CHAT_TAB])]);
  return [tabs[id], labelled, focused].find((tab) => holdsView(tab, panes)
    && (tab === tabs[id] || !taken.has(tab))) ?? null;
}

/** KEPT (CHAT_TABS) with the chat ID's TAB (null: none), the tabs no longer among TABS (ids) dropped; none listed (the
 * app starting) drops none. @param {unknown} kept @param {string} id @param {string | null} tab
 * @param {string[]} tabs @returns {Record<string, string>} */
export function keepChatTab(kept, id, tab, tabs) {
  const was = Object.entries(kept && typeof kept === "object" ? kept : {});
  return Object.fromEntries([...was.filter(([chat, t]) => chat !== id && (!tabs.length || tabs.includes(t))),
    ...(tab ? [[id, tab]] : [])]);
}

// a chat waiting on you, in herdr-fold's own signals: its tab, its space's row, the ✦'s count, Chats, sound, toast
export const CHAT_WAITS = "herdr-fold.chat-waits";      // shared: each chat waiting on you, by its tab
export const WAY_OUT = 2000;     // ms an agent asks in its own terminal, no card coming, before the chat says so

/** How a chat waits on you at NOW: "request" while its card asks (PENDING), "terminal" once its agent has asked in its
 * own terminal (since BLOCKED, no card) for WAY_OUT ms, else null. @param {any} pending
 * @param {number | null} blocked @param {number} now */
export const chatWait = (pending, blocked, now) => (pending ? "request"
  : blocked !== null && now - blocked >= WAY_OUT ? "terminal" : null);

/** KEPT (CHAT_WAITS) with TAB's WAIT ({space, address, since}; null: gone), the chats whose agent is not LIVE any more
 * dropped. @param {any} kept @param {string} tab @param {any} wait @param {Set<string>} live */
export function keepWait(kept, tab, wait, live) {
  const next = Object.fromEntries(Object.entries(kept ?? {}).filter(([at, w]) => at !== tab && live.has(w?.address)));
  return wait ? { ...next, [tab]: wait } : next;
}

/** The chats waiting in KEPT (CHAT_WAITS) whose agent still runs among TERMINALS (the app's): the tabs of those that
 * ask you (blocked) and their agents, each space's longest wait (since when; one done and not seen yet too), and every
 * one with its tab (Waiting for you's LIST). @param {any} kept @param {any[]} terminals */
export function waiting(kept, terminals) {
  const live = new Set(terminals.filter((t) => t.state === "live").map((t) => t.address));
  const found = Object.entries(kept ?? {}).filter(([, w]) => live.has(w?.address));
  const asks = found.filter(([, w]) => !w.done);
  /** @type {Record<string, number>} */
  const spaces = {};
  for (const [, w] of found) spaces[w.space] = Math.min(spaces[w.space] ?? Infinity, w.since);
  return { tabs: new Set(asks.map(([tab]) => tab)), spaces, agents: new Set(asks.map(([, w]) => w.address)),
    list: found.map(([tab, w]) => ({ ...w, tab })) };
}

/** The chat tabs' agents among TERMINALS as core/chats.py takes herdr's (coreAgents'): each by its session and its
 * program (Claude or Codex; Claude until it says), blocked while its chat waits on you (WAITING: their addresses), else
 * as it says. @param {any[]} terminals @param {Set<string>} waiting */
export const chatAgents = (terminals, waiting) => terminals
  .filter((t) => t.state === "live" && t.labels?.[CHAT_TAB] && t.labels?.[CHAT_LABEL])
  .map((t) => ({ agent: t.program?.key === "codex" ? "codex" : "claude",
    agent_status: waiting.has(t.address) ? "blocked" : t.status ?? "idle",
    pane_id: t.address, agent_session: { value: t.labels[CHAT_LABEL] } }));

/** The statuses the status bar counts: the agents in panes (AGENTS, the app's) and the chat tabs' among TERMINALS
 * (chatAgents', WAITING: their addresses while their chat waits on you). @param {any[]} agents
 * @param {any[]} terminals @param {Set<string>} waiting */
export const barStatuses = (agents, terminals, waiting) => [...agents.map((a) => a.status),
  ...chatAgents(terminals, waiting).map((a) => a.agent_status)];

const URGENCY = ["blocked", "done", "working", "idle"];      // as the app orders a space's agents

/** SPACE's state, its most urgent agent's: what the app says of its panes (SpaceInfo.status) and its chats' agents,
 * terminals with no pane among TERMINALS (WAITING: the tabs of the chats waiting on you); null: no agent.
 * @param {any} space @param {any[]} terminals @param {Set<string>} waiting */
export function spaceStatus(space, terminals, waiting) {
  const tabs = new Set((space.tabs ?? []).map((/** @type {any} */ tab) => tab.id));
  const states = [space.status, ...terminals.filter((t) => t.state === "live" && tabs.has(t.labels?.[CHAT_TAB]))
    .map((t) => (waiting.has(t.labels[CHAT_TAB]) ? "blocked" : t.status))];
  return URGENCY.find((state) => states.includes(state)) ?? null;
}

/** The live chat agents among TERMINALS (the app's) whose tab is no longer among TABS (ids), to end.
 * @param {any[]} terminals @param {string[]} tabs */
export const orphanChats = (terminals, tabs) => terminals
  .filter((t) => t.state === "live" && t.labels?.[CHAT_TAB] && !tabs.includes(t.labels[CHAT_TAB]))
  .map((t) => t.address);

// core/'s code runs where the repository is, isolated (a module there, a json.py, is never imported for Python's)
// and in UTF-8 on every system; BINARY: python3, or the Python a Windows machine's python.ps1 names
/** @param {string} binary @returns {string[]} */
export const pythonCommand = (binary) => [binary, "-X", "utf8", "-I", "-c"];

/** core/'s SOURCE with ARGS in the background (core/job.py): prepare makes its folder; start, hc's arguments, runs it
 * in a core terminal, which outlives the 30 s an exec may take; poll answers 3, 0 or 4; clear removes the folder.
 * @param {string} binary @param {string} source @param {string[]} args @param {number} [keep] */
export function background(binary, source, args, keep = 600) {
  /** @param {string[]} rest */
  const job = (...rest) => [...pythonCommand(binary), JOB, ...rest];
  return {
    prepare: job("prepare", source),
    /** @param {string} folder @param {string} root @param {string | null} on */
    start: (folder, root, on) => ["run", "--bg", "--json", "--no-parent", "--rm", ...(on ? ["--on", on] : []),
      "--cwd", root, "--", ...job("run", folder, String(keep), ...args)],
    /** @param {string} folder */
    poll: (folder) => job("poll", folder),
    /** @param {string} folder */
    clear: (folder) => job("clear", folder),
  };
}

/** The question before a commit of PATHS, staged files named like secrets (core/commit_message.py), or null.
 * @param {string[]} paths */
export function secretQuestion(paths) {
  const names = paths.map((path) => path.split("/").pop());
  if (!names.length) return null;
  const shown = names.slice(0, 3).join(", ") + (names.length > 3 ? ` and ${names.length - 3} more` : "");
  return names.length === 1 ? `${shown} looks like a secret. Commit it anyway?`
    : `${shown} look like secrets. Commit them anyway?`;
}

/** The commit message writer's answer (core/commit_message.py): the message to fill in, a line to show beside it.
 * @param {{ message: string | null, note: string | null, secret_looking: string[], files?: string[] }} answer */
export function written(answer) {
  if (answer.message) {
    const secrets = answer.secret_looking ?? [];
    const note = secrets.length ? `Staged, named like a secret: ${secrets.join(", ")}` : null;
    return { message: answer.message, note };
  }
  if (!answer.files?.length) return { message: null, note: "Nothing to commit" };
  return { message: null, note: `No message: ${answer.note}` };
}

/** The reopened chats KEPT ({terminal: id}) whose agents still run (LIVE, their terminals); all of them while
 * none is known (the app starting, its core reconnecting): never forgotten for a moment's empty list.
 * @param {Record<string, string>} kept @param {Set<string>} live */
export function stillResumed(kept, live) {
  return live.size ? Object.fromEntries(Object.entries(kept).filter(([terminal]) => live.has(terminal))) : { ...kept };
}

/** The message field on a change of space: FROM's MESSAGE kept in DRAFTS (an empty one forgotten), TO's own given
 * back and taken out ("" for one without). @param {Map<string, string>} drafts @param {string | null} from
 * @param {string} to @param {string} message */
export function swapDraft(drafts, from, to, message) {
  if (from !== null && message.trim()) drafts.set(from, message);
  else if (from !== null) drafts.delete(from);
  const back = drafts.get(to) ?? "";
  drafts.delete(to);
  return back;
}

/** PATH's extension, lowercase with its dot; "" without one. @param {string} path */
function extension(path) {
  const dot = path.lastIndexOf("."), name = path.lastIndexOf("/") + 1;
  return dot > name ? path.slice(dot).toLowerCase() : "";
}

/** PATH's kind by its extension, as core/filekinds.py has it: image, pdf, html, svg, audio or video, else null.
 * @param {string} path */
export function mediaKind(path) {
  return /** @type {Record<string, string>} */ (MEDIA_KINDS)[extension(path)] ?? null;
}

/** A clip's time as a player says it: 0:07, 1:05:09. @param {number} seconds */
export function clipTime(seconds) {
  const whole = Math.max(0, Math.floor(seconds)), [h, m, s] = [Math.floor(whole / 3600), Math.floor(whole / 60) % 60,
    whole % 60];
  return `${h ? `${h}:${String(m).padStart(2, "0")}` : m}:${String(s).padStart(2, "0")}`;
}

/** Where Open in … opens PATH on PLATFORM (window()'s), as core/media.py's opener(): audio and video in the player,
 * the browser, or on a Mac Preview for a picture no browser shows (a browser would only download a PSD or an EXR). */
export function opener(path, platform) {
  if (["audio", "video"].includes(mediaKind(path) ?? "")) return "Player";
  return platform === "macos" && !MEDIA_WEB.includes(extension(path)) ? "Preview" : "Browser";
}

/** A changed picture's sides, as VS Code's image diff: the last commit's and the file's (HEAD, Working Tree), each
 * [its caption with its own pixels, it]; a new one's after alone, a deleted one's before alone.
 * @param {{ before: any, after: any }} change @returns {[string, any][]} */
export function changeSides({ before, after }) {
  return /** @type {[string, any][]} */ ([["HEAD", before], ["Working Tree", after]].filter(([, side]) => side)
    .map(([label, side]) => [side.pixels ? `${label} · ${side.pixels[0]} × ${side.pixels[1]}` : label, side]));
}

/** Whether WHAT, the preview's, opens in the browser: a page, a PDF or a picture, a file on this Mac.
 * @param {{ kind: string, path: string, on?: string | null } | null} what */
export function browsable(what) {
  return what?.kind === "file" && !what.on && mediaKind(what.path) !== null;
}

const MARKDOWN = [".md", ".markdown"];
/** The editor's language by a file's extension; another is plain text. */
const LANGUAGES = /** @type {Record<string, string>} */ ({ ".json": "json", ".jsonc": "json", ".toml": "toml",
  ".yaml": "yaml", ".yml": "yaml", ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
  ".jsx": "javascript", ".ts": "typescript", ".tsx": "tsx", ".py": "python", ".rs": "rust", ".go": "go",
  ".sh": "bash", ".bash": "bash", ".zsh": "bash", ".md": "markdown", ".markdown": "markdown", ".html": "html",
  ".htm": "html", ".svg": "html", ".css": "css", ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp", ".java": "java",
  ".rb": "ruby", ".swift": "swift", ".sql": "sql", ".lua": "lua", ".zig": "zig" });
export const FOUND_MOST = 9999;    // a find's matches counted at most (the count says "9999+")

/** Whether PATH opens in an editor tab of its own: text, nothing the preview draws (a picture, a PDF, a page, an SVG,
 * Markdown, each with its code a view away). @param {string} path */
export const editsInTab = (path) => mediaKind(path) === null && !MARKDOWN.includes(extension(path));

/** Whether PATH is Markdown, which the preview draws. @param {string} path */
export const markdownFile = (path) => MARKDOWN.includes(extension(path));

/** PATH's language for the editor, by its extension. @param {string} path */
export const editorLanguage = (path) => LANGUAGES[extension(path)] ?? "text";

/** TEXT's indent as its lines have it: tabs where more lines start with one than with spaces, else the fewest
 * spaces an indented line has (2 to 8), 2 without any. @param {string} text */
export function indentOf(text) {
  const starts = text.split("\n", 2000).map((line) => /^(\t+| +)\S/.exec(line)?.[1] ?? "").filter(Boolean);
  const tabs = starts.filter((start) => start[0] === "\t").length;
  const spaces = starts.filter((start) => start[0] === " ").map((start) => start.length).filter((n) => n > 1);
  return { size: Math.min(8, Math.max(2, spaces.length ? Math.min(...spaces) : 2)), hard: tabs > spaces.length };
}

/** TEXT as it is written over DISK (the file's text as read): CRLF throughout where the file had it, as a line typed
 * comes in as LF. @param {string} text @param {string | null} disk */
export const withEnds = (text, disk) => (disk?.includes("\r\n") ? text.replace(/\r?\n/g, "\r\n") : text);

/** QUERY's places in TEXT, case aside, as VS Code's find: [start, end] (UTF-16 offsets), MOST at most.
 * @param {string} text @param {string} query @returns {[number, number][]} */
export function findAll(text, query, most = FOUND_MOST) {
  if (!query) return [];
  const found = /** @type {[number, number][]} */ ([]);
  const pattern = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi");
  for (let hit = pattern.exec(text); hit && found.length < most; hit = pattern.exec(text)) {
    found.push([hit.index, hit.index + hit[0].length]);
  }
  return found;
}

/** The match to go to among MATCHES from the selection's start AT: the first at or after it, or (BACK) the last before
 * it, round past either end; -1 for none. @param {[number, number][]} matches @param {number} at */
export function nextMatch(matches, at, back = false) {
  if (!matches.length) return -1;
  if (back) {
    const after = matches.findIndex(([start]) => start >= at);
    return (after < 0 ? matches.length : after || matches.length) - 1;
  }
  const after = matches.findIndex(([start]) => start >= at);
  return after < 0 ? 0 : after;
}

/** The find bar's count: "2 of 3", "No results" for a query found nowhere. @param {number} at
 * @param {[number, number][]} matches @param {string} query */
export const findCount = (at, matches, query) => (!query ? "" : !matches.length ? "No results"
  : `${at + 1} of ${matches.length}${matches.length >= FOUND_MOST ? "+" : ""}`);

/** A draft's file name for the file at PATH: a hash of it (cyrb53), so the state folder's names hold no path.
 * @param {string} path */
export function draftName(path) {
  let a = 0xdeadbeef, b = 0x41c6ce57;
  for (let i = 0; i < path.length; i++) {
    const ch = path.charCodeAt(i);
    a = Math.imul(a ^ ch, 2654435761);
    b = Math.imul(b ^ ch, 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return `${(4294967296 * (2097151 & b) + (a >>> 0)).toString(16).padStart(14, "0")}.json`;
}

/** SPACE's tab named NAME with herdr-fold in it (PANES, the app's panes()): an editor's, named for its file; or null.
 * @param {{ tabs?: { id: string, name: string }[] } | undefined} space @param {string} name
 * @param {{ tab: string, mod?: string }[]} panes */
export const modTab = (space, name, panes) => space?.tabs?.find((t) => t.name === name &&
  holdsView(t.id, panes))?.id ?? null;

/** The key an editor's unsaved changes are kept under in UNSAVED (shared): the space and its tab's name.
 * @param {string} space @param {string} tab */
export const unsavedKey = (space, tab) => `${space}\t${tab}`;

/** SPACE's tabs with unsaved changes, as UNSAVED (shared: unsavedKey()'s) says: their × a dot.
 * @param {{ id: string, tabs?: { id: string, name: string }[] } | undefined} space
 * @param {Record<string, boolean>} unsaved */
export const unsavedTabs = (space, unsaved) => new Set((space?.tabs ?? [])
  .filter((t) => unsaved[unsavedKey(space?.id ?? "", t.name)]).map((t) => t.id));

/** The projects the Start tab offers: the folders of CHATS (core/chats.py's list), the newest first, each once, at
 * most LIMIT; HOME and a folder above it left out (an agent works in a project, never there).
 * @param {{ folder: string, time: number }[]} chats @param {string} home @returns {string[]} */
export function recentProjects(chats, home, limit = 6) {
  const out = (/** @type {string} */ f) => f === "/" || f === home || home.startsWith(`${f}/`);
  const found = [];
  for (const chat of [...chats].sort((a, b) => b.time - a.time)) {
    const folder = String(chat.folder ?? "").replace(/(.)\/+$/, "$1");
    if (folder.startsWith("/") && !out(folder) && !found.includes(folder)) found.push(folder);
    if (found.length === limit) break;
  }
  return found;
}

/** FOLDER as the Start tab says it: under HOME as ~/…. @param {string} folder @param {string} home */
export const homeShort = (folder, home) => folder.startsWith(`${home}/`) ? `~${folder.slice(home.length)}` : folder;
