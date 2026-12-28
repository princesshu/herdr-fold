"""The plugin's panes in a tab: the right column (the sidebar above a terminal; on the dock's rail that is under the
agent), the left bar. Usage: panes.py --restore (closed by hand) | --closed (the agent's place filled) | --new-tab (laid
out) | --shown (gets the left bar) | --moved (its column follows) | --startup (herdr's) | --leave (closes the tab)"""
import contextlib
import glob
import json
import os
import re
import shlex
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import column  # noqa: E402
import leftbar  # noqa: E402
import panels  # noqa: E402
import statefile  # noqa: E402
from chat_index import state_folder          # noqa: E402
from chats import archive, archived_in, change, keep, setting          # noqa: E402
from leftbar import PLACEHOLDER  # noqa: E402
from herdr_cli import Herdr, typed  # noqa: E402

SETTLE = 2.0                  # seconds a pane the plugin closes itself on the way takes to be back
SIDEBAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sidebar.py")
NEW_TAB = 1.5                 # seconds a new tab is left to whatever made it: a builder names its pane or runs in it
NEW_SHELL = (0.5, 16)         # a new tab's shell not started yet (a busy machine): looked at again so often, so many
# the agents herdr-fold starts (`herdr agent start`), beside a right column
AGENTS = ("claude", "codex", "opencode", "copilot")
# The shells a pane can run with nothing else in its foreground (Unix and Windows)
COLLAPSED = column.SPLIT[0]   # the terminal's share of the rows under the agent on the rail: herdr's least, a tenth
RAISED = 0.3                  # its share raised there, where its height in the right column is not known
REDRAW = 0.3                  # seconds a pane takes to have its new size: a shell's Ctrl+L after that
SHELLS = {"zsh", "bash", "sh", "dash", "fish", "ksh", "nu", "pwsh", "powershell", "cmd"}
# At startup herdr is still running its own `claude --resume` commands (those without a chat exit after a few
# seconds): a pane is decided about only once its state is the same over this many consecutive checks (every POLL s).
STEADY, POLL, STARTUP_LIMIT = 3, 2, 120
# What 0.3.0 and before left: each tab's chat column, a pane of this name before the right column (sidebar.py
# --conversations), and its files in the state folder, the settings with the archived chats first
OLD_COLUMN, OLD_FILES = "conversations", ("conversations.json", "conversation-index.json")


def sidebar_command(windows=os.name == "nt"):
    """This plugin's sidebar, with this Python, on its pane's own folder: herdr types a pane's command into its shell,
    so a folder's name (a downloaded repository's, control characters and all) never goes there, only --cwd."""
    if windows:
        return f"& {typed(sys.executable, True)} -B {typed(SIDEBAR, True)}"
    return f"{typed(sys.executable, False)} -B {typed(SIDEBAR, False)}"


def own_shell(scope=""):
    """The user's shell, where herdr can start the sidebar through it (panels.open_sidebar()): zsh or bash; None for
    another, on Windows and on a machine (SCOPE), whose shell this computer does not know."""
    shell = os.environ.get("SHELL") or ""
    return shell if not scope and os.name != "nt" and os.path.basename(shell) in ("zsh", "bash") else None


def project_folders(found):
    """Each workspace's own folder in herdr's panes FOUND: its first sidebar's, as the right column starts in it and
    stays there whatever pane moves in (an agent's moved from home keeps home), else its first pane's (herdr's)."""
    folders = {}
    for pane in found:
        if pane.get("label") == panels.KINDS[0] and pane.get("cwd"):
            folders.setdefault(pane.get("workspace_id"), pane["cwd"])
    for pane in found:
        folders.setdefault(pane.get("workspace_id"), pane.get("cwd"))
    return folders


def program_names(processes):
    """The plain names of a pane's foreground programs: no folder, no .exe, no login dash, lowercase."""
    return [re.sub(r"(?i)\.exe$", "", p["name"].replace("\\", "/").split("/")[-1]).lstrip("-").lower()
            for p in processes]


def only_shells(processes):
    """True if nothing but a shell runs in the pane's foreground (Unix: -zsh; Windows: pwsh.exe / cmd.exe)."""
    names = program_names(processes)
    return bool(names) and all(n in SHELLS for n in names)


