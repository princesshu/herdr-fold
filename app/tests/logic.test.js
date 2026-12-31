// @ts-check
// Tests for the mod's logic that needs no window: node --test in app/ (tests/test_app.py runs them, Node there).
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { accountEnv, afterCommit, background, branchLabel, changeColor, changeName, commitMode, commitRows, chatChoices,
  chatRows, chatsAsked, coreAgents, coreSpaces, deleteOff, groupPlace, stillLeaving, withoutLeaving,
  diffRows, firstChange, excerpt, fileRows, floatHeight, folderIcon, foldedSections, foldedWidth,
  issueAgent, lastLine, launcher, letter, machineOf, marked, MODES, PANEL, panelShown, previewName,
  previewTab, priorityBar, priorityColor, pushOffer, pythonCommand, railed, resumeArgv, rowActions, safeMarkdown, said,
  searchRows, searchSummary, secretQuestion, shownView, strays, syncLabel, tabLabel, TALL, terminalId, TERMINALS,
  spaceTip, withoutTabs, withTerminal, written, waited, nextWaits, toggleUnread, spaceWaits, placeLabel, nested,
  folderKey, folderName, tabToClose, atHome, homeAsked, homeFirst, homeId, homesEmpty, homesSeen, homeSpace,
  withHomes, HOME_NAME,
  spaceLabel, spaceColor, placeKey, spaceColors, avatarFill, listBody, listHeight, rowHeight, panelRailed,
  railFollow, railToggle, RAIL, RAIL_BLOCK,
  PANEL_PX, activeTerminal, hovering, tabRows, titleSide, fieldWidth, FIELD, FIELD_LEAST, paletteKey, toggleRoom,
  keyNames, keyWord, paletteEntries, entryKey, palettePlace, PALETTE_NAMED, PALETTE_GROUPS, PALETTE_OWNED,
  mediaKind, clipTime, aboutState, stacks, swapDraft,
  browsable, opener, changeSides, fileIcon, stillResumed, CHAT_TAB, orphanChats, menuPlace, menuHeight, VIEWS_APP,
  CHATS_BLOCK, BADGE, badgeSpot, DOCK, TAB_GAP, TAB_H, TAB_ICON, TAB_IN, TABS_H, TABS_IN, TABS_PAD, TABS_SIDE,
  RAIL_BELOW, shownPanels, panelsFollow, pickCommands, panelChoices, hideCommands, PAD, waitingChats, shortCount,
  changeRows, splitPath, stuckSection, starShown,
  chosenFor, keepChosen, chatsListed, chatsToggle, tabFit, repoTold, openIssues, countDue, issuesParts, NOTE_MS, CENTER,
  BOTTOM_PX,
  TERMINALS_WEIGHT, floatMin, floatMax, railFloatPx, keepFloat, dragPx, FLOAT_GRIP, restWidth, UNFOLD, SETTLE, dockRest,
  sidebarRest,
  sidebarRail, SIDEBAR_PX, sidebarFollow, sidebarToggle, floatStale, floating, floatX, floatTop, FLOAT_GAP, restAt,
  pressCloses, foldCommands, fitFloatPx,
  terminalsAt, bottomPx, bottomShown, placeTerminals, bottomToggle, terminalChoice, NO_TERMINAL, find, CHAT_LABEL,
  CHAT_ID, chatIdOf, chatWait, keepWait, WAY_OUT, chatTabOf, keepChatTab,
  waiting, chatAgents, updateNotice, ABOUT, aboutHeight, licenseOf, aboutTargets, agentsSaid, barStatuses, spaceAt,
  spaceStatus,
  updateReady, SETTINGS,
  SECTIONS, APP_SECTIONS, settingsSection, sectionStep, settingsTargets, columnToggle, restoreCommands, keyMenuBounds,
  themeChoices, layoutToast, soundsFor, NOTE_SWITCHES, switchOn, noteShown, modTab, unsavedKey, unsavedTabs,
  editsInTab, markdownFile,
  editorLanguage, indentOf, withEnds, findAll, nextMatch, findCount, FOUND_MOST, draftName, commentAt, reviewReady,
  primaryLit, loginColor, recentProjects, homeShort, networkLook, agentPicture, noRepository }
  from "../mods/herdr-fold/logic.js";
import { format } from "../mods/herdr-fold/timeline.js";
import { MARK, NETWORKS } from "../mods/herdr-fold/icons.js";

test("a tab nobody named after its program, an agent's first, else Terminal; an agent's icon; zoomed marked", () => {
  const space = { tabs: [{ id: "t1", name: "1", named: false, active: true, status: "working" },
    { id: "t2", name: "2", named: false }, { id: "t3", name: "notes", named: true, zoomed: true, status: "done" }] };
  const panes = [{ tab: "t1", program: { name: "zsh" } }, { tab: "t1", program: { name: "Claude", agent: true,
    icon: "claude.svg", tint: true } }, { tab: "t3", program: { name: "vim", icon: "vim.png" } }];
  assert.deepEqual(tabRows(space, panes), [
    { id: "t1", name: "Claude", active: true, status: "working", icon: "claude.svg", tint: true, unsaved: false },
    { id: "t2", name: "Terminal", active: false, status: null, icon: null, tint: false, unsaved: false },
    { id: "t3", name: "notes Z", active: false, status: "done", icon: null, tint: false, unsaved: false }]);
  assert.deepEqual(tabRows(undefined, panes), []);
});

test("a chat tab wears its agent's icon and state, its agent being a terminal with no pane", () => {
  const space = { tabs: [{ id: "t4", name: "Fix the page past the last one", named: true }] };
  const chats = { t4: { status: "working", program: { name: "Claude", agent: true, icon: "claude.svg", tint: true } } };
  assert.deepEqual(tabRows(space, [{ tab: "t4", program: { name: "herdr-fold" } }], chats), [
    { id: "t4", name: "Fix the page past the last one", active: false, status: "working", icon: "claude.svg",
      tint: true, unsaved: false }]);
});

test("an editor's tab: named for its file, herdr-fold its pane; its × a dot while unsaved", () => {
  const space = { id: "s1", tabs: [{ id: "t1", name: "config/limits.json" }, { id: "t2", name: "README.md" },
    { id: "t3", name: "config/logging.toml" }] };
  const panes = [{ tab: "t1", mod: "herdr-fold" }, { tab: "t2" }, { tab: "t3", mod: "herdr-fold" }];
  assert.equal(modTab(space, "config/limits.json", panes), "t1");
  assert.equal(modTab(space, "README.md", panes), null);                 // a terminal so named is no editor
  const unsaved = { [unsavedKey("s1", "config/limits.json")]: true, [unsavedKey("s2", "config/logging.toml")]: true };
  assert.deepEqual([...unsavedTabs(space, unsaved)], ["t1"]);
  assert.deepEqual(tabRows(space, panes, {}, new Set(), unsavedTabs(space, unsaved)).map((row) => row.unsaved),
    [true, false, false]);
});

test("a text file opens in the editor; what the preview draws stays there, its code a view away", () => {
  assert.deepEqual(["config/limits.json", "pyproject.toml", "Makefile", ".env", "docs/a.png", "docs/p.pdf",
    "docs/pagination.html", "icon.svg", "README.md", "notes.markdown"].map(editsInTab),
  [true, true, true, true, false, false, false, false, false, false]);
  assert.deepEqual(["README.md", "a.MARKDOWN", "a.txt"].map(markdownFile), [true, true, false]);
  assert.deepEqual(["a.json", "b.TOML", "c.py", "Makefile", "d.svg"].map(editorLanguage),
    ["json", "toml", "python", "text", "html"]);
});

test("a file's indent as its lines have it", () => {
  assert.deepEqual(indentOf('{\n  "page": {\n    "size": 25\n  }\n}\n'), { size: 2, hard: false });
  assert.deepEqual(indentOf("def a():\n    return 1\n"), { size: 4, hard: false });
  assert.deepEqual(indentOf("a:\n\tb\n\tc\n"), { size: 2, hard: true });
  assert.deepEqual(indentOf("plain\n"), { size: 2, hard: false });
});

test("a save keeps the file's line ends: a line typed into a CRLF file is written CRLF", () => {
  assert.equal(withEnds("a\r\nb\nc\n", "a\r\nb\r\n"), "a\r\nb\r\nc\r\n");
  assert.equal(withEnds("a\nb\n", "a\n"), "a\nb\n");
  assert.equal(withEnds("a\nb", null), "a\nb");
});

test("find: case aside, the next match from the cursor and back, round past either end", () => {
  const text = "page 1, Page 2, PAGE 3", matches = findAll(text, "page");
  assert.deepEqual(matches, [[0, 4], [8, 12], [16, 20]]);
  assert.deepEqual(findAll("a+b a+b", "a+b"), [[0, 3], [4, 7]]);       // the query is text, not a pattern
  assert.deepEqual(findAll(text, ""), []);
  assert.equal(findAll("aaaa", "a", 3).length, 3);
  assert.deepEqual([nextMatch(matches, 0), nextMatch(matches, 5), nextMatch(matches, 17)], [0, 1, 0]);
  assert.deepEqual([nextMatch(matches, 8, true), nextMatch(matches, 0, true), nextMatch(matches, 30, true)],
    [0, 2, 2]);
  assert.equal(nextMatch([], 0), -1);
  assert.deepEqual([findCount(1, matches, "page"), findCount(-1, [], "zz"), findCount(-1, [], "")],
    ["2 of 3", "No results", ""]);
  assert.equal(findCount(0, Array(FOUND_MOST).fill([0, 1]), "a"), `1 of ${FOUND_MOST}+`);
});

test("a draft's name is its file's hash, the same for the same path, no path in it", () => {
  const name = draftName("/Users/dev/lumen-api/.env");
  assert.match(name, /^[0-9a-f]{14}\.json$/);
  assert.equal(draftName("/Users/dev/lumen-api/.env"), name);
  assert.notEqual(draftName("/Users/dev/lumen-api/.env.local"), name);
});

test("an SVG's or a page's code goes above its picture as chosen, else where the room is taller than wide", () => {
  assert.equal(stacks(null, { width: 800, height: 600 }), false);
  assert.equal(stacks(null, { width: 400, height: 900 }), true);
  assert.equal(stacks(true, { width: 800, height: 600 }), true);
  assert.equal(stacks(false, { width: 400, height: 900 }), false);
  assert.equal(stacks(null, null), false);                          // not measured yet: side by side
});

// Settings' About (Panels Task 10): its rows in each state, the update said once
const NOON = Date.UTC(2026, 10, 13, 17, 30) / 1000;                  // a look's time, epoch seconds
const FOUND = { version: "0.3.0", latest: "0.3.0", newer: false, on: true, checked: NOON, error: null, updated: null,
  releases: "https://example.com/releases", how: "git pull in its folder, then ./install.sh" };
const at = (seconds) => `at ${format(new Date(seconds * 1000), "HH:mm")}`;

test("About says up to date and when it looked, or a newer one and how, or checked by hand", () => {
  const now = (NOON + 600) * 1000;                                            // ms, as Date.now()
  const current = aboutState(FOUND, { now });
  assert.deepEqual(current.state, { mark: "ok", title: "Up to date", note: `Checked ${at(NOON)}`, tone: "foreground",
    spin: false });
  assert.deepEqual(current.buttons.map((b) => b.label), ["What's new", "Check now"]);
  assert.equal(current.how, null);
  assert.equal(current.box, true);
  assert.deepEqual(current.credits, [[{ text: "Version 0.3.0" }]]);          // the LICENSE not read yet: no name
  const license = licenseOf(readFileSync(new URL("../mods/herdr-fold/LICENSE", import.meta.url), "utf8"));
  assert.deepEqual(aboutState(FOUND, { now, license }).credits, [[{ text: "Version 0.3.0" }],
    [{ text: `© ${license?.year}` }, { text: String(license?.name), url: license?.url }], [{ text: "MIT License" }]]);
  const newer = aboutState({ ...FOUND, latest: "0.4.0", newer: true }, { now });
  assert.deepEqual([newer.state.mark, newer.state.title, newer.how], ["up", "0.4.0 is out", FOUND.how]);
  assert.deepEqual(newer.buttons[0], { id: "first", label: "Release notes ↗", url: FOUND.releases });
  const earlier = aboutState(FOUND, { now: (NOON + 3 * 86400) * 1000 });
  assert.equal(earlier.state.note, `Checked on ${format(new Date(NOON * 1000), "MMM d")}`);   // another day: the day
  const hand = aboutState({ ...FOUND, on: false, checked: null, latest: null }, { now });
  assert.deepEqual([hand.state.title, hand.state.tone, hand.state.mark, hand.box], ["Checked by hand only", "muted",
    null, false]);
});

test("About says a failed look in the error's color with the last good one, a look under way with a spinner", () => {
  const now = (NOON + 600) * 1000;
  const failed = aboutState({ ...FOUND, error: "GitHub did not answer" }, { now });
  assert.deepEqual(failed.state, { mark: null, title: "Couldn't check", note: `Last checked ${at(NOON)}`,
    tone: "ansi1", spin: false });
  assert.equal(aboutState({ ...FOUND, error: "GitHub did not answer", checked: null }, { now }).state.note,
    "GitHub did not answer");
  assert.equal(aboutState({ ...FOUND, error: "GitHub did not answer", latest: "0.4.0", newer: true }, { now }).how,
    `0.4.0 is out: ${FOUND.how}`);
  const looking = aboutState(FOUND, { now, checking: true });
  assert.deepEqual([looking.state.title, looking.state.spin, looking.state.note], ["Checking for updates…", true, ""]);
  assert.equal(aboutState(null, { now }).state.spin, true);                   // not looked yet: looking
  const none = aboutState({ ...FOUND, version: null, said: "Not installed by herdr-fold's installer here" }, { now });
  assert.deepEqual([none.credits, none.buttons, none.box], [[], [], null]);
  assert.equal(none.state.title, "Not installed by herdr-fold's installer here");          // core's words, the TUI's
});

test("About's author is the mod's LICENSE's holder, a link to their page; the keys step its links and buttons", () => {
  assert.deepEqual(licenseOf("MIT License\n\nCopyright (c) 2026 Ada Lane (https://example.com/ada)\n\nPermission"),
    { kind: "MIT License", year: "2026", name: "Ada Lane", url: "https://example.com/ada" });
  assert.deepEqual(licenseOf("MIT License\n\nCopyright (c) 2025 Ada Lane\n"), { kind: "MIT License", year: "2025",
    name: "Ada Lane", url: null });
  assert.equal(licenseOf("no license here"), null);
  const license = { kind: "MIT License", year: "2026", name: "Ada Lane", url: "https://example.com/ada" };
  const now = NOON * 1000;
  assert.deepEqual(aboutTargets(aboutState(FOUND, { now, license })), ["author", "first", "check", "box", "notices"]);
  assert.deepEqual(aboutTargets(aboutState({ ...FOUND, version: null }, { now, license })), ["author", "notices"]);
  assert.deepEqual(aboutTargets(aboutState(FOUND, { now, license: { ...license, url: null } })),
    ["first", "check", "box", "notices"]);                                     // a name with no page: no link
});

test("Settings keeps one size, 600 × 380: its sections and the Herdr app's beside About's tallest state", () => {
  const now = NOON * 1000, room = SETTINGS.high - SETTINGS.head - 2 * SETTINGS.pad;
  const plain = aboutHeight(aboutState(FOUND, { now })), newer = aboutHeight(aboutState({ ...FOUND, latest: "0.4.0",
    newer: true }, { now }));
  assert.deepEqual([SETTINGS.wide, SETTINGS.high], [600, 380]);
  assert.equal(plain, ABOUT.head + ABOUT.gap + ABOUT.state + ABOUT.gap + ABOUT.box + ABOUT.gap + ABOUT.legal);
  assert.equal(newer - plain, ABOUT.howGap + ABOUT.how);
  assert.ok(newer <= room);                                                 // nothing grows, nothing is cut
  const rows = SECTIONS.length + 1 + APP_SECTIONS.length;                   // Application, their title, a row too
  assert.ok(rows * SETTINGS.row + (rows - 1) * 2 + SETTINGS.apart <= room, "every section in the list");
  for (const more of [{ error: "GitHub did not answer", latest: "0.4.0", newer: true }, { version: null },
    { on: false, checked: null }]) {
    assert.ok(aboutHeight(aboutState({ ...FOUND, ...more }, { now })) <= room);
  }
});

test("Notifications' switches: An agent waits on you on, Sound off until set; the app's sounds follow them", () => {
  assert.deepEqual(Object.entries(NOTE_SWITCHES).map(([id, s]) => [id, s.label, s.by]),
    [["notes", "An agent waits on you", true], ["sound", "Sound", false]]);
  assert.equal(NOTE_SWITCHES.notes.key, "herdr-fold.agent-notes");             // as an earlier version kept it
  assert.match(NOTE_SWITCHES.notes.note, /when an agent in another tab asks or finishes\. Errors always show\.$/);
  assert.equal(NOTE_SWITCHES.sound.note, "A sound with each note: the app's own and a chat's.");
  assert.deepEqual([undefined, null, "on", true, false].map((kept) => switchOn("sound", kept)),
    [false, false, false, true, false]);
  assert.deepEqual([undefined, true, false].map((kept) => switchOn("notes", kept)), [true, true, false]);
  // the app's sounds: off keeps the person's own value to give back; on gives it back (theirs off: still off)
  const settings = JSON.stringify({ zoom: 1, sounds: { enabled: true, done: "a.mp3" } });
  const quiet = /** @type {{ text: string, kept: boolean | null }} */ (soundsFor(settings, false, null));
  assert.deepEqual([JSON.parse(quiet.text).sounds, quiet.kept, JSON.parse(quiet.text).zoom],
    [{ enabled: false, done: "a.mp3" }, true, 1]);
  assert.deepEqual(soundsFor(quiet.text, true, true), { text: `${JSON.stringify(JSON.parse(settings), null, 2)}\n`,
    kept: null });
  assert.equal(JSON.parse(String(soundsFor(quiet.text, true, false)?.text)).sounds.enabled, false);
  assert.deepEqual(soundsFor(null, false, null), { text: `${JSON.stringify({ sounds: { enabled: false } }, null, 2)}\n`,
    kept: true });                                                                  // no file yet: the default on
  // so already, nothing written: an update's first start quiets them once, then the app's own Alerts may turn them on
  assert.equal(soundsFor(quiet.text, false, true), null);
  assert.equal(soundsFor(settings, false, true), null);
  assert.equal(soundsFor(settings, true, null), null);
});

test("Settings opens at the section last looked at, General at first; ↑ ↓ step them, Tab its controls", () => {
  assert.deepEqual(SECTIONS, [["general", "General"], ["notifications", "Notifications"], ["about", "About"]]);
  // the app's own, under Application: each opens the app's Settings there (app.settings' sections), never shown here;
  // Alerts is Notifications' Herdr app alerts
  assert.deepEqual(APP_SECTIONS, [["look", "Look"], ["machines", "Machines"], ["updates", "Updates"],
    ["privacy", "Privacy"]]);
  assert.deepEqual([settingsSection(null), settingsSection("about"), settingsSection("gone"),
    settingsSection("look")], ["general", "about", "general", "general"]);
  assert.deepEqual([sectionStep("general", 1), sectionStep("about", 1), sectionStep("about", -1),
    sectionStep("general", -1)], ["notifications", "about", "notifications", "general"]);
  const about = aboutState(FOUND, { now: NOON * 1000 });
  assert.deepEqual(settingsTargets("general", about), ["opens", "asks"]);
  assert.deepEqual(settingsTargets("notifications", about), ["notes", "sound", "alerts"]);
  assert.deepEqual(settingsTargets("about", about), aboutTargets(about));
});

test("An agent waits on you: off, the layout's toast is herdr-fold's, closing each note; sounds with Sound", () => {
  const layout = `${JSON.stringify({ theme: "herdr-fold", children: [] }, null, 2)}\n`;
  const off = layoutToast(layout, false, "herdr-fold");
  assert.deepEqual(JSON.parse(String(off)), { theme: "herdr-fold", children: [], toast: "herdr-fold" });
  assert.equal(layoutToast(String(off), false, "herdr-fold"), null);                  // so already: nothing written
  assert.equal(layoutToast(String(off), true, "herdr-fold"), layout);                 // on: the app's own toast
  assert.equal(layoutToast(layout, true, "herdr-fold"), null);
  const mine = JSON.stringify({ toast: "my-toast" });
  assert.equal(layoutToast(mine, true, "herdr-fold"), null);                          // another mod's: left alone
  const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  assert.match(source("main.js"), /"level" in shown && !shown\.part[^]*?closeOverlay\(shown\.overlay\)/);
  // errors always show: an error or a warning (notify()'s levels) drawn by herdr-fold's part, as the app's toast
  assert.deepEqual(["error", "warning", "info", "success", undefined].map((level) => noteShown(level)),
    [true, true, false, false, false]);
  assert.match(source("main.js"), /if \(noteShown\(shown\.level\)\) return void \(this\.toast = shown\);/);
  assert.match(source("main.js"), /if \(this\.toast\) return noteToast\(t, this\.toast\);/);
  assert.match(source("main.js"), /followNotes\(\)/);                                // at start: an install rewrote it
  assert.match(source("settings.js"), /soundsFor\(was, soundsOn\(\)/);              // the app's sounds with it
  assert.match(source("settings.js"), /export const soundsOn = \(\) => notesOn\(\) && isOn\("sound"\);/);
  assert.match(source("chat.js"), /if \(!notesOn\(\)\) return;[^]*?if \(soundsOn\(\)\) playSound\("blocked"\);/);
  assert.match(source("settings.js"), /"Herdr app alerts", false, \(\) => this\.appSection\("alerts"\)/);
});

test("one Settings: the sidebar's Settings, open or on its rail, and ⌘, open herdr-fold's; the app's from it", () => {
  const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  const sidebar = source("sidebar.js"), settings = source("settings.js");
  const keys = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"));
  assert.equal(keys["layout:herdr-fold"]["cmd-,"], "herdr-fold.settings");
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  assert.deepEqual(find(root, "sidebar-footer")?.content, { mod: "herdr-fold", props: { part: "footer" } });
  assert.doesNotMatch(JSON.stringify(root), /workspace-chrome/);                // the app's footer ran app.settings
  assert.doesNotMatch(sidebar, /app\.settings/);
  assert.match(sidebar, /\["settings", "settings", "Settings…",\s*\(\) => openSettings\(\)\]/);
  assert.match(sidebar, /\["machine", "server", "Add machine…", \(\) => addMachine\(\)\]/);    // it opens a window
  assert.equal(sidebar.match(/FOOT\.map\(/g)?.length, 2);                        // open, and on its rail
  assert.match(settings, /\.child\("Settings"\)/);                                // its title, the one Settings
  assert.match(settings, /command\("app\.settings", \{ section \}\)/);           // Look … Privacy: the app's, there
});

test("the TUI's six in the app, a key each: a new space in a folder, Add machine, the dock, Restore, a file, a theme",
  () => {
    const keys = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"))["layout:herdr-fold"];
    assert.deepEqual(["ctrl-b shift-n", "ctrl-b shift-m", "cmd-shift-e", "cmd-shift-o", "cmd-shift-l", "cmd-k cmd-t"]
      .map((key) => keys[key]), ["herdr-fold.new-space", "herdr-fold.add-machine", "herdr-fold.column",
      "herdr-fold.restore", "herdr-fold.open-file", "herdr-fold.theme"]);
    const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
    for (const asked of ["new-space", "add-machine", "column", "restore", "open-file", "theme"]) {
      assert.match(main, new RegExp(`asked === "${asked}"`), asked);
    }
    // a list a key opens stands where the palette does, at the window's top centre
    const room = { width: 1280, height: 820 };
    assert.deepEqual(menuPlace(keyMenuBounds(room, 320), 200, room, 320),
      { x: 480, y: palettePlace(room, 320, 200).y });
  });

test("the TUI's navigation keys in herdr-fold's layout: spaces, tabs and agents, each shown in the palette", () => {
  const all = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"))["layout:herdr-fold"];
  const app = Object.fromEntries(Object.entries(all).filter(([, action]) => !String(action).startsWith("herdr-fold.")));
  assert.deepEqual(app, { ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => [`cmd-${n}`,
    `space.select:${n}`])), "cmd-down": "space.next", "cmd-up": "space.prev", "cmd-d": "agent.next",
  "cmd-e": "agent.prev",
  ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => [`ctrl-b ${n}`, `tab.select:${n}`])),
  "ctrl-b w": "mod.open:picker" });
  // Cmd+← → stay the terminal's line start and end (the app's): its pane.go steps only a tab's splits, and the TUI's
  // cycle (the tab, the dock's view, its terminal) needs a view's focus the app does not report; the keys of two
  // strokes are the TUI's own, Ctrl+B's and Cmd+K's (the owner tried Ctrl+B, then w, from a terminal)
  const terminal = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8")).terminal;
  assert.ok(!["cmd-left", "cmd-right"].some((keys) => keys in terminal || keys in all));
  assert.ok(Object.keys(all).filter((keys) => keys.includes(" ")).every((keys) => /^(ctrl-b|cmd-k) \S+$/.test(keys)));
  assert.ok(!["cmd-shift-n", "cmd-shift-m", "cmd-shift-t"].some((keys) => keys in all));     // no stand-ins left
  // Cmd+T a new tab and Cmd+Shift+] / [ the next / previous tab: the app's own, as everywhere on macOS
  assert.ok(!["cmd-t", "cmd-r", "cmd-shift-]", "cmd-shift-["].some((keys) => keys in all));
  const bound = [...Object.entries({ "cmd-t": "tab.new", "cmd-shift-[": "tab.prev" }).map(([keys, action]) => ({
    section: "global", keys, action })),
  ...Object.entries(all).map(([keys, action]) => ({ section: "layout:herdr-fold", keys, action }))];
  const named = paletteEntries(["space.next", "tab.new", "tab.prev", "agent.next"].map((name) => ({ name, args: [],
    about: "" })), [], true);
  assert.deepEqual(Object.fromEntries(named.map((entry) => [entry.name, entryKey(entry, bound, "herdr-fold")])),
    { "space.next": "cmd-down", "tab.new": "cmd-t", "tab.prev": "cmd-shift-[", "agent.next": "cmd-d" });
});

test("Cmd+Shift+E hides the dock entirely or shows it as it was; Cmd+Shift+O brings back all that was hidden", () => {
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  assert.deepEqual(columnToggle(root), [["layout.hide", { id: PANEL }]]);
  const hidden = JSON.parse(JSON.stringify(root));
  find(hidden, PANEL).hidden = true;
  const shown = JSON.parse(JSON.stringify(root));
  const bottom = { shown: true, px: BOTTOM_PX };
  assert.deepEqual(columnToggle(hidden, bottom), [["layout.show", { id: PANEL }], ...railFollow(shown, bottom)]);
  // Restore panels: the views More hid (Issues on GitHub only) and the ✦, the dock, the terminal under the tab on its
  // rail
  for (const view of ["search", "issues", CHATS_BLOCK]) find(hidden, view).hidden = true;
  assert.deepEqual(restoreCommands(hidden, false, bottom), [["layout.show", { id: "search" }],
    ["layout.show", { id: CHATS_BLOCK }], ["layout.show", { id: PANEL }], ...railFollow(shown, bottom)]);
  assert.deepEqual(restoreCommands(hidden, true, bottom).slice(0, 4).map(([, args]) => args.id),
    ["search", "issues", CHATS_BLOCK, PANEL]);
  assert.deepEqual(restoreCommands(root, true, bottom), railFollow(root, bottom));
});

test("the theme picker: herdr-fold's themes by the TUI's names, in its order, the one in use checked", () => {
  const list = [{ name: "graphite", light: false, colors: { a: "1" } }, { name: "herdr-fold-nord", light: false,
    colors: { a: "2" } }, { name: "herdr-fold-dracula", light: false, colors: { a: "3" } },
  { name: "herdr-fold", light: false, colors: { a: "3" } }];
  const names = { "herdr-fold-dracula": "Dracula", "herdr-fold-nord": "Nord", "herdr-fold-gone": "Gone" };
  assert.deepEqual(themeChoices(list, names, "herdr-fold"), [{ name: "herdr-fold-dracula", label: "Dracula", on: true },
    { name: "herdr-fold-nord", label: "Nord", on: false }]);        // the layout's own: the one of its colors
  assert.deepEqual(themeChoices(list, names, "graphite").map((c) => c.on), [false, false]);
});

