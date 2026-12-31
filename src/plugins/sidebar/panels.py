"""The plugin's panes in a tab: the sidebar above a terminal (the right column), the left bar where herdr's own is put
away. What a tab has had is kept in panels.json, so a pane closed by hand stays closed until the user brings it back;
one it never had may be put in. A connected machine's tabs are kept apart under its name (SCOPE)."""
import contextlib
import os
import shlex

import column
import leftbar
import statefile
from column import LEFT

FILE = "panels.json"
KINDS = ("sidebar", "terminal")               # the right column's, as on screen: top to bottom
ALL = (LEFT, *KINDS)
RESTORE = "Restore panels"
PLUGIN = "herdr-fold.sidebar"
# what open_beside() and herdr give a plugin's pane in its environment, taken from the sidebar and the shell after it
GIVEN = ("RUN", *(f"HERDR_PLUGIN_{name}" for name in ("ID", "ROOT", "STATE_DIR", "CONFIG_DIR", "CONTEXT_JSON",
                                                       "ENTRYPOINT_ID")))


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


def open_beside(entry, beside, cwd, direction="right", ratio=0.5, **env):
    """The plugin's pane ENTRY (herdr-plugin.toml) in DIRECTION of BESIDE, which keeps RATIO of their split, with ENV;
    its pane id. herdr starts its program itself: typed into a pane's shell, the line would show first."""
    tab = column.call("layout.export", {"pane_id": beside})["layout"]
    made = column.call("plugin.pane.open", {
        "plugin_id": PLUGIN, "entrypoint": entry, "placement": "split", "target_pane_id": beside,
        "direction": direction, "cwd": cwd, "env": env, "focus": False})["plugin_pane"]["pane"]["pane_id"]
    with contextlib.suppress(OSError):                                  # half and half until here
        column.call("layout.set_split_ratio", {"tab_id": tab["tab_id"], "ratio": round(ratio, 4),
                                               "path": column.find(tab["root"], beside, "pane_id")})
    return made


def through(shell, run):
    """RUN through the user's SHELL (panes.py's own_shell()), which reads its files (PATH) first and stays after it: the
    ENV of an entry whose command is that shell's."""
    return {"SHELL": shell, "RUN": f"unset {' '.join(GIVEN)}; {run}; exec {shlex.quote(shell)} -l"}


def open_tab(workspace, cwd, name, run, shell, hold, env):
    """A new tab NAME of WORKSPACE, not shown, RUN in it with ENV through SHELL (through()) once the folder HOLD is
    empty (its tab laid out), 5 s at most, HOLD removed as it starts; its (pane, tab). None, for RUN to be typed: as
    open_sidebar()'s."""
    if shell:
        # no job control: a stopped editor would be out of reach of the shell after it. Ctrl+C is the program's alone
        hold = shlex.quote(hold)
        run = (f"set +m; trap : INT; n=0; until [ ! -d {hold} ] || rmdir {hold} 2>/dev/null || "
               f"[ $((n+=1)) -gt 100 ]; do sleep 0.05; done; {run}")
        with contextlib.suppress(OSError, KeyError):
            made = column.call("plugin.pane.open", {
                "plugin_id": PLUGIN, "entrypoint": "program", "placement": "tab", "workspace_id": workspace,
                "cwd": cwd, "env": {**env, **through(shell, run)}, "focus": False})["plugin_pane"]["pane"]
            with contextlib.suppress(OSError):                          # named a number until here
                column.call("tab.rename", {"tab_id": made["tab_id"], "label": name})
            return made["pane_id"], made["tab_id"]
    return None


def open_sidebar(beside, cwd, run, shell, direction="right", ratio=0.5):
    """The sidebar's pane beside BESIDE (open_beside()), the command RUN in it through SHELL (through()). None, for RUN
    to be typed: no SHELL (a machine's pane, Windows), or herdr refused."""
    if shell:
        with contextlib.suppress(OSError, KeyError):
            return open_beside("sidebar", beside, cwd, direction, ratio, **through(shell, run))
    return None


def put_sidebar(call, beside, direction, ratio, cwd, run, shell, settle):
    """The sidebar in a new pane in DIRECTION of BESIDE, which keeps RATIO of their split; its pane id. SETTLE(its pane)
    puts the panes in place around it, before RUN where that is typed. RUN, SHELL as open_sidebar()'s."""
    side = open_sidebar(beside, cwd, run, shell, direction, ratio)
    typed = side is None
    if typed:
        side = split(call, beside, direction, ratio, cwd)
        call("pane", "rename", side, "sidebar")
    settle(side)
    if typed:
        call("pane", "run", side, run)
    return side


def show_sidebar(call, terminal, cwd, run, height=0.5, shell=None):
    """The sidebar back above TERMINAL (put below it, then swapped: the terminal keeps what runs in it), HEIGHT of the
    column; its pane id. RUN, SHELL as open_sidebar()'s."""
    return put_sidebar(call, terminal, "down", height, cwd, run, shell, lambda side: call(
        "pane", "swap", "--source-pane", side, "--target-pane", terminal))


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


def show_left(call, agent, cwd, state_dir):
    """The left bar left of AGENT where it lacks_left(), noted as its tab's, by one builder at a time; a terminal under
    AGENT (the dock's rail) goes aside for it and back, so it has all of the tab's rows. Whether it came: herdr may have
    no room for it."""
    def put():                      # on herdr's socket: right of AGENT and swapped before a frame shows it so
        left = open_beside(LEFT, agent, cwd, ratio=leftbar.share(state_dir, agent))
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


def show_rail(call, beside, cwd, run, share, tall=0.5, left=lambda: None, shell=None):
    """The right column as the dock's rail, right of BESIDE (the agent), SHARE of the split BESIDE's, and a terminal
    under BESIDE, TALL of its rows; the sidebar's pane id. RUN, SHELL as open_sidebar()'s. LEFT puts the left bar beside
    BESIDE: before the terminal goes under it, so the rail has all of the tab's rows."""
    def settle(_):
        left()
        show_terminal(call, beside, cwd, tall)
    return put_sidebar(call, beside, "right", share, cwd, run, shell, settle)


def show_column(call, beside, cwd, run, share, shell=None):
    """The right column back, right of BESIDE (the agent): the sidebar above a terminal, SHARE of the split BESIDE's;
    the sidebar's pane id. RUN, SHELL as open_sidebar()'s."""
    return put_sidebar(call, beside, "right", share, cwd, run, shell, lambda side: show_terminal(call, side, cwd))