def on_windows(cwd=None):
    """Whether a pane in folder CWD is on a Windows machine: this machine itself, or a connected machine's C:\\… style
    folder."""
    return os.name == "nt" or bool(re.match(r"^[A-Za-z]:[\\/]", cwd or ""))


def asked(call, *args):
    """herdr's answer to ARGS, {} if it gives none (an error)."""
    try:
        return call(*args)
    except RuntimeError:
        return {}


def state_of(call, pane):
    """"shell", the names of the foreground programs, or None if the pane has not started yet."""
    info = asked(call, "pane", "process-info", "--pane", pane["pane_id"])
    processes = (info.get("process_info") or {}).get("foreground_processes") or []
    names = program_names(processes)
    return ("shell" if only_shells(processes) else ",".join(names)) if names else None


def last_agent(state_dir):
    """The agent herdr-fold started last (the sidebar's settings.json in STATE_DIR), else the first of AGENTS: a new one
    starts as it, the folder picker's toggle on it."""
    agent = statefile.read(os.path.join(state_dir, "settings.json")).get("agent")
    return agent if agent in AGENTS else AGENTS[0]


def remember_agent(state_dir, agent):
    """AGENT the one started last, kept with the sidebar's settings (every tab's sidebar and the picker read it)."""
    statefile.update(os.path.join(state_dir, "settings.json"), lambda kept: {**kept, "agent": agent}, indent=2)


def resumed(state_dir):
    """{pane: the chat id reopened in it}, kept until herdr knows the pane's session."""
    return reopened(setting(state_dir))


def reopened(kept):
    """resumed() in what chats.json KEPT."""
    found = kept.get("resumed")
    return {pane: id for pane, id in found.items() if isinstance(id, str)} if isinstance(found, dict) else {}


def resume(state_dir, pane, id):
    """PANE noted as reopening the chat ID."""
    change(state_dir, lambda kept: {**kept, "resumed": {**reopened(kept), pane: id}})


def build(call, pane, cwd, state_dir, sidebar_run=None, scope="", left=True):
    """The right column right of PANE, as wide as in the other tabs: the sidebar (SIDEBAR_RUN: its command) above a
    terminal (on the dock's rail that is under PANE), and with LEFT the left bar where this computer has it, noted as
    the tab's (panels.py: SCOPE, a machine's name, or this one); the sidebar's pane id."""
    run = sidebar_run or sidebar_command()

    def beside():
        if left and not scope:
            panels.show_left(call, pane, cwd, state_dir)

    if column.railed(state_dir) and not scope:                  # the sidebar then sets the rail's width to the cell
        side = panels.show_rail(call, pane, cwd, run, column.SPLIT[1], low(state_dir), beside, own_shell())
    else:
        side = panels.show_column(call, pane, cwd, run, column.split_share(state_dir, pane), own_shell(scope))
        beside()
    tab = (call("pane", "get", side).get("pane") or {}).get("tab_id")
    if tab:
        panels.note(state_dir, {tab: panels.KINDS}, scope)
    return side


def bring(call, tab, kinds, state_dir, sidebar_run=None, scope=""):
    """The KINDS (panels.ALL) TAB lacks, back in it and noted as the tab's: the whole column where neither is left,
    else each in its place. SIDEBAR_RUN: the sidebar's command for a folder (else this plugin's). Which came back."""
    found = [p for p in call("pane", "list").get("panes") or [] if p.get("tab_id") == tab]
    mine = {p["label"]: p["pane_id"] for p in found if p.get("label") in panels.ALL}
    others = [p["pane_id"] for p in found if p.get("label") not in panels.ALL]
    cwd = next((p.get("cwd") for p in found if p.get("cwd")), None)
    run = sidebar_run(cwd) if sidebar_run else sidebar_command()
    wanted, side, term = set(kinds) - set(mine), mine.get("sidebar"), mine.get("terminal")
    rail = bool(others) and not scope and column.railed(state_dir)        # the terminal under the agent, then
    brought = set()
    if not side and not term and wanted & set(panels.KINDS) and others:
        side = build(call, others[0], cwd, state_dir, run, scope, left=column.LEFT in wanted)
        wanted, brought = wanted - {column.LEFT}, brought | set(panels.KINDS)
    if "sidebar" in wanted and not side and term:
        side = rail_beside(call, others[0], cwd, run) if rail and not held(term) else panels.show_sidebar(
            call, term, cwd, run, shell=own_shell(scope))
        brought.add("sidebar")
    if "terminal" in wanted and side and "terminal" not in brought and not term:
        panels.show_terminal(call, others[0] if rail else side, cwd, low(state_dir) if rail else 0.5)
        brought.add("terminal")
    if column.LEFT in wanted and others and panels.show_left(call, others[0], cwd, state_dir):
        brought.add(column.LEFT)
    panels.note(state_dir, {tab: brought}, scope)
    return brought