test("every new agent's way in decides by Open agents in in one place; a new space starts one, >_ a terminal", () => {
  const folder = new URL("../mods/herdr-fold/", import.meta.url);
  const mods = Object.fromEntries(readdirSync(folder).filter((name) => name.endsWith(".js") && name !== "helper.js")
    .map((name) => [name, readFileSync(new URL(name, folder), "utf8")]));
  const all = Object.values(mods).join("\n");
  assert.equal(all.match(/newAgent\(shared\(RECENT_AGENTS\), agentsOpen\(shared\(AGENTS_OPEN\)\)/g)?.length, 1);
  assert.match(mods["chat.js"], /export const nextAgent = /);
  for (const name of ["tabs.js", "title.js"]) assert.match(mods[name], /nextAgent\(/, name);
  // a space shown with shells alone gets its chat first, once (chat.js's firstChat, from the tab bar's copy): so does
  // one newSpace or the app's own picker made; newSpace itself starts only Terminal's CLI
  assert.match(mods["chat.js"], /export function firstChat\(/);
  assert.match(mods["main.js"], /firstChat\(/);
  assert.equal(all.match(/openChat\(\{ space: space\.id, agent, first: true \}\)/g)?.length, 1);
  const spaceMade = mods["chat.js"].slice(mods["chat.js"].indexOf("export async function newSpace"));
  assert.doesNotMatch(spaceMade.slice(0, spaceMade.indexOf("\n}\n")), /openChat/);
  // a space made by herdr-fold starts its agent too (newSpace), but home's stand-in, a terminal in the home folder
  const made = Object.entries(mods).flatMap(([name, text]) => (text.match(/command\("space\.new"/g) ?? [])
    .map(() => name));
  assert.deepEqual(made.sort(), ["chat.js", "spaces.js"]);
  assert.match(mods["spaces.js"], /export async function openHome[^]*?command\("space\.new"/);
  for (const name of ["spaces.js", "sidebar.js", "files.js", "title.js"]) assert.match(mods[name], /newSpace\(/, name);
  assert.doesNotMatch(all, /mod: "new-menu"/);              // the app's list started each agent's CLI, as it was
});

test("an update's toast is said once: by the copy that marked it seen, with What's new", () => {
  const updated = { ...FOUND, updated: "0.3.0" };
  assert.deepEqual(updateNotice(updated, true), { title: "Updated to herdr-fold 0.3.0", body: "What's new",
    level: "success", action: { name: "herdr-fold.whats-new" } });
  assert.equal(updateNotice(updated, false), null);                          // another copy, or a sidebar, said it
  assert.equal(updateNotice(FOUND, true), null);                             // nothing new installed
});

test("a space's first tab, while nobody named it, takes the space's name, as the TUI's main tab", () => {
  const space = { name: "lumen-api", tabs: [{ id: "t1", name: "1", named: false, status: "working" },
    { id: "t2", name: "2", named: false }] };
  const panes = [{ tab: "t1", program: { name: "Claude", agent: true, icon: "claude.svg", tint: true } }];
  assert.deepEqual(tabRows(space, panes).map((r) => [r.name, r.icon]), [["lumen-api", "claude.svg"],
    ["Terminal", null]]);
  Object.assign(space.tabs[0], { name: "review", named: true });     // named by hand: that name
  assert.equal(tabRows(space, panes)[0].name, "review");
});

test("the title row keeps the traffic lights' room at each end on macOS, else the window's buttons', else PAD", () => {
  const root = { traffic_lights: [17, 9.5] }, mac = { platform: "macos", titlebar: "none", fullscreen: false };
  assert.equal(titleSide(root, mac, 1, 102), 81);
  assert.equal(titleSide(root, mac, 2, 102), 40.5);                   // the mod's px follow the zoom, the lights not
  assert.equal(titleSide(root, { ...mac, fullscreen: true }, 1, 102), PAD);
  assert.equal(titleSide({}, mac, 1, 102), PAD);
  assert.equal(titleSide(root, { platform: "linux", titlebar: "none", buttons: true }, 1, 102), 102);
  assert.equal(titleSide(root, { platform: "linux", titlebar: "system", buttons: false }, 1, 102), PAD);
});

test("the command field: as drawn, else the room between the row's ends, else its mark alone (0)", () => {
  assert.equal(FIELD, 300);                                            // commands.html's B
  assert.equal(fieldWidth(null, 81), FIELD);                           // not measured yet
  assert.equal(fieldWidth(1470, 81), FIELD);
  assert.equal(fieldWidth(2 * 81 + 200, 81), 200);
  assert.equal(fieldWidth(2 * 81 + FIELD_LEAST, 81), FIELD_LEAST);
  assert.equal(fieldWidth(2 * 81 + FIELD_LEAST - 1, 81), 0);
});

test("the palette's key: herdr-fold's own as bound, the layout's over global, in the platform's words", () => {
  const own = { section: "layout:herdr-fold", keys: "cmd-shift-p", action: "herdr-fold.palette" };
  const app = { section: "global", keys: "cmd-shift-p", action: "app.palette" };
  assert.equal(paletteKey([app, own], true, "herdr-fold"), "⌘⇧P");
  assert.equal(paletteKey([app, own], false, "herdr-fold"), "Ctrl+Shift+P");
  assert.equal(paletteKey([app, own], true, "main"), null);           // the app's own palette's key: not this one
  assert.equal(paletteKey([{ ...own, section: "global" }], true, "main"), "⌘⇧P");
  assert.equal(paletteKey([own, { ...own, section: "global", keys: "cmd-k" }], true, "herdr-fold"), "⌘⇧P");
  assert.equal(paletteKey([{ ...own, keys: "cmd--" }], true, "herdr-fold"), "⌘-");
  assert.equal(paletteKey([{ ...own, keys: "cmd-k cmd-p" }], true, "herdr-fold"), "⌘K ⌘P");
  assert.equal(paletteKey([], true, "herdr-fold"), null);
});

test("a key's parts as its caps read: macOS's signs, else words; a named key by its sign or name", () => {
  assert.deepEqual(keyNames("cmd-shift-]", true), [["⌘", "⇧", "]"]]);
  assert.deepEqual(keyNames("cmd-shift-]", false), [["Ctrl", "Shift", "]"]]);
  assert.deepEqual(keyNames("f2", true), [["F2"]]);
  assert.deepEqual(keyNames("cmd-shift-enter", true), [["⌘", "⇧", "↩"]]);
  assert.deepEqual(keyNames("cmd-alt-left", false), [["Ctrl", "Alt", "←"]]);
  assert.deepEqual(keyNames("cmd--", true), [["⌘", "-"]]);
  assert.deepEqual(keyNames("cmd-k cmd-t", true), [["⌘", "K"], ["⌘", "T"]]);
  assert.equal(keyWord("cmd-shift-p", true), "⌘⇧P");
  assert.equal(keyWord("ctrl-shift-p", false), "Ctrl+Shift+P");
});

test("the palette's entries: the app's, named and grouped as its palette, a layout each, the rest titled", () => {
  const commands = ["tab.new", "pane.split", "pane.go", "mod.open", "window.close", "layout.switch", "app.theme",
    "space.move", "tab.select", "terminal.kill", "app.palette", "app.frobnicate", "space.new"].map((name) => ({ name,
    args: name === "space.move" ? [{ name: "id", required: true }] : name === "terminal.kill"
      ? [{ name: "terminal", required: true }] : [], about: name === "app.frobnicate" ? "Twist the knobs." : "" }));
  const mac = paletteEntries(commands, ["main", "herdr-fold"], true);
  assert.deepEqual(mac.map((e) => e.title), ["New tab", "Go to space or tab…", "Split right", "Split down",
    "Focus pane left", "Focus pane right", "Focus pane up", "Focus pane down", "New space", "Next layout",
    "Layout: Herdr", "Layout: herdr-fold", "Theme: graphite", "Theme: ink", "Theme: moss", "Theme: atom one dark",
    "Frobnicate app"]);
  assert.deepEqual([...new Set(mac.map((e) => e.group))], ["Tab", "Pane", "Space", "Layout", "App"]);
  assert.equal(mac.find((e) => e.title === "Frobnicate app")?.words, "Twist the knobs.");
  assert.deepEqual(mac.find((e) => e.title === "Split down")?.args, { direction: "down" });
  assert.equal(mac.find((e) => e.title === "Split down")?.id, 'pane.split:{"direction":"down"}');
  const other = paletteEntries(commands, [], false);
  assert.ok(other.some((e) => e.title === "Close window"));          // the window's own buttons' commands off macOS
  assert.ok(!mac.some((e) => e.name === "window.close"));
  assert.ok(PALETTE_NAMED.every(([, , group]) => PALETTE_GROUPS.includes(group)));
  assert.equal(new Set(PALETTE_NAMED.map(([, , , title]) => title)).size, PALETTE_NAMED.length);   // one name each
  // one Settings: herdr-fold's, the app's sections in it, found by the app's words too
  assert.ok(!PALETTE_NAMED.some(([name]) => name === "app.settings"));
  assert.ok(!paletteEntries([{ name: "app.settings", args: [], about: "" }], [], true).length);
  assert.match(String(PALETTE_OWNED.find(([name]) => name === "herdr-fold.settings")?.[2]), /\btheme\b.*\bmachines\b/);
});

test("the palette's own group: herdr-fold's commands after the app's groups, in their order, each its real key", () => {
  const commands = ["tab.new", "tab.close", "app.quit", "app.frobnicate", "zeta.run"].map((name) => ({ name, args: [],
    about: "" }));
  const own = paletteEntries(commands, [], true, { github: true, plus: "New chat" });
  assert.deepEqual([...new Set(own.map((e) => e.group))], ["Tab", "App", "herdr-fold", "Zeta"]);
  assert.equal(PALETTE_GROUPS.at(-1), "herdr-fold");                  // after App: the app's groups stay first
  assert.deepEqual(own.filter((e) => e.group === "herdr-fold").map((e) => [e.title, e.name]), [
    ["Settings…", "herdr-fold.settings"], ["Files", "herdr-fold.files"], ["Search", "herdr-fold.search"],
    ["Changes", "herdr-fold.changes"], ["Issues", "herdr-fold.issues"], ["Agent", "herdr-fold.agent"],
    ["Agents", "herdr-fold.agents"], ["Usage", "herdr-fold.usage"], ["Runs", "herdr-fold.runs"],
    ["Chats", "herdr-fold.chats"],
    ["Collapse or expand sidebar", "herdr-fold.sidebar"], ["Collapse or expand panels", "herdr-fold.panels"],
    ["Show or hide the dock", "herdr-fold.column"], ["Restore panels", "herdr-fold.restore"],
    ["New chat", "herdr-fold.new-agent"], ["New space in a folder…", "herdr-fold.new-space"],
    ["Add machine…", "herdr-fold.add-machine"], ["Open file from output…", "herdr-fold.open-file"],
    ["Color theme…", "herdr-fold.theme"],
    ["Styleguide", "herdr-fold.styleguide"], ["Waiting for you…", "herdr-fold.waiting"],
    ["Mark agent unread", "herdr-fold.unread"], ["Commit and push", "herdr-fold.commit-push"],
    ["Write commit message", "herdr-fold.write"]]);
  assert.ok(!paletteEntries(commands, [], true).some((e) => e.group === "herdr-fold"));      // asked for, else none
  const local = paletteEntries(commands, [], true, { github: false, plus: "New Codex" });
  assert.ok(!local.some((e) => e.name === "herdr-fold.issues"));     // off GitHub the key shows nothing: no row
  assert.equal(local.find((e) => e.name === "herdr-fold.new-agent")?.title, "New Codex");    // as + names it
  // what is not for a list: the palette itself, Commit (its message is typed in Changes), a toast's press, and Cmd+V's
  // paste (a list's is the app's own, terminal.paste)
  for (const out of ["palette", "commit", "whats-new", "machine-notice", "paste"]) {
    assert.ok(!PALETTE_OWNED.some(([name]) => name === `herdr-fold.${out}`));
  }
  // Close tab is herdr-fold's (a space's last tab keeps the space), in the app's Tab group and never beside its own
  assert.deepEqual(own.filter((e) => /close/i.test(e.name)).map((e) => [e.group, e.title, e.name]),
    [["Tab", "Close tab", "herdr-fold.close-tab"]]);
  // each key keys.json binds in the layout is a row's, but the palette's own and Cmd+V; a row shows it (entryKey)
  const bound = Object.entries(JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"))[
    "layout:herdr-fold"]).map(([keys, action]) => ({ section: "layout:herdr-fold", keys, action: String(action) }));
  const mine = (/** @type {string} */ action) => /^herdr-fold\.(?!(?:palette|paste)$)/.test(action);
  for (const { keys, action } of bound.filter((k) => mine(k.action))) {
    assert.equal(entryKey(/** @type {any} */ (own.find((e) => e.name === action)), bound, "herdr-fold"), keys);
  }
});

test("an entry's key: the layout's own, else a global one the layout leaves, else a terminal's; none", () => {
  const list = [{ section: "global", keys: "cmd-t", action: "tab.new" },
    { section: "global", keys: "cmd-d", action: "pane.split:right" },
    { section: "global", keys: "cmd-n", action: "space.new" },
    { section: "global", keys: "cmd-p", action: "mod.open:picker" },
    { section: "layout:herdr-fold", keys: "cmd-n", action: "herdr-fold.new-agent" },
    { section: "layout:herdr-fold", keys: "cmd-shift-t", action: "tab.new" },
    { section: "global", keys: "ctrl-tab", action: "tab.next" },
    { section: "global", keys: "cmd-shift-]", action: "tab.next" },
    { section: "terminal", keys: "cmd-f", action: "terminal.search" }];
  const at = (/** @type {string} */ name, args = {}) => entryKey({ name, args }, list, "herdr-fold");
  assert.equal(at("tab.new"), "cmd-shift-t");                         // the layout's own over global
  assert.equal(at("tab.next"), "cmd-shift-]");                        // a Cmd key over the app's Ctrl + Tab, the TUI's
  assert.equal(entryKey({ name: "tab.new", args: {} }, list, "main"), "cmd-t");
  assert.equal(at("pane.split", { direction: "right" }), "cmd-d");   // its first argument's value in the action
  assert.equal(at("pane.split", { direction: "down" }), null);
  assert.equal(at("mod.open", { name: "picker" }), "cmd-p");
  assert.equal(at("space.new"), null);                                // cmd-n starts an agent in the layout
  assert.equal(entryKey({ name: "space.new", args: {} }, list, "main"), "cmd-n");
  assert.equal(at("terminal.search"), "cmd-f");                       // a terminal's key, the one that runs it
});

test("the palette opens on the window's centre, 8 under its top (the app's least), over the title row's field", () => {
  assert.deepEqual(palettePlace({ width: 1470, height: 836 }, 600, 428), { x: 435, y: 8, width: 600, height: 428 });
  assert.deepEqual(palettePlace({ width: 500, height: 300 }, 600, 428), { x: 8, y: 8, width: 484, height: 284 });
});

test("the tab bar's end leaves room so its panel toggle, a BUTTON wide, sits over the rail's middle", () => {
  assert.equal(toggleRoom({ children: [{ id: "work-body", padding: 8 }] }, 26), 8 + (RAIL - 26) / 2);
  assert.equal(toggleRoom({ children: [] }, 26), (RAIL - 26) / 2);
});

test("a row hovered: its key while the pointer is over it, let go only by its own leaving", () => {
  const holder = { hovered: null }, drawn = [], cx = { notify: () => drawn.push(holder.hovered) };
  hovering(holder, "a")(true, cx);
  hovering(holder, "b")(true, cx);
  hovering(holder, "a")(false, cx);
  assert.equal(holder.hovered, "b");
  hovering(holder, "b")(false, cx);
  assert.deepEqual(drawn, ["a", "b", "b", null]);
});

test("a diff's lines numbered once, old and new apart; no hunk header, a gap between two hunks", () => {
  const rows = diffRows(["@@ -3,2 +3,3 @@ def index():", " same", "-old", "+new", "+more", "@@ -20 +21 @@", "-x",
    "+y"]);
  assert.deepEqual(rows.map((r) => [r.kind, r.number ?? null]),
    [[" ", 3], ["-", 4], ["+", 4], ["+", 5], ["gap", null], ["-", 20], ["+", 21]]);
});

test("a changed file, shown whole, opens at its first change", () => {
  const same = Array.from({ length: 40 }, (_, n) => ` line ${n + 1}`);
  const rows = diffRows(["@@ -1,41 +1,41 @@", ...same.slice(0, 20), "-old", "+new", ...same.slice(20)]);
  assert.equal(rows.length, 42);
  assert.equal(rows[firstChange(rows)].text, "old");
  assert.equal(firstChange(diffRows(["@@ -0,0 +1 @@", "+all of it"])), 0);
  assert.equal(firstChange([]), 0);
});

test("a commit's diff: its header as it is, each file's name a heading, its hunks numbered, its own lines left out",
  () => {
    const rows = commitRows(["abc1234  dev  2 days ago", "", "fix: two files", "",
      "diff --git a/a.txt b/a.txt", "index 1..2 100644", "--- a/a.txt", "+++ b/a.txt", "@@ -1 +1 @@", "-1", "+2",
      "diff --git a/new.png b/new.png", "new file mode 100644", "Binary files /dev/null and b/new.png differ", ""]
      .join("\n"));
    assert.deepEqual(rows.map((r) => [r.kind, r.number ?? null, r.text]), [
      ["", null, "abc1234  dev  2 days ago"], ["", null, ""], ["", null, "fix: two files"], ["", null, ""],
      ["@", null, "a.txt"], ["-", 1, "1"], ["+", 1, "2"],
      ["@", null, "new.png"], ["", null, "Binary files /dev/null and b/new.png differ"]]);
  });

test("the search's hits under a row for their file, in the order they came, each file counted", () => {
  const hit = (path, line) => ({ path, line, text: "x", spans: [[0, 1]] });
  const rows = searchRows([hit("a.py", 3), hit("a.py", 9), hit("b/c.py", 1)]);
  assert.deepEqual(rows.map((r) => [r.kind, r.path, r.line ?? r.count]),
    [["file", "a.py", 2], ["hit", "a.py", 3], ["hit", "a.py", 9], ["file", "b/c.py", 1], ["hit", "b/c.py", 1]]);
});

test("a line in pieces, the matches marked: as the TUI sidebar marks them", () => {
  assert.deepEqual(marked("const hero = hero", [[6, 10], [13, 17]]), [{ text: "const ", hit: false },
    { text: "hero", hit: true }, { text: " = ", hit: false }, { text: "hero", hit: true }]);
  assert.deepEqual(marked("plain", []), [{ text: "plain", hit: false }]);
});

test("a file's lines round a hit: a few before it, numbered from where they start", () => {
  const text = Array.from({ length: 40 }, (_, i) => `line ${i + 1}`).join("\n") + "\n";
  const { start, lines } = excerpt(text, 20, 5, 10);
  assert.equal(start, 15);
  assert.deepEqual([lines[0], lines.at(-1), lines.length], ["line 15", "line 24", 10]);
  assert.equal(excerpt(text, 2, 5, 10).start, 1);                  // never before the first line
  assert.equal(excerpt("a\r\nb\n", 1, 5, 10).lines[0], "a");      // a line ends at its newline, \r and all
});

test("the search's summary, in the TUI sidebar's words", () => {
  assert.equal(searchSummary({ total: 7, files: 1, hits: new Array(7), error: null }), "7 results in 1 file");
  assert.equal(searchSummary({ total: 1, files: 1, hits: new Array(1), error: null }), "1 result in 1 file");
  assert.equal(searchSummary({ total: 1500, files: 30, hits: new Array(1000), error: null }),
    "1000 of 1500 results shown");
  assert.equal(searchSummary({ total: 0, files: 0, hits: [], error: null }), "No results found");
  assert.equal(searchSummary({ total: 0, files: 0, hits: [], error: "invalid regex: x" }), "invalid regex: x");
});

/** A layout as herdr-fold's has it: the panel, its groups above, its tabs' terminals below (the stand-in first). */
const tree = () => ({ id: "root", children: [{ id: PANEL, children: [{ id: "fold-project", children: [] },
  { id: TERMINALS, active: "fold-terminal-none",
    children: [{ id: "fold-terminal-none", content: { mod: "x" } }] }] }] });

test("a tab's terminal in the panel's stack: added once, its address kept up to date", () => {
  const first = withTerminal(tree(), "tb42", "lab/t7");
  assert.equal(first.changed, true);
  const stack = first.tree.children[0].children[1];
  assert.deepEqual(stack.children.map((c) => c.id), ["fold-terminal-none", terminalId("tb42")]);
  assert.deepEqual(stack.children[1], { id: terminalId("tb42"), type: "block", content: { terminal: "lab/t7" } });
  assert.equal(withTerminal(first.tree, "tb42", "lab/t7").changed, false);       // nothing to write again
  const moved = withTerminal(first.tree, "tb42", "lab/t9");
  assert.equal(moved.changed, true);
  assert.deepEqual(moved.tree.children[0].children[1].children[1].content, { terminal: "lab/t9" });
});

test("the tab's terminal the stack shows, for the rail's float: none while the stand-in shows", () => {
  const two = withTerminal(tree(), "tb1", "lab/t1").tree;
  assert.equal(activeTerminal(two), null);
  two.children[0].children[1].active = terminalId("tb1");
  assert.equal(activeTerminal(two), "lab/t1");
  assert.equal(activeTerminal({ id: "root" }), null);
});

test("the terminals of tabs that are gone come out of the stack; the stand-in and the live ones stay", () => {
  const two = withTerminal(withTerminal(tree(), "tb1", "t1").tree, "tb2", "t2").tree;
  const { tree: left, gone } = withoutTabs(two, ["tb2"], new Set([null]));
  assert.deepEqual(gone, [terminalId("tb1")]);
  assert.deepEqual(left.children[0].children[1].children.map((c) => c.id), ["fold-terminal-none", terminalId("tb2")]);
  assert.deepEqual(withoutTabs(left, ["tb2"], new Set([null])).gone, []);
});

test("a terminal on a machine away stays, its tabs not listed meanwhile; it goes once the machine is back", () => {
  const away = withTerminal(withTerminal(tree(), "lab/tb1", "lab/t1").tree, "tb2", "t2").tree;
  assert.deepEqual(withoutTabs(away, ["tb2"], new Set([null])).gone, []);
  assert.deepEqual(withoutTabs(away, ["tb2"], new Set([null, "lab"])).gone, [terminalId("lab/tb1")]);
});

test("a second terminal started for a tab ends while the one its block shows is live, not while that one is gone",
  () => {
    const shown = withTerminal(tree(), "tb1", "t2").tree;
    const one = (address, live) => ({ address, tab: "tb1", live });
    assert.deepEqual(strays(shown, [one("t1", true), one("t2", true), one("t0", false)]), ["t1"]);
    assert.deepEqual(strays(shown, [one("t1", true), one("t2", false)]), []);       // t1 may be the one replacing it
    assert.deepEqual(strays(tree(), [one("t1", true)]), []);                        // no block yet: it is coming
  });

test("what a failed program said: its error's last line, else its output's, else its exit code", () => {
  assert.equal(lastLine({ code: 1, stdout: "out\n", stderr: "warning\nno machine: lab\n" }), "no machine: lab");
  assert.equal(lastLine({ code: 2, stdout: "first\nlast\n", stderr: "" }), "last");
  assert.equal(lastLine({ code: 3, stdout: "", stderr: "  \n" }), "exit 3");
  assert.equal(said(new Error("gone")), "gone");
  assert.equal(said("plain"), "plain");
});

test("a terminal's machine from its address: the name before the slash, none on this computer", () => {
  assert.equal(machineOf("lab/t7"), "lab");
  assert.equal(machineOf("t7"), null);
});

test("a tab's id makes a layout id of letters, digits and dashes only", () => {
  assert.equal(terminalId("tb4223ef"), "fold-terminal-tb4223ef");
  assert.match(terminalId("lab/tb 1:x"), /^fold-terminal-[a-z0-9-]+$/);
});

test("a row's buttons, as the TUI sidebar's: a staged file unstages, a change stages and discards", () => {
  assert.deepEqual(rowActions("staged", "M"), ["unstage"]);
  assert.deepEqual(rowActions("changes", "M"), ["discard", "stage"]);
  assert.deepEqual(rowActions("changes", "D"), ["discard", "stage"]);
  assert.deepEqual(rowActions("changes", "?"), ["discard", "stage"]); // a new file: to the Trash, never deleted
  assert.deepEqual(rowActions("changes", "U"), ["stage"]);           // a conflict is settled, not undone
});

test("many files of a folder changed alike are one row in the first one's place, under it once opened", () => {
  const one = (/** @type {string} */ path, code = "M") => ({ path, code });
  const flags = [one("public/flags/be.svg", "D"), one("public/flags/hu.svg", "D")];
  const files = [one("README.md"), flags[0], one("public/flags/new.svg", "?"), flags[1], one("src/app.py")];
  const row = (/** @type {{ path: string, code: string }} */ file, inside = false) => ({ file, inside });
  const folder = { folder: "public/flags", code: "D", files: flags };
  assert.deepEqual(changeRows(files, [], () => true), files.map((file) => row(file)));      // none told by core
  assert.deepEqual(changeRows(files, [["public/flags", "D"]], () => false),
    [row(files[0]), folder, row(files[2]), row(files[4])]);
  assert.deepEqual(changeRows(files, [["public/flags", "D"]], (path, code) => path === "public/flags" && code === "D"),
    [row(files[0]), folder, ...flags.map((file) => row(file, true)), row(files[2]), row(files[4])]);
  assert.deepEqual(splitPath("README.md"), { name: "README.md", folder: "" });
  assert.deepEqual(splitPath("vendor/inner/"), { name: "inner", folder: "vendor" });          // a repository inside
});

test("the commit modes, named as in the TUI sidebar, and what follows each commit", () => {
  assert.deepEqual(Object.values(MODES), ["Commit", "Commit & Push", "Commit & Sync"]);
  assert.equal(commitMode("push"), "push");
  assert.equal(commitMode(undefined), "commit");                    // nothing kept yet, or something else kept
  assert.equal(commitMode("rm -rf"), "commit");
  assert.deepEqual(["commit", "push", "sync"].map(afterCommit), [null, "push", "sync"]);
});

test("the sync button says how far the branch is from its upstream, as VS Code's (its icon alone when even)", () => {
  assert.equal(syncLabel({ upstream: "origin/main", ahead: 2, behind: 1 }), "1↓ 2↑");
  assert.equal(syncLabel({ upstream: "origin/main", ahead: 0, behind: 0 }), "");
  assert.equal(syncLabel({ upstream: null, ahead: 0, behind: 0 }), "");
  assert.equal(syncLabel(null), "");
});

test("nothing to commit with commits ahead offers their push, as the TUI's Cmd + Shift + C does", () => {
  const status = { staged: [], changes: [], upstream: "origin/main", ahead: 2, behind: 0 };
  assert.equal(pushOffer(status), "Nothing to commit. Push 2 commits?");
  assert.equal(pushOffer({ ...status, ahead: 1 }), "Nothing to commit. Push 1 commit?");
  assert.equal(pushOffer({ ...status, ahead: 0 }), null);
  assert.equal(pushOffer({ ...status, upstream: null }), null);
  assert.equal(pushOffer({ ...status, changes: [{ path: "a.txt", code: "M" }] }), null);
  assert.equal(pushOffer(null), null);
});

test("the repository row's branch, as the TUI's footer names it: * with changes, detached without one", () => {
  const status = (branch, staged, changes) => ({ branch, staged: Array(staged).fill({}),
    changes: Array(changes).fill({}) });
  assert.equal(branchLabel(status("main", 0, 0)), "main");
  assert.equal(branchLabel(status("main", 1, 0)), "main*");
  assert.equal(branchLabel(status(null, 0, 2)), "detached*");
  assert.equal(branchLabel(null), "");
});

test("the folded sections as kept, as the TUI sidebar keeps them: staged, changes, graph; nothing else", () => {
  assert.deepEqual([...foldedSections(["graph", "staged", "x", 3, "repositories"])],
    ["graph", "staged", "repositories"]);
  assert.deepEqual([...foldedSections(true)], []);
  assert.deepEqual([...foldedSections(undefined)], []);
});

test("an issue's text has no image to fetch and no HTML, in code or not, and reads as written", () => {
  // what a parser may take as code where a filter would not (an escaped or unmatched backtick, an open fence)
  const written = ['See ![shot](https://x.example/a.png "t") here', "![](https://x.example/p.gif)",
    "![logo][1]\n\n[1]: https://x.example/l.png", "![logo]\n\n[logo]: https://x.example/l.png",
    "![a [b] c](https://x.example/n.png)", "\\`![x](https://x.example/e.png)\\`", "`![x](https://x.example/u.png)``",
    "text ```![x](https://x.example/f.png)", '<img src="https://x.example/t.gif"> <b>hi</b>', "<IMG SRC=x>",
    "</b><!-- c --><?x?>", "\\`<img src=x>\\`", "```html\n<img src=x>\n```", "use `<div>` here"];
  for (const markdown of written) {
    const safe = safeMarkdown(markdown);
    assert.doesNotMatch(safe, /!\[|<[A-Za-z/!?]/, markdown);
    assert.equal(safe.replaceAll("\u2060", ""), markdown);
  }
  const plain = "a < b, x <3, see [docs](https://x.example)";
  assert.equal(safeMarkdown(plain), plain);
});

test("an issue goes to the focused tab's own coding agent, not another tab's nor another program", () => {
  const agents = [{ tab: "t1", address: "t3", program: { key: "claude" } },
    { tab: "t2", address: "t4", program: { key: "codex" } }, { tab: "t2", address: "t5", program: { key: "pi" } },
    { tab: "t10", address: "t11", program: { key: "opencode" } },
    { tab: "t12", address: "t13", program: { key: "copilot" } }];
  assert.equal(issueAgent(agents, "t1")?.address, "t3");
  assert.equal(issueAgent(agents, "t2")?.address, "t4");
  assert.equal(issueAgent(agents, "t10")?.address, "t11");              // as the TUI hands it to OpenCode
  assert.equal(issueAgent(agents, "t12")?.address, "t13");              // and to Copilot
  assert.equal(issueAgent(agents, "t9"), null);
  // a chat tab's agent, a terminal with no pane: the tab's own when no pane's agent is there; an ended one is not
  const chats = [{ address: "t8", state: "live", labels: { [CHAT_TAB]: "t9" } },
    { address: "t7", state: "exited", labels: { [CHAT_TAB]: "t6" } }];
  assert.deepEqual(issueAgent(agents, "t9", chats), { ...chats[0], chat: true });
  assert.equal(issueAgent(agents, "t1", chats)?.address, "t3");
  assert.equal(issueAgent(agents, "t6", chats), null);
  assert.equal(issueAgent(agents, undefined, chats), null);
});

test("the preview tab named as the TUI sidebar names it: the file, the commit, the issue's number and title's start",
  () => {
    const at = { root: "/r", on: null };
    assert.equal(previewName({ ...at, kind: "diff", path: "src/app.py" }), "preview: src/app.py");
    assert.equal(previewName({ ...at, kind: "commit", hash: "abc1234" }), "preview: abc1234");
    assert.equal(previewName({ ...at, kind: "file", path: "README.md" }), "preview: README.md");
    assert.equal(previewName({ ...at, kind: "issue", github: "o/r", number: 42, title: "Login fails" }),
      "preview: #42 Login fails");
    assert.equal(previewName({ ...at, kind: "issue", github: "o/r", number: 7, title: "Pagination returns an empty" }),
      "preview: #7 Pagination returns…");
  });

test("a change's color, as the TUI's: new green, deleted or in conflict red, any other change yellow", () => {
  const t = { ansi1: "red", ansi2: "green", ansi3: "yellow" };
  assert.deepEqual(["A", "?", "D", "U", "M", "R"].map((code) => changeColor(t, code)),
    ["green", "green", "red", "red", "yellow", "yellow"]);
});

test("a folder's icon, Catppuccin Icons' closed or open", () => {
  assert.equal(folderIcon(false), "mods/herdr-fold/icons/catppuccin/folder.svg");
  assert.equal(folderIcon(true), "mods/herdr-fold/icons/catppuccin/folder-open.svg");
});

test("the Files tree's rows as the TUI's: an open folder's entries under it, a very full one's count of the rest last",
  () => {
    const entry = (name, dir = false, mark = null) => ({ name, dir, mark, ignored: false });
    const folders = { "": { entries: [entry("src", true, "M"), entry("a.txt")], more: 0 },
      src: { entries: [entry("app.py", false, "M")], more: 2 } };
    assert.deepEqual(fileRows(folders, new Set()).map((r) => r.path), ["src", "a.txt"]);
    const open = fileRows(folders, new Set(["src"]));
    assert.deepEqual(open.map((r) => [r.path, r.depth]), [["src", 0], ["src/app.py", 1], [null, 1], ["a.txt", 0]]);
    assert.equal(open[0].open, true);
    assert.equal(open[2].more, 2);
    assert.deepEqual(fileRows({ "": folders[""] }, new Set(["src"])).map((r) => r.path), ["src", "a.txt"]);
    assert.deepEqual(fileRows({}, new Set()), []);
  });

test("a priority's color as the TUI sidebar's traffic light: urgent and high red, medium yellow, low green", () => {
  const t = { ansi1: "red", ansi3: "yellow", ansi2: "green", blocked: "red", accent: "accent", foreground: "text",
    input: "quiet" };
  assert.deepEqual([0, 1, 2, 3, null, undefined].map((level) => priorityColor(t, level)),
    ["red", "red", "yellow", "green", "text", "text"]);                // none: its number plain text
  assert.deepEqual([0, 3, null].map((level) => priorityBar(t, level)), ["red", "green", "quiet"]);   // a quiet bar
});

test("a space's preview tab: named as one, herdr-fold its pane; another tab so named is not it", () => {
  const space = { tabs: [{ id: "t1", name: "1" }, { id: "t2", name: "preview: notes" },
    { id: "t3", name: "preview: a" }] };
  const panes = [{ tab: "t1", mod: undefined }, { tab: "t2", mod: undefined }, { tab: "t3", mod: "herdr-fold" }];
  assert.equal(previewTab(space, panes)?.id, "t3");
  assert.equal(previewTab(space, panes.slice(0, 2)), null);
  assert.equal(previewTab(undefined, panes), null);
});

test("a change's letter as the TUI sidebar shows it: an untracked file U, a conflict !", () => {
  assert.deepEqual(["?", "U", "M", "A", "D"].map(letter), ["U", "!", "M", "A", "D"]);
});

/** @param {string[]} argv @param {string} [cwd] */
function run(argv, cwd) {
  const out = spawnSync(argv[0], argv.slice(1), { encoding: "utf8", cwd });
  return { code: out.status, stdout: out.stdout, stderr: out.stderr };
}

/** The job's poll until it no longer answers 3, five seconds at most.
 * @param {ReturnType<typeof background>} job
 * @param {string} folder */
function finished(job, folder) {
  let done = run(job.poll(folder));
  for (let i = 0; i < 50 && done.code === 3; i++) {
    run(["sleep", "0.1"]);
    done = run(job.poll(folder));
  }
  return done;
}

/** The job prepared, then run as the core's terminal would run it (what comes after hc's --): its folder.
 * @param {ReturnType<typeof background>} job @param {string} [cwd] */
function started(job, cwd) {
  const folder = run(job.prepare, cwd).stdout.trim(), argv = job.start(folder, cwd ?? ".", null);
  const terminal = argv.slice(argv.indexOf("--") + 1);
  spawn(terminal[0], terminal.slice(1), { cwd, detached: true, stdio: "ignore" }).unref();
  return folder;
}

test("a job's terminal: in the background, of no parent, gone once it ends, where the repository is", () => {
  const job = background("python3", "print(1)", ["write", "/srv/app"]), start = job.start("/tmp/f", "/srv/app", "box");
  assert.deepEqual(start.slice(0, start.indexOf("--")),
    ["run", "--bg", "--json", "--no-parent", "--rm", "--on", "box", "--cwd", "/srv/app"]);
  assert.deepEqual(start.slice(-5), ["run", "/tmp/f", "600", "write", "/srv/app"]);
  assert.equal(job.start("/tmp/f", "/srv/app", null).includes("--on"), false);         // this machine's own core
});

test("a long job runs in the background, answers 3 until done, then its output; clear removes its folder", () => {
  const job = background("python3", "import sys, time; time.sleep(0.3); print(sys.argv[1])", ["/srv/app"]);
  const folder = started(job);
  assert.match(folder, /[/\\]herdr-fold\.[A-Za-z0-9_]+$/);
  assert.equal(run(job.poll(folder)).code, 3);
  const done = finished(job, folder);
  assert.deepEqual([done.code, done.stdout], [0, "/srv/app\n"]);
  run(job.clear(folder));
  assert.equal(existsSync(folder), false);
});

test("a failed job answers 4 with its error's last lines; clear removes only a job's folder", () => {
  const job = background("python3", "raise SystemExit('broken here')", []);
  const folder = started(job);
  const done = finished(job, folder);
  assert.deepEqual([done.code, done.stderr.trim()], [4, "broken here"]);
  run(job.clear(folder));
  const other = mkdtempSync(join(tmpdir(), "other-"));
  run(job.clear(other));
  assert.equal(existsSync(other), true);
  rmSync(other, { recursive: true });
});

test("a job's folder removes itself a while after the job ends, should the mod be gone and never clear it", () => {
  const job = background("python3", "print(1)", [], 1), folder = started(job);
  assert.equal(finished(job, folder).code, 0);
  run(["sleep", "1.5"]);
  assert.equal(existsSync(folder), false);
});

test("the helpers run in the repository's folder but never import a module it holds (a json.py) for Python's", () => {
  const repo = mkdtempSync(join(tmpdir(), "repo-")), mark = join(repo, "ran");
  writeFileSync(join(repo, "json.py"), `open(${JSON.stringify(mark)}, "w")\n`);
  const source = "import json; print(json.dumps(1))";
  assert.equal(run([...pythonCommand("python3"), source], repo).stdout, "1\n");
  const job = background("python3", source, []), folder = started(job, repo), done = finished(job, folder);
  assert.deepEqual([done.code, done.stdout], [0, "1\n"]);
  run(job.clear(folder));
  assert.equal(existsSync(mark), false);
  rmSync(repo, { recursive: true });
});

test("the writer's answer: a message to fill in, a warning for files named like secrets, or why there is none", () => {
  assert.deepEqual(written({ message: "feat: a", secret_looking: [], note: null }), { message: "feat: a", note: null });
  assert.deepEqual(written({ message: "feat: a", secret_looking: [".env"], note: null }),
    { message: "feat: a", note: "Staged, named like a secret: .env" });
  assert.deepEqual(written({ message: null, secret_looking: [], note: "claude is not installed", files: ["a"] }),
    { message: null, note: "No message: claude is not installed" });
  assert.deepEqual(written({ message: null, secret_looking: [], note: "", files: [] }),
    { message: null, note: "Nothing to commit" });
});

test("files named like secrets are asked about before a commit, in the TUI sidebar's words", () => {
  assert.equal(secretQuestion([]), null);
  assert.equal(secretQuestion(["deploy/.env"]), ".env looks like a secret. Commit it anyway?");
  assert.equal(secretQuestion(["a.key", "b.key", "c.key", "d.key", "e.key"]),
    "a.key, b.key, c.key and 2 more look like secrets. Commit them anyway?");
});

/** The right dock as the layout has it: its card, one stack of the views and the Chats list under the row (its
 * header), the terminals, the rail; OVER changes a node by its id. @param {Record<string, any>} [over] */
function dock(over = {}) {
  const node = (/** @type {string} */ id, rest = {}) => ({ id, ...rest, ...(over[id] ?? {}) });
  return { id: "root", children: [node(PANEL, { size: { px: PANEL_PX }, children: [
    node(DOCK, { type: "stack", active: "files", children: [...VIEWS_APP, CHATS_BLOCK].map((id) => node(id)) }),
    node(TERMINALS), node(RAIL_BLOCK, { hidden: true })] })] };
}

test("one stack of views under the row: the shown ones, Issues on GitHub only, the chosen one while it can", () => {
  assert.deepEqual(VIEWS_APP, ["files", "search", "changes", "issues", "agent"]);       // the TUI's row, Chats aside
  assert.deepEqual(shownPanels(dock(), true), ["files", "search", "changes", "issues", "agent"]);
  assert.deepEqual(shownPanels(dock({ search: { hidden: true } }), false), ["files", "changes", "agent"]);
  assert.deepEqual(pickCommands(dock(), "agent", { github: false }),                  // Agent: off GitHub too
    [["layout.select", { stack: DOCK, child: "agent" }]]);
  assert.equal(shownView(dock(), true), "files");
  assert.equal(shownView(dock(), true, "changes"), "changes");                    // a space's own choice
  assert.equal(shownView(dock({ [DOCK]: { active: "issues" } }), false), "files"); // off GitHub: another
  assert.deepEqual(shownPanels({ id: "root" }, true), []);                       // another layout: none
});

test("a view's button or key shows it in the stack, hidden in More: shown again, the dock opened from its rail", () => {
  assert.deepEqual(pickCommands(dock(), "changes", { github: true }),
    [["layout.select", { stack: DOCK, child: "changes" }]]);
  assert.deepEqual(pickCommands(dock(), "files", { github: true }), []);          // shown already: nothing
  assert.deepEqual(pickCommands(dock({ search: { hidden: true } }), "search", { github: true }),
    [["layout.show", { id: "search" }], ["layout.select", { stack: DOCK, child: "search" }]]);
  assert.deepEqual(pickCommands(dock(), "issues", { github: false }), []);       // off GitHub: left as it is
  assert.deepEqual(pickCommands(dock(), "chats", { github: true }), []);         // the list: the ✦'s
  const railed = dock({ [PANEL]: { size: { px: RAIL } } });
  assert.deepEqual(pickCommands(railed, "issues", { github: true, kept: 420 }).slice(0, 2),
    [["layout.select", { stack: DOCK, child: "issues" }], ["layout.resize", { id: PANEL, px: 420 }]]);
});

test("More's views as the TUI's, each with its check; the last one shown stays; hidden, the stack moves on", () => {
  assert.deepEqual(panelChoices(dock({ search: { hidden: true } }), true).map((c) => [c.panel, c.on]),
    [["files", true], ["search", false], ["changes", true], ["issues", true], ["agent", true], [CHATS_BLOCK, true]]);
  assert.deepEqual(panelChoices(dock(), false).map((c) => c.label), ["Files", "Search", "Changes", "Agent", "Chats"]);
  const last = dock({ files: { hidden: true }, search: { hidden: true }, issues: { hidden: true },
    agent: { hidden: true } });
  assert.deepEqual(panelChoices(last, true)[2], { panel: "changes", label: "Changes", on: true, off: true });
  assert.deepEqual(hideCommands(dock(), "files", true, true), [["layout.hide", { id: "files" }],
    ["layout.select", { stack: DOCK, child: "search" }]]);
  assert.deepEqual(hideCommands(last, "changes", true, true), []);                // one view stays shown
  assert.deepEqual(panelsFollow(dock({ [DOCK]: { active: "issues" } }), false, "issues"),
    [["layout.select", { stack: DOCK, child: "files" }]]);                       // off GitHub meanwhile
  assert.deepEqual(panelsFollow(dock({ [DOCK]: { active: CHATS_BLOCK } }), true, "changes"), []);   // the list stays
});

test("Chats in More after the views, the owner's (2026-12-07): its ✓ while the ✦ is on the row and the rail; hidden "
  + "on its own, never the last view; its key brings it back", () => {
  const off = dock({ [CHATS_BLOCK]: { hidden: true } });
  assert.deepEqual([starShown(dock()), starShown(off)], [true, false]);
  assert.deepEqual(panelChoices(off, true).at(-1), { panel: CHATS_BLOCK, label: "Chats", on: false, off: false });
  assert.deepEqual(hideCommands(dock(), CHATS_BLOCK, true, true), [["layout.hide", { id: CHATS_BLOCK }]]);
  assert.deepEqual(hideCommands(off, CHATS_BLOCK, false, true), [["layout.show", { id: CHATS_BLOCK }]]);
  // its list showing: hidden, the view back in its place
  assert.deepEqual(hideCommands(dock({ [DOCK]: { active: CHATS_BLOCK } }), CHATS_BLOCK, true, true, "changes"),
    [["layout.hide", { id: CHATS_BLOCK }], ["layout.select", { stack: DOCK, child: "changes" }]]);
  // never the last one shown: Agent alone left, Chats still hides, Agent stays
  const last = dock({ files: { hidden: true }, search: { hidden: true }, changes: { hidden: true },
    issues: { hidden: true }, [DOCK]: { active: "agent" } });
  assert.deepEqual(panelChoices(last, true).map((c) => [c.panel, c.off]).slice(-2), [["agent", true],
    [CHATS_BLOCK, false]]);
  assert.deepEqual(hideCommands(last, CHATS_BLOCK, true, true), [["layout.hide", { id: CHATS_BLOCK }]]);
  assert.deepEqual(hideCommands(last, "agent", true, true), []);
  // Cmd+Shift+R (and a chat's clock): the ✦ back with its list, the dock opened from its rail
  assert.deepEqual(chatsToggle(off, true, "files"), [["layout.show", { id: CHATS_BLOCK }],
    ["layout.select", { stack: DOCK, child: CHATS_BLOCK }]]);
  const railed = dock({ [PANEL]: { size: { px: RAIL } }, [CHATS_BLOCK]: { hidden: true } });
  assert.deepEqual(chatsToggle(railed, true, "files", 420).slice(0, 3), [["layout.show", { id: CHATS_BLOCK }],
    ["layout.select", { stack: DOCK, child: CHATS_BLOCK }], ["layout.resize", { id: PANEL, px: 420 }]]);
});

test("More's line after the views, the TUI's: Close terminal while it shows, else Show terminal, the rail's toggle",
  () => {
  // an action, no check: not a view (menus.js draws a check only for a line with ON)
  assert.deepEqual(terminalChoice(dock()), { label: "Close terminal", off: false });          // at the dock's foot
  assert.deepEqual(bottomToggle(dock()), { commands: [["layout.hide", { id: TERMINALS }]], shown: false });
  const hidden = dock({ [TERMINALS]: { hidden: true } });
  assert.deepEqual(terminalChoice(hidden), { label: "Show terminal", off: false });
  assert.deepEqual(bottomToggle(hidden), { commands: [["layout.show", { id: TERMINALS }]], shown: true });
  // not a view: off only where none can show, as the rail's Terminal is faint; no stack, nothing to show
  const folded = (/** @type {string} */ active) => {
    const tree = placeTerminals(shipped(), "bottom", { shown: active !== "fold-terminal-none", px: 240 }).tree;
    Object.assign(find(tree, PANEL), { size: { px: RAIL } });
    find(tree, TERMINALS).active = active;
    return tree;
  };
  assert.deepEqual(terminalChoice(folded(terminalId("w1:t1"))), { label: "Close terminal", off: false });
  assert.deepEqual(terminalChoice(folded("fold-terminal-none")),
    { label: "Show terminal", off: true, tip: NO_TERMINAL });
  assert.equal(terminalChoice({ id: "root" }).off, true);
  // the dock opened from its rail by a view's button or the ✦ keeps the terminal hidden at its foot, as chosen
  const railed = dock({ [PANEL]: { size: { px: RAIL } }, [DOCK]: { hidden: true }, [TERMINALS]: { hidden: true },
    [RAIL_BLOCK]: { hidden: false } });
  const shows = (/** @type {[string, any][]} */ commands) => commands.some(([name, args]) =>
    name === "layout.show" && args.id === TERMINALS);
  const hide = { shown: false, px: BOTTOM_PX };
  assert.equal(shows(pickCommands(railed, "changes", { github: true, kept: 420, bottom: hide })), false);
  assert.equal(shows(pickCommands(railed, "changes", { github: true, kept: 420 })), true);
  assert.equal(shows(chatsToggle(railed, true, "files", 420, hide)), false);
});

test("each space keeps its own view, a new one starting on Files; spaces gone drop out as one is kept", () => {
  assert.equal(chosenFor({ sp1: "changes", sp2: "search" }, "sp2"), "search");
  assert.equal(chosenFor({ sp1: "changes" }, "sp3"), "files");                   // a new space
  assert.equal(chosenFor("changes", "sp1"), "files");                           // an older version's one for all
  assert.equal(chosenFor(null, null), "files");
  assert.deepEqual(keepChosen({ sp1: "changes", gone: "issues" }, "sp2", "search", new Set(["sp1", "sp2"])),
    { sp1: "changes", sp2: "search" });
  assert.deepEqual(keepChosen("changes", "sp1", "issues", new Set(["sp1"])), { sp1: "issues" });
  // as the TUI's: the kept one while it is on the row, else Files, else the row's first; never another space's
  assert.equal(shownView(dock({ [DOCK]: { active: "changes" } }), true, chosenFor({}, "sp9")), "files");
  assert.equal(shownView(dock({ files: { hidden: true } }), true, "issues"), "issues");
  assert.equal(shownView(dock({ files: { hidden: true }, [DOCK]: { active: "changes" } }), false, "issues"),
    "search");
});

test("Chats over the view: the ✦ again, Esc or another button brings a view back; shut, it opens", () => {
  const open = dock({ [DOCK]: { active: CHATS_BLOCK } });
  assert.equal(chatsListed(open), true);
  assert.deepEqual(chatsToggle(open, true, "changes"), [["layout.select", { stack: DOCK, child: "changes" }]]);
  assert.deepEqual(chatsToggle(open, false, "issues"), [["layout.select", { stack: DOCK, child: "files" }]]);
  assert.deepEqual(chatsToggle(dock(), true, "files"), [["layout.select", { stack: DOCK, child: CHATS_BLOCK }]]);
  // the ✦ on the rail, Cmd+Shift+R or a chat's clock with the dock a rail or hidden: the dock opened on the list, as
  // the TUI's ✦ opens its sidebar; never a float of its own
  const railed = dock({ [PANEL]: { size: { px: RAIL } } });
  assert.deepEqual(chatsToggle(railed, true, "files", 420).slice(0, 2),
    [["layout.select", { stack: DOCK, child: CHATS_BLOCK }], ["layout.resize", { id: PANEL, px: 420 }]]);
  const hidden = dock({ [PANEL]: { hidden: true } });
  assert.deepEqual(chatsToggle(hidden, true, "files").slice(0, 3), [["layout.select", { stack: DOCK,
    child: CHATS_BLOCK }], ["layout.show", { id: PANEL }], ["layout.resize", { id: PANEL, px: PANEL_PX }]]);
  // the list left in a rail or a hidden dock: not listed, opened again as it is, never put away unseen
  const left = dock({ [PANEL]: { size: { px: RAIL } }, [DOCK]: { active: CHATS_BLOCK } });
  assert.equal(chatsListed(left), false);
  assert.deepEqual(chatsToggle(left, true, "files", 420)[0], ["layout.resize", { id: PANEL, px: 420 }]);
  assert.deepEqual(chatsToggle({ id: "root" }, true, "files"), []);               // another layout: nothing
  // another button while the list shows: that view in its place
  assert.deepEqual(pickCommands(open, "search", { github: true }),
    [["layout.select", { stack: DOCK, child: "search" }]]);
  assert.deepEqual(pickCommands(dock({ [DOCK]: { active: CHATS_BLOCK }, search: { hidden: true } }), "search"),
    [["layout.show", { id: "search" }], ["layout.select", { stack: DOCK, child: "search" }]]);
});

test("Esc in the Chats list, or in its filter, closes it; Esc while a chat is renamed drops the name only", () => {
  const chats = readFileSync(new URL("../mods/herdr-fold/chats.js", import.meta.url), "utf8");
  const list = chats.slice(chats.indexOf("  list(t, rows)"), chats.indexOf("  members(t, row)"));
  assert.match(list, /on_key_down\(\(e, cx\) => this\.escape\(e, cx\)\)/);
  const at = chats.indexOf("  escape(e, cx)"), escape = chats.slice(at, chats.indexOf("\n  }\n", at));
  assert.match(escape, /e\.key !== "escape"/);
  assert.ok(escape.indexOf("this.naming") < escape.indexOf("this.close()"), "a name being typed is dropped first");
});

test("» and « sit at the tab bar's end, the left toggle's row, open, folded or hidden: never moving", () => {
  const panel = readFileSync(new URL("../mods/herdr-fold/panel.js", import.meta.url), "utf8");
  const at = panel.indexOf("export function panelToggle"), toggle = panel.slice(at, panel.indexOf("\n}\n", at));
  assert.doesNotMatch(toggle, /return div\(\)/, "drawn in every state");
  assert.match(toggle, /"chevrons-right"/);
  assert.match(toggle, /"chevrons-left"/);
  assert.doesNotMatch(panel, /"dock-fold"|"rail-open"/, "none in the dock's head or on the rail");
});

const TABS = ["files", "search", "changes", "issues", "agent", "chats"];      // five views, then the ✦

test("the dock's tabs, one square each, the ✦ last; past the card's width the last views leave, never the shown one "
  + "nor the ✦", () => {
  assert.ok(TABS.length * (TAB_H + TAB_GAP) - TAB_GAP <= 192 - 2 * TABS_IN, "all six from 192 px");
  for (const px of [192, PANEL_PX, 900]) assert.deepEqual(tabFit(px, TABS, ["files", "chats"]), TABS);
  assert.deepEqual(tabFit(191, TABS, ["files", "chats"]), ["files", "search", "changes", "issues", "chats"]);
  const narrow = RAIL_BELOW;                                     // the open dock's narrowest: four
  assert.deepEqual(tabFit(narrow, TABS, ["files", "chats"]), ["files", "search", "changes", "chats"]);  // the last
  assert.deepEqual(tabFit(narrow, TABS, ["agent", "chats"]), ["files", "search", "agent", "chats"]);  // not the shown
  assert.deepEqual(tabFit(narrow, TABS, ["chats", "chats"]), ["files", "search", "changes", "chats"]);  // the list
  assert.deepEqual(tabFit(60, TABS, ["issues", "chats"]), ["issues", "chats"]);              // the shown, the ✦
  assert.deepEqual(tabFit(narrow, TABS.filter((id) => id !== "issues"), ["files", "chats"]),  // off GitHub
    ["files", "search", "changes", "chats"]);
});

test("a dock tab: a 28 square, radius 8, its icon 16 alone, 6 in, its name in its tip; the row 8 over and under, 6 "
  + "at the sides, the tabs 2 apart", () => {
  assert.deepEqual([TAB_H, TAB_IN, TAB_ICON, TABS_PAD, TABS_SIDE, TAB_GAP], [28, 6, 16, 8, 6, 2]);
  assert.equal(TAB_ICON + 2 * TAB_IN, TAB_H);                     // the icon in the middle
  assert.equal(TABS_H - 1 - TAB_H, 2 * TABS_PAD);                  // as much room above the tabs as under them
  assert.equal(TABS_IN + TAB_IN, 1 + PAD);                // the first icon in line with the views' words under it
  const panel = readFileSync(new URL("../mods/herdr-fold/panel.js", import.meta.url), "utf8");
  const at = panel.indexOf("const viewTab"), tab = panel.slice(at, panel.indexOf("\n\n", at));
  assert.match(tab, new RegExp(String.raw`\.size\(TAB_H\)\.flex_none\(\)\.flex\(\)\.items_center\(\)`
    + String.raw`\.justify_center\(\)\.rounded\(8\)\.cursor_pointer\(\)\.tooltip\(tip\)`));
  assert.match(tab, /text_color\(shown \|\| hovered \? t\.foreground : t\.muted\)/);     // muted, the shown one not
  assert.match(tab, /e\.bg\(hovered \? t\.hover\s*: t\.raised\)/);                          // the shown one raised
  assert.match(tab, /\.hover\(\(s\) => s\.bg\(t\.hover\)\.text_color\(t\.foreground\)\)/);
  // its state's dot or Changes' count centred on its icon's corner, the dot ringed in the card's color
  assert.match(tab, /cornerDot\(String\(dot\), t\.surface, TAB_IN\)/);
  assert.match(tab, /countBadge\(t, count, TAB_IN\)/);
  assert.doesNotMatch(tab, /text_size|font_(bold|semibold)|on_size_change/, "no words: nothing measured");
  // its icon, name and signals the rail's: one table, one signals()
  const dock = panel.slice(panel.indexOf("export function dockTabs"), panel.indexOf("export function liveDockTabs"));
  assert.match(dock, /MARKS\.filter\(\(\[id\]\) => tabs\.includes\(id\)\)\.map\(\(\[id, name, word\]\)/);
  assert.match(dock, /mark: icon\(name, TAB_ICON\)/);                    // Agent too: the TUI's robot, no brand mark
  assert.match(dock, /\$\{word\} · \$\{agent\.name\}/);                       // its tip names the agent
  assert.match(dock, /\.\.\.signals\(t, id, id === "agent"[^]*?: word, \{ changed, issues, waiting, problems \}\)/);
  const rail = panel.slice(panel.indexOf("export function rail("), panel.indexOf("export const liveRail"));
  assert.match(rail, /signals\(t, panel, word, \{ changed, issues, waiting, problems \}\)/);
  const at2 = panel.indexOf("function signals("), signals = panel.slice(at2, panel.indexOf("\n}\n", at2));
  assert.match(signals, /return \{ dot, count, tip: said \? `\$\{name\} · \$\{said\}` : name \};/);
});

test("a list's rows stand 12 in on both sides: the list 6 in, a row 6 more, a tree's indent at the left", () => {
  for (const name of ["files.js", "main.js", "issues.js", "chats.js"]) {
    const source = readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url), "utf8");
    assert.doesNotMatch(source, /\.pl\(6\)|\.pr\(8\)|\.pl\(6 \+/, `${name}: a row's right as its left`);
  }
});

test("the tab bar's end over the dock: More, then » or «; the ✦ the dock's own, after its views and on its rail",
  () => {
  const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  const tabs = source("tabs.js"), panel = source("panel.js");
  const end = tabs.slice(tabs.indexOf("export const barEnd"), tabs.indexOf("\nexport class TabsView"));
  const order = ['"bar-more", "ellipsis"', "panelToggle(t, open, acts.fold)"].map((part) => end.indexOf(part));
  assert.ok(order.every((at, i) => at > 0 && (i === 0 || at > order[i - 1])), "More, » in that order");
  assert.doesNotMatch(tabs, /sparkle|bar-chats|waiting/, "no ✦ at the bar's end: Chats has one home, the dock");
  // More has no dot: a newer herdr-fold is the status bar's to say; its menu's views and Chats (panelChoices), Close
  // or Show terminal (the rail's toggle), then Settings at About (Settings: the sidebar's, ⌘,)
  assert.match(end, /\{ size: 15, left: true, press: acts\.press \}/);
  assert.match(end, /menu \? null : "More"/);                             // its tip never over its own menu
  assert.match(panel, new RegExp(String.raw`\[\.\.\.\(chats \? \[chats, null\] : \[\]\), \.\.\.panels, null,\s*`
    + String.raw`\{ \.\.\.terminalChoice\(root\), act: toggleBottom \}, null,\s*`
    + String.raw`\{ label: "About herdr-fold", act: \(\) => openSettings\("about"\) \}\], bounds\)`));
  assert.doesNotMatch(panel, /CHATS_LINE/, "Chats is a ✓ among the views, no line of its own");
  assert.doesNotMatch(tabs + panel, /Settings…|Agents open in:/);
  assert.match(tabs, /\.child\(div\(\)\.flex_1\(\)\)\s*\.child\(barEnd\(t, bar, acts/);       // at the bar's end
  // the dock's row: the views, then the ✦ (Lucide's sparkle, its waiting dot at its corner, the number in its tip),
  // raised while its list shows, kept in a narrow card; the rail: after Agent, before Terminal, its press the toggle;
  // both without it while More hides it
  const dock = panel.slice(panel.indexOf("export function dockTabs"), panel.indexOf("export function liveDockTabs"));
  assert.ok(dock.includes("tabs = tabFit(px, [...views, ...(star ? [STAR] : [])], [lit, STAR]);"));
  assert.match(panel, /px: panelPx\(root\) \?\? PANEL_PX, star: starShown\(root\),/);
  assert.match(panel, /const on = [^;]*\(panel === STAR \? star : shown/);
  assert.match(panel, /export const liveRail = [^]*?waiting: waiting\(\), star: starShown\(layout\(\)\) \}/);
  assert.match(panel, /panel === STAR && waiting \? t\.ansi3 : null;/);
  assert.match(panel, /panel === STAR && waiting \? `\$\{waiting\} waiting`/);     // Chats · 2 waiting
  assert.ok(panel.includes("{ pick: (/** @type {string} */ panel) => pickPanel(panel), chats: () => toggleChats() }"));
  assert.match(panel, /\["agent", "bot", "Agent"\], \[STAR, "sparkle", "Chats"\],\s*\["terminal", "square-terminal"/);
  assert.match(panel, /panel === "terminal" \? terminalPress\(\) : panel === STAR \? toggleChats\(\) : railPress\(/);
  assert.doesNotMatch(panel, /function rowButton|"more", "ellipsis"/, "nothing of the bar's end in the dock");
});

test("a count's badge, as VS Code's activity bar's: 14 high, its centre on the icon's top-right corner, growing left",
  () => {
  assert.equal(BADGE, 14);
  for (const [box, glyph] of [[30, 15], [TAB_H, TAB_ICON]]) {            // the rail's square, the dock's tab
    const inset = (box - glyph) / 2, at = badgeSpot(inset);
    assert.deepEqual([box - at - BADGE / 2, at + BADGE / 2], [box - inset, inset], "a digit's centre on the corner");
  }
  assert.deepEqual([badgeSpot(7.5), badgeSpot(6)], [0.5, -1]);         // its top and right, either side of the box's
  const parts = readFileSync(new URL("../mods/herdr-fold/parts.js", import.meta.url), "utf8");
  /** parts.js's statement NAME starts, to its end @param {string} name */
  const piece = (name) => parts.slice(parts.indexOf(name), parts.indexOf(";\n", parts.indexOf(name)));
  // round, BADGE high and at least as wide, its number 10 semibold on a line as high; out of the flow, held by its
  // right, so a longer count grows over its own icon, never into the next tab
  const badge = piece("export const countBadge =");
  assert.match(badge, /div\(\)\.absolute\(\)\.top\(at\)\.right\(at\)/);
  assert.match(badge, /div\(\)\.h\(BADGE\)\.min_w\(BADGE\)\.px\(4\)/);
  assert.match(badge, /\.text_size\(10\)\s*\.line_height\(`\$\{BADGE\}px`\)\.font_semibold\(\)/);
  // the rail's icon stands where it would without it: the badge hangs off the icon's own box
  const from = parts.indexOf("export function iconTab"), tab = parts.slice(from, parts.indexOf("\n}\n", from));
  assert.match(tab, /countBadge\(t, count, \(size - glyph\) \/ 2\)/);
  assert.match(tab, /cornerDot\(\/\*\* @type \{string\} \*\/ \(dot\), t\.chrome\)/);
});

test("the dock's lists keep one inset: a head's field 12 in, a row's highlight 6 in, its first mark or word 12", () => {
  const src = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  const chats = src("chats.js"), issues = src("issues.js"), files = src("files.js"), main = src("main.js");
  const raw = (/** @type {string[]} */ ...parts) => new RegExp(parts.join(""));
  // the heads: the field (Files' folder name) PAD from the card's top and sides
  assert.match(chats, raw(String.raw`h_flex\(\)\.flex_none\(\)\.p\(PAD\)\.pb\(6\)\.gap\(4\)\.items_center\(\)\s*`,
    String.raw`\.child\(field\(t, "chats-filter"`));
  assert.match(issues, raw(String.raw`h_flex\(\)\.flex_none\(\)\.p\(PAD\)\.pb\(6\)\.gap\(6\)\.items_center\(\)\s*`,
    String.raw`\.child\(field\(t, "issue-search"`));
  assert.match(main, raw(String.raw`v_flex\(\)\.flex_none\(\)\.p\(PAD\)\.gap\(6\)[^\n]*\n\s*`,
    String.raw`\.child\(field\(t, "search"`));
  assert.match(files, /h_flex\(\)\.h\(PAD \+ BUTTON\)\.flex_none\(\)\.pl\(PAD\)/);
  // the lists PAD / 2 in, where a row's highlight starts; its first mark or word PAD / 2 further in
  const scrolled = (/** @type {string} */ id) => raw(String.raw`id\("${id}"\)\.flex_1\(\)\.min_h\(0\)`,
    String.raw`\.overflow_y_scrollbar\(\)\.px\(PAD / 2\)\.pb\(PAD / 2\)`);
  assert.match(chats, scrolled("chats"));
  assert.match(issues, scrolled("issues"));
  assert.match(files, scrolled("files-tree"));
  assert.match(main, /div\(\)\.flex_1\(\)\.min_h\(0\)\.relative\(\)\.px\(PAD \/ 2\)\.pb\(PAD \/ 2\)\.text_size\(12\)/);
  assert.match(main, /id\(`hit-\$\{r\.path\}:\$\{r\.line\}`\)\.w_full\(\)\.h\(24\)\.flex_none\(\)\.px\(PAD \/ 2\)/);
  assert.match(files, /\.pl\(PAD \/ 2 \+ depth \* INDENT\)\.pr\(PAD \/ 2\)/);         // a tree's indent at the left
  assert.match(chats, /id\(`space-\$\{row\.name\}`\)\.h\(SPACE_ROW\)\.flex_none\(\)\.px\(PAD \/ 2\)/);
  assert.match(chats, /id\(`chat-\$\{key\}`\)\.h\(CHAT_ROW\)\.flex_none\(\)\.pl\(UNDER\)\.pr\(PAD \/ 2\)/);
  assert.match(chats, /const UNDER = PAD \/ 2 \+ CHEVRON \+ 6;/);      // a chat's mark under its space's name
  // what a list says in its first row's place, its words PAD in, as Issues'
  assert.match(chats, /h_flex\(\)\.min_h\(SPACE_ROW\)\.py\(2\)\.px\(PAD \/ 2\)\.items_center\(\)\.text_size\(12\)/);
  assert.match(issues, /h_flex\(\)\.min_h\(ROW\)\.flex_none\(\)\.px\(PAD \/ 2\)/);
  assert.doesNotMatch(chats, /\.p[xytblr]?\(8\)/, "Chats on the 12 px rhythm, none of its old 8s");
});

test("what was done or went wrong stands under the list, never over its rows: Issues and Chats, as the TUI's foot",
  () => {
    assert.equal(NOTE_MS, 4000);                  // as the TUI's last row: a done thing's line goes, an error stays
    const src = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
      "utf8");
    const issues = src("issues.js"), chats = src("chats.js"), parts = src("parts.js");
    const body = (/** @type {string} */ source, /** @type {string} */ name) => source.slice(source.indexOf(name),
      source.indexOf("\n  }\n", source.indexOf(name)));
    // Issues: its head, its list, then the foot's line; nothing of it beside Open and Closed
    assert.match(body(issues, "  render(t) {"), new RegExp(String.raw`\.children\(shown\.map\(\(issue\) => `
      + String.raw`this\.row\(t, issue, slot\)\)\)\)\s*`
      + String.raw`\.when\(Boolean\(foot\), \(e\) => e\.child\(footNote\(t, foot\)\)\)`));
    assert.doesNotMatch(body(issues, "  states(t, parts) {"), /this\.busy|this\.note/);
    // Chats: the filter right over the list, the line after it; the list's own failure in its first row's place
    const list = body(chats, "  list(t, rows) {");
    assert.ok(list.indexOf("this.note") > list.indexOf('id("chats")'), "the line under the list, not over it");
    assert.match(list, /\.when\(Boolean\(this\.note\), \(e\) => e\.child\(footNote\(t, this\.note\)\)\)/);
    assert.match(list, /this\.failed \? `Couldn't read the chats: \$\{this\.failed\}` : "Loading chats…"/);
    // one line for both, as Files' and Changes' problems: PAD in, PAD / 2 over it, 11, dim or ansi1; done things go
    // (a change made: the same line, its check before its words)
    assert.match(parts, new RegExp(String.raw`export const footNote = \(t, note\) => note\.done && !note\.error\s+`
      + String.raw`\? h_flex\(\)\.flex_none\(\)\.px\(PAD\)\.pt\(PAD / 2\)\.pb\(PAD\)[^]*?`
      + String.raw`: div\(\)\.flex_none\(\)\.px\(PAD\)\.pt\(PAD / 2\)\.pb\(PAD\)`));
    assert.match(body(parts, "export function keepNote"), /!note\.error[^]*cx\.timer\.after\(NOTE_MS/);
    for (const [name, source] of [["issues.js", issues], ["chats.js", chats]]) {
      assert.doesNotMatch(source, /this\.note = (?!null)/, `${name}: its notes through keepNote()`);
    }
  });

test("Issues loading moves nothing: the list's first row stays put, the head's refresh turns to a spinner", () => {
  const one = { issues: [{ number: 42 }], error: null };
  const two = { issues: [{ number: 42 }, { number: 41 }], error: null };
  const parts = (/** @type {any} */ s) => issuesParts({ asked: false, listing: null, shown: 0, filtered: false,
    state: "open", ...s });
  // a refresh with a list shown: before, during, after, the list's first row is its first issue, nothing over it
  assert.deepEqual(parts({ listing: one, shown: 1 }), { refresh: "button", say: null });
  assert.deepEqual(parts({ asked: true, listing: one, shown: 1 }), { refresh: "spinner", say: null });
  assert.deepEqual(parts({ listing: two, shown: 2 }), { refresh: "button", say: null });
  // the first load, a failure, none found: said in the first row's place, which the rows then take, faint as the
  // TUI's and the other views' empty lists; the first load says it there alone, Refresh as it is
  assert.deepEqual(parts({ asked: true }), { refresh: "button", say: ["Loading issues…", "dim"] });
  assert.deepEqual(parts({ asked: true, listing: { issues: [], error: "x" } }).refresh, "spinner");
  assert.deepEqual(parts({ listing: { issues: [], error: "gh: not signed in" } }).say, ["gh: not signed in", "ansi1"]);
  assert.deepEqual(parts({ listing: { issues: [], error: null } }).say, ["No open issues", "dim"]);
  assert.deepEqual(parts({ listing: one, filtered: true }).say, ["No issues match", "dim"]);
  // drawn so: the head (the field, then Open and Closed with the refresh at their end) right over the list, no row
  // that comes and goes between them but the chips of the filters on (issue-types.html); what there is to say first
  // in the list; the spinner as big as the button
  const issues = readFileSync(new URL("../mods/herdr-fold/issues.js", import.meta.url), "utf8");
  const body = (/** @type {string} */ name) => issues.slice(issues.indexOf(name), issues.indexOf("\n  }\n",
    issues.indexOf(name)));
  const render = body("  render(t) {");
  assert.match(render, new RegExp(String.raw`\.child\(this\.field\(t, filtered\)\)\s*\.when\(filtered, \(e\) => `
    + String.raw`e\.child\(filterChips\([^\n]*\)\)\)\s*\.child\(this\.states\(t, parts\)\)\s*`
    + String.raw`\.child\(v_flex\(\)\.id\("issues"\)`));
  assert.match(render, new RegExp(String.raw`\.when\(Boolean\(parts\.say\), \(e\) => e\.child\(this\.say\(t, `
    + String.raw`parts\.say\)\)\)\s*\.children\(`));
  assert.match(body("  states(t, parts) {"), /parts\.refresh === "spinner"/);
  assert.match(body("  states(t, parts) {"), /div\(\)\.id\("issue-loading"\)\.size\(BUTTON\)/);
  assert.match(body("  states(t, parts) {"), /tooltip\("Loading issues…"\)/);
  assert.match(body("  states(t, parts) {"), /iconButton\(t, "issue-refresh", "refresh-cw", "Refresh"/);
  assert.match(body("  say(t, [text, role]) {"), /\.min_h\(ROW\)/);              // a row's height, its words PAD in
});

test("the row's counts and Issues come from the focused folder's repository, no view having shown yet", async () => {
  /** @type {string[]} */
  const asked = [];
  const ask = {
    top: async (/** @type {string} */ cwd) => (asked.push(`top ${cwd}`), cwd.startsWith("/repo") ? "/repo" : null),
    status: async () => (asked.push("status"), { staged: [{}, {}], changes: [{}] }),
    github: async () => (asked.push("github"), "lumenworks/lumen-api"),
  };
  const known = new Map();
  assert.deepEqual(await repoTold({ cwd: "/repo/src", on: null }, ask, known),
    { root: "/repo", github: "lumenworks/lumen-api", changed: 3 });
  assert.deepEqual(await repoTold({ cwd: "/repo", on: null }, ask, known),
    { root: "/repo", github: "lumenworks/lumen-api", changed: 3 });
  assert.equal(asked.filter((a) => a === "github").length, 1);              // a repository's GitHub asked once
  assert.deepEqual(await repoTold({ cwd: "/tmp", on: null }, ask, known), { root: null, github: null, changed: 0 });
  assert.deepEqual(await repoTold({ cwd: null, on: null }, ask, known), { root: null, github: null, changed: 0 });
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  const bar = main.slice(main.indexOf('if (part === "tabs")'), main.indexOf('if (part === "preview")'));
  assert.match(bar, /new RepoLook\(/, "the tab bar, which always shows, looks at the repository");
});

test("the open issues' number by Issues' icon: the repository's once they were shown, asked again 30 s on", () => {
  const core = readFileSync(new URL("../../core/github.py", import.meta.url), "utf8");
  assert.equal(ISSUES_COUNTED, Number(/^COUNTED = (\d+)/m.exec(core)?.[1]));
  const kept = { "lumenworks/lumen-api": { totals: { open: 6, closed: 4 }, at: 1000 } };
  assert.equal(openIssues(kept, "lumenworks/lumen-api"), 6);
  for (const repo of ["lumenworks/harbor-web", null]) assert.equal(openIssues(kept, repo), 0);
  assert.equal(openIssues(null, "lumenworks/lumen-api"), 0);
  const later = 1000 + ISSUES_COUNTED * 1000;
  assert.equal(countDue(kept, "lumenworks/lumen-api", later, ISSUES_COUNTED), true);
  assert.equal(countDue(kept, "lumenworks/lumen-api", later - 1, ISSUES_COUNTED), false);
  // never shown (a stranger's clone): GitHub is not asked about it (SECURITY.md)
  assert.equal(countDue(kept, "lumenworks/harbor-web", later, ISSUES_COUNTED), false);
  assert.equal(countDue(null, "lumenworks/lumen-api", later, ISSUES_COUNTED), false);
  const issues = readFileSync(new URL("../mods/herdr-fold/issues.js", import.meta.url), "utf8");
  assert.match(issues, /if \(answer\.totals\) keepCount\(github, answer\.totals\);/, "kept as the list is shown");
  const panel = readFileSync(new URL("../mods/herdr-fold/panel.js", import.meta.url), "utf8");
  const at = panel.indexOf("function signals("), signals = panel.slice(at, panel.indexOf("\n}\n", at));
  assert.match(signals, /panel === "changes" \? changed : panel === "issues" \? issues : 0/);
  assert.match(panel, /recount\(told\.github, \(repo\) => this\.ask\.count\(repo, told\.root, here\.on\)\)/);
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  assert.match(main, /import \{[^}]*\bGITHUB\b[^}]*\} from "\.\/helper\.js"/, "a missing name would fail unseen");
  assert.match(main, /python\(GITHUB, \["count", repo\], root, on\)\)\.totals/);
});

test("the layout with a terminal stays within the host's 16 levels for layout.set", () => {
  // the host refuses an argument nested deeper ("a host argument may not nest more than 16 levels deep", measured in
  // the demo: 16 by this count passes, 17 throws): {layout: tree}, the tree after withTerminal() added the tab's, at
  // the dock's foot or under the centre
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  const depth = (/** @type {any} */ v) => (v && typeof v === "object"
    ? 1 + Math.max(0, ...Object.values(v).map(depth)) : 0);
  const { tree } = withTerminal(root, "w1:t1", "w1/t1");
  for (const shown of [tree, placeTerminals(tree, "bottom").tree]) {
    assert.ok(depth({ layout: shown }) <= 16, `depth ${depth({ layout: shown })}`);
  }
});

test("a card keeps PAD inside on every side: the terminals' text, a view's words", () => {
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  const parts = readFileSync(new URL("../mods/herdr-fold/parts.js", import.meta.url), "utf8");
  const space = /^export const SPACE = \[([\d, ]+)\];/m.exec(parts)?.[1].split(",").map(Number) ?? [];
  assert.ok(space.includes(PAD) && space.includes(PAD / 2), "PAD and a row's pad, halfway in, on the scale");
  assert.ok(/^export \{ PAD \};/m.test(parts), "parts.js hands logic.js's PAD to the views, no value of its own");
  assert.deepEqual(root.terminal_padding, [PAD, PAD]);                          // the centre's and the dock's
});

/** herdr-fold's layout as the app has it, its tab's terminal in its stack, shown (withTerminal's, the follower's). */
function shipped() {
  const tree = withTerminal(JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8")),
    "w1:t1", "w1/t1").tree;
  find(tree, TERMINALS).active = terminalId("w1:t1");
  return tree;
}
/** The ids of node ID's children in ROOT. @param {any} root @param {string} id */
const kids = (root, id) => find(root, id).children.map((/** @type {any} */ c) => c.id);

test("folded to its rail, the dock puts the tab's terminal under the centre, as VS Code's panel; open, back", () => {
  const open = shipped();
  assert.deepEqual(kids(open, CENTER), ["main"]);                          // the tab alone while the dock is open
  assert.equal(terminalsAt(open), "dock");
  assert.equal(find(open, TERMINALS).size.weight, TERMINALS_WEIGHT);
  assert.equal(find(open, CENTER).gap, 8);                                  // the dock's gap over the terminal's card
  const down = placeTerminals(open, "bottom", { shown: true, px: 300 });
  assert.equal(down.changed, true);
  assert.deepEqual(kids(down.tree, CENTER), ["main", TERMINALS]);           // the centre's width, under the tab
  assert.deepEqual([find(down.tree, TERMINALS).size, find(down.tree, TERMINALS).hidden], [{ px: 300 }, false]);
  assert.deepEqual(kids(down.tree, PANEL), [DOCK, RAIL_BLOCK]);
  assert.equal(find(down.tree, TERMINALS).children.length, 2);             // its terminals go with it
  assert.equal(placeTerminals(down.tree, "bottom").changed, false);         // there already: nothing to write
  assert.equal(find(placeTerminals(open, "bottom", { shown: false }).tree, TERMINALS).hidden, true);   // as chosen
  const back = placeTerminals(down.tree, "dock");
  assert.deepEqual(kids(back.tree, PANEL), [DOCK, TERMINALS, RAIL_BLOCK]);  // back at the dock's foot, as it was
  assert.deepEqual([find(back.tree, TERMINALS).size, find(back.tree, TERMINALS).hidden],
    [{ weight: TERMINALS_WEIGHT }, false]);
  const depth = (/** @type {any} */ v) => (v && typeof v === "object" ? 1 + Math.max(0, ...Object.values(v).map(depth))
    : 0);
  assert.ok(depth({ layout: down.tree }) <= 16, `depth ${depth({ layout: down.tree })}`);   // the host's most
});

test("the dock's » folds it with its terminal under the centre at the height last dragged; « brings it back", () => {
  const open = shipped();
  const folded = railToggle(open, 368, { shown: true, px: 300 });
  assert.deepEqual(folded[0], ["layout.resize", { id: PANEL, px: RAIL }]);
  const set = folded.find(([name]) => name === "layout.set");
  assert.ok(set, "the terminal moved by a layout.set");
  assert.equal(terminalsAt(set[1].layout), "bottom");
  assert.deepEqual(folded.filter(([name, args]) => args.id === TERMINALS && name !== "layout.set"),
    [["layout.resize", { id: TERMINALS, px: 300 }], ["layout.show", { id: TERMINALS }]]);
  assert.deepEqual(folded.filter(([, args]) => [DOCK, RAIL_BLOCK].includes(args.id)),
    [["layout.hide", { id: DOCK }], ["layout.show", { id: RAIL_BLOCK }]]);
  // as the app has it then: the height dragged kept, hidden by the rail's Terminal kept for the next fold
  const railed = set[1].layout;
  Object.assign(find(railed, PANEL), { size: { px: RAIL } });
  Object.assign(find(railed, DOCK), { hidden: true });
  Object.assign(find(railed, RAIL_BLOCK), { hidden: false });
  find(railed, TERMINALS).size = { px: 280 };
  assert.equal(bottomPx(railed), 280);
  assert.equal(bottomPx(open), null);
  assert.deepEqual(railFollow(railed, { shown: true, px: 280 }), []);          // as it should be: nothing to do
  assert.equal(bottomShown(railed), true);
  assert.deepEqual(bottomToggle(railed), { commands: [["layout.hide", { id: TERMINALS }]], shown: false });
  find(railed, TERMINALS).hidden = true;
  assert.equal(bottomShown(railed), false);
  assert.deepEqual(railFollow(railed, { shown: false, px: 280 }), []);         // hidden stays hidden
  assert.deepEqual(bottomToggle(railed), { commands: [["layout.show", { id: TERMINALS }]], shown: true });
  // the dock open: the same toggle at its foot, More's; the choice goes with it, back at the foot hidden or shown
  assert.deepEqual(bottomToggle(open), { commands: [["layout.hide", { id: TERMINALS }]], shown: false });
  const terminal = (/** @type {[string, any][]} */ commands) => commands.filter(([name, args]) =>
    args.id === TERMINALS && name !== "layout.set");
  const opened = railToggle(railed, 368, { shown: false, px: 280 });
  const back = opened.find(([name]) => name === "layout.set");
  assert.ok(back && terminalsAt(back[1].layout) === "dock");
  assert.equal(find(back[1].layout, TERMINALS).hidden, true);
  assert.deepEqual(terminal(opened),
    [["layout.resize", { id: TERMINALS, weight: TERMINALS_WEIGHT }], ["layout.hide", { id: TERMINALS }]]);
  assert.deepEqual(terminal(railToggle(railed, 368, { shown: true, px: 280 })),
    [["layout.resize", { id: TERMINALS, weight: TERMINALS_WEIGHT }], ["layout.show", { id: TERMINALS }]]);
  assert.deepEqual(railFollow(open, { shown: false, px: 280 }), [["layout.hide", { id: TERMINALS }]]);
  assert.equal(BOTTOM_PX, 240);                                                // its first height
});

test("Changes moves nothing: its list and Graph keep their place through a run, a failure, typing, an offer, a link",
  () => {
    const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
    const issues = readFileSync(new URL("../mods/herdr-fold/issues.js", import.meta.url), "utf8");
    const body = (/** @type {string} */ source, /** @type {string} */ name) => source.slice(source.indexOf(name),
      source.indexOf("\n  }\n", source.indexOf(name)));
    const composer = body(main, "  composer(t) {"), repository = body(main, "  repository(t) {");
    // above the list, two rows of the composer and nothing that comes and goes: the push offered is said in the
    // empty field, the issue the next commit fixes is a chip in it
    assert.equal(composer.match(/\.child\(h_flex\(\)\.gap\(8\)/g)?.length, 2);
    assert.doesNotMatch(composer, /fixesLine\(|\.when\(Boolean\(this\.offer\), \(e\) => e\.child\(div\(\)/);
    assert.match(composer, /this\.offer \?\? "Commit message"/);
    assert.match(composer, /\.when\(Boolean\(this\.linked\), \(e\) => e\.child\(fixesChip\(t, /);
    assert.match(issues, /export function fixesChip\(t, linked, unlink\)/);
    // a run: the sync's glyph a spinner, its tip the step; Commit keeps its own words
    assert.match(repository, /step \? div\(\)\.size\(14\)[^]*?frames\(SPINNER, 100\)[^]*?: icon\("refresh-cw"\)/);
    assert.match(repository, /step \?\? "Sync"/);
    assert.doesNotMatch(composer, /this\.busy \?\?/);
    // who writes, in ✦'s tip while the field holds words, a spinner in it then
    assert.match(composer, /\.tooltip\(writing \?\? "Write message"\)/);
    // a failure: the dock's foot line over the card's last strip, red until the next action or its ×
    assert.match(body(main, "  problem(t) {"), /\.absolute\(\)\.left_0\(\)\.right_0\(\)\.bottom_0\(\)/);
    assert.match(body(main, "  panel(t) {"), /return frame\.relative\(\)\.child\(this\.repository\(t\)\)/);
  });

test("Changes without a repository: its empty line alone, as the TUI's; never the toast's dot", () => {
  const view = (/** @type {any} */ over) => ({ root: null, note: null, loading: false, ...over });
  assert.deepEqual([view({ note: "Not a git repository" }), view({ note: "Not a git repository", loading: true }),
    view(), view({ loading: true }), view({ root: "/w/lumen-api", note: "Nothing to commit" })].map(noRepository),
  [true, true, true, false, false]);           // a home folder, looked at again, no folder; a first look; a failure
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  // a toast's props in a field of its own: Changes' words once drew the toast, an accent dot and nothing else
  assert.equal(main.match(/this\.toast = /g)?.length, 1);
  assert.doesNotMatch(main, /noteToast\(t, this\.note\)/);
  assert.match(main, /if \(noRepository\(this\)\) return frame\.child\(this\.list\(t\)\);/);
  assert.match(main, /if \(key !== this\.key\) this\.refresh\(cx\);/);    // another space shown during a look
});

test("folded, a tab with no terminal leaves the centre whole: no stand-in under it; one coming back shows it", () => {
  const open = shipped();
  const railed = (/** @type {string} */ active) => {
    const tree = placeTerminals(open, "bottom", { shown: true, px: 240 }).tree;
    Object.assign(find(tree, PANEL), { size: { px: RAIL } });
    Object.assign(find(tree, DOCK), { hidden: true });
    Object.assign(find(tree, RAIL_BLOCK), { hidden: false });
    find(tree, TERMINALS).active = active;
    return tree;
  };
  const none = railed("fold-terminal-none"), one = railed(terminalId("w1:t1"));
  assert.deepEqual(railFollow(none, { shown: true, px: 240 }), [["layout.hide", { id: TERMINALS }]]);
  find(none, TERMINALS).hidden = true;
  assert.deepEqual(railFollow(none, { shown: true, px: 240 }), []);            // stays out while there is none
  find(one, TERMINALS).hidden = true;                                          // as it was while there was none
  assert.deepEqual(railFollow(one, { shown: true, px: 240 }), [["layout.show", { id: TERMINALS }]]);
  assert.deepEqual(railFollow(one, { shown: false, px: 240 }), []);           // unless a Terminal toggle hid it
  // folded with none: it goes under the centre hidden, the choice kept as it was
  const nothing = JSON.parse(JSON.stringify(open));
  find(nothing, TERMINALS).active = "fold-terminal-none";
  const folded = railToggle(nothing, 368, { shown: true, px: 240 });
  assert.equal(find(folded.find(([name]) => name === "layout.set")[1].layout, TERMINALS).hidden, true);
  assert.deepEqual(folded.filter(([name, args]) => args.id === TERMINALS && name === "layout.hide").length, 1);
});

test("a view floating beside the rail is as tall as dragged: its head and 3 rows at least, the rail's height at most",
  () => {
    // the least: the float's head (36), the view's own head, 3 of its rows, the grip; each view's own
    const views = ["files", "search", "issues", "changes", "agent"];
    assert.deepEqual(Object.fromEntries(views.map((v) => [v, floatMin(v)])),
      { files: 36 + 38 + 3 * 26 + 12, search: 36 + 81 + 3 * 24 + 12,
        issues: 36 + 38 + 84 + 3 * 48 + 12, changes: 36 + 58 + 97 + 3 * 26 + 12 + 12,
        agent: 36 + 44 + 37 + 4 + 28 + 2 * 26 + 12 });       // its head, its health line, a section and two rows
    assert.equal(FLOAT_GRIP, 12);
    // the most: the rail's height, from the centre card's top under the tab bar to its foot over the status bar
    const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
    assert.equal(floatMax(700, root), 700);
    // as kept for the view, inside those; else the most; the rail not measured yet: a height that fits a laptop
    assert.equal(railFloatPx("files", { files: 300 }, 700, root), 300);
    assert.equal(railFloatPx("files", { files: 90 }, 700, root), floatMin("files"));
    assert.equal(railFloatPx("files", { files: 5000 }, 700, root), floatMax(700, root));
    assert.equal(railFloatPx("search", { files: 300 }, 700, root), floatMax(700, root));
    assert.equal(railFloatPx("files", null, null, root), 560);
    // kept per view, the others as they were; a drag clamped to the same bounds
    assert.deepEqual(keepFloat({ files: 300, gone: "x" }, "issues", 420), { files: 300, issues: 420 });
    assert.deepEqual(keepFloat("old", "files", 250), { files: 250 });
    assert.equal(dragPx({ y: 500, px: 400 }, 560, 200, 700), 460);
    assert.equal(dragPx({ y: 500, px: 400 }, 100, 200, 700), 200);
    assert.equal(dragPx({ y: 500, px: 400 }, 900, 200, 700), 700);
    // drawn so: the window as tall as its content (no height of its own), the grip at the panel's foot
    const panel = readFileSync(new URL("../mods/herdr-fold/panel.js", import.meta.url), "utf8");
    const at = panel.indexOf("export function openRail"), open = panel.slice(at, panel.indexOf("\n}\n", at));
    assert.doesNotMatch(open, /height:/);
    assert.match(panel, /cursor_row_resize\(\)/);
    assert.match(panel, /e\.click_count === 2 \? size\.toggle\(cx\) : size\.press\(e\)/);
  });

test("the rail's Terminal shows and hides the terminal under the centre, lit while shown; no window of its own", () => {
  const panel = readFileSync(new URL("../mods/herdr-fold/panel.js", import.meta.url), "utf8");
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  assert.doesNotMatch(panel, /rail-terminal|float-head/);
  assert.doesNotMatch(main, /float-head/);
  const at = panel.indexOf("export function rail("), rail = panel.slice(at, panel.indexOf("\n}\n", at));
  assert.ok(rail.includes('panel === "terminal" ? terminalPress() : panel === STAR ? toggleChats() : railPress(panel, '
    + "e.bounds)"));
  assert.match(rail, /active: lit/);
  assert.match(rail, /tip: off \? NO_TERMINAL : lit && panel === "terminal" \? `\$\{word\} · shown` : tip,/);
  assert.equal(NO_TERMINAL, "No terminal in this tab");
});

test("the right dock folds to its rail and opens again, as its » and « and a drag do it", () => {
  /** @param {number} px @param {{ hidden?: boolean, rail?: boolean }} [shown] */
  const tree = (px, { hidden = false, rail = false } = {}) => dock({ [PANEL]: { hidden, size: { px } },
    [DOCK]: { hidden: rail }, [TERMINALS]: { hidden: rail }, [RAIL_BLOCK]: { hidden: !rail } });
  /** @param {boolean} open the card (its row over its view) and the terminal's, else the rail */
  const blocks = (open) => [[open ? "layout.show" : "layout.hide", { id: DOCK }],
    [open ? "layout.show" : "layout.hide", { id: TERMINALS }],
    [open ? "layout.hide" : "layout.show", { id: RAIL_BLOCK }]];
  assert.equal(panelRailed(tree(RAIL, { rail: true })), true);
  assert.equal(panelRailed(tree(PANEL_PX)), false);
  assert.deepEqual(railToggle(tree(420), 368), [["layout.resize", { id: PANEL, px: RAIL }], ...blocks(false)]);
  assert.deepEqual(railToggle(tree(RAIL, { rail: true }), 420), [["layout.resize", { id: PANEL, px: 420 }],
    ...blocks(true)]);
  assert.deepEqual(railToggle(tree(RAIL, { rail: true }), undefined)[0],
    ["layout.resize", { id: PANEL, px: PANEL_PX }]);
  assert.deepEqual(railToggle(tree(420, { hidden: true }), 368), [["layout.show", { id: PANEL }],
    ["layout.resize", { id: PANEL, px: 420 }]]);
  // dragged narrow: the rail's blocks at once, its width once let go (dockRest), never fighting the drag; dragged
  // wide again: the dock; hidden: nothing
  assert.deepEqual(railFollow(tree(120)), blocks(false));
  assert.deepEqual(railFollow(tree(300, { rail: true })), blocks(true));
  assert.deepEqual(railFollow(tree(RAIL, { rail: true })), []);
  assert.deepEqual(railFollow(tree(120, { hidden: true })), []);
  assert.equal(panelShown(tree(420)), true);
  assert.equal(panelShown(tree(420, { hidden: true })), false);
  assert.equal(panelShown({ id: "root" }), false);
  assert.equal(PANEL, "fold-panel");                       // herdr-fold's own id: the app's Settings leaves it alone
});

test("a side let go of comes to rest as the TUI's: a rail widened past 24 px opens as its toggle does, else the rail",
  () => {
    assert.deepEqual([UNFOLD, SETTLE], [24, 300]);         // the TUI's 3 cells; a drag's width unchanged that long
    // from its rail: a nudge back to the rail, a drag past UNFOLD the width it had open, however far it went
    assert.equal(restWidth(RAIL + UNFOLD, RAIL, RAIL, 368), RAIL);
    assert.equal(restWidth(RAIL + UNFOLD + 1, RAIL, RAIL, 368), 368);
    assert.equal(restWidth(300, RAIL, RAIL, 368), 368);
    assert.equal(restWidth(368, RAIL, RAIL, 368), null);   // « or a view's key opened it: as it is
    // from open: narrower than 160 the rail, else as dragged
    assert.equal(restWidth(120, 368, RAIL, 368), RAIL);
    assert.equal(restWidth(200, 368, RAIL, 368), null);
    // first seen (a start): a rail at its own width, an open one as it is; none: nothing
    assert.equal(restWidth(120, null, RAIL, 368), RAIL);
    assert.equal(restWidth(RAIL, null, RAIL, 368), null);
    assert.equal(restWidth(420, null, RAIL, 368), null);
    assert.equal(restWidth(null, RAIL, RAIL, 368), null);
  });

test("a side's rest counts once its own setting held: a pause mid-drag never turns a fold into an unfold", () => {
  const rest = (/** @type {number | null} */ from, /** @type {number} */ px) => {
    const to = restWidth(px, from, RAIL, 368);
    return to ?? px;
  };
  /** @param {any} seen @param {number} px */
  const step = (seen, px) => restAt(seen, px, (/** @type {number | null} */ from) => rest(from, px));
  // let go narrower than 160: set to the rail, which counts once it holds there
  const seen = { px: null, from: 368, pending: null };
  step(seen, 150);
  assert.deepEqual([seen.from, seen.pending], [368, RAIL]);
  step(seen, RAIL);
  assert.deepEqual([seen.from, seen.pending], [RAIL, null]);
  // a pause at 150 mid-drag set the rail, the drag went on to 145 and let go: still a fold, from the open width
  const paused = { px: null, from: 368, pending: null };
  step(paused, 150);
  step(paused, 145);
  assert.deepEqual([paused.from, paused.pending], [368, RAIL]);
  // a rail widened and let go: open as « opens it, which counts once it holds
  const rail = { px: null, from: RAIL, pending: null };
  step(rail, 130);
  assert.equal(rail.pending, 368);
  step(rail, 368);
  assert.deepEqual([rail.from, rail.pending], [368, null]);
  // let go where it may stay: rested there at once
  const open = { px: null, from: 368, pending: null };
  step(open, 300);
  assert.deepEqual([open.from, open.pending], [300, null]);
});

test("the right dock let go of: narrowed under 160 its rail, a rail widened the dock as « opens it; hidden, as it is",
  () => {
    /** @param {number} px @param {{ hidden?: boolean, rail?: boolean }} [shown] */
    const tree = (px, { hidden = false, rail = false } = {}) => dock({ [PANEL]: { hidden, size: { px } },
      [DOCK]: { hidden: rail }, [TERMINALS]: { hidden: rail }, [RAIL_BLOCK]: { hidden: !rail } });
    // narrowed while open: the rail's blocks came at once (railFollow), its width once let go
    assert.deepEqual(dockRest(tree(120, { rail: true }), 368, 420),
      { to: RAIL, open: false, commands: [["layout.resize", { id: PANEL, px: RAIL }]] });
    // a rail widened: the dock at the width it had, its card and terminal back, the rail gone
    assert.deepEqual(dockRest(tree(130, { rail: true }), RAIL, 420), { to: 420, open: true, commands: [
      ["layout.resize", { id: PANEL, px: 420 }], ["layout.show", { id: DOCK }], ["layout.show", { id: TERMINALS }],
      ["layout.hide", { id: RAIL_BLOCK }]] });
    assert.deepEqual(dockRest(tree(130, { rail: true }), RAIL, undefined).to, PANEL_PX);
    // a nudge: back to the rail; open as dragged: nothing to do, its width the one « opens to
    assert.deepEqual(dockRest(tree(90, { rail: true }), RAIL, 420).commands,
      [["layout.resize", { id: PANEL, px: RAIL }]]);
    assert.deepEqual(dockRest(tree(300), 368, 420), { to: 300, open: true, commands: [] });
    assert.deepEqual(dockRest(tree(120, { hidden: true }), 368, 420), { to: 120, open: false, commands: [] });
    // its terminal moves back from under the centre with it
    const folded = placeTerminals(shipped(), "bottom", { shown: true, px: 240 }).tree;
    Object.assign(find(folded, PANEL), { size: { px: 140 } });
    Object.assign(find(folded, DOCK), { hidden: true });
    Object.assign(find(folded, RAIL_BLOCK), { hidden: false });
    const back = dockRest(folded, RAIL, 400, { shown: true, px: 240 }).commands;
    assert.equal(terminalsAt(back.find(([name]) => name === "layout.set")[1].layout), "dock");
  });

test("the left sidebar let go of as the right dock: under 160 its rail, a rail widened past 24 px open again", () => {
  /** @param {number} px @param {boolean} [hidden] */
  const at = (px, hidden = false) => ({ id: "root", children: [{ id: "sidebar", size: { px }, hidden }] });
  assert.deepEqual([sidebarRail(true), sidebarRail(false), SIDEBAR_PX], [76, 44, 268]);
  assert.deepEqual(sidebarRest(at(140), 268, 300, true), { to: 76, open: false,
    commands: [["layout.resize", { id: "sidebar", px: 76 }]] });
  assert.deepEqual(sidebarRest(at(130), 76, 300, true), { to: 300, open: true,
    commands: [["layout.resize", { id: "sidebar", px: 300 }]] });
  assert.equal(sidebarRest(at(130), 76, undefined, true).to, SIDEBAR_PX);
  assert.deepEqual(sidebarRest(at(90), 76, 300, true).commands, [["layout.resize", { id: "sidebar", px: 76 }]]);
  assert.deepEqual(sidebarRest(at(320), 268, 300, true), { to: 320, open: true, commands: [] });
  assert.deepEqual(sidebarRest(at(140, true), 268, 300, true), { to: 140, open: false, commands: [] });
  assert.deepEqual(sidebarRest({ id: "root" }, null, 300, true), { to: null, open: false, commands: [] });
  // off macOS the rail is 44, but never under the layout's least (76 here): a nudge from there stays a nudge
  const least = (/** @type {number} */ px) => ({ id: "root", children: [{ id: "sidebar", size: { px }, min: 76 }] });
  assert.deepEqual(sidebarRest(least(90), 76, 300, false).commands, [["layout.resize", { id: "sidebar", px: 76 }]]);
  assert.equal(sidebarRest(least(110), 76, 300, false).to, 300);
});

test("the left sidebar is open or a rail, never hidden: shown again at once; its footer while open", () => {
  /** @param {number} px @param {{ hidden?: boolean, footer?: boolean }} [how] */
  const at = (px, { hidden = false, footer = true } = {}) => ({ id: "root", children: [
    { id: "sidebar", size: { px }, hidden, children: [{ id: "sidebar-footer", hidden: !footer }] }] });
  assert.deepEqual(sidebarFollow(at(76)), [["layout.hide", { id: "sidebar-footer" }]]);
  assert.deepEqual(sidebarFollow(at(76, { footer: false })), []);
  assert.deepEqual(sidebarFollow(at(268, { footer: false })), [["layout.show", { id: "sidebar-footer" }]]);
  assert.deepEqual(sidebarFollow(at(268)), []);
  assert.deepEqual(sidebarFollow(at(268, { hidden: true })), [["layout.show", { id: "sidebar" }]]);
  assert.deepEqual(sidebarFollow({ id: "root" }), []);
  // the toggle: open, folded to its rail; a rail, open the width it had; hidden (the app's own key), shown open
  assert.deepEqual(sidebarToggle(at(268), true, 300), [["layout.resize", { id: "sidebar", px: 76 }]]);
  assert.deepEqual(sidebarToggle(at(76), true, 300), [["layout.resize", { id: "sidebar", px: 300 }]]);
  assert.deepEqual(sidebarToggle(at(76), false, undefined), [["layout.resize", { id: "sidebar", px: SIDEBAR_PX }]]);
  assert.deepEqual(sidebarToggle(at(268, { hidden: true }), true, 300), [["layout.show", { id: "sidebar" }]]);
  assert.deepEqual(sidebarToggle(at(76, { hidden: true }), true, 300), [["layout.show", { id: "sidebar" }],
    ["layout.resize", { id: "sidebar", px: 300 }]]);
  assert.deepEqual(sidebarToggle({ id: "root" }, true, 300), []);
});

test("a float beside a rail is gone once its side opens or hides: never the panel and its float at once", () => {
  const side = (px, hidden = false) => ({ id: "root", children: [{ id: "sidebar", size: { px }, hidden }] });
  assert.equal(floatStale("spaces", side(76)), false);
  assert.equal(floatStale("spaces", side(268)), true);
  assert.equal(floatStale("spaces", side(76, true)), true);
  const right = (px, hidden = false) => dock({ [PANEL]: { hidden, size: { px } } });
  for (const view of ["files", "changes"]) {
    assert.equal(floatStale(view, right(RAIL)), false);
    assert.equal(floatStale(view, right(PANEL_PX)), true);
    assert.equal(floatStale(view, right(RAIL, true)), true);
  }
  // a side's float as its shared value names it, else none
  assert.deepEqual(floating({ panel: "changes", overlay: "o7" }), { panel: "changes", overlay: "o7" });
  assert.equal(floating({ panel: "changes" }), null);
  assert.equal(floating("o7"), null);
  assert.equal(floating(null), null);
});

test("a press outside a float closes it, never one in a menu it opened nor on its side's own controls", () => {
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  Object.assign(find(root, PANEL), { size: { px: RAIL } });
  Object.assign(find(root, "sidebar"), { size: { px: RAIL } });
  const end = toggleRoom(root, 26) + 2 * 26 + 4;          // the tab bar's More and «, from the window's edge
  const at = (/** @type {number} */ x, /** @type {number} */ y) => ({ x, y });
  // a view's float: the centre, a tab, the title row close it; the rail's column and the bar's end are its own
  assert.equal(pressCloses("changes", at(500, 400), root, 1280, end, false), true);
  assert.equal(pressCloses("changes", at(300, 60), root, 1280, end, false), true);       // a tab
  assert.equal(pressCloses("changes", at(1250, 20), root, 1280, end, false), true);      // the title row
  assert.equal(pressCloses("changes", at(1230, 300), root, 1280, end, false), false);    // a rail icon
  assert.equal(pressCloses("changes", at(1200, 60), root, 1280, end, false), false);     // More
  assert.equal(pressCloses("changes", at(1170, 60), root, 1280, end, false), true);      // the bar, where ✦ was
  assert.equal(pressCloses("changes", at(1230, 60), root, 1280, end, false), false);     // «
  assert.equal(pressCloses("changes", at(40, 300), root, 1280, end, false), true);       // the left rail
  // Spaces' float: the left rail and its head (its toggle) are its own; the right rail is not
  assert.equal(pressCloses("spaces", at(40, 300), root, 1280, end, false), false);
  assert.equal(pressCloses("spaces", at(40, 60), root, 1280, end, false), false);
  assert.equal(pressCloses("spaces", at(1230, 300), root, 1280, end, false), true);
  assert.equal(pressCloses("spaces", at(40, 20), root, 1280, end, false), true);
  // while a menu or a window of the mod is up, a press anywhere is the float's own (a choice in its menu)
  assert.equal(pressCloses("changes", at(500, 400), root, 1280, end, true), false);
  const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  const sidebar = source("sidebar.js"), menus = source("menus.js"), main = source("main.js");
  assert.match(sidebar, /\.on_mouse_down_out\(\(e\) => \{\s+if \(pressCloses\(panel, e\.position, layout\(\)/);
  assert.match(sidebar, /menusOpen\(\)\.length > 0 \|\| settingsOpen\(\)/);
  // a menu marked up as it opens, forgotten however it closes (its choice, Esc, a press beside); none after a start
  assert.match(menus,
    /this\.overlay = openOverlay\([^]*?\);\n {4}setShared\(MENUS, \[\.\.\.menusOpen\(\), this\.overlay\]\);/);
  assert.match(main.slice(main.indexOf("  async close() {")), /if \(this\.popup\) menuGone\(this\.popup\.overlay\);/);
  assert.match(main, /forgetFloats\(\);\s+forgetMenus\(\);/);
});

test("a float always opens beside its rail, the one floating before closed first: no window kept by its key", () => {
  const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  const body = (/** @type {string} */ text, /** @type {string} */ name) => text.slice(text.indexOf(name),
    text.indexOf("\n}\n", text.indexOf(name)));
  const rail = body(source("panel.js"), "export function openRail("), dock = body(source("sidebar.js"),
    "function openFloat(");
  for (const [open, mark] of [[rail, "RAIL_FLOAT"], [dock, "DOCK_FLOAT"]]) {
    assert.doesNotMatch(open, /key:/);
    assert.match(open, new RegExp(`shutFloat\\(${mark}\\);`));
    assert.ok(open.indexOf("shutFloat(") < open.indexOf("openOverlay("));
  }
  assert.doesNotMatch(rail, /bounds \?/);                  // a key's float beside the rail too
});

test("both rails as one: on the side's level, their first icons level, each toggle over its rail, one pair of tips",
  () => {
    const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
    const rail = find(root, RAIL_BLOCK);
    assert.deepEqual([find(root, "sidebar").background, rail.background, rail.radius], ["chrome", "chrome", 10]);
    assert.equal(rail.border, undefined);                  // its icons start where the left's do: no edge over them
    assert.equal(find(root, "sidebar-trigger"), null);    // the left's toggle is in its head, over its rail
    assert.deepEqual(find(root, "top").children.map((/** @type {any} */ c) => c.id), ["tabs"]);
    const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
      "utf8");
    const sidebar = source("sidebar.js"), panel = source("panel.js");
    // the first icon: the left one under its head, the right one inside the work body's pad, both at one height
    const left = Number(/v_flex\(\)\.flex_1\(\)\.pt\((\d+)\)\.gap\(12\)\.items_center\(\)/.exec(sidebar)?.[1]);
    const right = Number(/id\("panel-rail"\)\.size_full\(\)\.items_center\(\)\.pt\((\d+)\)/.exec(panel)?.[1]);
    assert.equal(find(root, "title").size.px + find(root, "sidebar-head").size.px + left,
      find(root, "title").size.px + find(root, "top").size.px + find(root, "work-body").padding + right);
    // the toggles: the left's in its head, centred over its rail when folded, as the right's « over its own
    const head = sidebar.slice(sidebar.indexOf("export function sidebarHead"), sidebar.indexOf("\n}\n",
      sidebar.indexOf("export function sidebarHead")));
    assert.match(head, /\.when\(!open, \(e\) => e\.justify_center\(\)\)/);
    assert.match(head, /open \? "Collapse to icons" : "Expand panels"/);
    assert.match(panel, /open \? "Collapse to icons"\s+: "Expand panels"/);
    assert.doesNotMatch(sidebar, /Hide sidebar|Show sidebar|sidebarTrigger/);
  });

test("Cmd+Option+B folds and opens the right dock, Cmd+B's twin for the left", () => {
  const keys = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"));
  assert.equal(keys["layout:herdr-fold"]["cmd-alt-b"], "herdr-fold.panels");
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  assert.match(main, /else if \(asked === "panels"\) foldDock\(\);/);
});

test("with Chats open, » or « closes it and does its own action at once; More keeps it",
  () => {
    // » with the list in the dock's view place: the view back, then the fold; « opens; a rail never has the list
    const tree = (/** @type {number} */ px, /** @type {string} */ active) => dock({ [PANEL]: { size: { px } },
      [DOCK]: { active, hidden: px < 160 }, [TERMINALS]: { hidden: px < 160 }, [RAIL_BLOCK]: { hidden: px >= 160 } });
    const folded = foldCommands(tree(368, CHATS_BLOCK), false, "changes", 368);
    assert.deepEqual(folded[0], ["layout.select", { stack: DOCK, child: "changes" }]);
    assert.deepEqual(folded.slice(1), railToggle(tree(368, CHATS_BLOCK), 368));
    assert.deepEqual(foldCommands(tree(368, "files"), false, "files", 368), railToggle(tree(368, "files"), 368));
    assert.deepEqual(foldCommands(tree(RAIL, "files"), false, "files", 400), railToggle(tree(RAIL, "files"), 400));
    const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
      "utf8");
    const panel = source("panel.js"), tabs = source("tabs.js"), sidebar = source("sidebar.js");
    assert.match(panel, /export const foldDock = \(\) => runPanel\(foldCommands\(layout\(\)/);
    // More: a float beside the rail closed, its menu opened; while Chats shows, kept, More listing Show archived
    // first; the rail's Terminal: the float closed, the terminal toggled
    assert.match(tabs, new RegExp(String.raw`shutFloat\(RAIL_FLOAT\);[^\n]*\n\s*`
      + String.raw`openMore\(this\.menus, this\.more, chatsShown\(\) \? archivedChoice\(\) : null\);`));
    assert.match(panel.slice(panel.indexOf("export function terminalPress")),
      /shutFloat\(RAIL_FLOAT\);\s+toggleBottom\(\);/);
    // the folded sidebar's own buttons close Spaces' float as they act
    assert.match(sidebar, /`dock-\$\{id\}`, glyph, name,\s*\(\) => \(shutFloat\(DOCK_FLOAT\), act\(\)\)/);
  });

test("Esc in a float goes to its view first (a field, a name, a list), the keys back to the float: the next closes it",
  () => {
    const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
      "utf8");
    const sidebar = source("sidebar.js"), agent = source("agent.js"), chats = source("chats.js");
    const float = sidebar.slice(sidebar.indexOf("export function floatPanel("));
    // the body: an Esc its view let go on (Search's query, the commit message, a name dropped) hands the keys back
    assert.match(float, /\.on_key_down\(\(e, cx\) => \{\s+if \(e\.key !== "escape" \|\| !focus\) return;\s+/);
    assert.match(float, /!focus\) return;\s+cx\.stop_propagation\(\);\s+focus\.focus\(\);/);
    // the Agent view's list, its ways to add, its form: shut by Esc, which goes on to the float
    assert.match(agent, /if \(e\.key === "escape"\) return void this\.list\(false, cx\);/);
    assert.match(agent, /if \(e\.key === "escape"\) return void this\.showWays\(false, cx\);/);
    assert.match(agent, /if \(e\.key === "escape"\) return void this\.dropForm\(cx\);/);
    // Chats: a name or a question dropped, the filter's words cleared, else the list (the float) closed
    const from = chats.indexOf("  escape(e, cx) {"), escape = chats.slice(from, chats.indexOf("\n  }\n", from));
    assert.match(escape, /this\.naming = this\.asking = null;\s+this\.focus\(\);/);
    assert.match(escape, /if \(this\.typed\) \{\s+this\.filter\(""\);/);
  });

test("a float's height dragged is kept for its panel, Spaces' too; it opens beside its rail at that height", () => {
  assert.equal(floatMin("spaces"), 36 + 32 + 16 + 12);      // its head, the open list's row and foot, the grip
  assert.equal(fitFloatPx("spaces", { spaces: 300 }, 200, 400), 300);
  assert.equal(fitFloatPx("spaces", { spaces: 900 }, 200, 400), 400);
  assert.equal(fitFloatPx("spaces", {}, 200, 400), 200);    // as tall as its rows until dragged
  assert.equal(fitFloatPx("spaces", null, 20, 400), floatMin("spaces"));
  const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  const sidebar = source("sidebar.js"), main = source("main.js");
  const open = sidebar.slice(sidebar.indexOf("function openFloat("), sidebar.indexOf("\n}\n",
    sidebar.indexOf("function openFloat(")));
  assert.match(open, /props: \{ part: "float", panel: "spaces", fit, most \}/);
  assert.doesNotMatch(open.slice(open.indexOf("openOverlay(")), /height/);    // as tall as its content: its grip
  assert.match(main, /this\.floatSize = new FloatSize\(panel, \{ fit: props\(\)\.fit, most: props\(\)\.most \}\);/);
  // the open sidebar's own list, its machines' heads too: one form for both
  assert.match(main, /sizedFloat\(t, this\.floatSize, "Spaces", float\.overlay,\s*this\.spaces\.list\(t\)/);
});

test("Cmd+B in herdr-fold's layout folds and opens the left dock, as its toggle; never the app's hide", () => {
  const keys = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"));
  assert.equal(keys["layout:herdr-fold"]["cmd-b"], "herdr-fold.sidebar");
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  assert.match(main, /else if \(asked === "sidebar"\) toggleSidebar\(\);/);
});

test("a float stands beside its rail on the centre card's edges, under the tab bar: the bar's end stays in reach",
  () => {
    const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
    Object.assign(find(root, PANEL), { size: { px: RAIL } });
    Object.assign(find(root, "sidebar"), { size: { px: RAIL } });
    // a view: FLOAT_GAP left of the rail, whichever icon was pressed; Spaces: as far right of the sidebar's divider
    assert.equal(FLOAT_GAP, 8);
    assert.equal(floatX("changes", root, 1280, PANEL_PX), 1280 - 8 - RAIL - 8 - PANEL_PX);
    assert.equal(floatX("files", root, 1280, PANEL_PX), floatX("changes", root, 1280, PANEL_PX));
    assert.equal(floatX("spaces", root, 1280, 300), RAIL + 1 + 8);
    assert.equal(floatX("changes", root, 300, PANEL_PX), FLOAT_GAP);          // a narrow window: inside it
    // both at the centre card's top, under the title row and the tab bar (their More and » uncovered)
    assert.equal(floatTop(root), 36 + 42 + 8);
    const panel = readFileSync(new URL("../mods/herdr-fold/panel.js", import.meta.url), "utf8");
    const at = panel.indexOf("export function openRail"), open = panel.slice(at, panel.indexOf("\n}\n", at));
    assert.ok(open.includes("at: { x: floatX(panel, root, window.viewport_size().width, PANEL_PX), "
      + "y: floatTop(root) }"));
    const sidebar = readFileSync(new URL("../mods/herdr-fold/sidebar.js", import.meta.url), "utf8");
    assert.match(sidebar, /at: \{ x: floatX\("spaces", root, room\.width, FLOAT\), y \}/);
  });

test("Spaces floating beside the folded sidebar is as tall as its list, no scroll, inside the window", () => {
  // its head 36 over the open list's own height (listHeight less its head): rows 32, a worktree's 28, the foot 16
  const one = [{ machine: null, folded: false, rebuilt: false, loading: false, rows: [{ tree: false }] }];
  assert.equal(floatHeight(listHeight(one) - 32), 36 + 32 + 16);
  assert.equal(floatHeight(2000), TALL);
  assert.equal(floatHeight(300, 150), 150);                // the window's room under its top: then it scrolls
  assert.equal(floatHeight(300, 20), 36 + 32 + 16);        // a row at least
});

test("a rail's icon floats its panel, lit while it floats; the lit icon again, Esc or its × closes it, both sides",
  () => {
    const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`,
      import.meta.url), "utf8");
    const panel = source("panel.js"), sidebar = source("sidebar.js"), main = source("main.js");
    const tabs = source("tabs.js");
    const body = (/** @type {string} */ text, /** @type {string} */ name) => text.slice(text.indexOf(name),
      text.indexOf("\n}\n", text.indexOf(name)));
    // the right rail: the icon of the view floating lit, as Terminal is while it shows; a press on it closes it
    const rail = body(panel, "export function rail(");
    assert.match(rail, /lit = panel === "terminal" \? !off && bottom : panel === floating/);
    assert.match(body(panel, "export function railPress("),
      /if \(open\?\.panel === panel\) return void shutFloat\(RAIL_FLOAT\)/);
    assert.match(body(panel, "export function openRail("), /setShared\(RAIL_FLOAT, \{ panel, overlay: openOverlay\(/);
    assert.match(panel, /export const liveRail = [^]*?floatingView\(\)/);
    // Chats never floats: the ✦ (its row, its rail), its key and a chat's clock open the dock on its list
    assert.doesNotMatch(panel + main + tabs, /askChats|openRail\("chats"|panel === "chats"/);
    assert.match(main, /else if \(asked === "chats"\) toggleChats\(\);/);
    // the left rail: Spaces lit while it floats, a press on it closes it
    assert.match(body(sidebar, "function dockButton("), /lit \? shutFloat\(DOCK_FLOAT\) : openFloat\(/);
    assert.match(body(sidebar, "function openFloat("),
      /setShared\(DOCK_FLOAT, \{ panel: "spaces", overlay: openOverlay\(/);
    // Esc: a float takes the keys as it opens (Chats its filter), Esc closes it once its view has none to drop
    const float = body(sidebar, "export function floatPanel(");
    assert.match(float, /\.when\(Boolean\(focus\), \(e\) => e\.track_focus\(focus\)\)/);
    assert.match(float, /if \(e\.key !== "escape"\) return;\s+cx\.stop_propagation\(\);\s+closeOverlay\(overlay\);/);
    assert.match(main, /this\.floatFocus = cx\.focus_handle\(\);/);
    assert.match(main, /cx\.timer\.after\(0, \(\) => this\.floatFocus\.focus\(\)\)/);
    assert.ok(source("files.js").includes('if (e.key === "escape" && (this.naming || this.asking)) this.drop(cx);'));
    assert.match(main, /if \(e\.key === "escape"\) this\.cancel\(cx\);/);
    // gone however it closes (×, Esc, its icon, a layout switch): its mark forgotten; a start forgets a last run's
    assert.match(body(main, "  async close() {"), /if \(this\.float\) forgetFloat\(this\.float\.overlay\);/);
    assert.match(main, /forgetSettings\(\);\s+forgetFloats\(\);/);
    // its side opened or hidden: closed (floatStale), Spaces too
    assert.ok(main.includes("if (float && floatStale(float.panel, layout())) cx.timer.after(0, () => "
      + "closeOverlay(float.overlay));"));
  });

test("the tab bar, which always shows, follows both sides: their blocks at once, their widths once let go", () => {
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  const at = main.indexOf("  followDock(cx) {"), follow = main.slice(at, main.indexOf("\n  }\n", at));
  assert.match(follow, /\.\.\.sidebarFollow\(root\)/);
  assert.match(follow, /restFollow\("dock", panelPx\(root\), restDock, cx\);/);
  assert.match(follow, /restFollow\("side", sidebarPx\(root\), restSide, cx\);/);
  const sidebar = readFileSync(new URL("../mods/herdr-fold/sidebar.js", import.meta.url), "utf8");
  assert.doesNotMatch(sidebar, /trackFold|followFold/);    // not from Spaces' block, which a hidden sidebar draws not
});

/** Layout ROOT's nodes by id, each once. @param {any} root @returns {Map<string, any>} */
function layoutNodes(root) {
  const nodes = new Map();
  const walk = (/** @type {any} */ node) => {
    assert.equal(nodes.has(node.id), false, `${node.id} twice`);
    nodes.set(node.id, node);
    (node.children ?? []).forEach(walk);
  };
  walk(root);
  return nodes;
}

test("the layout's right dock: one stack of the views and the Chats list under the row, the terminals, the rail",
  () => {
    const nodes = layoutNodes(JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8")));
    const ids = (/** @type {string} */ id) => nodes.get(id).children.map((/** @type {any} */ c) => c.id);
    assert.deepEqual(ids(PANEL), [DOCK, TERMINALS, RAIL_BLOCK]);
    assert.equal(nodes.get(PANEL).resizable, undefined);     // the views and the terminal drag apart, as the TUI's
    assert.deepEqual(nodes.get(DOCK).header, { content: { mod: "herdr-fold", props: { part: "dock-head" } },
      height: TABS_H });                                                           // the tabs: the stack's own
    assert.deepEqual([nodes.get(DOCK).type, nodes.get(DOCK).active], ["stack", "files"]);
    assert.deepEqual(nodes.get(DOCK).children.map((/** @type {any} */ c) => [c.id, c.content.props]),
      [...VIEWS_APP.map((id) => [id, id === "files" ? { part: "files" } : { view: id }]),
        [CHATS_BLOCK, { part: "chats" }]]);
  });

test("the dock's tabs and its view are one card, as the tab's and the terminal's, its top at the tab's card's", () => {
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  const nodes = layoutNodes(root), pane = nodes.get("main").content.pane;
  const look = (/** @type {any} */ n) => ({ border: n.border, radius: n.radius });
  assert.deepEqual(look(nodes.get(DOCK)), look(pane));
  assert.deepEqual(look(nodes.get(TERMINALS)), look(pane));
  // the levels (tools/build.py LEVELS): the window canvas, the left sidebar chrome, the dock a card (surface); a
  // terminal and the pane round it in the terminals' own background, as Herdr paints a terminal
  assert.deepEqual([root.background, nodes.get("sidebar").background, nodes.get(DOCK).background],
    ["canvas", "chrome", "surface"]);
  assert.deepEqual([pane.background, nodes.get(TERMINALS).background], ["background", "background"]);
  /** px from the window's top to node ID's edge: each column's padding, the shown nodes above it and their gaps
   * @param {string} id @returns {number} */
  const top = (id, node = root) => {
    if (node.id === id) return 0;
    const at = (node.children ?? []).findIndex((/** @type {any} */ c) => JSON.stringify(c).includes(`"${id}"`));
    if (at < 0) return NaN;
    const above = node.type === "column" ? node.children.slice(0, at).filter((/** @type {any} */ c) => !c.hidden)
      : [];
    const pad = [node.padding ?? 0].flat()[0];
    return pad + above.reduce((y, /** @type {any} */ c) => y + c.size.px + (node.gap ?? 0), 0)
      + top(id, node.children[at]);
  };
  assert.equal(top(DOCK), top("main"));
  assert.equal(top("main"), nodes.get("title").size.px + nodes.get("top").size.px + nodes.get("work-body").padding);
  // in the card's border, the tabs TABS_PAD in over and under and TABS_SIDE at the sides, as center-chat.html's
  // .ptabs (narrowed so the first tab's words stand over the views'); then a hairline, as a view's head has one
  assert.deepEqual([nodes.get(DOCK).border.width, root.terminal_padding], [pane.border.width, [PAD, PAD]]);
  assert.deepEqual([TABS_H, TABS_IN], [TABS_PAD + TAB_H + TABS_PAD + 1, nodes.get(DOCK).border.width + TABS_SIDE]);
  const panel = readFileSync(new URL("../mods/herdr-fold/panel.js", import.meta.url), "utf8");
  const at = panel.indexOf("export function dockTabs"), row = panel.slice(at, panel.indexOf("\n}\n", at));
  assert.match(row, new RegExp(String.raw`\.py\(TABS_PAD\)\.px\(TABS_SIDE\)\.gap\(TAB_GAP\)\.items_center\(\)\s*`
    + String.raw`\.overflow_hidden\(\)`
    + String.raw`\.border_b\(1\)\.border_color\(t\.border\)`));
});

test("a menu as tall as its rows, a rule between its parts thinner", () => {
  assert.equal(menuHeight([{ label: "a" }, { label: "b" }]), 2 * 30 + 8);
  assert.equal(menuHeight([{ label: "a" }, null, { label: "b" }]), 2 * 30 + 11 + 8);
  assert.equal(menuHeight([{ label: "a" }], { label: "head" }), 2 * 30 + 8);
  assert.equal(menuHeight([{ label: "a" }], undefined, true), 30 + 34 + 8);       // a filter on top, a field
});

test("a count short when large, as the TUI's: as it is to 999, then k and m, a decimal under ten, 4 characters", () => {
  const cases = [[0, "0"], [7, "7"], [999, "999"], [1000, "1k"], [1234, "1.2k"], [9999, "9.9k"], [18432, "18k"],
    [111000, "111k"], [999999, "999k"], [1000000, "1m"], [1300000, "1.3m"], [12000000, "12m"]];
  assert.deepEqual(cases.map(([n]) => shortCount(Number(n))), cases.map(([, said]) => said));
  assert.equal(shortCount(5e9), "999m");                                   // never past 4 characters
});

test("a section's head sticks at the list's top while its rows show under it, as the TUI's", () => {
  const heights = [3 * 26, 201 * 26];                     // Staged: its head and 2 rows; Changes: its head and 200
  assert.equal(stuckSection(heights, 6, 0, 26), null);    // at the top: every head in its place
  assert.equal(stuckSection(heights, 6, 6, 26), null);    // Staged's head just at the top
  assert.equal(stuckSection(heights, 6, 30, 26), 0);      // its rows under the top
  assert.equal(stuckSection(heights, 6, 6 + 2 * 26, 26), null);           // its last row: Changes' head comes up
  assert.equal(stuckSection(heights, 6, 6 + 3 * 26 + 1, 26), 1);
  assert.equal(stuckSection([26], 6, 10, 26), null);     // a folded one has no rows to stick over
});

test("the ✦'s count is the chats waiting on you: this Mac's Claude and Codex blocked, as the TUI's", () => {
  const agent = (/** @type {string} */ space, /** @type {string} */ key, /** @type {string} */ status) =>
    ({ address: `${space}-${key}-${status}`, space, status, program: { key } });
  const agents = [agent("s1", "claude", "blocked"), agent("s1", "codex", "blocked"), agent("s1", "claude", "done"),
    agent("s2", "claude", "blocked"), agent("s1", "aider", "blocked"),
    { address: "t9", space: "s1", status: "blocked" }];
  assert.equal(waitingChats(agents, new Set(["s1"])), 2);                 // s2 is another machine's
  assert.equal(waitingChats([], new Set(["s1"])), 0);
});

test("the Spaces list's height, on the grid: a machine's head once another is there, 8 under what is above it but "
  + "this computer's, a worktree's row lower", () => {
  const group = (machine, rows, more = {}) => ({ machine, rows, folded: false, rebuilt: false, loading: false,
    ...more });
  const row = { tree: false }, tree = { tree: true };
  assert.equal(listHeight([group(null, [row, row])]), 32 + 2 * 32 + 16);
  assert.equal(listHeight([group(null, [row, tree]), group("lab", [row]), group("mini", [])]),
    32 + 3 * 28 + 32 + 28 + 32 + 28 + 2 * 8 + 16);              // mini: "New space there"
  assert.equal(listHeight([group(null, [row]), group("lab", [row], { folded: true }),
    group("old", [row], { rebuilt: true })]), 32 + 3 * 28 + 32 + 2 * 8 + 16);
  assert.equal(listHeight([group(null, [], { loading: true })]), 32 + 28 + 16);
  assert.equal(listBody(group(null, []), false), "none");
});

test("a Spaces row with a line under its name, its repository or branch, is 12 taller", () => {
  // lumen-api's main, a worktree's branch, root with none
  assert.deepEqual([{ tree: false, label: "main" }, { tree: true, label: "fix-42" }, { tree: false, label: "" }]
    .map(rowHeight), [44, 40, 32]);
  assert.equal(listHeight([{ machine: null, folded: false, rebuilt: false, loading: false,
    rows: [{ tree: false, label: "harbor-web · main" }, { tree: false }] }]), 32 + 44 + 32 + 16);
});

test("the title row across the whole window: 36 with its hairline, dragging the window, the lights on its line", () => {
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  assert.deepEqual([root.type, root.resizable, root.titlebar], ["column", false, "none"]);   // it never drags
  const [title, below] = root.children;
  assert.deepEqual([title.id, title.size, title.window_drag, title.content],
    ["title", { px: 36 }, true, { mod: "herdr-fold", props: { part: "title" } }]);
  assert.deepEqual(below.children.map((/** @type {any} */ c) => c.id), ["sidebar", "work"]);
  assert.deepEqual(below.divider, { width: 1, color: "border" });                  // between them, not through it
  // macOS draws the lights in a frame 16 high, their circles 1 in from its left and 2 under its top (measured in the
  // demo): 18 in, as commands.html's B draws them, their middle on the row's, its hairline under it
  assert.deepEqual([root.traffic_lights[0] + 1, root.traffic_lights[1] + 8], [18, (title.size.px - 1) / 2]);
});

test("the layout's left sidebar: its head, Spaces by an id of its own, the app's footer; no Chats", () => {
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  const sidebar = find(root, "sidebar");
  assert.deepEqual(sidebar.children.map((/** @type {any} */ c) => c.id), ["sidebar-head", "fold-spaces",
    "sidebar-footer"]);
  // the head on the tab row's line: as high as the tab bar beside it, under the title row
  assert.equal(sidebar.children[0].size.px, find(root, "top").size.px);
  assert.deepEqual(sidebar.children[0].content, { mod: "herdr-fold", props: { part: "head" } });
  const spaces = sidebar.children[1];
  assert.deepEqual([spaces.type, spaces.size, spaces.content], ["block", { weight: 1 },
    { mod: "herdr-fold", props: { part: "spaces" } }]);
  assert.equal(JSON.stringify(sidebar).includes('"part":"chats"'), false);   // Chats: the right dock's, in its stack
});

test("a change's letter named, as the mouse resting on it says it: git's code, the TUI's letter for it", () => {
  assert.deepEqual(["M", "A", "D", "?", "U", "R"].map(changeName),
    ["Modified", "Added", "Deleted", "Untracked", "Conflict", "Renamed"]);
  assert.equal(changeName("X"), "X");
});

test("Cmd+Shift+G's launcher is the popup mod.open makes, not the mod's own (a folded sidebar's panel)", () => {
  assert.equal(launcher({ overlay: "o1" }), "o1");
  assert.equal(launcher({ overlay: "o2", part: "flyout", panel: "spaces" }), null);
  assert.equal(launcher({ part: "chats" }), null);
  assert.equal(launcher(undefined), null);
});

// this Mac's spaces in the Spaces list's order, and a chat in its folder's space as core places it (chats.places')
const SPACES = [{ id: "w1", name: "shop" }, { id: "w2", name: "api" }, { id: "w3", name: "notes" }];
const PLACE = { "/repo/shop": "w1", "/repo/api": "w2" };
const talk = (id, folder, time, state = "", pane = "") =>
  ({ agent: "claude", id, title: `Talk ${id}`, folder, time, state, pane, space: PLACE[folder] ?? null });
const shown = (rows) => rows.map((r) => (r.kind === "group" ? `${r.name} ${r.items.length} ${r.open}` : r.item.id));

test("the app's agents as core/chats.py takes herdr's: those whose chats it lists on this Mac, with their folder",
  () => {
    const agents = [{ address: "t1", pane: "p1", space: "s1", status: "working", program: { key: "claude" } },
      { address: "t2", pane: "p2", space: "s1", status: "idle", program: { key: "pi" } },
      { address: "t4", pane: "p4", space: "s1", status: "blocked", program: { key: "opencode" } },
      { address: "t5", pane: "p5", space: "s1", status: "done", program: { key: "copilot" } },
      { address: "box/t3", pane: "p3", space: "s2", status: "blocked", program: { key: "codex" } }];
    const panes = [{ pane: "p1", cwd: "/repo/app" }, { pane: "p3", cwd: "/srv" }, { pane: "p4", cwd: "/repo/api" },
      { pane: "p5", cwd: "/repo/web" }];
    assert.deepEqual(coreAgents(agents, panes, new Set(["s1"])),
      [{ agent: "claude", agent_status: "working", pane_id: "t1", cwd: "/repo/app" },
        { agent: "opencode", agent_status: "blocked", pane_id: "t4", cwd: "/repo/api" },
        { agent: "copilot", agent_status: "done", pane_id: "t5", cwd: "/repo/web" }]);
  });

test("this Mac's spaces as core's Chats rule takes them: each its id, its own folder, its panes' folders", () => {
  const spaces = [{ id: "s1", name: "shop", machine: null, folder: "/repo/shop", tabs: [{ id: "a" }] },
    { id: "s2", name: "api", machine: null, tabs: [{ id: "b" }] },
    { id: "s3", name: "far", machine: "box", folder: "/srv", tabs: [{ id: "c" }] }];
  const panes = [{ tab: "a", cwd: "/repo/shop" }, { tab: "b", cwd: "/repo/shop" }, { tab: "b", cwd: "/repo/api" },
    { tab: "c", cwd: "/srv" }, { tab: "a", cwd: null }];
  // a machine's left out: its folders are not this Mac's, nor are its chats
  assert.deepEqual(coreSpaces(spaces, panes), [["s1", "/repo/shop", ["/repo/shop"]],
    ["s2", null, ["/repo/shop", "/repo/api"]]]);
});

test("each space's chats in the Spaces order, the front tab's first, then the newest; one of no space not listed",
  () => {
    const items = [talk("a", "/repo/shop", 300), talk("b", "/repo/shop", 100, "working", "t9"),
      talk("x", "/elsewhere", 500), talk("d", "/repo/api", 200)];
    const front = new Set(["t9"]);
    assert.deepEqual(shown(chatRows(items, SPACES, { here: "shop", front })),
      ["shop 2 true", "b", "a", "api 1 false"]);                           // notes, with none, left out
  });

test("a space with no chat shown is left out: none at all while the list is still read, never a false 0", () => {
  assert.deepEqual(chatRows([], SPACES, { here: "shop" }), []);
});

test("the chats of a folder whose space is gone are not listed; its space opened again brings them back", () => {
  // the owner's app: ~/.claude/projects full of old projects' chats, their spaces long closed
  const items = [talk("a", "/repo/shop", 300), talk("b", "/repo/api", 500), talk("x", "/old/tidepool", 100)];
  assert.deepEqual(chatRows(items, [], { opened: new Set(["api", "shop"]) }), []);
  assert.deepEqual(shown(chatRows(items, SPACES, { here: "shop" })), ["shop 1 true", "a", "api 1 false"]);
  const back = [...items.slice(0, 2), { ...items[2], space: "w4" }];      // Start's Recent: its space made there
  assert.deepEqual(shown(chatRows(back, [...SPACES, { id: "w4", name: "tidepool" }], { here: "tidepool" })),
    ["shop 1 false", "api 1 false", "tidepool 1 true", "x"]);
});

test("two spaces of one name are one group, as the TUI's column groups them", () => {
  const items = [talk("a", "/repo/shop", 300), { ...talk("b", "/old/shop", 200), space: "w9" }];
  assert.deepEqual(shown(chatRows(items, [...SPACES, { id: "w9", name: "shop" }], { here: "shop" })),
    ["shop 2 true", "a", "b"]);
});

test("typing narrows the spaces shown and opens them; an archived one only while typed for or shown", () => {
  const items = [talk("a", "/repo/shop", 300), talk("d", "/repo/api", 200), talk("x", "/old/tidepool", 100)];
  const archived = new Set(["claude:a"]);
  const rows = (more) => shown(chatRows(items, SPACES, { here: "shop", archived, ...more }));
  assert.deepEqual(rows({}), ["api 1 false"]);                             // shop's one archived: shop left out
  assert.deepEqual(rows({ typed: "talk" }), ["shop 1 true", "a", "api 1 true", "d"]);
  assert.deepEqual(rows({ typed: "API" }), ["api 1 true", "d"]);
  assert.deepEqual(rows({ typed: "archived" }), ["shop 1 true", "a"]);
  assert.deepEqual(rows({ typed: "tidepool" }), []);                      // the filter searches what is shown
  assert.deepEqual(rows({ showArchived: true }), ["shop 1 true", "a", "api 1 false"]);
});

test("a space opened or closed by hand stays so, the one here open unless closed", () => {
  const items = [talk("a", "/repo/shop", 300), talk("d", "/repo/api", 200)];
  assert.deepEqual(shown(chatRows(items, SPACES,
    { here: "shop", opened: new Set(["api"]), closed: new Set(["shop"]) })), ["shop 1 false", "api 1 true", "d"]);
});

test("a closed one reopens with its agent's resume, its id never an option, a space or a control code", () => {
  assert.deepEqual(resumeArgv({ agent: "claude", id: "0a1b-2c" }), ["claude", "--resume", "0a1b-2c"]);
  assert.deepEqual(resumeArgv({ agent: "codex", id: "019a.x_y" }), ["codex", "resume", "019a.x_y"]);
  assert.deepEqual(resumeArgv({ agent: "opencode", id: "ses_2150a9850001ZJ5z" }),
    ["opencode", "--session", "ses_2150a9850001ZJ5z"]);
  assert.deepEqual(resumeArgv({ agent: "copilot", id: "0cb916db-26aa-40f2-86b5-1ba81b225fd2" }),
    ["copilot", "--resume", "0cb916db-26aa-40f2-86b5-1ba81b225fd2"]);
  for (const id of ["--help", "-x", "a b", "a\u001b[2J", ""]) {
    assert.throws(() => resumeArgv({ agent: "claude", id }), id);
  }
  assert.throws(() => resumeArgv({ agent: "pi", id: "0a1b" }));                 // no chat of its is listed
});

test("another Claude account's chat reopens with its folder as CLAUDE_CONFIG_DIR, the default one's as it was", () => {
  assert.deepEqual(resumeArgv({ agent: "claude", id: "0a1b-2c", account: "Claude work", config: "/u/.claude-work" }),
    ["env", "CLAUDE_CONFIG_DIR=/u/.claude-work", "claude", "--resume", "0a1b-2c"]);
  assert.deepEqual(resumeArgv({ agent: "claude", id: "0a1b-2c", account: "", config: "" }),
    ["claude", "--resume", "0a1b-2c"]);
  assert.deepEqual(accountEnv(undefined), []);
  for (const config of ["-i", "u/.claude-work", "=x"]) assert.throws(() => accountEnv(config), /folder/);
});

test("a right click: Open, Copy chat, Rename, Archive or Unarchive, then Delete…; elsewhere the archived shown or not",
  () => {
    const archived = new Set(["claude:c"]), first = ["Open", "Copy chat", "Rename"];
    assert.deepEqual(chatChoices(talk("r", "/x", 1, "working"), archived, false), [...first, "Delete…"]);
    assert.deepEqual(chatChoices(talk("o", "/x", 1), archived, false), [...first, "Archive", "Delete…"]);
    assert.deepEqual(chatChoices(talk("c", "/x", 1), archived, false), [...first, "Unarchive", "Delete…"]);
    assert.deepEqual(chatChoices(null, archived, false), ["Show archived"]);
    assert.deepEqual(chatChoices(null, archived, true), ["Hide archived"]);
    assert.deepEqual(chatChoices(null, new Set(), false), []);
  });

test("Delete… is off for a running chat, its tip saying why; a closed or an archived one's is on", () => {
  assert.equal(deleteOff(talk("r", "/x", 1, "working")), "A running chat is not deleted: close it first");
  assert.equal(deleteOff(talk("i", "/x", 1, "idle")), "A running chat is not deleted: close it first");
  assert.equal(deleteOff(talk("o", "/x", 1)), null);
  // an OpenCode chat is a row of its database, no file of its own to move
  assert.equal(deleteOff({ ...talk("s", "/x", 1), agent: "opencode" }),
    "OpenCode keeps its chats in its own database: delete it there");
  assert.equal(deleteOff({ ...talk("s", "/x", 1, "working"), agent: "opencode" }),
    "A running chat is not deleted: close it first");
  // a Copilot chat is a folder of its session store, which Copilot's own /session delete keeps in order
  assert.equal(deleteOff({ ...talk("s", "/x", 1), agent: "copilot" }),
    "Copilot keeps its chats in its own session store: delete it there");
});

test("a chat on its way to the Trash is no row, its space counting one fewer", () => {
  const items = [talk("a", "/x", 2), talk("b", "/x", 1)];
  assert.deepEqual(withoutLeaving(items, new Set(["claude:a"])).map((c) => c.id), ["b"]);
  assert.deepEqual(withoutLeaving(items, new Set()).map((c) => c.id), ["a", "b"]);
  // read again without it: no longer waited for; one still listed (a read begun before it left) stays hidden
  assert.deepEqual([...stillLeaving(new Set(["claude:a", "claude:z"]), items)], ["claude:a"]);
});

test("a reopened chat's tab: its title, printable, no leading dash, cut at 24 with an ellipsis", () => {
  assert.equal(tabLabel("- Fix\u001b the login"), "Fix the login");
  assert.equal(tabLabel("A very long chat title for its tab"), "A very long chat title …");
});

test("the sidebar is a rail narrower than 160 px, as the app's own mods draw it", () => {
  const at = (px) => ({ id: "root", children: [{ id: "sidebar", size: { px } }] });
  assert.equal(railed(at(76)), true);
  assert.equal(railed(at(268)), false);
  assert.equal(railed({ id: "root" }), false);
});

test("folded, the sidebar is as wide as the traffic lights on macOS; opened, the width it had", () => {
  const at = (px) => ({ id: "root", children: [{ id: "sidebar", size: { px } }] });
  assert.equal(foldedWidth(at(268), true, 300), 76);
  assert.equal(foldedWidth(at(268), false, 300), 44);
  assert.equal(foldedWidth(at(76), true, 300), 300);
  assert.equal(foldedWidth(at(76), true, undefined), 268);
});

test("on the folded sidebar a space's tip says its name, the line under it in the list and its wait", () => {
  assert.equal(spaceTip({ name: "lumen-api", label: "main", wait: "waiting 3m" }), "lumen-api\nmain\nwaiting 3m");
  assert.equal(spaceTip({ name: "notes", label: "", wait: null }), "notes");
  assert.equal(spaceTip({ name: "harbor-web", label: "main", wait: null, locked: true }), "harbor-web · locked\nmain");
  assert.equal(spaceTip({ name: "~", label: "", wait: null, empty: true }),
    "home\nNothing open in the home folder. Click to open a terminal there.");
});

test("a wait as a Space row says it, core's WAIT as the TUI's: under a minute, then minutes, hours, days", () => {
  assert.deepEqual([-5e3, 30e3, 60e3, 12 * 60e3, 61 * 60e3, 25 * 3600e3].map(waited),
    ["waiting <1m", "waiting <1m", "waiting 1m", "waiting 12m", "waiting 1h", "waiting 1d"]);
});

test("an agent waits on you since its last change while blocked or done, and no longer once it works or idles", () => {
  const agent = (status, seq) => ({ address: "t1", pane: "p1", space: "s1", status, seq });
  let waits = nextWaits({}, [agent("done", 4)], 1000, null);
  assert.deepEqual(waits, { t1: { seq: 4, since: 1000 } });
  waits = nextWaits(waits, [agent("done", 4)], 5000, null);
  assert.equal(waits.t1.since, 1000);                          // the same wait: its start kept
  assert.equal(nextWaits(waits, [agent("blocked", 5)], 9000, null).t1.since, 9000);
  assert.deepEqual(nextWaits(waits, [agent("idle", 6)], 9000, "p1"), {});
});

test("marked unread, an agent waits until its pane is left and come back to; marked again, the mark goes", () => {
  const agent = { address: "t1", pane: "p1", space: "s1", status: "idle", seq: 7 };
  let waits = toggleUnread({}, agent, 2000);
  assert.deepEqual(waits, { t1: { seq: 7, since: 2000, unread: true, left: false } });
  assert.deepEqual(nextWaits(waits, [agent], 3000, "p1"), waits);       // still on it
  waits = nextWaits(waits, [agent], 4000, "p2");
  assert.equal(waits.t1.left, true);
  assert.deepEqual(nextWaits(waits, [agent], 5000, "p1"), {});          // back on it: read
  assert.deepEqual(toggleUnread(toggleUnread({}, agent, 1), agent, 2), {});
  assert.equal(toggleUnread({ t1: { seq: 7, since: 500 } }, agent, 2000).t1.since, 500);    // from when it waits
});

test("a space's wait is its longest: since when its first agent waits", () => {
  const agents = [{ address: "a", space: "s1" }, { address: "b", space: "s1" }, { address: "c", space: "s2" }];
  assert.deepEqual(spaceWaits({ a: { since: 300 }, b: { since: 100 } }, agents), { s1: 100 });
});

test("after a space's name its branch, main too, as the TUI's; its repository where unusual; never the name", () => {
  assert.equal(placeLabel({ name: "lumen-api", branch: "main" }, false, "lumen-api"), "main");
  assert.equal(placeLabel({ name: "lumen-api", branch: "master" }, false, "lumen-api"), "master");
  assert.equal(placeLabel({ name: "lumen-api", branch: "fix-login" }, false, "api"), "lumen-api · fix-login");
  assert.equal(placeLabel({ name: "lumen-api", branch: "fix-login" }, true, "fix-login"), "");
  assert.equal(placeLabel({ name: "lumen-api", branch: null }, false, "lumen-api"), "detached");
});

test("a worktree's space under its checkout's, in order; one whose checkout has no space stays where it is", () => {
  const row = (id, g) => ({ w: { id }, g });
  const rows = nested([row("wt1", { repo: "r", linked: true }), row("main", { repo: "r", linked: false }),
    row("other", null), row("wt2", { repo: "r", linked: true }), row("lone", { repo: "q", linked: true })]);
  assert.deepEqual(rows.map((r) => [r.w.id, r.tree]),
    [["main", false], ["wt1", true], ["wt2", true], ["other", false], ["lone", false]]);
});

test("a machine's home is first among its machine's rows, a stand-in where no space is there", () => {
  const space = (id, machine, name, more = {}) => ({ id, machine, name, named: false, folder: `/work/${name}`,
    ...more });
  const list = [space("api", null, "lumen-api"), space("root", null, "~", { folder: "/Users/dev" }),
    space("named", null, "scratch", { named: true, folder: "/Users/dev/" }), space("ci", "lab", "lumen-ci"),
    space("tilde", null, "~", { named: true, folder: "/work/tilde" })];
  // the app's own "~" (nobody named it), or one in the machine's known home folder; a space named ~ elsewhere is not
  const homes = homesSeen({ "": "/Users/dev" }, list, []), home = (s) => atHome(s, [], homes);
  assert.deepEqual(list.filter(home).map((s) => s.id), ["root", "named"]);
  // a machine's home is learned from its own "~", so a named space there is known by it afterwards
  const lab = homesSeen({}, [space("r", "lab", "~", { folder: "/home/dev" })], []);
  assert.deepEqual(lab, { lab: "/home/dev" });
  assert.equal(atHome(space("box", "lab", "box", { named: true, folder: "/home/dev" }), [], lab), true);
  assert.equal(atHome(space("box", "lab", "box", { named: true, folder: "/home/dev" }), [], {}), false);
  // first among its machine's, the others in their order; a checkout's worktrees go with it
  const rows = [{ w: list[0] }, { w: list[1] }, { w: { id: "wt", machine: null }, tree: true }, { w: list[3] }];
  assert.deepEqual(homeFirst(rows, (r) => r.w.id === "root").map((r) => r.w.id), ["root", "wt", "api", "ci"]);
  assert.deepEqual(homeFirst(rows, () => false), rows);
  // the homes with nothing open, of the machines a terminal can start on
  assert.deepEqual(homesEmpty([null, "lab"], list, home), ["lab"]);
  assert.deepEqual(homesEmpty([null, "lab"], [list[0]], home), [null, "lab"]);
  // the flat list: by machine, this computer first, each home first, a stand-in at an empty one's head
  const flat = withHomes([list[0], list[1], list[3]], ["mini", "lab"], home);
  assert.deepEqual(flat.map((s) => [s.id, Boolean(s.empty)]),
    [["root", false], ["api", false], [homeId("lab"), true], ["ci", false], [homeId("mini"), true]]);
  assert.deepEqual(flat[4], { id: "home:mini", name: HOME_NAME, machine: "mini", active: false, status: null,
    empty: true });
  assert.equal(homeId(null), "home:");
});

test("another machine's home opens at the folder it tells, never where its core started", () => {
  // a remote core started at / opened the home row's space at / (a colleague's): its home asked of it goes along
  assert.deepEqual(homeSpace("lab", "/home/dev"), { machine: "lab", folder: "/home/dev" });
  assert.deepEqual(homeSpace(null, "/Users/dev"), { machine: "", folder: "/Users/dev" });
  assert.deepEqual(homeSpace("lab", null), { machine: "lab" });                // none told: as the app opens it
  // a new space there takes it where the app would pick that home itself: no folder, the shown space elsewhere
  assert.equal(homeAsked({ machine: "lab" }, null), "lab");
  assert.equal(homeAsked({ machine: "lab" }, "mini"), "lab");
  assert.equal(homeAsked({ machine: "lab" }, "lab"), null);              // the focused terminal's folder there
  assert.equal(homeAsked({ machine: "lab", folder: "/srv/api" }, null), null);
  assert.equal(homeAsked({ machine: "" }, "lab"), null);                 // this computer: the app's own
  assert.equal(homeAsked({}, null), null);
});

test("a space showing the repository inside its folder is no checkout, nor a worktree under one", () => {
  // its folder is no repository: core/git.py's place found one inside it (marked inside), which its row names
  const row = (id, g) => ({ w: { id }, g });
  const rows = nested([row("archive", { repo: "r", linked: false, inside: true }),
    row("wt", { repo: "r", linked: true }), row("box", { repo: "r", linked: true, inside: true }),
    row("main", { repo: "r", linked: false })]);
  assert.deepEqual(rows.map((r) => [r.w.id, r.tree]),
    [["archive", false], ["box", false], ["main", false], ["wt", true]]);
});

test("a tab's close knows its space's last tab: the space stays, a fresh tab in its place", () => {
  const list = [{ id: "s1", active: false, tabs: [{ id: "a", active: true }] },
    { id: "s2", active: true, tabs: [{ id: "b", active: false }, { id: "c", active: true }] }, { id: "s3" }];
  const said = (/** @type {string | null} */ id, of = list) => {
    const found = tabToClose(of, id);
    return found && [found.space.id, found.tab, found.last];
  };
  assert.deepEqual(said(null), ["s2", "c", false]);                  // Cmd+W: the shown space's shown tab
  assert.deepEqual(said("a"), ["s1", "a", true]);                    // a tab's ×, in a space not shown too
  assert.deepEqual([said("gone"), said(null, []), said(null, [list[0]])], [null, null, null]);
});

test("a space is named as its folder, as the TUI names its space", () => {
  // a name given by hand gives way (harbor in harbor-web); home and a root keep the app's own, words spaceLabel's
  assert.equal(folderName({ name: "harbor", folder: "/w/harbor-web/" }), "harbor-web");
  assert.equal(folderName({ name: "deploy", folder: "C:\\srv\\harbor-web" }), "harbor-web");
  assert.equal(folderName({ name: "~", folder: "/home/dev" }, true), "~");
  assert.equal(folderName({ name: "scratch", folder: "/home/dev" }, true), "scratch");
  assert.equal(folderName({ name: "/", folder: "/" }), "/");
  assert.equal(folderName({ name: "lumen-api" }), "lumen-api");
});

test("a space is where it was made, whatever tab moves in", () => {
  // a new tab of its starts there; a tab moved in from home keeps home, the space stays its own folder's
  const s = { machine: null, folder: "/w/lumen-api", tabs: [{ id: "t1", active: true }, { id: "t2", active: false }] };
  const ps = [{ tab: "t1", cwd: "/home/dev", focused: true }, { tab: "t2", cwd: "/w/lumen-api" }];
  assert.equal(folderKey(s, ps), JSON.stringify([null, "/w/lumen-api"]));
  assert.equal(folderKey({ ...s, machine: "lab" }, []), JSON.stringify(["lab", "/w/lumen-api"]));
  assert.equal(folderKey({ ...s, folder: undefined }, ps), JSON.stringify([null, "/home/dev"]));   // else its first
});

test("a space whose folder is no repository is looked up with its active pane's folder too", () => {
  // the repository inside it shown is the one its active pane (the focused one of its shown tab) is in
  const s = { machine: null, folder: "/w/archive", tabs: [{ id: "t1", active: false }, { id: "t2", active: true }] };
  const ps = [{ tab: "t1", cwd: "/w/archive" }, { tab: "t2", cwd: "/w/archive/one/src", focused: true },
    { tab: "t1", cwd: "/w/archive/two", focused: true }];
  const plain = JSON.stringify([null, "/w/archive"]);
  const active = JSON.stringify([null, "/w/archive", "/w/archive/one/src"]);
  assert.equal(folderKey(s, ps), plain);
  assert.equal(placeKey(s, ps, {}), plain);                                // not looked at yet
  assert.equal(placeKey(s, ps, { [plain]: { repo: "r", inside: false } }), plain);     // a repository: its own
  assert.equal(placeKey(s, ps, { [plain]: null }), active);
  assert.equal(placeKey(s, ps, { [plain]: { repo: "r", inside: true } }), active);
  assert.equal(placeKey(s, [ps[0], { ...ps[1], cwd: "/w/archive" }], { [plain]: null }), plain);   // in the folder
  assert.equal(placeKey(s, [ps[0], ps[2]], { [plain]: null }), plain);    // no pane focused in its shown tab
});

test("a space without a color gets the one fewest use, as every app mod gives it; home's and a root's none", () => {
  const list = [{ id: "a", name: "x" }, { id: "b", name: "y" }, { id: "c", name: "~" }, { id: "d", name: "/" },
    { id: "e", name: "C:\\" }];
  assert.deepEqual(spaceColors(list, { a: "ansi4", gone: "ansi3" }), { a: "ansi4", b: "ansi3" });
  assert.equal(spaceColors(list.slice(0, 1), { a: "ansi4" }), null);    // nothing to write
  // home's color (ansi6) is a machine's own places' alone: a project kept in it from before gets one of its own
  assert.deepEqual(spaceColors(list.slice(0, 1), { a: "ansi6" }), { a: "ansi3" });
});

test("a root's space is named by a word, as the TUI names it: root, a drive's letter; home for ~", () => {
  // the app names one as its path, as herdr does; a name given by hand shows as it is
  assert.deepEqual(["/", "C:\\", "d:\\", "~", "lab", "/srv", "C:", undefined].map(spaceLabel),
    ["root", "C:", "d:", "home", "lab", "/srv", "C:", ""]);
});

test("home's and a root's avatar is a glyph tile in home's color, whatever color is kept for it", () => {
  const colors = { a: "ansi3", c: "ansi4", d: "ansi5" };
  assert.deepEqual([{ id: "a", name: "lab" }, { id: "b", name: "x" }, { id: "c", name: "/" }, { id: "d", name: "C:\\" },
    { id: "e", name: "~" }].map((s) => spaceColor(s, colors)), ["ansi3", "ansi3", "ansi6", "ansi6", "ansi6"]);
});

test("an avatar's fill: the app's strong color for a theme color's name, a picked one as it is", () => {
  assert.equal(avatarFill("ansi3", {}), MARK.ansi3);
  assert.equal(avatarFill("#123456", {}), "#123456");
});

test("a picture, a PDF, a page, audio or a video by its name, as core/filekinds.py has them", () => {
  assert.deepEqual(["docs/shot.WEBP", "a.pdf", "site/index.html", "logo.svg", "notes.md", ".bashrc", "src.png/app",
    "renders/voice-over.mp3", "renders/hero-shot.MP4"].map(mediaKind),
  ["image", "pdf", "html", "svg", null, null, null, "audio", "video"]);
});

test("a clip's time as a player says it", () => {
  assert.deepEqual([0, 7.9, 18, 65, 3909].map(clipTime), ["0:00", "0:07", "0:18", "1:05", "1:05:09"]);
});

test("the message field keeps each space's own draft, a message written for one waiting there", () => {
  const drafts = new Map();
  assert.equal(swapDraft(drafts, null, "a", ""), "");                     // the first space: an empty field
  assert.equal(swapDraft(drafts, "a", "b", "fix: a"), "");                 // a's typed message kept, b's new
  drafts.set("a", "feat: written for a");                                  // the AI's answer, come while on b
  assert.equal(swapDraft(drafts, "b", "a", ""), "feat: written for a");
  assert.equal(swapDraft(drafts, "a", "b", "feat: written for a"), "");    // b's was empty: nothing kept for it
  assert.equal(drafts.has("b"), false);
});

test("a page, a PDF or a picture on this Mac opens in the browser, nothing else and nothing on another machine", () => {
  const file = (path, on = null) => ({ kind: "file", path, on });
  const asked = [file("site/index.html"), file("a.pdf"), file("shot.png"), file("a.py"), file("index.html", "lab"),
    { kind: "commit", path: "index.html", on: null }, null];
  assert.deepEqual(asked.map(browsable), [true, true, true, false, false, false, false]);
});

test("a picture no browser shows opens in Preview, the web's own in the browser, as the TUI's", () => {
  assert.deepEqual(["art.PSD", "render.exr", "photo.dng", "shot.png", "logo.svg", "a.pdf", "site/index.html"]
    .map((path) => opener(path, "macos")),
  ["Preview", "Preview", "Preview", "Browser", "Browser", "Browser", "Browser"]);
  assert.equal(opener("art.psd", "linux"), "Browser");                     // the desktop's own opener there
  assert.deepEqual(["voice-over.mp3", "hero-shot.mp4"].map((path) => opener(path, "macos")), ["Player", "Player"]);
});

test("a changed picture's sides: its last commit's and the file's, each with its pixels, either one missing", () => {
  const side = (w, h) => ({ png: "herdr-fold-pictures/x.png", size: [w, h], pixels: [w * 4, h * 4] });
  const [before, after] = [side(160, 120), side(120, 160)];
  assert.deepEqual(changeSides({ before, after }), [["HEAD · 640 × 480", before], ["Working Tree · 480 × 640", after]]);
  assert.deepEqual(changeSides({ before: null, after }).map(([caption]) => caption), ["Working Tree · 480 × 640"]);
  const deleted = { before: { png: "p", size: null, pixels: null }, after: null };   // its pixels not known
  assert.deepEqual(changeSides(deleted).map(([caption]) => caption), ["HEAD"]);
});

test("a file named for an object's own property gets the plain file icon, never that property", () => {
  for (const name of ["x.constructor", "x.toString", "x.__proto__", "x.hasOwnProperty"]) {
    assert.equal(fileIcon(name), fileIcon("x.unknown-kind"), name);
  }
});

test("a network's mark: its brand's own logo, a one-color one in its color or the text's, else a plain icon", () => {
  const logo = (name) => `mods/herdr-fold/icons/logos/${name}.svg`;
  const plain = (name) => `mods/herdr-fold/icons/lucide/${name}.svg`;
  assert.deepEqual(networkLook("tailscale"), { path: logo("tailscale"), image: false, tint: "foreground" });
  assert.deepEqual(networkLook("zerotier"), { path: logo("zerotier"), image: false, tint: "#ffb441" });
  assert.deepEqual(networkLook("netbird"), { path: logo("netbird"), image: true, tint: null });
  // WireGuard's and Cloudflare's own marks, by referential use: WireGuard's one color in the text's, Cloudflare's own
  assert.deepEqual(networkLook("wireguard"), { path: logo("wireguard"), image: false, tint: "foreground" });
  assert.deepEqual(networkLook("cloudflare"), { path: logo("cloudflare-icon"), image: true, tint: null });
  assert.deepEqual(["local", "public", "tunnel"].map((network) => networkLook(network)), ["network", "globe", "shield"]
    .map((name) => ({ path: plain(name), image: false, tint: "muted" })));
  for (const network of Object.keys(NETWORKS)) {
    const path = networkLook(network)?.path;
    assert.ok(!path || existsSync(new URL(`../${path}`, import.meta.url)), network);
  }
});

test("an agent's picture: its own mark where the app's icon is a stand-in (Gemini CLI), else the app's own", () => {
  assert.deepEqual(agentPicture({ key: "gemini", icon: "/app/gemini.svg", tint: true }),
    { path: "mods/herdr-fold/icons/logos/gemini-cli.svg", tint: false });
  assert.deepEqual(agentPicture({ key: "claude", icon: "/app/claude.svg", tint: false }),
    { path: "/app/claude.svg", tint: false });
  assert.deepEqual(agentPicture({ key: "copilot", icon: "/app/copilot.svg", tint: true }),
    { path: "/app/copilot.svg", tint: true });
  assert.equal(agentPicture({ key: "codex" }), null);                      // the app's icons not told yet
  assert.equal(agentPicture(null), null);
});

test("no mark for no network", () => {
  assert.deepEqual(["through", "constructor", null, undefined].map((network) => networkLook(network)),
    [null, null, null, null]);                                             // one behind another: its indent says it
});

test("a reopened chat is forgotten once its agent is gone, never for a moment's empty list", () => {
  const kept = { t1: "talk-1", t2: "talk-2" };
  assert.deepEqual(stillResumed(kept, new Set(["t1", "t9"])), { t1: "talk-1" });
  assert.deepEqual(stillResumed(kept, new Set()), kept);                   // the app starting, its core reconnecting
});

test("a chat's agent whose tab is gone is ended; one whose tab is there, or that has ended, stays", () => {
  const agent = (address, tab, state = "live") => ({ address, state, labels: { [CHAT_TAB]: tab } });
  assert.deepEqual(orphanChats([agent("t1", "tb1"), agent("t2", "tb2"), agent("t3", "tb3", "exited"),
    { address: "t4", state: "live", labels: {} }], ["tb1"]), ["t2"]);
});

// the chats waiting on you (Task 8): a card asking, or the agent asking in its own terminal

/** A chat tab's agent as terminals() lists it. */
const chatAgent = (address, tab, session, more = {}) => ({ address, state: "live", status: "working",
  labels: { [CHAT_TAB]: tab, [CHAT_LABEL]: session }, ...more });

test("a chat waits on you while a card asks, and once its agent has asked in its own terminal for 2 s", () => {
  assert.equal(chatWait({ id: "r1" }, null, 1000), "request");
  assert.equal(chatWait({ id: "r1" }, 0, 9000), "request");                 // a card first: it is drawn
  assert.equal(chatWait(null, 1000, 1000 + WAY_OUT - 1), null);             // a card may come yet
  assert.equal(chatWait(null, 1000, 1000 + WAY_OUT), "terminal");
  assert.equal(chatWait(null, null, 9000), null);
});

test("a chat's wait is kept by its tab, gone once answered; a closed chat's is dropped", () => {
  const wait = { space: "s1", address: "t1", since: 500 };
  let kept = keepWait({}, "tb1", wait, new Set(["t1"]));
  assert.deepEqual(kept, { tb1: wait });
  kept = keepWait(kept, "tb2", { space: "s2", address: "t2", since: 900 }, new Set(["t2"]));
  assert.deepEqual(Object.keys(kept), ["tb2"]);                             // t1 has ended: its tab is gone
  assert.deepEqual(keepWait(kept, "tb2", null, new Set(["t2"])), {});
  assert.deepEqual(keepWait(null, "tb1", null, new Set()), {});
});

test("a chat drawn anew keeps its own tab, never the terminal tab in front (New terminal stays a shell)", () => {
  const panes = [{ pane: "p1", tab: "tb-chat", mod: "herdr-fold", terminal: null },
    { pane: "p2", tab: "tb-shell", terminal: "t1" }, { pane: "p3", tab: "tb-new", mod: "herdr-fold", terminal: null }];
  assert.equal(chatTabOf("s1", {}, [], "tb-chat", panes), "tb-chat");                 // a new chat: tab.new shows it
  assert.equal(chatTabOf("s1", { s1: "tb-chat" }, [], "tb-shell", panes), "tb-chat");  // the mod reloaded meanwhile
  assert.equal(chatTabOf("s1", {}, [], "tb-shell", panes), null);
  assert.equal(chatTabOf("s1", null, [chatAgent("t9", "tb-chat", "s1")], "tb-shell", panes), "tb-chat");
  assert.equal(chatTabOf("s1", {}, [chatAgent("t9", "tb-shell", "s1")], "tb-shell", panes), null);   // an older copy's
  assert.equal(chatTabOf("s2", { s1: "tb-chat" }, [], "tb-chat", panes), null);          // another chat's tab
  assert.equal(chatTabOf("s2", {}, [chatAgent("t9", "tb-chat", "s1")], "tb-chat", panes), null);
  assert.equal(chatTabOf("s1", { s1: "tb-closed" }, [], "tb-new", panes), "tb-new");      // reopened in a new tab
});

test("a chat is known by its own id whatever session its agent is in, an older one by its session", () => {
  const panes = [{ pane: "p1", tab: "tb-chat", mod: "herdr-fold", terminal: null }];
  const gone = chatAgent("t9", "tb-chat", "s2");
  gone.labels[CHAT_ID] = "c1";
  assert.equal(chatIdOf(gone.labels), "c1");
  assert.equal(chatIdOf(chatAgent("t9", "tb-chat", "s2").labels), "s2");
  assert.equal(chatIdOf(undefined), null);
  assert.equal(chatTabOf("c1", null, [gone], "tb-shell", panes), "tb-chat");
  assert.equal(chatTabOf("s2", null, [gone], "tb-chat", panes), null);                  // s2 opened again: not its tab
});

test("each chat's tab is kept by its id, the closed tabs' dropped, none while no tab is listed yet", () => {
  assert.deepEqual(keepChatTab({ s1: "tb1", s2: "tb-closed" }, "s3", "tb3", ["tb1", "tb3"]), { s1: "tb1", s3: "tb3" });
  assert.deepEqual(keepChatTab({ s1: "tb1" }, "s1", "tb2", ["tb2"]), { s1: "tb2" });
  assert.deepEqual(keepChatTab({ s1: "tb1" }, "s1", null, ["tb1"]), {});
  assert.deepEqual(keepChatTab({ s1: "tb1" }, "s2", "tb2", []), { s1: "tb1", s2: "tb2" });   // the app starting
  assert.deepEqual(keepChatTab("broken", "s1", "tb1", ["tb1"]), { s1: "tb1" });
});

test("the chats waiting mark their tabs and spaces (the longest wait) while their agents run", () => {
  const kept = { tb1: { space: "s1", address: "t1", since: 300 }, tb2: { space: "s1", address: "t2", since: 100 },
    tb3: { space: "s2", address: "t3", since: 50 } };
  const found = waiting(kept, [chatAgent("t1", "tb1", "a"), chatAgent("t2", "tb2", "b"),
    chatAgent("t3", "tb3", "c", { state: "finished" })]);
  assert.deepEqual([...found.tabs], ["tb1", "tb2"]);
  assert.deepEqual(found.spaces, { s1: 100 });
  assert.deepEqual([...found.agents], ["t1", "t2"]);
  assert.deepEqual(waiting(undefined, []).spaces, {});
  // one done and not seen yet waits too (its space, Waiting for you's list), but asks nothing: no blocked tab
  const done = waiting({ ...kept, tb4: { space: "s3", address: "t4", since: 70, done: true } },
    [chatAgent("t1", "tb1", "a"), chatAgent("t4", "tb4", "d", { status: "done" })]);
  assert.deepEqual([[...done.tabs], [...done.agents], done.spaces], [["tb1"], ["t1"], { s1: 300, s3: 70 }]);
  assert.deepEqual(done.list, [{ space: "s1", address: "t1", since: 300, tab: "tb1" },
    { space: "s3", address: "t4", since: 70, done: true, tab: "tb4" }]);
});

test("a waiting chat's tab shows blocked, not its agent's spinner, as a waiting agent's tab does", () => {
  const space = { tabs: [{ id: "t4", name: "Book tests", named: true }, { id: "t5", name: "Notes", named: true }] };
  const chats = { t4: { status: "working", program: { name: "Claude", agent: true, icon: "claude.svg", tint: true } },
    t5: { status: "working", program: { name: "Claude", agent: true, icon: "claude.svg", tint: true } } };
  assert.deepEqual(tabRows(space, [], chats, new Set(["t4"])).map((r) => r.status), ["blocked", "working"]);
});

test("a space's wait counts its chats waiting too, the longest one", () => {
  const agents = [{ address: "a", space: "s1" }];
  assert.deepEqual(spaceWaits({ a: { since: 300 } }, agents, { s1: 200, s2: 700 }), { s1: 200, s2: 700 });
  assert.deepEqual(spaceWaits({ a: { since: 300 } }, agents, { s1: 900 }), { s1: 300 });
});

test("the ✦'s count adds the chats waiting on you, each agent once", () => {
  const agents = [{ address: "t1", space: "s1", status: "blocked", program: { key: "claude" } }];
  assert.equal(waitingChats(agents, new Set(["s1"]), new Set(["t7", "t8"])), 3);
  assert.equal(waitingChats(agents, new Set(["s1"]), new Set(["t1"])), 1);         // its terminal shown in a pane
});

test("a chat tab's agent reaches the Chats list by its session, blocked while its chat waits on you", () => {
  const terminals = [chatAgent("t1", "tb1", "aaaa-1"), chatAgent("t2", "tb2", "bbbb-2", { status: null }),
    chatAgent("t3", "tb3", "cccc-3", { state: "finished" }), { address: "t4", state: "live", labels: {} },
    chatAgent("t5", "tb5", "dddd-5", { program: { key: "codex" } })];
  assert.deepEqual(chatAgents(terminals, new Set(["t2"])), [
    { agent: "claude", agent_status: "working", pane_id: "t1", agent_session: { value: "aaaa-1" } },
    { agent: "claude", agent_status: "blocked", pane_id: "t2", agent_session: { value: "bbbb-2" } },
    { agent: "codex", agent_status: "working", pane_id: "t5", agent_session: { value: "dddd-5" } }]);
});

test("a menu opens under its button where it fits there, else above it, else as far in as the window lets it", () => {
  const room = { width: 1200, height: 800 };
  const button = (y) => ({ x: 600, y, width: 60, height: 24 });
  assert.deepEqual(menuPlace(button(100), 120, room, 180), { x: 480, y: 128 });            // under, right edges in line
  assert.deepEqual(menuPlace(button(740), 120, room, 180), { x: 480, y: 616 });            // the chat's bar: above
  assert.deepEqual(menuPlace(button(60), 760, room, 180), { x: 480, y: 32 });              // neither: in the window
  assert.deepEqual(menuPlace({ x: 2, y: 100, width: 24, height: 24 }, 120, room, 180).x, 8);   // the left edge kept
});

test("the status bar says the agents as the mockups' bar does: those waiting first, then those working, else how many",
  () => {
    assert.deepEqual(agentsSaid([]), { words: "No agents", role: null });
    assert.deepEqual(agentsSaid(["idle"]), { words: "1 agent", role: null });
    assert.deepEqual(agentsSaid(["idle", "done"]), { words: "2 agents", role: null });
    assert.deepEqual(agentsSaid(["working"]), { words: "1 agent working", role: "working" });
    assert.deepEqual(agentsSaid(["working", "idle"]), { words: "1 of 2 agents working", role: "working" });
    // those waiting: Waiting for you's rows (blocked, done and not seen yet, marked unread), never a status alone
    assert.deepEqual(agentsSaid(["blocked"], 1), { words: "1 agent waiting for you", role: "waiting" });
    assert.deepEqual(agentsSaid(["blocked", "done"], 2), { words: "2 agents waiting for you", role: "waiting" });
    assert.deepEqual(agentsSaid(["working", "blocked", "idle"], 1),
      { words: "1 of 3 agents waiting for you", role: "waiting" });
    assert.deepEqual(agentsSaid(["blocked", "done", "idle", "working"], 3),          // navigation.html's bar
      { words: "3 of 4 agents waiting for you", role: "waiting" });
    assert.deepEqual(agentsSaid(["working", "working", "idle", "idle"], 0),          // and its empty list's
      { words: "2 of 4 agents working", role: "working" });
  });

test("every element a view measures has an id of that view's own: the app keeps a size by its id alone", () => {
  // two chats or previews side by side, or the styleguide's specimens: a second element of one id and size is told
  // no size, so its bar never fits and its room is never known
  for (const name of ["agentstab.js", "machinestab.js", "chat.js", "editor.js", "preview.js"]) {
    const source = readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url), "utf8");
    for (const found of source.matchAll(/\.on_size_change\(/g)) {
      const before = source.slice(0, found.index);
      const from = Math.max(before.lastIndexOf(".id("), before.lastIndexOf("artboard(t, "));
      assert.match(before.slice(from), /\$\{viewId\(this\)\}/, `${name}: ${before.slice(from, from + 40)}`);
    }
  }
});

test("a folder that has a space on its machine is that space: every way of opening one switches to it", () => {
  const all = [{ id: "s1", machine: null, folder: "/Users/dev/lumen-api" }, { id: "s2", machine: "lab",
    folder: "/home/dev/lumen-api" }, { id: "s3", machine: null, folder: "/Users/dev" }];
  assert.equal(spaceAt(all, "", "/Users/dev/lumen-api")?.id, "s1");
  assert.equal(spaceAt(all, null, "/Users/dev/lumen-api/")?.id, "s1");          // its trailing slash aside
  assert.equal(spaceAt(all, "lab", "/home/dev/lumen-api")?.id, "s2");
  assert.equal(spaceAt(all, "lab", "/Users/dev/lumen-api"), null);              // another machine's: a new one
  assert.equal(spaceAt(all, "", "/Users/dev/lumen-api/docs"), null);            // a folder inside: a new one
  assert.equal(spaceAt(all, "", ""), null);
  const chat = readFileSync(new URL("../mods/herdr-fold/chat.js", import.meta.url), "utf8");
  const start = readFileSync(new URL("../mods/herdr-fold/start.js", import.meta.url), "utf8");
  assert.match(chat, /spaceAt\(spaces\(\), machine, where\.folder\)/);       // Spaces' +, Shift+N, Files' New space
  assert.doesNotMatch(start, /space\.select/);                                    // Start's Recent: the same one rule
});

test("the status bar counts the chat tabs' agents with those in panes: a chat's Claude at work is one working", () => {
  const chat = { address: "t7", state: "live", status: "working", program: { key: "claude" },
    labels: { [CHAT_TAB]: "tab-2", [CHAT_LABEL]: "aaaa-1" } };
  const pane = { address: "t1", status: "idle" };
  assert.deepEqual(agentsSaid(barStatuses([], [chat], new Set())), { words: "1 agent working", role: "working" });
  assert.deepEqual(agentsSaid(barStatuses([pane], [chat], new Set(["t7"])), 1),
    { words: "1 of 2 agents waiting for you", role: "waiting" });                // its card asks: it waits on you
  assert.deepEqual(agentsSaid(barStatuses([], [{ ...chat, state: "dead" }], new Set())),
    { words: "No agents", role: null });                                         // ended: none left
});

test("a space's state is its most urgent agent's, its chats' agents among them, which have no pane", () => {
  const space = { status: "idle", tabs: [{ id: "tb1" }, { id: "tb2" }] };
  const chat = (/** @type {string} */ tab, /** @type {any} */ more) => ({ state: "live", status: "working",
    labels: { "herdr-fold.chat-tab": tab, "herdr-fold.chat": "s1" }, ...more });
  assert.equal(spaceStatus(space, [], new Set()), "idle");
  assert.equal(spaceStatus(space, [chat("tb1", {})], new Set()), "working");
  assert.equal(spaceStatus(space, [chat("tb1", {}), chat("tb2", { status: "done" })], new Set()), "done");
  assert.equal(spaceStatus(space, [chat("tb1", {})], new Set(["tb1"])), "blocked");       // its card asks
  assert.equal(spaceStatus({ ...space, status: "blocked" }, [chat("tb1", {})], new Set()), "blocked");
  assert.equal(spaceStatus(space, [chat("tb9", {}), chat("tb1", { state: "dead" })], new Set()), "idle");
  assert.equal(spaceStatus({ status: null }, [], new Set()), null);
});

test("an update Herdr has ready is one item: the app's a restart (its core along), the core's an update, none managed",
  () => {
    const app = (/** @type {string | null} */ ready) => ({ version: "0.1.15", ready, updates: true });
    const core = (/** @type {any} */ more) => ({ version: "0.1.20", managed: null, ready: null, updating: false,
      error: null, ...more });
    assert.equal(updateReady({ app: app(null), core: core({}) }), null);
    assert.equal(updateReady(null), null);
    assert.deepEqual(updateReady({ app: app(null), core: core({ ready: "0.1.21" }) }),
      { words: "Update ready: herdr-core 0.1.21", command: "app.update_core", busy: false,
        tip: "Update herdr-core to 0.1.21 now; your terminals keep running" });
    assert.equal(updateReady({ app: app(null), core: core({ ready: "0.1.21", managed: "homebrew" }) }), null);
    assert.deepEqual(updateReady({ app: app(null), core: core({ ready: "0.1.21", updating: true }) }),
      { words: "Updating herdr-core to 0.1.21…", command: "app.update_core", busy: true,
        tip: "Update herdr-core to 0.1.21 now; your terminals keep running" });
    assert.deepEqual(updateReady({ app: app("0.1.16"), core: core({}) }),
      { words: "Update ready: Herdr 0.1.16", command: "app.update", busy: false,
        tip: "Restart into Herdr 0.1.16; your terminals keep running" });
    assert.equal(updateReady({ app: app("0.1.16"), core: core({ ready: "0.1.21" }) }).tip,
      "Restart into Herdr 0.1.16 and herdr-core 0.1.21; your terminals keep running");
  });

test("a newer herdr-fold is the status bar's item after Herdr's and herdr-core's: a press opens Settings at About",
  () => {
    const newer = { ...FOUND, latest: "0.4.0", newer: true };
    const none = { app: { ready: null }, core: { ready: null } };
    assert.deepEqual(updateReady(none, newer), { words: "herdr-fold 0.4.0 is out", opens: "about", busy: false,
      tip: "Open herdr-fold's Settings at About" });
    assert.equal(updateReady(null, newer)?.opens, "about");
    assert.equal(updateReady(none, FOUND), null);                              // up to date: the item's place empty
    assert.equal(updateReady(none, { ...newer, version: null }), null);        // not installed by the installer
    assert.equal(updateReady({ app: { ready: "0.1.16" }, core: {} }, newer)?.command, "app.update");
    assert.equal(updateReady({ app: {}, core: { ready: "0.1.21" } }, newer)?.command, "app.update_core");
    assert.equal(updateReady({ app: {}, core: { ready: "0.1.21", managed: "homebrew" } }, newer)?.opens, "about");
  });

test("the status bar is herdr-fold's, where the app's own was, and the one place in the mod that says an update",
  () => {
    const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
    assert.deepEqual(find(root, "status")?.content, { mod: "herdr-fold", props: { part: "status" } });
    const mod = new URL("../mods/herdr-fold/", import.meta.url);
    const reading = readdirSync(mod).filter((name) => name.endsWith(".js") && name !== "helper.js"
      && /import \{[^}]*\bupdates\b[^}]*\} from "herdr"/.test(readFileSync(new URL(name, mod), "utf8")));
    assert.deepEqual(reading, ["status.js"]);
    const status = readFileSync(new URL("status.js", mod), "utf8");          // herdr-fold's own check: there too
    assert.match(status, /updateReady\(updates\(\), shared\(UPDATES\)\)/);
    assert.match(status, /update\.opens \? openSettings\(update\.opens\) : command\(/);
  });

test("the list's opening as kept: when, and the group asked for; an older number is a when alone", () => {
  assert.deepEqual(chatsAsked({ at: 1700, space: "api" }), { at: 1700, space: "api", find: null });
  assert.deepEqual(chatsAsked({ at: 1700, space: "api", find: "page" }), { at: 1700, space: "api", find: "page" });
  assert.deepEqual(chatsAsked(1700), { at: 1700, space: null, find: null });
  assert.deepEqual(chatsAsked({ at: 1700, space: 4, find: 4 }), { at: 1700, space: null, find: null });
  assert.deepEqual(chatsAsked(null), { at: null, space: null, find: null });
});

test("the group the clock asked for is open, and scrolled to: from the list's end back to its head, so first", () => {
  const items = [talk("a", "/repo/shop", 300), talk("d", "/repo/api", 200), talk("e", "/repo/api", 100)];
  const opened = new Set([chatsAsked({ at: 1, space: "api" }).space]);
  const rows = chatRows(items, SPACES, { here: "shop", opened });
  assert.deepEqual(shown(rows), ["shop 1 true", "a", "api 2 true", "d", "e"]);
  // the list draws a group as its head, then its chats' block: two children each
  assert.deepEqual(groupPlace(rows, "api"), { head: 2, last: 3 });
  assert.deepEqual(groupPlace(rows, "shop"), { head: 0, last: 3 });
  assert.equal(groupPlace(rows, "harbor"), null);
});

/** The classes in SOURCE with a field named as one of their own methods: `this.name = …` or a key Object.assign gives
 * `this`. Such a field hides the method, and its call is "not a function". @param {string} source */
function hiddenMethods(source) {
  /** @type {string[]} */
  const found = [];
  for (const [, name, body] of source.matchAll(/^(?:export (?:default )?)?class (\w+)[^\n]*\{\n([\s\S]*?)\n\}$/gm)) {
    const methods = new Set([...body.matchAll(/^ {2}(?:static )?(?:async )?(?:get |set )?\*?(\w+)\(/gm)]
      .map((m) => m[1]));
    const fields = new Set([...body.matchAll(/\bthis\.(\w+)\s*(?:[-+*/%|&?]{1,2})?=(?![=>])/g)].map((m) => m[1]));
    for (const given of body.matchAll(/Object\.assign\(this, \{/g)) {
      let depth = 1, at = given.index + given[0].length, key = true;
      for (; depth > 0 && at < body.length; at++) {
        const ch = body[at];
        if (depth === 1 && key && /\w/.test(ch)) {
          const word = /^\w+/.exec(body.slice(at))?.[0] ?? "";
          fields.add(word);
          at += word.length - 1;
          key = false;
        } else if ("'\"`".includes(ch)) at = body.indexOf(ch, at + 1);
        else if ("{[(".includes(ch)) depth++;
        else if ("}])".includes(ch)) depth--;
        else if (ch === "," && depth === 1) key = true;
        else if (ch === "." && depth === 1) key = false;          // a spread: no key
      }
    }
    found.push(...[...methods].filter((method) => method !== "constructor" && fields.has(method))
      .map((method) => `${name}.${method}`));
  }
  return found;
}

test("no view keeps a field under one of its methods' names: the field would hide the method", () => {
  // AgentView once had signing() beside this.signing: every tick of its watch was "not a function" in the app's log
  const hides = "export class Sample {\n  constructor() {\n    this.busy = false;\n    this.signing = null;\n  }\n\n"
    + "  signing() {\n    return {};\n  }\n\n  read(cx) {\n    Object.assign(this, { busy: true, waits: { read: 1 },\n"
    + "      watch: 2 });\n    if (this.busy === true) this.watch = () => this.read(cx);\n  }\n\n  watch() {}\n}\n";
  assert.deepEqual(hiddenMethods(hides), ["Sample.signing", "Sample.watch"]);
  const mod = new URL("../mods/herdr-fold/", import.meta.url);
  const sources = readdirSync(mod).filter((name) => name.endsWith(".js"));
  assert.ok(sources.includes("agent.js") && sources.includes("chat.js"));
  for (const name of sources) {
    assert.deepEqual(hiddenMethods(readFileSync(new URL(name, mod), "utf8")), [], name);
  }
});

test("a pull request's lists say so in their own words: loading, none open, none matching", () => {
  const parts = (/** @type {any} */ s) => issuesParts({ asked: false, listing: null, shown: 0, filtered: false,
    state: "open", noun: "pull requests", ...s });
  assert.deepEqual(parts({ asked: true }).say, ["Loading pull requests…", "dim"]);
  assert.deepEqual(parts({ listing: { error: null } }).say, ["No open pull requests", "dim"]);
  assert.deepEqual(parts({ listing: { error: null }, filtered: true }).say, ["No pull requests match", "dim"]);
});

test("a review comment goes on its line: a removed one's in the old file, LEFT; none on a hunk's head", () => {
  assert.deepEqual(commentAt({ kind: "+", old: null, new: 31 }), { line: 31, side: "RIGHT" });
  assert.deepEqual(commentAt({ kind: " ", old: 29, new: 30 }), { line: 30, side: "RIGHT" });
  assert.deepEqual(commentAt({ kind: "-", old: 30, new: null }), { line: 30, side: "LEFT" });
  assert.equal(commentAt({ kind: "@", old: null, new: null }), null);
});

test("a review goes as GitHub takes it: Approve never on one's own, Comment and Request changes with a summary", () => {
  assert.equal(reviewReady("approve", "", false), true);
  assert.equal(reviewReady("approve", "", true), false);
  assert.equal(reviewReady("comment", "  ", false), false);
  assert.equal(reviewReady("request", "Page it", true), true);
});

test("a primary button is lit when it can be pressed or its work runs, unlit otherwise (no title, no summary)", () => {
  assert.equal(primaryLit(false, false), false);
  assert.equal(primaryLit(false, null), false);
  assert.equal(primaryLit(true, false), true);
  assert.equal(primaryLit(false, "Submitting…"), true);
});

test("a login's avatar color is one of the spaces' and the same every time", () => {
  assert.ok(Object.values(MARK).includes(loginColor("ada")));
  assert.equal(loginColor("tomas"), loginColor("tomas"));
});

test("the Start tab offers the chats' projects, newest first, never the home or a folder above it", () => {
  const chats = [{ folder: "/Users/dev/work/lumen-api", time: 3 }, { folder: "/Users/dev", time: 9 },
    { folder: "/Users/dev/work/harbor-web/", time: 5 }, { folder: "/Users/dev/work/lumen-api", time: 8 },
    { folder: "/srv/work/demo", time: 7 }, { folder: "/Users", time: 6 }, { folder: "", time: 4 },
    { folder: "/Volumes/Work/tidepool", time: 2 }];
  assert.deepEqual(recentProjects(chats, "/Users/dev"), ["/Users/dev/work/lumen-api", "/srv/work/demo",
    "/Users/dev/work/harbor-web", "/Volumes/Work/tidepool"]);
  assert.deepEqual(recentProjects(chats, "/Users/dev", 1), ["/Users/dev/work/lumen-api"]);
  assert.deepEqual(recentProjects([], "/Users/dev"), []);
  assert.deepEqual([homeShort("/Users/dev/work/lumen-api", "/Users/dev"), homeShort("/Volumes/Work", "/Users/dev"),
    homeShort("/Users/dev/workshop", "/Users/dev/work")], ["~/work/lumen-api", "/Volumes/Work",
    "/Users/dev/workshop"]);
});


// --- Issues' and Pull requests' filters, core/github.py's groups (tests/test_core_github.py's Filters, the same list)
import { CENTRED, chipGroups, counted, filterGroups, ISSUE_GROUPS, issueFacets, issueKind, issueSearch, issueSet,
  listOther, listStale, menuAt, offered, ordered, passes, PULL_GROUPS, pullFacets, pullSearch, toggled, TOP_LABELS }
  from "../mods/herdr-fold/logic.js";
import { ISSUES_COUNTED, ISSUES_STALE } from "../mods/herdr-fold/helper.js";

// issue-types.html's list as core/github.py's listed gives it: #42 Urgent Bug, #47 High Feature (its enhancement
// label), #39 Medium Task, #51 Low Bug (its bug label), #53 none
const TYPED = [[42, ["api"], ["you"], "ada", 0, "Bug"], [47, ["shelves", "enhancement"], ["ada"], "you", 1, ""],
  [39, ["docs"], [], "ada", 2, "Task"], [51, ["export", "bug"], ["tomas"], "ada", 3, ""],
  [53, ["question"], [], "ada", null, ""]].map(([number, labels, assignees, author, level, type]) => issueSet({
  number, title: `Issue ${number}`, labels, assignees, author, level, ranked_by: level === null ? null : "p",
  priority: "", issue_type: type, said: "", ago: "1d" }, {}));

test("an issue's type: GitHub's own, else a bug, enhancement or feature label, which then leaves its labels", () => {
  assert.deepEqual(issueKind("Feature", ["bug"]), { type: "Feature", by: null });
  assert.deepEqual(issueKind("", ["question", "Bug"]), { type: "Bug", by: "Bug" });
  assert.deepEqual(issueKind("", ["type: bug", "docs"]), { type: "", by: null });
  assert.deepEqual(TYPED.map((issue) => [issue.type, issue.shown]), [["Bug", ["api"]], ["Feature", ["shelves"]],
    ["Task", ["docs"]], ["Bug", ["export"]], ["", ["question"]]]);
});

test("a priority or type set shows on the row at once", () => {
  const set = issueSet({ ...TYPED[3], priority: "", ranked_by: null, level: null }, { priority: "High" });
  assert.deepEqual([set.level, set.ranked_by], [1, "High"]);
  const typed = issueSet(TYPED[3], { issue_type: "Feature" });
  assert.deepEqual([typed.type, typed.typed_by, typed.shown], ["Feature", null, ["export", "bug"]]);   // bug's back
  const cleared = issueSet({ ...TYPED[0], priority: "Urgent", ranked_by: "Urgent" }, { priority: "" });
  assert.deepEqual([cleared.level, cleared.ranked_by], [null, null]);
});

test("each value counts how many would stay with it on: the other groups' filters, not its own", () => {
  const items = TYPED.map((issue) => issueFacets(issue, "you"));
  assert.deepEqual(items[1], { assigned: [], authored: [true], level: [1], type: ["Feature"], label: ["shelves"] });
  assert.deepEqual(offered(items, {}, "type").map(({ value, count }) => [value, count]),
    [["Bug", 2], ["Feature", 1], ["Task", 1]]);
  const chosen = { level: [0, 1], type: ["Bug"] };                     // Urgent or High, and Bug: issue-types.html's
  assert.deepEqual(offered(items, chosen, "level").map(({ value, count }) => [value, count]),
    [[0, 1], [1, 0], [2, 0], [3, 1]]);
  assert.deepEqual(offered(items, chosen, "type").map(({ count }) => count), [1, 1, 0]);
  assert.deepEqual(TYPED.filter((_, n) => passes(items[n], chosen)).map((issue) => issue.number), [42]);
  assert.deepEqual(offered(items, { label: ["gone"] }, "label").at(-1), { value: "gone", count: 0, uses: 0 });
});

test("the menu's groups as the list holds them, labels past six behind N more", () => {
  const items = TYPED.map((issue) => issueFacets(issue, "you"));
  const shown = filterGroups(items, {}, ISSUE_GROUPS);
  assert.deepEqual(shown.mine, [{ group: "assigned", on: false }, { group: "authored", on: false }]);
  assert.deepEqual(shown.groups.map(({ group }) => group), ["level", "type", "label"]);
  assert.equal(shown.find, false);
  assert.deepEqual(filterGroups([{ label: ["x"] }], {}, ISSUE_GROUPS).groups.map(({ group }) => group), ["label"]);
  const many = ["api", "docs", "export", "question", "shelves", "search", "auth", "perf"]
    .map((label, n) => ({ label: n < TOP_LABELS ? [label, "api"] : [label] }));
  const labels = filterGroups(many, { label: ["shelves"] }, ISSUE_GROUPS).groups[0];
  assert.deepEqual(labels.values.filter((one) => !one.hidden).map(({ value }) => value),
    ["api", "auth", "docs", "export", "perf", "question", "shelves"]);        // the six most used, and one on
  assert.equal(labels.hidden, 1);
  assert.equal(filterGroups(many, {}, ISSUE_GROUPS, true).groups[0].hidden, 0);
  assert.equal(filterGroups(many, {}, ISSUE_GROUPS).find, true);
});

test("what is on, a chip a group in its order; a value turned on, then off", () => {
  assert.deepEqual(chipGroups({ authored: [true], type: ["Task", "Bug"], level: [1, 0], label: [] }, ISSUE_GROUPS),
    [{ group: "authored", values: [true] }, { group: "level", values: [0, 1] }, { group: "type",
      values: ["Bug", "Task"] }]);
  assert.deepEqual(toggled(toggled({ level: [] }, "level", 1), "level", 0), { level: [1, 0] });
  assert.deepEqual(toggled({ level: [1, 0] }, "level", 1), { level: [0] });
  assert.deepEqual(ordered("type", ["Epic", "Task", "Bug"]), ["Bug", "Task", "Epic"]);
});

test("GitHub's search for the filters on, wider than they are, as core/github.py's", () => {
  assert.equal(issueSearch({ assigned: [true], level: [0], type: ["Bug", "Epic"], label: ["good first issue"] }),
    'assignee:@me (type:"Bug" OR type:"Epic" OR label:"bug") label:"good first issue"');
  assert.equal(issueSearch({ type: ["Feature"] }), '(type:"Feature" OR label:"enhancement" OR label:"feature")');
  assert.equal(issueSearch({ label: ['say "hi"'] }), "");
  assert.equal(pullSearch({ authored: [true], review: ["changes", "yours"], checks: ["failed"], label: ["api"] }),
    'author:@me (review-requested:@me OR review:changes_requested) label:"api"');
  const pull = { review: "draft", reviews: ["draft", "yours"], mark: "running", labels: ["api"], assignees: [],
    author: "you" };                                    // core's pull_listed: your own "you", every review state
  assert.deepEqual(pullFacets(pull, "dev"), { assigned: [], authored: [true], review: ["draft", "yours"],
    checks: ["running"], label: ["api"] });             // a draft asking your review: found under Draft and Yours
  assert.deepEqual(pullFacets({ ...pull, author: "ada" }, "dev").authored, []);
  assert.deepEqual(PULL_GROUPS, ["assigned", "authored", "review", "checks", "label"]);
});

test("a list shown is asked again a minute on, as the TUI's: core's one number, never while one is on its way", () => {
  const core = readFileSync(new URL("../../core/github.py", import.meta.url), "utf8");
  assert.equal(ISSUES_STALE, Number(/^STALE = (\d+)/m.exec(core)?.[1]));
  assert.equal(listStale(1000, 1000 + ISSUES_STALE * 1000, false, ISSUES_STALE), true);
  assert.equal(listStale(1000, 1000 + ISSUES_STALE * 1000 - 1, false, ISSUES_STALE), false);
  assert.equal(listStale(1000, 1000 + ISSUES_STALE * 1000, true, ISSUES_STALE), false);
  assert.equal(listStale(null, 5, false, ISSUES_STALE), false);
  // an issue made on GitHub: the number told since is another, the list asked at once; unknown on a side: not for that
  assert.equal(listOther({ open: 0, closed: 4 }, { open: 1, closed: 4 }), true);
  assert.equal(listOther({ open: 1, closed: 4 }, { open: 1, closed: 5 }), true);
  assert.equal(listOther({ open: 1, closed: 4 }, { closed: 4, open: 1 }), false);
  for (const [totals, told] of [[null, { open: 1, closed: 4 }], [{ open: 1, closed: 4 }, undefined]]) {
    assert.equal(listOther(totals, told), false);
  }
  const main = readFileSync(new URL("../mods/herdr-fold/main.js", import.meta.url), "utf8");
  assert.match(main, /\(!board\.listing && !board\.asked \|\| board\.stale\(\)\)\) board\.load\(cx\)/);
  for (const name of ["issues.js", "pulls.js"]) {
    const view = readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url), "utf8");
    assert.match(view, /return listStale\(this\.at, Date\.now\(\), Boolean\(this\.asked\), ISSUES_STALE\)/, name);
  }
  const issues = readFileSync(new URL("../mods/herdr-fold/issues.js", import.meta.url), "utf8");
  assert.match(issues, /\|\| !this\.asked && listOther\(this\.listing\?\.totals, told\);/);
});

test("a right click's menu opens with its corner at the pointer, a chained one at the first one's", () => {
  const room = { width: 1000, height: 800 };
  assert.deepEqual(menuAt({ x: 300, y: 200 }, 250, room, 200), { x: 300, y: 200 });
  assert.deepEqual(menuAt({ x: 950, y: 700 }, 250, room, 200), { x: 792, y: 450 });     // in, and above it
  assert.deepEqual(menuAt({ x: 3, y: 100 }, 900, room, 200), { x: 8, y: 8 });
});

test("the filters' parts centre to the pixel: each room and part differ by an even number", () => {
  for (const [name, [room, part]] of Object.entries(CENTRED)) {
    assert.ok(part <= room, name);
    assert.equal((room - part) % 2, 0, `${name}: ${room} round ${part}`);
  }
  const issues = readFileSync(new URL("../mods/herdr-fold/issues.js", import.meta.url), "utf8");
  for (const part of ["funnel[1]", "funnelIcon[1]", "chip[0]", "chipX[0]", "chipX[1]", "chipMark[1]"]) {
    assert.ok(issues.includes(`CENTRED.${part}`), part);
  }
});

test("a menu's group names and its hidden rows in its height", () => {
  assert.equal(menuHeight([{ label: "a" }, { label: "Priority", group: true }]), 30 + 24 + 8);
  assert.equal(menuHeight([{ label: "a" }, { label: "b", hidden: true }]), 30 + 8);
});

test("Open and Closed each with the repository's count, the word alone till it is known, never a 0 that is no count",
  () => {
    assert.deepEqual(counted({ open: 2, closed: 1 }), [["open", "Open 2"], ["closed", "Closed 1"]]);
    assert.deepEqual(counted({ open: 0, closed: 340 }), [["open", "Open 0"], ["closed", "Closed 340"]]);
    assert.deepEqual(counted(null), [["open", "Open"], ["closed", "Closed"]]);
    assert.deepEqual(counted({ open: "2" }), [["open", "Open"], ["closed", "Closed"]]);
    for (const name of ["issues.js", "pulls.js"]) {             // both lists, from the answer's totals, kept meanwhile
      const view = readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url), "utf8");
      assert.match(view, /choices\(t, "(issues|pulls)", counted\(this\.totals\)/, name);
      assert.match(view, /totals: answer\.totals \?\? this\.totals/, name);
    }
  });


// --- Spaces by network (remote-machines-mockups/machines.html's App frames): what core/networks.py's here said,
// checked, the machines grouped by it, the list's items and height, the status bar's mark
import { appMachines, byNetwork, GROUPED_FROM, importCommand, LIST, MACHINE_NOTICE, machineNotices, machineTip,
  networkOf, networksSeen, networkState, noticedNode, setupFolder, spacesItems, toAddWords, whyWords }
  from "../mods/herdr-fold/logic.js";
import { MACHINE_WORDS } from "../mods/herdr-fold/helper.js";

const via = (network, address, through = null) => ({ network, address, user: "root", port: null, through });
const why = (key, args = [], action = null, then = null) => ({ key, args, action, then });
const todo = (key, args = [], command = null) => ({ key, args, command });
const OFF = why("machines.why_netbird_off", [], todo("machines.why_do_start", [], "netbird up"));
// the mockup's machines, as networks.py's here answers for them: build-01 and db-02 behind lumen-api, studio on the
// local network and on Tailscale
const TOLD = [["lumen-api", "tailscale", [via("tailscale", "lumen-api.tail0000.ts.net")]],
  ["build-01", "through", [via("through", "198.51.100.30", "lumen-api")], "lumen-api"],
  ["db-02", "through", [via("through", "db-02.local", "lumen-api")], "lumen-api"],
  ["harbor-web", "tailscale", [via("tailscale", "harbor-web.tail0000.ts.net")]],
  ["studio", "local", [via("local", "studio.local"), via("tailscale", "studio.tail0000.ts.net")]],
  ["lab-pi", "local", [via("local", "lab-pi.local")]],
  ["tidepool", "netbird", [via("netbird", "tidepool.netbird.cloud")]],
  ["kelp-ci", "netbird", [via("netbird", "kelp-ci.netbird.cloud")]],
  ["vps-edge", "public", [via("public", "203.0.113.7")]]];
const answered = ({ netbird = { installed: true, state: "on", why: null, offered: [] }, only = null } = {}) => ({
  checked: 1795683600, machines: TOLD.filter(([name]) => !only || only.includes(name)).map(([name, network, routes,
    through = null]) => ({ name, os: "linux", target: `herdr-fold.${name}`, network, through, why: null,
    figures: {}, routes })),
  networks: { tailscale: { installed: true, state: "on", why: null, offered: [] }, netbird,
    zerotier: { installed: false, state: null, why: null, offered: [] },
    wireguard: { installed: false, state: null, why: null, offered: [] } } });
const NAMES = TOLD.map(([name]) => name).sort();
const flat = (entries) => entries.flatMap((e) => [e.name, ...flat(e.behind)]);

test("what networks.py said is checked before it shows: known shapes kept, anything else dropped", () => {
  const seen = networksSeen(answered({ netbird: { installed: true, state: "off", why: OFF, offered: [] } }));
  assert.deepEqual(seen.machines["build-01"], { network: "through", through: "lumen-api",
    routes: [{ network: "through", address: "198.51.100.30", through: "lumen-api" }], why: null, restart: false });
  assert.deepEqual(seen.networks.netbird, { installed: true, state: "off", why: OFF, offered: [] });
  // a network's or a machine's own words: control characters gone, cut; a sentence only by a catalog key; a name,
  // an address, a network and a state of their shapes; a name no object's own property; each list capped
  const crafted = networksSeen({ machines: [
    { name: "constructor", network: "tailscale", routes: [via("tailscale", "a.tail0000.ts.net")] },
    { name: "-oProxyCommand=x", network: "tailscale", routes: [] },
    { name: "evil", network: "nowhere", through: "x", routes: [via("tailscale", "a;touch x"),
      via("mesh", "198.51.100.9"), via("through", "2001:db8::7", "-o")], why: why("machines.why_offline",
      ["evil\u001b]0;owned\u0007", "x".repeat(400)], todo("machines.why_do_start", [], "netbird up\nrm -rf"),
      why("not.a.key")) },
    { name: "evil", network: "local", routes: [] },
    ...Array.from({ length: 10000 }, (_, n) => ({ name: `m${n}`, network: "local", routes: [] }))],
  networks: { netbird: { installed: "yes", state: "hacked", why: why("lib.yes_answers"),
    offered: ["tidepool", "x;y", "tidepool", 7] }, constructor: { state: "on" } } });
  assert.equal(Object.hasOwn(crafted.machines, "-oProxyCommand=x"), false);
  assert.deepEqual(crafted.machines.evil, { network: null, through: null,
    routes: [{ network: null, address: "198.51.100.9", through: null },
      { network: "through", address: "2001:db8::7", through: null }],
    why: { key: "machines.why_offline", args: ["evil]0;owned", "x".repeat(300)],
      action: { key: "machines.why_do_start", args: [], command: "netbird uprm -rf" }, then: null }, restart: false });
  assert.equal(crafted.machines.constructor.network, "tailscale");
  assert.deepEqual(["m251", "m252"].map((name) => Object.hasOwn(crafted.machines, name)), [true, false]);  // 256 read
  assert.deepEqual(crafted.networks, { netbird: { installed: false, state: null, why: null, offered: ["tidepool"] } });
  assert.deepEqual(networksSeen(null), { machines: {}, networks: {} });
  assert.deepEqual(networksSeen("[]"), { machines: {}, networks: {} });
});

test("a machine's state turned worse, as core's look claimed it, is a toast whose press opens it in Machines", () => {
  // core's words and tone (the graph's mark): a restart an error, security updates a warning; one of no shape none
  const said = { notices: [{ machine: "lumen-api", title: "lumen-api needs a restart", tone: "bad" },
    { machine: "harbor-web", title: "harbor-web: 5 security\u001b]0;x\u0007 updates", tone: "warn" },
    { machine: "a;b", title: "x", tone: "bad" }, { machine: "lab-pi", title: 7, tone: "bad" },
    { machine: "lab-pi", title: "lab-pi", tone: "ok" }, { machine: "constructor", title: "x", tone: "toString" }] };
  const action = { name: `herdr-fold.${MACHINE_NOTICE}` };
  assert.deepEqual(machineNotices(said), [
    { machine: "lumen-api", note: { title: "lumen-api needs a restart", body: "Show in Machines", level: "error",
      action } },
    { machine: "harbor-web", note: { title: "harbor-web: 5 security]0;x updates", body: "Show in Machines",
      level: "warning", action } }]);
  assert.deepEqual([machineNotices(null), machineNotices({ notices: "x" })], [[], []]);
  // the press: the node of the machine the last notice named, none for anything else
  assert.deepEqual([noticedNode("lumen-api"), noticedNode("-oProxyCommand=x"), noticedNode(undefined)],
    ["machine:lumen-api", null, null]);
});

test("why a machine or a network is away, in the catalog's words: its sentence, then what to do, as machines.sh says",
  () => {
    assert.equal(whyWords(OFF), "NetBird is not running on this computer.\nStart it: netbird up");
    assert.equal(whyWords(why("machines.why_through", ["build-01", "lumen-api"], null, why(
      "machines.why_tailscale_off", [], todo("machines.why_do_turn_on", [], "tailscale up")))),
    "build-01 is reached through lumen-api, which does not answer.\nTailscale is off on this computer.\n"
      + "Turn it on: tailscale up");
    assert.equal(whyWords(why("machines.why_offline", ["harbor-web", "Tailscale", "3 h"])),
      "harbor-web is offline on Tailscale, last seen 3 h ago.");
    assert.equal(whyWords(null), null);
    assert.equal(MACHINE_WORDS["machines.network_local"], "Local network");
  });

test("Spaces groups by network once five remote machines are on two networks; below that, no group heads", () => {
  assert.equal(GROUPED_FROM, 5);
  // the long list: the networks in the routes' order, a machine behind another under it, each counted in its
  // jump host's network
  const long = byNetwork(NAMES, networksSeen(answered()));
  assert.equal(long.grouped, true);
  assert.deepEqual(long.groups.map((g) => [g.network, g.count, flat(g.machines)]), [
    ["local", 2, ["lab-pi", "studio"]], ["tailscale", 4, ["harbor-web", "lumen-api", "build-01", "db-02"]],
    ["netbird", 2, ["kelp-ci", "tidepool"]], ["public", 1, ["vps-edge"]]]);
  const lumen = long.groups[1].machines[1];
  assert.deepEqual(lumen.behind.map((e) => [e.name, e.through, e.mark]), [["build-01", "lumen-api", null],
    ["db-02", "lumen-api", null]]);
  // the short list: three machines on Tailscale are a list, each head its network's mark
  const short = byNetwork(["harbor-web", "lumen-api", "studio"], networksSeen({ machines: [
    { name: "lumen-api", network: "tailscale", routes: [via("tailscale", "lumen-api.tail0000.ts.net")] },
    { name: "harbor-web", network: "tailscale", routes: [via("tailscale", "harbor-web.tail0000.ts.net")] },
    { name: "studio", network: "tailscale", routes: [via("tailscale", "studio.tail0000.ts.net")] }] }));
  assert.equal(short.grouped, false);
  assert.deepEqual(short.groups.map((g) => [g.network, g.machines.map((e) => [e.name, e.mark])]), [[null, [
    ["harbor-web", "tailscale"], ["lumen-api", "tailscale"], ["studio", "tailscale"]]]]);
  // five on one network, or four on two: no group heads
  const one = answered();
  for (const m of one.machines) m.network = "tailscale";
  assert.equal(byNetwork(NAMES, networksSeen(one)).grouped, false);
  assert.equal(byNetwork(["lumen-api", "build-01", "studio", "lab-pi"], networksSeen(answered())).grouped, false);
  assert.equal(byNetwork(["lumen-api", "build-01", "studio", "lab-pi"], networksSeen(answered()), { min: 4 }).grouped,
    true);
  // nothing said yet: the machines as they are, by name, none with a mark
  assert.deepEqual(byNetwork(["lab", "mini"], null).groups.map((g) => g.machines.map((e) => [e.name, e.mark])),
    [[["lab", null], ["mini", null]]]);
});

test("a network off says so on its head, its tip the ladder's sentence; one with nothing added offers what it lists",
  () => {
    const off = byNetwork(NAMES, networksSeen(answered({ netbird: { installed: true, state: "off", why: OFF,
      offered: [] } }))).groups.find((g) => g.network === "netbird");
    assert.deepEqual([off.state, off.count, whyWords(off.why)], ["off", 2,
      "NetBird is not running on this computer.\nStart it: netbird up"]);
    assert.deepEqual(networkState("netbird", off), { word: "off", tone: "dim" });
    assert.deepEqual(networkState("tailscale", { state: "signed_out", installed: true }),
      { word: "signed out", tone: "ansi3" });
    assert.deepEqual(networkState("netbird", { state: null, installed: false }),
      { word: "not installed", tone: "dim" });
    assert.equal(networkState("netbird", { state: "on", installed: true }), null);
    assert.equal(networkState("local", { state: null, installed: null }), null);       // no client: no state word
    // a network with machines to add: NetBird on, none added, three offered: only grouped, only while its client is on
    // and the package's machines.sh can ask about them
    const offering = { installed: true, state: "on", why: null, offered: ["tidepool", "kelp-ci", "ci-runner"] };
    const five = ["harbor-web", "lab-pi", "lumen-api", "studio", "vps-edge"];
    const seen = { ...networksSeen(answered({ netbird: offering, only: five })), setup: "/work/herdr-fold" };
    const empty = byNetwork(five, seen);
    assert.deepEqual(empty.groups.map((g) => [g.network, g.count, g.toAdd]), [["local", 2, []],
      ["tailscale", 2, []], ["netbird", 0, ["tidepool", "kelp-ci", "ci-runner"]], ["public", 1, []]]);
    assert.equal(byNetwork(five, { ...seen, setup: null }).groups.some((g) => g.network === "netbird"), false);
    assert.equal(byNetwork(five, { ...seen, networks: { ...seen.networks, netbird: { ...offering, state: "off" } } })
      .groups.some((g) => g.network === "netbird"), false);
    assert.equal(byNetwork(five.slice(0, 3), seen).grouped, false);                  // three: no network shown empty
    // the owner's ruling (2026-11-27): the network's name and the count, an ellipsis as questions follow; no count of 0
    assert.deepEqual(toAddWords("netbird", offering.offered), { words: "Add 3 machines…",
      tip: "Offered by NetBird: tidepool, kelp-ci, ci-runner\nA click asks about each, in a terminal tab" });
    assert.deepEqual(toAddWords("tailscale", ["a", "b", "c", "d", "e"]).tip.split("\n")[0],
      "Offered by Tailscale: a, b, c and 2 more");
    assert.equal(toAddWords("tailscale", ["reef-mac"]).words, "Add 1 machine…");
    const spacesOf = (names) => names.map((machine) => ({ machine, rows: [], connected: true, state: "connected",
      rebuilt: false, error: null, busy: false, folded: true, wait: null, since: null, loading: false }));
    const heads = spacesItems(spacesOf(five), seen).filter((item) => item.kind === "network");
    assert.deepEqual(heads.map((item) => [item.network, item.count]), [["local", 2], ["tailscale", 2],
      ["netbird", null], ["public", 1]]);
  });

test("one machine on two routes is one head under the route in use; one behind another under it: their tips", () => {
  const seen = networksSeen(answered()), groups = byNetwork(NAMES, seen).groups;
  const find = (name) => groups.flatMap((g) => g.machines).flatMap((e) => [e, ...e.behind])
    .find((e) => e.name === name);
  assert.equal(flat(groups.flatMap((g) => g.machines)).filter((name) => name === "studio").length, 1);
  assert.equal(machineTip(find("studio")), "Through the local network (studio.local)\nAlso on Tailscale");
  assert.equal(machineTip(find("build-01")), "Through lumen-api (198.51.100.30)");
  assert.equal(machineTip(find("lumen-api")), null);                          // one route: its group says it
  assert.equal(machineTip({ route: via("tailscale", "x.tail0000.ts.net"), also: [via("local", "x.local"),
    via("through", "192.0.2.4", "lumen-api"), via("public", "203.0.113.9")] }),
  "Through Tailscale (x.tail0000.ts.net)\nAlso on the local network, through lumen-api and on the internet");
  // a jump host the app does not show: the machine stays in that one's network, its corner and tip saying it
  const alone = byNetwork(["build-01", "harbor-web", "lab-pi", "studio", "vps-edge"], seen);
  assert.deepEqual(alone.groups.find((g) => g.network === "tailscale").machines.map((e) => e.name),
    ["build-01", "harbor-web"]);
  // a loop of jump hosts (a list edited by hand) nests none
  const loop = answered();
  loop.machines.find((m) => m.name === "lumen-api").network = "through";
  loop.machines.find((m) => m.name === "lumen-api").through = "build-01";
  const looped = byNetwork(NAMES, networksSeen(loop));
  assert.deepEqual(flat(looped.groups.flatMap((g) => g.machines)).sort(), NAMES);
  // a machine none of the networks tells: last, under no network's head
  const unknown = byNetwork([...NAMES, "mini"], seen);
  assert.deepEqual(unknown.groups.at(-1), { network: null, state: null, installed: null, why: null, count: 1,
    toAdd: [], machines: [{ name: "mini", network: null, mark: null, through: null, route: null, also: [],
      behind: [], restart: false }] });
});

test("a machine's head in Spaces says restart while one is required, a yes alone, never while it is away", () => {
  const said = (/** @type {any} */ updates, why = null) => networksSeen({ machines: [{ name: "lumen-api",
    network: "tailscale", routes: [], why, updates }, { name: "harbor-web", network: "tailscale", routes: [] }] });
  assert.equal(said({ restart: true, count: 23 }).machines["lumen-api"].restart, true);
  assert.equal(said({ restart: "yes" }).machines["lumen-api"].restart, false);
  assert.equal(said({ restart: true }, { key: "machines.why_no_answer", args: ["lumen-api"] })
    .machines["lumen-api"].restart, false);
  const groups = [{ machine: null, rows: [] }, { machine: "lumen-api", rows: [] }, { machine: "harbor-web", rows: [] }];
  const heads = spacesItems(groups, said({ restart: true })).filter((item) => item.kind === "machine" && item.group
    .machine);
  assert.deepEqual(heads.map((item) => [item.group.machine, item.restart]), [["lumen-api", true],
    ["harbor-web", false]]);
});

test("the Spaces list's items: this computer first, a network's head 8 under what is above it, its machines 8 in, "
  + "one behind another 12 further", () => {
  assert.deepEqual([LIST.gap, LIST.grouped, LIST.behind], [8, 8, 12]);
  const group = (machine, rows = [], more = {}) => ({ machine, rows, connected: true, state: "connected",
    rebuilt: false, error: null, busy: false, folded: false, wait: null, since: null, loading: false, ...more });
  const row = { tree: false };
  const groups = [group(null, [row]), ...NAMES.map((name) => group(name, name === "lumen-api" ? [row, row] : [],
    { folded: name !== "lumen-api", wait: name === "build-01" ? "waiting 4m" : null,
      since: name === "build-01" ? 1000 : null }))];
  const seen = networksSeen(answered());
  const items = spacesItems(groups, seen);
  const shown = items.map((item) => [item.kind, item.network ?? item.group?.machine ?? null, item.indent ?? null,
    Boolean(item.gap), item.lead ?? null]);
  assert.deepEqual(shown.slice(0, 7), [["machine", null, 0, false, "monitor"], ["row", null, 0, false, null],
    ["network", "local", null, true, null], ["machine", "lab-pi", 8, false, null],
    ["machine", "studio", 8, false, null], ["network", "tailscale", null, true, null],
    ["machine", "harbor-web", 8, false, null]]);
  assert.deepEqual(shown.slice(7, 12), [["machine", "lumen-api", 8, false, null], ["row", "lumen-api", 8, false, null],
    ["row", "lumen-api", 8, false, null], ["machine", "build-01", 20, false, "corner"],
    ["machine", "db-02", 20, false, "corner"]]);
  assert.equal(items.find((item) => item.group?.machine === "studio").tip,
    "Through the local network (studio.local)\nAlso on Tailscale");
  const tailscale = items.find((item) => item.kind === "network" && item.network === "tailscale");
  assert.deepEqual([tailscale.name, tailscale.count, tailscale.said, tailscale.tip], ["Tailscale", 4, null, null]);
  // the height on the grid: each head 28, a network's 8 under what is above it, a row 32
  assert.equal(listHeight(groups, seen), 32 + 16 + 28 + 32 + 4 * (8 + 28) + 9 * 28 + 2 * 32);
  // a network folded as a machine is: its machines gone, its head saying their longest wait
  const folded = spacesItems(groups, seen, ["tailscale"]);
  assert.equal(folded.some((item) => item.group?.machine === "lumen-api"), false);
  assert.deepEqual(((n) => [n.folded, n.wait])(folded.find((item) => item.network === "tailscale")),
    [true, "waiting 4m"]);
  assert.equal(listHeight(groups, seen, ["tailscale"]), listHeight(groups, seen) - 4 * 28 - 2 * 32);
  // no group heads: each machine's head wears its network's mark, 8 under what is above it, as the short list has it;
  // one none tells, the server icon, as before
  const few = [group(null, [row]), group("lumen-api", [], { folded: true }), group("mini", [], { folded: true })];
  assert.deepEqual(spacesItems(few, seen).map((item) => [item.lead ?? null, item.network ?? null, Boolean(item.gap)]),
    [["monitor", null, false], [null, null, false], ["mark", "tailscale", true], ["server", null, true]]);
  assert.equal(listHeight(few, seen), 32 + 16 + 28 + 32 + 2 * (8 + 28));
  // the empty network's row, 8 in under its head
  const five = ["harbor-web", "lab-pi", "lumen-api", "studio", "vps-edge"];
  const offering = { ...networksSeen(answered({ only: five, netbird: { installed: true, state: "on", why: null,
    offered: ["tidepool"] } })), setup: "/work/herdr-fold" };
  const empty = spacesItems([group(null), ...five.map((name) => group(name))], offering);
  const add = empty.findIndex((item) => item.kind === "add");
  assert.deepEqual([empty[add - 1].network, empty[add].indent, empty[add].offered], ["netbird", 8, ["tidepool"]]);
  // one machine alone, this computer's head none: the list as before
  assert.deepEqual(spacesItems([group(null, [row])], seen).map((item) => item.kind), ["row"]);
});

test("the app's own machines go to networks.py by name and target; one reached by a command, or crafted, does not",
  () => {
    assert.deepEqual(appMachines({ machines: [{ name: "lumen-api", target: "root@lumen-api.tail0000.ts.net" },
      { name: "vps", target: "vps" }, { name: "tmp", target: "root@192.0.2.9", temporary: true },
      { name: "jump", target: "ssh -J lumen-api root@192.0.2.8", via: true },
      { name: "-oProxyCommand=x", target: "x" }, { name: "evil", target: "-oProxyCommand=touch x" },
      { name: "evil-2", target: "root@a\nb" }, { name: "evil-3", target: 7 }] }),
    [["lumen-api", "root@lumen-api.tail0000.ts.net"], ["vps", "vps"]]);
    assert.equal(appMachines({ machines: Array.from({ length: 100 }, (_, n) => ({ name: `m${n}`, target: `m${n}` })) })
      .length, 64);
    assert.deepEqual(appMachines(null), []);
  });

test("what the network's machines to add ask through: the package's machines.sh, in a terminal tab on this Mac", () => {
  assert.equal(setupFolder("/work/herdr-fold\n"), "/work/herdr-fold");
  for (const text of [null, "", "work/herdr-fold", "/work/a\nb", "/work/\u001b[2J", `/${"a".repeat(1100)}`]) {
    assert.equal(setupFolder(text), null, String(text));
  }
  const tab = { name: "NetBird", folder: "/work/herdr-fold", argv: ["/bin/bash", "/work/herdr-fold/machines.sh",
    "new", "netbird"] };                         // its questions, then the machines taken set up (new's)
  const list = [{ id: "s1", machine: "lumen-api", active: true }, { id: "s2", machine: null, active: false },
    { id: "s3", machine: null, active: false }];
  assert.deepEqual(importCommand("netbird", "/work/herdr-fold", list), ["tab.new", { ...tab, space: "s2" }]);
  assert.deepEqual(importCommand("netbird", "/work/herdr-fold", [{ ...list[1] }, { ...list[2], active: true }]),
    ["tab.new", { ...tab, space: "s3" }]);
  assert.deepEqual(importCommand("netbird", "/work/herdr-fold", [list[0]]), ["space.new", { ...tab, machine: "" }]);
});

test("the status bar's machine wears its network's mark; this computer and one behind another none", () => {
  const seen = networksSeen(answered());
  assert.deepEqual(["lumen-api", "studio", "build-01", "mini", "constructor"].map((name) => networkOf(seen, name)),
    ["tailscale", "local", null, null, null]);
  assert.equal(networkOf(null, "lumen-api"), null);
});

test("a Spaces head's and the status bar's marks centre to the pixel in their 28", () => {
  for (const name of ["headMark", "headChevron", "headCorner", "headDot", "headAdd", "barMark"]) {
    assert.equal(CENTRED[name][0], name === "barMark" ? 28 : LIST.machine, name);
  }
  assert.deepEqual(CENTRED.headAddIcon, [18, 12]);
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  const status = (function find(node) {
    return node?.id === "status" ? node : (node?.children ?? []).map(find).find(Boolean);
  })(root);
  assert.equal(status.size.px, CENTRED.barMark[0]);
  const spaces = readFileSync(new URL("../mods/herdr-fold/spaces.js", import.meta.url), "utf8");
  for (const part of ["headMark[1]", "headChevron[1]", "headCorner[1]", "headDot[1]", "headAdd[1]", "headAddIcon[1]"]) {
    assert.ok(spaces.includes(`CENTRED.${part}`), part);
  }
  assert.ok(readFileSync(new URL("../mods/herdr-fold/status.js", import.meta.url), "utf8")
    .includes("CENTRED.barMark[1]"));
});

// --- the Machines tab (remote-machines-mockups/graph.html): what runs on each machine, the machines herdr keeps, the
// look piped into core's graph, a machine's actions in a terminal tab on this Mac
import { graphPipe, lookFlags, machineCommand, machineRuns, machinesKept } from "../mods/herdr-fold/logic.js";

test("what runs on each machine, as Spaces knows it: its spaces, each agent there working or waiting on you", () => {
  // since when Codex waits, in seconds, as Spaces keeps it; none kept for Claude: null
  const list = [{ id: "s1", machine: null }, { id: "s2", machine: "lumen-api" }, { id: "s3", machine: "lumen-api" },
    { id: "s4", machine: "build-01" }, { id: "s5", machine: "-oProxyCommand=x" }, { id: "s6", machine: "studio" }];
  const running = [{ space: "s2", status: "working", program: { key: "claude" } },
    { address: "t4", space: "s4", status: "blocked", program: { key: "codex" } },
    { space: "s1", status: "blocked", program: { key: "claude" } },
    { space: "s3", status: "idle", program: { key: "opencode" } },
    { space: "s3", status: "working", program: { key: "Evil\u001b[2J" } }, { space: "s6", status: "done" }];
  const waits = { t4: { seq: 3, since: 1_794_999_750_400 } };
  assert.deepEqual(machineRuns(list, running, waits), { "lumen-api": { spaces: 2, agents: [["claude", "working",
    null]] }, "build-01": { spaces: 1, agents: [["codex", "blocked", 1_794_999_750]] }, studio: { spaces: 1,
    agents: [] } });
  assert.deepEqual(machineRuns([], null, {}), {});
});

test("the machines herdr keeps, connected or not; a temporary one, or one of no shape, none", () => {
  assert.deepEqual(machinesKept({ machines: [{ name: "lumen-api", state: "connected" },
    { name: "db-02", state: "unreachable" }, { name: "tmp", state: "connected", temporary: true },
    { name: "-oProxyCommand=x", state: "connected" }, { name: "constructor", state: "asleep" }] }),
  { "lumen-api": true, "db-02": false, constructor: false });
  assert.equal(machinesKept(null), null);                                 // herdr told nothing
  assert.equal(Object.keys(machinesKept({ machines: Array.from({ length: 300 }, (_, n) => ({ name: `m${n}`,
    state: "connected" })) }) ?? {}).length, 256);
});

test("the look goes to core's graph through a pipe, never one argument: argv alone, a failed look ends it", () => {
  const dir = mkdtempSync(join(tmpdir(), "herdr-fold-pipe-"));
  try {
    const python = join(dir, "python3");
    writeFileSync(python, "#!/bin/sh\n[ \"$1 $2 $3 $4\" = \"-X utf8 -I -c\" ] || exit 9\nshift 4\nsource=$1\nshift\n"
      + "if [ \"$source\" = NETS ]; then\n  [ \"$3\" = fail ] && { echo 'networks.py: no list' >&2; exit 3; }\n"
      + "  for a in \"$@\"; do printf '[%s]' \"$a\"; done\nelse\n  printf 'look=%s;' \"$(cat)\"\n"
      + "  for a in \"$@\"; do printf '[%s]' \"$a\"; done\nfi\n", { mode: 0o755 });
    const graph = ["W", "--runs={}", "--kept={\"a\": true}"];
    const [command, args] = graphPipe(python, "GRAPH", graph, "NETS", ["/x/machines.txt", "--login", "a b",
      "-oProxyCommand=x;touch y", "$(touch z)"]);
    assert.equal(command, "/bin/sh");
    const done = spawnSync(command, args, { encoding: "utf8" });
    assert.equal(done.status, 0, done.stderr);
    assert.equal(done.stdout, "look=[here][/x/machines.txt][--login][a b][-oProxyCommand=x;touch y][$(touch z)];"
      + "[-][W][--runs={}][--kept={\"a\": true}]");
    assert.equal(existsSync("y") || existsSync("z"), false);                       // nothing it ran
    const failed = spawnSync(...graphPipe(python, "GRAPH", graph, "NETS", ["/x/machines.txt", "fail"]),
      { encoding: "utf8" });
    assert.deepEqual([failed.status, failed.stdout, failed.stderr.trim()], [3, "", "networks.py: no list"]);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("a machine's action asks through the package's machines.sh in a terminal tab on this Mac, by its name alone",
  () => {
    const list = [{ id: "s1", machine: "lumen-api", active: true }, { id: "s2", machine: null, active: false }];
    const tab = (/** @type {string} */ name, /** @type {string} */ word) => ({ name, folder: "/work/herdr-fold",
      argv: ["/bin/bash", "/work/herdr-fold/machines.sh", word, "lumen-api"], space: "s2" });
    assert.deepEqual(machineCommand("status", "lumen-api", "/work/herdr-fold", list),
      ["tab.new", tab("Status lumen-api", "status")]);
    assert.deepEqual(machineCommand("again", "lumen-api", "/work/herdr-fold", list),
      ["tab.new", tab("Set up again lumen-api", "add")]);
    assert.deepEqual(machineCommand("remove", "lumen-api", "/work/herdr-fold", list),
      ["tab.new", tab("Remove lumen-api", "remove")]);
    assert.deepEqual(machineCommand("login", "lumen-api", "/work/herdr-fold", list)?.[1].argv,
      ["/bin/bash", "/work/herdr-fold/machines.sh", "login", "lumen-api"]);       // a new Mac's key, put on it again
    assert.deepEqual(machineCommand("through", "lumen-api", "/work/herdr-fold", list),
      ["tab.new", tab("Look around from lumen-api", "through")]);
    assert.deepEqual(machineCommand("update", "lumen-api", "/work/herdr-fold", list),       // sudo asks in its tab
      ["tab.new", tab("Update lumen-api", "update")]);
    assert.equal(machineCommand("status", "-oProxyCommand=x", "/work/herdr-fold", list), null);
    assert.equal(machineCommand("format", "lumen-api", "/work/herdr-fold", list), null);
    assert.equal(machineCommand("constructor", "lumen-api", "/work/herdr-fold", list), null);
    assert.deepEqual(machineCommand("status", "lumen-api", "/work/herdr-fold", [list[0]])?.[0], "space.new");
  });

test("networks.py here's flags: the status check's login, Check now's machine, the machines herdr is connected to",
  () => {
    const kept = { "lumen-api": true, "harbor-web": false, "build-01": true, "-oProxyCommand=x": true };
    assert.deepEqual(lookFlags(kept), ["--connected=lumen-api,build-01"]);
    assert.deepEqual(lookFlags(kept, true, "lumen-api"), ["--login", "--now=lumen-api",
      "--connected=lumen-api,build-01"]);
    assert.deepEqual(lookFlags(null, false, "-oX"), []);                   // herdr told nothing; a name of no shape
  });

// --- Waiting for you (navigation.html's #waiting): every agent waiting on you, here and on the machines, one list
import { agentTitle, STATUS, waitingList, waitingPlace, waitWords, whyWaits } from "../mods/herdr-fold/logic.js";

test("one rule for waiting on you, core's: blocked, done and not seen yet, or a wait kept for it (marked unread)",
  () => {
    assert.deepEqual([["blocked", null], ["done", null], ["idle", 500], ["working", 500], ["idle", null],
      ["working", undefined], [null, null]].map(([status, since]) => whyWaits(status, since)),
    ["blocked", "done", "unread", "unread", null, null, null]);
  });

test("what runs on a machine counts a done agent and one marked unread as waiting, as core's graph says them", () => {
  const list = [{ id: "s2", machine: "build-01" }];
  const running = [{ address: "t1", space: "s2", status: "done", program: { key: "claude" } },
    { address: "t2", space: "s2", status: "idle", program: { key: "opencode" } },
    { address: "t3", space: "s2", status: "idle", program: { key: "codex" } },
    { address: "t4", space: "s2", status: "Evil\u001b[2J", program: { key: "codex" } }];
  const waits = { t1: { seq: 4, since: 1_794_999_000_000 }, t2: { seq: 1, since: 1_794_999_900_000, unread: true },
    t4: { seq: 2, since: 1_794_999_000_000, unread: true } };
  assert.deepEqual(machineRuns(list, running, waits), { "build-01": { spaces: 1, agents: [["claude", "done",
    1_794_999_000], ["opencode", "idle", 1_794_999_900]] } });                   // the idle one no one waits on: out
});

test("a row's title is its chat's name: its pane's, else its terminal's title past its mark; a fresh one's none",
  () => {
  const claude = { key: "claude", name: "Claude Code" };
  assert.equal(agentTitle({ pane_name: "Login fix", title: "✳ Other", program: claude }), "Login fix");
  assert.equal(agentTitle({ pane_name: "claude", title: "✳ Empty page past the last one", program: claude }),
    "Empty page past the last one");
  assert.equal(agentTitle({ pane_name: null, title: "⠂ Claude Code", program: claude }), null);
  assert.equal(agentTitle({ pane_name: null, title: "codex", program: { key: "codex", name: "Codex" } }), null);
  assert.equal(agentTitle({ title: "", program: claude }), null);
});

test("Waiting for you lists the chat tabs waiting and the agents in panes, each once, the blocked first, oldest first",
  () => {
    // navigation.html's story: tidepool's Claude blocked 1h, build-01's Codex blocked 4m, lumen-api's chat tab done
    // 4m (a minute later); an idle agent on harbor-web waits on no one, a working one marked unread does
    const now = 1_795_000_000_000, min = 60000;
    const spaces = [{ id: "s1", name: "lumen-api", machine: null,
      tabs: [{ id: "tb1", name: "Empty page past the last one" }] }, { id: "s2", name: "tidepool", machine: null,
      tabs: [] }, { id: "b1", name: "home", machine: "build-01", tabs: [] },
    { id: "s3", name: "harbor-web", machine: null, tabs: [] }];
    const claude = { key: "claude", name: "Claude Code" }, codex = { key: "codex", name: "Codex" };
    const agents = [{ address: "t2", space: "s2", status: "blocked", title: "Claude Code", program: claude },
      { address: "b1/t1", space: "b1", status: "blocked", title: "", program: codex },
      { address: "t3", space: "s3", status: "idle", title: "Notes", program: claude },
      { address: "t4", space: "s3", status: "working", title: "✳ Book tests", program: claude },
      { address: "t1", space: "s1", status: "done", title: "", program: claude }];       // the chat's, in a pane too
    const waits = { t2: { since: now - 60 * min }, "b1/t1": { since: now - 4 * min - 10000 },
      t4: { since: now - 2 * min, unread: true }, t1: { since: now - 3 * min } };
    const chats = [{ space: "s1", address: "t1", since: now - 3 * min - 30000, done: true, tab: "tb1" }];
    const rows = waitingList(agents, waits, chats, [{ address: "t1", program: claude }], spaces);
    assert.deepEqual(rows.map((row) => [row.key, row.why, row.state, row.title, row.tab]), [
      ["t2", "blocked", "blocked", null, null], ["b1/t1", "blocked", "blocked", null, null],
      ["t1", "done", "done", "Empty page past the last one", "tb1"], ["t4", "unread", "working", "Book tests", null]]);
    assert.deepEqual(rows.map(waitWords), ["Blocked · tidepool · This computer", "Blocked · home · build-01",
      "Done · lumen-api · This computer", "Unread · harbor-web · This computer"]);
    assert.deepEqual(waitingList([], {}, [], [], []), []);
  });

test("Waiting for you opens upward from the status bar's agents item, 8 over it, its left on the item's fill", () => {
  const root = JSON.parse(readFileSync(new URL("../layouts/herdr-fold.json", import.meta.url), "utf8"));
  const room = { width: 1280, height: 820 };
  // the sidebar 268 and its divider, the bar's 16, the machine and the branch 150, 16 between, the fill's 6
  assert.deepEqual(waitingPlace(root, room, 150, 440, 560), { x: 445, y: 348, width: 560, height: 440, gap: 8 });
  assert.equal(348 + 440 + 8, room.height - STATUS.high + (STATUS.high - STATUS.item) / 2);    // the item's top
  assert.deepEqual(waitingPlace(root, { width: 600, height: 200 }, 150, 440, 560),           // a small window
    { x: 445, y: 8, width: 147, height: 160, gap: 8 });
});

test("the status bar's agents item opens Waiting for you, as Cmd+Shift+A and the palette do; the bar counts its rows",
  () => {
    const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`,
      import.meta.url), "utf8");
    const status = source("status.js"), main = source("main.js");
    assert.match(status, /press\("status-agents"\)\.tooltip\(WAITING\.title\)\.on_click\(toggleWaiting\)/);
    assert.match(status, /agentsSaid\(barStatuses\(agents\(\), terminals\(\), chatWaits\(\)\.agents\),\s*/.source
      ? /chatWaits\(\)\.agents\), waitingNow\(\)\.length\)/ : /never/);
    assert.match(main, /else if \(asked === "waiting"\) toggleWaiting\(\);/);
    assert.match(main, /part === "waiting"/);
    const keys = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"))["layout:herdr-fold"];
    assert.equal(keys["cmd-shift-a"], "herdr-fold.waiting");
  });

test("a mod file reading the window's viewport_size() never takes herdr's window by that name: it hides it", () => {
  // waiting.js did: its list never opened ("not a function"); title.js and sidebar.js name herdr's appWindow
  const folder = new URL("../mods/herdr-fold/", import.meta.url);
  for (const name of readdirSync(folder).filter((file) => file.endsWith(".js"))) {
    const text = readFileSync(new URL(name, folder), "utf8");
    if (!text.includes("window.viewport_size(")) continue;
    for (const found of text.matchAll(/import\s*\{([^}]*)\}\s*from\s*"herdr"/g)) {
      assert.ok(!/(^|[\s,])window(\s*,|\s*$)/.test(found[1]), `${name} imports window from herdr`);
    }
  }
});

// --- Cmd+V: the question before a paste into another space, and the locks (paste.js; the TUI's rule, one table)
import { pasteVerdict, isLocked, pastedPart, pastePlace, pasteStart, spaceMenu, lockItem } from
  "../mods/herdr-fold/logic.js";

test("a paste's rule is the TUI's: both clients hold to tests/paste_cases.json", () => {
  const cases = JSON.parse(readFileSync(new URL("../../tests/paste_cases.json", import.meta.url), "utf8"));
  assert.ok(cases.length >= 8);
  for (const one of cases) assert.equal(pasteVerdict(one.here, one.last, one.locked, one.ask), one.is, one.case);
});

test("a lock holds its folder on its machine alone, a machine's holds every space on it", () => {
  const held = [{ machine: null, folder: "/work/harbor-web" }, { machine: "vps-edge", folder: null }];
  assert.ok(isLocked(held, null, "/work/harbor-web"));
  assert.ok(!isLocked(held, null, "/work/harbor-web/docs"));
  assert.ok(!isLocked(held, "build-box", "/work/harbor-web"));
  assert.ok(isLocked(held, "vps-edge", "/srv/any") && isLocked(held, "vps-edge", null));
  assert.ok(!isLocked([{ machine: null, folder: null }], null, "/work/lumen-api"));     // this computer never as one
});

test("a paste is told from typing by the clipboard, which one key's change never reads", () => {
  let read = 0;
  const clip = (/** @type {string | undefined} */ text) => () => { read += 1; return text; };
  for (const [before, after, end] of /** @type {[string, string, number][]} */ ([["", "a", 1], ["ab", "abc", 3],
    ["ab", "axb", 2], ["abc", "ab", 2], ["abc", "ac", 1], ["same", "same", 4]])) {
    assert.equal(pastedPart(before, after, end, clip(after)), null, `${before} > ${after}`);
  }
  assert.equal(read, 0);
  assert.deepEqual(pastedPart("", "fix the page", 12, clip("fix the page")), { at: 0, was: "" });
  assert.deepEqual(pastedPart("see: .", "see: #42.", 8, clip("#42")), { at: 5, was: "" });
  assert.deepEqual(pastedPart("say old now", "say brand new now", 13, clip("brand new")), { at: 4, was: "old" });
  assert.equal(pastedPart("", "a dictated line", 15, clip("something else")), null);
  assert.equal(pastedPart("", "a dictated line", 15, clip(undefined)), null);
});

test("Tab's paste goes where the space was last written in, else to an agent, else to what takes text there", () => {
  const space = { id: "s1", tabs: [{ id: "t1" }, { id: "t2" }, { id: "t3" }] };
  const ps = [{ tab: "t1", pane: "p1", terminal: "a", status: null }, { tab: "t2", pane: "p2", terminal: "b",
    status: "idle" }, { tab: "t2", pane: "p3", terminal: "c", status: null }, { tab: "t9", pane: "p9", terminal: "d",
    status: "idle" }];
  const at = (/** @type {string} */ tab, /** @type {string | null} */ pane, /** @type {string[]} */ ...fields) =>
    pastePlace(space, { space: "s1", tab, pane }, ps, fields);
  assert.deepEqual(at("t2", "p3"), { space: "s1", tab: "t2", pane: "p3" });
  assert.deepEqual(at("t1", "gone"), { space: "s1", tab: "t1", pane: "p1" });
  assert.deepEqual(at("gone", "gone"), { space: "s1", tab: "t2", pane: "p2" });
  assert.deepEqual(at("t3", null, "t3"), { space: "s1", tab: "t3", pane: null });
  assert.equal(pastePlace({ id: "s2", tabs: [{ id: "t5" }] }, { space: "s2", tab: "t5", pane: null }, ps, []), null);
  assert.equal(pasteStart("\n  \n  first\nsecond"), "  first\nsecond");
  assert.equal(pasteStart("x".repeat(9000)).length, 400);
});

test("a space's menu has the app's items and Lock over Close; none while the question is off", () => {
  const names = (/** @type {string | null} */ git, /** @type {boolean | null} */ locked) =>
    spaceMenu("s1", git, locked).map((item) => item && item[0]);
  assert.deepEqual(names(null, false), ["Rename…", "Lock", null, "Close space…"]);
  assert.deepEqual(names("main", true), ["Rename…", "New worktree…", "Open worktree…", "Unlock", null, "Close space…"]);
  assert.deepEqual(names("linked", null), ["Rename…", "New worktree…", "Open worktree…", "Remove worktree…", null,
    "Close space…"]);
  assert.deepEqual([lockItem(false)[0], lockItem(true)[0]], ["Lock", "Unlock"]);
});

test("Cmd+V is herdr-fold's in its own layout alone; Cmd+Shift+V is the terminal's own paste in every one", () => {
  const keys = JSON.parse(readFileSync(new URL("../keys.json", import.meta.url), "utf8"));
  assert.deepEqual([keys.global["cmd-v"], keys["layout:herdr-fold"]["cmd-v"], keys.terminal["cmd-shift-v"]],
    ["terminal.paste", "herdr-fold.paste", "terminal.paste"]);
  assert.ok(!("cmd-v" in keys.terminal));                  // it would win over the layout's, in every layout
});

test("a paste's text stays in memory: never in a shared value, a popup's props or the log", () => {
  const source = readFileSync(new URL("../mods/herdr-fold/paste.js", import.meta.url), "utf8");
  for (const [, value] of source.matchAll(/setShared\(([^;]*)\);/g)) assert.doesNotMatch(value, /text|clip/i);
  for (const [, value] of source.matchAll(/openOverlay\(([^;]*)\);/g)) assert.doesNotMatch(value, /text|clip/i);
  assert.doesNotMatch(source, /console\./);
});

test("the question's answers are the tab bar's to do: a paste its own dialog timed would end with it", () => {
  const source = (/** @type {string} */ name) => readFileSync(new URL(`../mods/herdr-fold/${name}`, import.meta.url),
    "utf8");
  const dialog = source("paste.js").split("export class PasteQuestion")[1];
  assert.match(dialog, /say\(how\)/);
  assert.doesNotMatch(dialog, /pasteAnswer\(|cx\.spawn\(|terminal\.paste/);
  assert.match(source("main.js"), /asked\.startsWith\("paste-"\)\) pasteAnswer\(asked\.slice\(6\), cx\)/);
});

test("every page opens the one way (links.js): Chrome, else the default browser, never the app's own", () => {
  const folder = new URL("../mods/herdr-fold/", import.meta.url);
  const sources = readdirSync(folder).filter((name) => name.endsWith(".js") && name !== "helper.js")
    .map((name) => [name, readFileSync(new URL(name, folder), "utf8")]);
  const having = (/** @type {string} */ words) => sources.filter(([, text]) => text.includes(words))
    .map(([name]) => name);
  assert.deepEqual(having("open_url("), []);
  assert.deepEqual(having("TextView.markdown("), ["links.js"]);               // the one place its links are given
});

test("a link in a terminal is herdr-fold's to open: its rules in mod.json, its place in the layout", () => {
  const read = (/** @type {string} */ name) => JSON.parse(readFileSync(new URL(name, import.meta.url), "utf8"));
  assert.deepEqual(read("../mods/herdr-fold/mod.json").link_handlers.map((/** @type {any} */ rule) => rule.kind),
    ["url", "file"]);
  assert.deepEqual(read("../layouts/herdr-fold.json").link_handlers, ["herdr-fold"]);
  assert.match(readFileSync(new URL("../mods/herdr-fold/link.js", import.meta.url), "utf8"),
    /export async function handleLink\(/);
});
