"""The plugin's panes in a tab: the sidebar above a terminal (the right column), the left bar where herdr's own is put
away. What a tab has had is kept in panels.json, so a pane closed by hand stays closed until the user brings it back;
one it never had may be put in. A connected machine's tabs are kept apart under its name (SCOPE)."""
import os

import column
import leftbar
import statefile
from column import LEFT

FILE = "panels.json"
KINDS = ("sidebar", "terminal")               # the right column's, as on screen: top to bottom
ALL = (LEFT, *KINDS)
RESTORE = "Restore panels"


def here():
    """The kinds a tab of this computer has: the left bar too where herdr's own is put away."""
    return ALL if leftbar.on() else KINDS


def menu(present, kinds=KINDS):
    """The sidebar's own menu's lines for a tab with the PRESENT ones of KINDS: each other pane, by its name in herdr,
    closed or shown back, in screen order; Restore panels while any is closed."""
    lines = [f"{'Close' if kind in present else 'Show'} {kind}" for kind in kinds if kind != "sidebar"]
    return lines + ([RESTORE] if set(kinds) - set(present) else [])


def chosen(line, present):
    """What a menu LINE asks for in a tab with the PRESENT kinds: ("close", kind), ("show", {kinds}), or None (not a
    panes' line)."""
    if line == RESTORE:
        return "show", set(here()) - set(present)
    what, _, name = line.partition(" ")
    kind = name if name in ALL else None
    if what == "Close" and kind:
        return "close", kind
    return ("show", {kind}) if what == "Show" and kind else None


def close(call, tab, kind):
    """TAB's pane of KIND closed, as by hand (it stays closed, panels.json)."""
    pane = next((p["pane_id"] for p in call("pane", "list").get("panes") or []
                 if p.get("tab_id") == tab and p.get("label") == kind), None)
    if pane:
        call("pane", "close", pane)


def key(tab, scope=""):
    return f"{scope}/{tab}" if scope else tab


def load(state_dir):
    return loaded(statefile.read(os.path.join(state_dir, FILE)))


def loaded(kept):
    """{tab: the kinds it has had} in what FILE KEPT."""
    return {name: set(kinds) & set(ALL) for name, kinds in kept.items() if isinstance(kinds, list)}


def had(state_dir, tab, scope=""):
    """The kinds TAB has had."""
    return load(state_dir).get(key(tab, scope), set())


def note(state_dir, present, scope="", tabs=None):
    """PRESENT ({tab: kinds it has now, none too}) added to what each tab has had; with TABS (every tab there is in
    SCOPE now), the tabs gone forgotten; on what FILE holds then (statefile.update: every tab's sidebar writes it)."""
    def noted(found):
        kept = loaded(found)
        for tab, kinds in present.items():
            kept.setdefault(key(tab, scope), set()).update(kind for kind in kinds if kind in ALL)
        if tabs is not None:
            alive = {key(tab, scope) for tab in tabs}
            kept = {name: kinds for name, kinds in kept.items()
                    if name in alive or (name.split("/", 1)[0] if "/" in name else "") != scope}
        return {name: sorted(kinds) for name, kinds in sorted(kept.items())}

    try:
        statefile.update(os.path.join(state_dir, FILE), noted)
    except OSError:
        pass


def forget(state_dir, kind):
    """KIND off what every tab has had: gone from all of them, it is new to each once it comes back."""
    try:
        statefile.update(os.path.join(state_dir, FILE),
                         lambda found: {tab: sorted(kinds - {kind}) for tab, kinds in loaded(found).items()})
    except OSError:
        pass


def present(panes):
    """{tab: the plugin's kinds it has} of PANES (herdr's pane list)."""
    found = {}
    for pane in panes:
        found.setdefault(pane["tab_id"], set())
        if pane.get("label") in ALL:
            found[pane["tab_id"]].add(pane["label"])
    return found


def closed(state_dir, tab, kinds, scope=""):
    """Of the KINDS TAB has now, the ones it has had but lacks: closed by hand, left closed."""
    return had(state_dir, tab, scope) - set(kinds)


def split(call, pane, direction, ratio, cwd):
    where = ["--cwd", cwd] if cwd else []
    return call("pane", "split", "--pane", pane, "--direction", direction, "--ratio", f"{ratio:.4g}", *where,
                "--no-focus")["pane"]["pane_id"]


def show_sidebar(call, terminal, cwd, run, height=0.5):
    """The sidebar back above TERMINAL (split below it, then swapped: the terminal keeps what runs in it), HEIGHT of
    the column; its pane id. RUN: its command."""
    side = split(call, terminal, "down", height, cwd)
    call("pane", "swap", "--source-pane", side, "--target-pane", terminal)
    call("pane", "rename", side, "sidebar")
    call("pane", "run", side, run)
    return side