def held(pane):
    """Whether PANE, the terminal, stands in a right column, as the open dock has it, not under the agent right of the
    left bar; not when herdr cannot say."""
    found = column.layout(pane)
    tab = column.columns(found, "terminal") if found else None
    return tab is not None and column.agent(column.at(found["root"], tab.outer + [True])) == pane


def rail_beside(call, agent, cwd, run):
    """The sidebar back as the dock's rail right of AGENT, the terminal set under the agent; its pane id."""
    return panels.put_sidebar(call, agent, "right", column.SPLIT[1], cwd, run, own_shell(),
                              lambda side: place_terminal(call, side, True))


def place_terminal(call, pane, rail, share=None):
    """The terminal of PANE's tab (PANE: its sidebar) under the agent while the dock is a RAIL, else back under the
    sidebar, SHARE of the rows there (None: as many as now), carried there (carry()), its pane id kept. Whether it
    moved; RuntimeError when herdr refused."""
    found = column.layout(pane)
    tab = column.columns(found) if found else None
    root = (found or {}).get("root") or {}
    path = column.find(root, "terminal")
    if tab is None or not path or path[:len(tab.outer) + 1] == tab.outer + [not rail]:
        return False                                # none, or where it goes already: the agent's side, or the column
    tall = share if share is not None else panels.rows(root, path)
    beside = column.agent(column.at(root, tab.outer + [False])) if rail else column.at(
        root, column.find(root, column.SIDEBAR)).get("pane_id")
    if not beside:                                  # the agent closed, the left bar alone beside the column
        return False
    panels.carry(call, column.at(root, path).get("pane_id"), tab.tab, beside, tall)
    return True


def same_folder(one, other):
    return bool(one and other) and os.path.realpath(one) == os.path.realpath(other)


def moved(call, event, state_dir):
    """herdr's pane.moved (EVENT): an agent's pane gone into a new tab takes along the column of the tab it left with
    nothing else there, into a new workspace or one of the same folder (project_folders); else a column of its own in
    its workspace's folder. Not the plugin's own moves, nor into a tab already there. "followed", "built" or None."""
    data = event.get("data") or {}
    pane, source = data.get("pane") or {}, data.get("previous_tab_id")
    agent, tab = pane.get("pane_id"), pane.get("tab_id")
    if not (agent and tab and source) or tab == source or pane.get("label") in panels.ALL \
            or not (data.get("created_tab") or data.get("created_workspace")) or data.get("closed_tab_id") == source:
        return None
    found = call("pane", "list").get("panes") or []
    if any(p.get("tab_id") == tab and p.get("label") in panels.ALL for p in found):
        return None                                     # it has its own already
    left = [p for p in found if p.get("tab_id") == source]
    bar, side, term = ({p.get("label"): p for p in left}.get(kind) for kind in panels.ALL)
    # the workspace it went to: its own folder (None for a new one), its tabs but the new one and the one left
    there = project_folders([p for p in found if p.get("tab_id") not in (tab, source)]).get(tab.split(":")[0])
    came = (side or {}).get("cwd") or project_folders(found).get(source.split(":")[0])
    if (side or term) and all(p.get("label") in panels.ALL for p in left) \
            and (there is None or same_folder(there, came)):
        panels.note(state_dir, {}, tabs={p["tab_id"] for p in found} - {source})        # it goes: never refill()ed
        if bar:                             # first, never the tab's last pane: herdr would end the workspace with it
            call("pane", "close", bar["pane_id"])
        panels.note(state_dir, {tab: follow(call, agent, tab, side, term, state_dir, bool(bar))})
        return "followed"
    build(call, agent, there or came or pane.get("cwd") or os.path.expanduser("~"), state_dir)
    return "built"


def follow(call, agent, tab, side, term, state_dir, bar=False):
    """SIDE and TERM (herdr's panes left in the tab AGENT came from, either None) beside AGENT in TAB, as build() lays
    a column out: the terminal at its rows there (on the dock's rail under AGENT; alone, in the column itself), and a
    left bar of its own where the tab it left had one (BAR). The kinds there now."""
    rail = column.railed(state_dir)
    left = ((column.layout(side["pane_id"]) or {}).get("root") or {}) if side and term and not rail else {}
    path = column.find(left, "terminal") if left else None          # its rows there, read before anything moves
    tall = panels.rows(left, path) if path else 0.5
    share = column.SPLIT[1] if rail else column.split_share(state_dir, agent)
    beside = agent
    if side:
        beside = panels.moved_id(call("pane", "move", side["pane_id"], "--tab", tab, "--target-pane", agent, "--split",
                               "right", "--ratio", f"{share:.4g}", "--no-focus"), side["pane_id"])
    # inside the agent's side of the tab: after the column right of it, before a terminal goes under it
    early, place = side or rail, lambda: bar and panels.show_left(call, agent, (side or term).get("cwd"), state_dir)
    bar = place() if early else bar
    if term:
        target, split, ratio = ((agent, "down", 1 - low(state_dir)) if rail else (beside, "down", 1 - tall) if side
                                else (agent, "right", share))
        call("pane", "move", term["pane_id"], "--tab", tab, "--target-pane", target, "--split", split,
             "--ratio", f"{ratio:.4g}", "--no-focus")
    bar = bar if early else place()
    return {kind for kind, pane in zip(panels.ALL, (bar, side, term)) if pane}


def terminal(pane):
    """PANE's tab's terminal (PANE: its sidebar): (its share of its split's rows, whether it is under the agent), or
    None: no terminal, or no herdr."""
    found = column.layout(pane)
    root, tab = (found or {}).get("root") or {}, column.columns(found) if found else None
    path = column.find(root, "terminal")
    if tab is None or not path:
        return None
    return round(panels.rows(root, path), 4), path[:len(tab.outer) + 1] == tab.outer + [False]


def size_terminal(pane, share):
    """PANE's tab's terminal SHARE of its split's rows, within herdr's shares; whether it was set."""
    found = column.layout(pane) or {}
    path = column.find(found.get("root") or {}, "terminal")
    if not path or column.at(found["root"], path[:-1]).get("direction") != "down":
        return False
    ratio = column.share(1 - share if path[-1] else share)
    try:
        column.call("layout.set_split_ratio", {"tab_id": found.get("tab_id"), "path": path[:-1],
                                                "ratio": round(ratio, 4)})
    except OSError:
        return False
    return True


def clear_shell(call, pane):
    """PANE's tab's terminal (PANE: its sidebar) drawn again from its top, Ctrl+L, when nothing but a shell runs in it
    (the sidebar moved or resized it: a prompt left low otherwise); whether it was."""
    found = column.layout(pane) or {}
    path = column.find(found.get("root") or {}, "terminal")
    terminal = column.at(found["root"], path).get("pane_id") if path else None
    state = state_of(call, {"pane_id": terminal}) if terminal else None
    if state not in (None, "shell"):                    # its prompt's own helpers (git) a moment, or a program
        time.sleep(REDRAW)
        state = state_of(call, {"pane_id": terminal})
    if state != "shell":
        return False
    time.sleep(REDRAW)                                  # sooner, the shell's own redraw for the new size comes after
    asked(call, "pane", "send-keys", terminal, "ctrl+l")
    return True


def kept_terminal(state_dir, found=None):
    """What column.json (or FOUND, what it holds) keeps of the terminal on the rail: {"raised": whether it stands raised
    under the agent, "share": its rows there raised, its height in the right column (RAISED until known)}."""
    kept = (column.kept(state_dir) if found is None else found).get("terminal")
    kept = kept if isinstance(kept, dict) else {}
    share = kept.get("share")
    share = share if isinstance(share, (int, float)) and COLLAPSED < share <= column.SPLIT[1] else RAISED
    return {"raised": kept.get("raised") is True, "share": share}


def low(state_dir):
    """The terminal's share of the rows under the agent on the rail, as in every tab: as kept while raised, else its
    least (COLLAPSED)."""
    kept = kept_terminal(state_dir)
    return kept["share"] if kept["raised"] else COLLAPSED


def keep_terminal(state_dir, **changes):
    """CHANGES to kept_terminal() kept in column.json; what it keeps now."""
    column.change(state_dir, lambda found: {**found, "terminal": {**kept_terminal(state_dir, found), **changes}})
    return kept_terminal(state_dir)