def carry(call, terminal, tab, above, tall, between=lambda: None):
    """TERMINAL set under the pane ABOVE in TAB, TALL of their rows, through a new tab, BETWEEN done while it is there:
    herdr moves no pane inside its own tab; its program runs on."""
    terminal = moved_id(call("pane", "move", terminal, "--new-tab", "--no-focus"), terminal)
    try:
        between()
    finally:
        call("pane", "move", terminal, "--tab", tab, "--target-pane", above, "--split", "down",
             "--ratio", f"{1 - tall:.4g}", "--no-focus")


def moved_id(answer, pane):
    """PANE's id after herdr's `pane move` ANSWER: a pane moved into another workspace gets a new one."""
    return ((answer.get("move_result") or {}).get("pane") or {}).get("pane_id") or pane


def rows(root, path):
    """The share of the rows the pane at PATH (not the top) has in its split, in a tab's layout ROOT: half where that
    split is not one above the other."""
    parent = column.at(root, path[:-1])
    ratio = float(parent.get("ratio", 0.5)) if parent.get("direction") == "down" else 0.5
    return 1 - ratio if path[-1] else ratio


def lacks_left(agent):
    """The pane in front, where AGENT's tab is in front and lacks the left bar this computer has now; else None. Only
    there: herdr brings a swap's tab to the front, and a finished chat seen so is no longer done. The other tabs get
    theirs once they are shown (panes.py --shown)."""
    found = column.call("pane.list", {}).get("panes") or []
    front = next((pane for pane in found if pane.get("focused")), {})
    tab = {pane["pane_id"]: pane.get("label") for pane in found if pane.get("tab_id") == front.get("tab_id")}
    return front if agent in tab and LEFT not in tab.values() else None


def run_left(beside, tab, cwd, ratio):
    """The left bar's program in a pane right of BESIDE in TAB, which keeps RATIO of their split; its pane id. herdr
    starts it itself, in a tab of its own on the way: typed into a pane's shell, its line would show first."""
    made = column.call("layout.apply", {"workspace_id": tab.split(":")[0], "root": {
        "type": "pane", "label": LEFT, "cwd": cwd, "command": leftbar.command()}})["layout"]["root"]["pane_id"]
    try:
        column.call("pane.move", {"pane_id": made, "destination": {
            "type": "tab", "tab_id": tab, "target_pane_id": beside, "split": "right", "ratio": ratio}})
    except OSError:                             # no room for it: never left in that tab
        column.call("pane.close", {"pane_id": made})
        raise
    return made


def show_left(call, agent, cwd, state_dir):
    """The left bar left of AGENT where it lacks_left(), noted as its tab's, by one builder at a time; a terminal under
    AGENT (the dock's rail) goes aside for it and back, so it has all of the tab's rows. Whether it came: herdr may have
    no room for it."""
    def put():                      # on herdr's socket: right of AGENT and swapped before a frame shows it so
        left = run_left(agent, front["tab_id"], cwd, round(leftbar.share(state_dir, agent), 4))
        column.call("pane.swap", {"source_pane_id": agent, "target_pane_id": left})
        if front["pane_id"] != agent:                                   # the swap gave AGENT the keys
            column.call("pane.focus", {"pane_id": front["pane_id"]})
        note(state_dir, {front["tab_id"]: {LEFT}})

    if not leftbar.on():
        return False
    try:
        with statefile.locked(os.path.join(state_dir, FILE)):
            front = lacks_left(agent)
            if not front:
                return False
            root = (column.layout(agent) or {}).get("root") or {}
            path = column.find(root, "terminal")
            if path and path[-1] and column.at(root, path[:-1] + [False]).get("pane_id") == agent:
                carry(call, column.at(root, path)["pane_id"], front["tab_id"], agent, rows(root, path), put)
            else:
                put()
    except (OSError, RuntimeError, KeyError):
        return False
    return True


def show_terminal(call, above, cwd, tall=0.5):
    """A terminal back under ABOVE (the sidebar; on the dock's rail, the agent), TALL of their rows; its pane id."""
    term = split(call, above, "down", 1 - tall, cwd)
    call("pane", "rename", term, "terminal")
    return term


def show_rail(call, beside, cwd, run, share, tall=0.5, left=lambda: None):
    """The right column as the dock's rail, right of BESIDE (the agent), SHARE of the split BESIDE's, and a terminal
    under BESIDE, TALL of its rows; the sidebar's pane id. RUN: the sidebar's command. LEFT puts the left bar beside
    BESIDE: before the terminal goes under it, so the rail has all of the tab's rows."""
    side = split(call, beside, "right", share, cwd)
    left()
    show_terminal(call, beside, cwd, tall)
    call("pane", "rename", side, "sidebar")
    call("pane", "run", side, run)
    return side


def show_column(call, beside, cwd, run, share):
    """The right column back, right of BESIDE (the agent): the sidebar above a terminal, SHARE of the split BESIDE's;
    the sidebar's pane id. RUN: the sidebar's command."""
    side = split(call, beside, "right", share, cwd)
    show_terminal(call, side, cwd)
    call("pane", "rename", side, "sidebar")
    call("pane", "run", side, run)
    return side