def refill(call, state_dir):
    """An empty terminal, with the keys, in the agent's place of the tab in front once the agent closed: with only the
    plugin's panes left there the left bar, or the right column, takes its room. Its pane id, or None."""
    with statefile.locked(os.path.join(state_dir, panels.FILE)):                    # by one of herdr's events alone
        found = call("pane", "list").get("panes") or []
        tab = next((p["tab_id"] for p in found if p.get("focused")), None)
        mine = {p.get("label"): p for p in found if p.get("tab_id") == tab}
        if not mine or set(mine) - set(panels.ALL) or tab not in panels.load(state_dir):
            return None                                 # not noted: a terminal on its way (panels.carry())
        left, side, term = ((mine.get(kind) or {}).get("pane_id") for kind in panels.ALL)
        cwd = next(mine[kind].get("cwd") for kind in (*panels.KINDS, column.LEFT) if kind in mine)
        rail = column.railed(state_dir)
        if left and not (rail and term):
            made = panels.split(call, left, "right", leftbar.share(state_dir, left), cwd)
        elif rail and term:
            made = put_before(call, term, "down", 1 - low(state_dir), cwd)
        else:
            made = beside_column(call, tab, side, term, column.SPLIT[1] if rail else None, cwd, state_dir)
        column.call("pane.focus", {"pane_id": made})
        return made


def leave(call, pane):
    """The tab of PANE, opened for the one program that ended there (preview.interactive()), closed with the plugin's
    panes in it; whether it was: not with a pane of the user's own beside it, nor the space's last tab, which herdr
    ends the space with (the shell's exit then closes PANE alone)."""
    try:
        found = call("pane", "list").get("panes") or []
        mine = next((p for p in found if p.get("pane_id") == pane), {})
        tab, space = mine.get("tab_id"), mine.get("workspace_id")
        beside = {p.get("label") for p in found if p.get("tab_id") == tab and p is not mine}
        others = [p for p in found if p.get("workspace_id") == space and p.get("tab_id") != tab]
        if not others or beside - set(panels.ALL):
            return False
        call("tab", "close", tab)
    except RuntimeError:
        return False
    return True


def put_before(call, pane, direction, share, cwd):
    """A terminal left of PANE (DIRECTION "right") or above it ("down"), SHARE of their split its; its pane id."""
    made = panels.split(call, pane, direction, share, cwd)
    call("pane", "swap", "--source-pane", made, "--target-pane", pane)
    return made


def beside_column(call, tab, side, term, share, cwd, state_dir):
    """A terminal left of the right column alone in TAB (SIDE, TERM: either None), SHARE of the width its (None: what
    the column leaves); the column's terminal goes aside meanwhile, so it stays under the sidebar. Its pane id."""
    beside, made = side or term, []

    def put():
        made.append(put_before(call, beside, "right", share or column.split_share(state_dir, beside), cwd))

    if side and term:
        root = (column.layout(side) or {}).get("root") or {}
        panels.carry(call, term, tab, side, panels.rows(root, column.find(root, "terminal") or [True]), put)
    else:
        put()
    return made[0]


def restore(call, state_dir, sidebar_run=None):
    """Restore panels: every pane of the plugin's (panels.here()) the tab the key is pressed in lacks, back, and the tab
    shown whole (Cmd+Shift+E hides the right column by zooming the agent). Which came back."""
    here = (call("pane", "current").get("pane") or {}).get("tab_id")
    if not here:
        return set()
    layouts = call("api", "snapshot").get("snapshot", {}).get("layouts") or []
    shown = next((tab for tab in layouts if tab.get("tab_id") == here), {})
    if shown.get("zoomed"):
        call("pane", "zoom", shown["focused_pane_id"], "--toggle")
    return bring(call, here, panels.here(), state_dir, sidebar_run)


def restore_hint():
    """How closed panels come back: herdr-fold's key (Cmd+Shift+O) where herdr's config binds Restore panels to one, or
    the menus that always have it (the sidebar's ⋯, a right click on a head) where the sidebar is installed alone."""
    try:
        with open(os.path.expanduser("~/.config/herdr/config.toml"), encoding="utf-8") as f:
            bound = "herdr-fold.sidebar.restore-panels" in f.read()
    except OSError:
        bound = False
    return "Cmd+Shift+O brings them back" if bound else "Restore panels in the ⋯ or right-click menu brings them back"


def tell(call, state_dir, workspace, wait=time.sleep):
    """A pane closed in WORKSPACE (herdr's pane.closed): the first time a tab there lacks one of the plugin's panes it
    has had, closed by hand, herdr says how they come back; never again. Whether it said so."""
    if setting(state_dir).get("told_closed") or not workspace:
        return False
    wait(SETTLE)
    tabs = {}
    for pane in call("pane", "list").get("panes") or []:
        if pane.get("workspace_id") == workspace:
            tabs.setdefault(pane["tab_id"], set()).add(pane.get("label"))
    if not any(panels.closed(state_dir, tab, labels) for tab, labels in tabs.items()):
        return False
    call("notification", "show", "Closed panels stay closed in their tab", "--body", restore_hint(), "--sound", "none")
    keep(state_dir, told_closed=True)
    return True


def picking(call, workspace):
    """Whether WORKSPACE is the "new" button's with Spaces' folder picker open: named PLACEHOLDER, one tab, one
    pane."""
    info = next((w for w in call("workspace", "list").get("workspaces") or [] if w.get("workspace_id") == workspace),
                None)
    return bool(info) and info.get("label") == PLACEHOLDER and info.get("tab_count") == info.get("pane_count") == 1


def new_tab(call, event, state_dir, wait=time.sleep):
    """herdr's tab.created (EVENT): a new tab still one unnamed pane running only a shell after NEW_TAB s (no builder's
    or preview tab; its shell waited for while it has not started) gets the right column, but for the "new" button's
    workspace while Spaces' picker is open in it; any other the left bar alone. The sidebar's pane id, or None."""
    tab = ((event.get("data") or {}).get("tab") or {}).get("tab_id")
    if not tab:
        return None
    workspace = tab.split(":")[0]
    wait(NEW_TAB)
    for _ in range(NEW_SHELL[1] + 1):
        found = [p for p in call("pane", "list", "--workspace", workspace).get("panes") or [] if p.get("tab_id") == tab]
        state = "someone's" if len(found) != 1 or found[0].get("label") else state_of(call, found[0])
        if state is not None:
            break
        wait(NEW_SHELL[0])
    if not found or state is None or picking(call, workspace):
        return None
    if state == "shell":
        return build(call, found[0]["pane_id"], found[0].get("cwd") or os.path.expanduser("~"), state_dir)
    bring(call, tab, {column.LEFT} - panels.had(state_dir, tab), state_dir)
    return None


def shown(call, state_dir, focused=True):
    """The left bar in the tab in front, where that never had one and herdr's own is put away: once it is, and at
    herdr's tab.focused (FOCUSED): not then in a tab not noted yet, which new_tab() or moved() lays out."""
    front = next((pane for pane in call("pane", "list").get("panes") or [] if pane.get("focused")), None) \
        if leftbar.on() else None
    known = panels.load(state_dir)
    if front and column.LEFT not in known.get(front["tab_id"], ()) and (front["tab_id"] in known or not focused):
        bring(call, front["tab_id"], {column.LEFT}, state_dir)


def when_steady(call, starting, look, act):
    """ACT(pane, what) once on each (pane, what) LOOK() lists that runs only a shell, never on the pane it answers with
    (in that one's place now); at herdr's start (STARTING) only once its state has stayed the same over STEADY looks,
    POLL s apart, for at most STARTUP_LIMIT s. LOOK runs each round."""
    seen, done = {}, set()
    deadline = time.time() + (STARTUP_LIMIT if starting else 0)
    while True:
        waiting = False
        for pane, what in look():
            if pane["pane_id"] in done:
                continue
            state = state_of(call, pane)
            if starting and state == "shell" and pane.get("agent_session"):
                state = "resuming"                                  # herdr may still resume the chat in it
            history = seen.setdefault(pane["pane_id"], [])
            history.append(state)
            if starting and (state in (None, "resuming") or history[-STEADY:] != [state] * STEADY):
                waiting = True
                continue
            done.add(pane["pane_id"])
            if state == "shell":                                    # running already: left as it is
                done.add(act(pane, what))
        if not waiting or time.time() > deadline:
            return
        time.sleep(POLL)


def old_column(call, pane):
    """Whether PANE, named OLD_COLUMN, is the old chat column: Python (the sidebar it ran, restarted into this version
    with --conversations for its folder), the shell it left, or not started yet; never an agent's pane named so."""
    state = state_of(call, pane)
    return state in (None, "shell") or all(name.startswith("python") for name in state.split(","))


def retire(call, workspaces, state_dir, local, say):
    """What 0.3.0 and before left (OLD_COLUMN, OLD_FILES): every tab's chat column closed, its list the ✦'s now; on
    this machine (LOCAL) the right column that took its room set back to its width, and the chats it archived kept
    archived, its files gone."""
    gone = archived_in(statefile.read(os.path.join(state_dir, OLD_FILES[0]))) if local else set()
    if gone:
        archive(state_dir, gone)
    for name in OLD_FILES if local else ():         # and a write of one cut short
        for path in [os.path.join(state_dir, name)] + glob.glob(os.path.join(state_dir, f".{name}.*.tmp")):
            if os.path.isfile(path):
                os.remove(path)
    for ws, label in workspaces:
        found = asked(call, "pane", "list", "--workspace", ws).get("panes") or []
        old = {p["pane_id"]: p["tab_id"] for p in found if p.get("label") == OLD_COLUMN and old_column(call, p)}
        for pane in old:
            asked(call, "pane", "close", pane)
        if not old:
            continue
        say("ok", "column_gone", label)
        for pane in found if local else ():
            tab = column.read(pane["pane_id"]) if pane.get("label") == "sidebar" and pane["tab_id"] in old.values() \
                else None
            if tab and tab.cells:                           # set before its sidebar takes the wider column as dragged
                column.arrange(tab, right=column.width(state_dir, tab, column.railed(state_dir)))


def left_bars(call, state_dir, wait=time.sleep):
    """The left bars where herdr's own is put away: one's program again in the place of the empty shell herdr's start
    leaves of it (no chat ever resumes there, so at once), the tab in front given its own; else each closed."""
    found = asked(call, "pane", "list").get("panes") or []
    mine = [pane for pane in found if pane.get("label") == column.LEFT]
    if not leftbar.on():
        if mine:
            panels.forget(state_dir, column.LEFT)               # not closed by hand: it comes again with the bar
        for pane in mine:
            asked(call, "pane", "close", pane["pane_id"])
        return
    for pane in mine:
        for _ in range(NEW_SHELL[1]):
            state = state_of(call, pane)
            if state is not None:
                break
            wait(NEW_SHELL[0])
        if state == "shell":
            with contextlib.suppress(OSError, KeyError):
                panels.open_beside(column.LEFT, pane["pane_id"], pane.get("cwd"))
                asked(call, "pane", "close", pane["pane_id"])
    shown(call, state_dir, focused=False)


def restore_all(call, state_dir, sidebar_run=None, scope="", starting=False, say=lambda *told: None):
    """Every tab's right column back at herdr's start (STARTING), or for restore_panes.py (SCOPE: a machine, through its
    CALL), an older version's retired first: what a tab never lost by hand, a lone started agent's, herdr's first
    shell's, an empty sidebar. SAY(mark, what, workspace, *details) tells each move; SIDEBAR_RUN as in bring()."""
    run = sidebar_run or (lambda cwd: sidebar_command())
    workspaces = [(w["workspace_id"], w.get("label") or "") for w in call("workspace", "list").get("workspaces") or []]
    if not scope:
        left_bars(call, state_dir)
    retire(call, workspaces, state_dir, not scope, say)
    columned = set()

    def look():
        """The tabs' missing panes back; the panes to start the sidebar or the whole column in, once steady."""
        started = {a["pane_id"] for a in asked(call, "agent", "list").get("agents") or []
                   if a.get("name") and a.get("agent") in AGENTS}
        listed = {ws: asked(call, "pane", "list", "--workspace", ws).get("panes") or [] for ws, _ in workspaces}
        fresh = sum(map(len, listed.values())) == 1               # herdr's very first workspace, nothing else yet
        decide = []
        for ws, label in workspaces:
            found = listed[ws]
            alone = {p["pane_id"] for p in found if sum(q["tab_id"] == p["tab_id"] for q in found) == 1}
            with_terminal = {p["tab_id"] for p in found if p.get("label") == "terminal"}
            with_sidebar = {p["tab_id"] for p in found if p.get("label") == "sidebar"}
            for pane in found:
                name, cwd, tab = pane.get("label") or "", pane.get("cwd"), pane["tab_id"]
                had = panels.had(state_dir, tab, scope)             # what the tab has had: closed by hand stays
                # a column whose sidebar was never there gets one above the terminal; the terminal keeps what runs
                # in it (split below it, then swapped)
                if name == "terminal" and tab not in with_sidebar and "sidebar" not in had:
                    with_sidebar.add(tab)
                    try:
                        panels.show_sidebar(call, pane["pane_id"], cwd, run(cwd), shell=own_shell(scope))
                        say("ok", "sidebar_back", label)
                    except (RuntimeError, KeyError) as err:
                        say("warn", "sidebar_back_failed", label, err)
                if name == "sidebar" and tab not in with_terminal and "terminal" not in had:
                    with_terminal.add(tab)
                    try:
                        panels.show_terminal(call, pane["pane_id"], cwd)
                        say("ok", "terminal_added", label)
                    except (RuntimeError, KeyError) as err:
                        say("warn", "terminal_failed", label, err)
                # a started agent alone in its tab, running or not, gets the column, unless it was closed by hand
                if pane["pane_id"] in alone and pane["pane_id"] in started and pane["pane_id"] not in columned \
                        and not had:
                    columned.add(pane["pane_id"])
                    try:
                        build(call, pane["pane_id"], cwd, state_dir, run(cwd), scope)
                        say("ok", "column_next_to", label, name)
                    except RuntimeError as err:
                        say("warn", "column_failed", label, err)
                role = None if pane["pane_id"] in started else "column" if fresh and not name else name
                # herdr on Windows names only the shell for a program that is not an agent: the sidebar may be
                # running there, so nothing is typed into it but at herdr's start (every pane a fresh shell then)
                if role == "column" or role == "sidebar" and (starting or not on_windows(cwd)):
                    decide.append((pane, (label, role)))
        return decide

    def act(pane, what):
        label, role = what
        cwd, made = pane.get("cwd"), None
        try:
            if role == "column":
                build(call, pane["pane_id"], cwd, state_dir, run(cwd), scope)
            else:
                made = panels.open_sidebar(pane["pane_id"], cwd, run(cwd), own_shell(scope))
                call("pane", *(("close", pane["pane_id"]) if made else ("run", pane["pane_id"], run(cwd))))
            say("ok", "done", label, role)
        except RuntimeError as err:
            say("warn", "start_failed", label, role, err)
        return made

    when_steady(call, starting, look, act)
    # what each tab has now, kept: a pane closed by hand from here on stays closed
    now = [pane for ws, _ in workspaces for pane in asked(call, "pane", "list", "--workspace", ws).get("panes") or []]
    panels.note(state_dir, panels.present(now), scope, {p["tab_id"] for p in now})


if __name__ == "__main__":
    if sys.argv[1:] not in (["--restore"], ["--closed"], ["--new-tab"], ["--shown"], ["--moved"], ["--startup"],
                            ["--leave"]):
        print(__doc__.strip(), file=sys.stderr)
        sys.exit(2)
    try:
        if sys.argv[1] == "--closed":                       # herdr runs it in the closed pane's workspace
            refill(Herdr().call, state_folder())
            if sys.platform == "darwin":
                tell(Herdr().call, state_folder(), os.environ.get("HERDR_WORKSPACE_ID"))
        elif sys.argv[1] == "--new-tab":                    # herdr's tab.created, the event in the environment
            new_tab(Herdr().call, json.loads(os.environ.get("HERDR_PLUGIN_EVENT_JSON") or "{}"), state_folder())
        elif sys.argv[1] == "--shown":                      # herdr's tab.focused
            refill(Herdr().call, state_folder())
            shown(Herdr().call, state_folder())
        elif sys.argv[1] == "--moved":                      # herdr's pane.moved, the event in the environment
            moved(Herdr().call, json.loads(os.environ.get("HERDR_PLUGIN_EVENT_JSON") or "{}"), state_folder())
        elif sys.argv[1] == "--startup":                    # herdr's [[startup]], the session restored
            restore_all(Herdr().call, state_folder(), starting=True)
        elif sys.argv[1] == "--leave":                      # typed after the program, in its pane
            leave(Herdr().call, os.environ.get("HERDR_PANE_ID"))
        else:
            restore(Herdr().call, state_folder())
    except (RuntimeError, OSError, ValueError) as err:
        print(f"Panels: {err}", file=sys.stderr)
        sys.exit(1)
