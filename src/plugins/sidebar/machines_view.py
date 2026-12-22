"""herdr-fold's Machines view in the TUI (the sidebar's ⋯ opens it over the tab: Machines…), as machines.html's TUI
frames: the list's machines by network from core/networks.py's look (no login, nothing scanned), the chosen one's
properties, its actions ./machines.sh in a terminal tab; g the tree in the preview tab. Its keys stand at its foot."""
import base64
import concurrent.futures
import importlib.util
import json
import os
import shlex
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fileops  # noqa: E402
import panels  # noqa: E402
import panes  # noqa: E402
import preview  # noqa: E402
import theme  # noqa: E402
from icons import glyphs, network_mark  # noqa: E402
from layers import GRAPH_KEY, tree_rows  # noqa: E402
from loop import Loop  # noqa: E402
from machine_graph import (BY_ADDRESS, CONTROLS, MOST, OTHER, clean, first_command, graph, grouped,  # noqa: E402
                           listed, machine_actions, machine_properties, name_ok, right_words, seen, seen_words,
                           state_words, to_add, update_sign)
from screen import (CONTENT, INSET, MAIN_BUTTON, SPIN, SPINNER, Canvas, Style, after, icons_on, truncate,  # noqa: E402
                    width)
from settings import CLOSE_CELLS  # noqa: E402
from usage_view import Row  # noqa: E402
from vt import Focus, Key, Mouse  # noqa: E402
from words import wait_since  # noqa: E402
from widgets import Confirm, Menu, wrap  # noqa: E402

# two folders up from the plugin, where herdr-fold installs it: the package's record (install.sh's setup-folder) and
# the machine list; a sidebar installed on its own has neither, and its ⋯ offers no Machines…
BESIDE = os.path.normpath(os.path.join(HERE, "..", ".."))
POLL = 60.0                   # seconds between two looks while it is open, as the app's; none in the background
LOOK_SECONDS = 90             # core's look at most: each network's client 5 s, a route 2 s a machine
CHECK_SECONDS = 120           # Refresh's at most, as the app's: a login to each machine, ssh's 10 s to connect
AT_ONCE = 8                   # machines herdr is asked about at once (what runs there)
TOP = 1                       # the list's first row: the close button's row above it
LABEL = 10                    # cells of a property's label (Last seen)
# core's tones (core/machine_graph.py's words, the graph's too) in the sidebar's roles
ROLES = {"text": "text", "muted": "muted", "warn": "modified", "ok": "added", "bad": "deleted"}

MACHINES = "Machines…"        # the sidebar's ⋯ line that opens it, over Settings…
MACHINES_GRAPH = "Machines graph"     # the ⋯ line under it: the tree in the preview tab, as g here shows it
LOADING, FAILED = "Loading machines…", "Couldn't read the machines"
NO_PACKAGE = "herdr-fold's package is not found here: the Machines view comes with herdr-fold's installer"
ADD_ONE = "Ctrl+B, Shift+M adds one"  # under the list's empty state where no network offers a machine
# its foot: each key and its word, a click does it; r the app's Refresh (a login to each), s the chosen one's Status,
# u its Update… (while it offers one)
HINTS = ((GRAPH_KEY, "Graph"), ("r", "Refresh"), ("s", "Status"), ("u", "Update"), ("Esc", ""))
CHECKING = "Checking…"        # r's word while its logins run, Check now's while its look runs
MORE = "⋯"                    # the chosen machine's menu: Set up again, Remove…, Look around from here…
OPENED, COPIED = "Opened in a new tab", "Copied"
NOTICE_WAY = f"Its properties: More › {MACHINES}"     # a machine's notice's body (tell()): its way, as an update's
NO_TAB = "It opens in a herdr tab: open Machines in herdr"
COMMANDS = {"status": "status", "again": "add", "remove": "remove", "through": "through", "update": "update",
            "login": "login"}         # machines.sh's commands and their tabs' names, the app's MACHINE_COMMANDS
TABS = {"status": "Status", "again": "Set up again", "remove": "Remove", "through": "Look around from",
        "update": "Update", "login": "Log in to"}


# --- what it reads

def package(beside=None):
    """The package's folder its record names (beside the plugin, where herdr-fold installs it): one absolute path with
    its machines.sh, core/networks.py and catalog; None for none, or anything else."""
    try:
        with open(os.path.join(beside or BESIDE, "setup-folder"), encoding="utf-8") as f:
            folder = f.read(2048).strip()
    except (OSError, UnicodeDecodeError):
        return None
    if not folder.startswith("/") or len(folder) > 1024 or CONTROLS.search(folder):
        return None
    needed = ("machines.sh", os.path.join("core", "networks.py"), os.path.join("src", "i18n.py"))
    return folder if all(os.path.isfile(os.path.join(folder, one)) for one in needed) else None


def catalog(folder):
    """The package's own t() (FOLDER/src/i18n.py, its lang/ beside it): core's keys in the words machines.sh says."""
    spec = importlib.util.spec_from_file_location("machines_i18n", os.path.join(folder, "src", "i18n.py"))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded.t


def last_line(text):
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return clean(lines[-1]) if lines else ""


def read_look(folder, listed, login=False, run=subprocess.run, now=None, connected=()):
    """On a job's thread: core/networks.py's here over the machine list LISTED (LOGIN, NOW, CONNECTED: its flags, the
    app's lookFlags()), its JSON (its arguments alone, no shell; PATH as a shell has it, for route and ifconfig);
    RuntimeError with what it said last."""
    path = os.pathsep.join([os.environ.get("PATH", ""), "/usr/bin", "/bin", "/usr/sbin", "/sbin", "/opt/homebrew/bin",
                            "/usr/local/bin"])
    flags = [*(["--login"] if login else []), *([f"--now={now}"] if now else []),
             *([f"--connected={','.join(connected)}"] if connected else [])]
    try:
        done = run([sys.executable, os.path.join(folder, "core", "networks.py"), "here", listed, *flags],
                   capture_output=True, text=True, timeout=CHECK_SECONDS if login or now else LOOK_SECONDS,
                   env=dict(os.environ, PATH=path))
    except (OSError, subprocess.TimeoutExpired) as err:
        raise RuntimeError(str(err)) from err
    if done.returncode != 0:
        raise RuntimeError(last_line(done.stderr or done.stdout) or f"exit {done.returncode}")
    try:
        return json.loads(done.stdout)
    except ValueError as err:
        raise RuntimeError("its answer is no JSON") from err


def look(folder, listed, login=False, now=None, connected=()):
    return read_look(folder, listed, login, now=now, connected=connected)


def read_machines(folder, beside, herdr, login=False, now=None):
    """On a job's thread: the machines herdr keeps, then core's look over the machine list BESIDE the plugin (LOGIN:
    logged in to each; NOW: Check now's machine), the updates of those herdr is connected to looked at when due; the
    notices it claimed said (tell())."""
    held = kept(herdr.text("machine", "list", "--json"))
    connected = [name for name, on in (held or {}).items() if on]
    found = seen(look(folder, os.path.join(beside, "machines.txt"), login, now, connected))
    tell(herdr, found["notices"])
    return {"found": found, "kept": held, "login": login}


def tell(herdr, notices):
    """Each of NOTICES (core's: a machine's state turned worse, said once whichever client looked) as herdr's own
    notification, its body the way to the machine's properties: herdr's notification takes no press."""
    for one in notices:
        try:
            herdr.call("notification", "show", one["title"], "--body", NOTICE_WAY, "--sound", "none")
        except RuntimeError:
            pass                                # herdr away: it was claimed, and is not said again


def kept(text):
    """The machines herdr keeps (`herdr machine list --json`'s TEXT): {label: enabled}; None where herdr said none."""
    try:
        found = json.loads(text) if text else None
    except ValueError:
        return None
    if not isinstance(found, list):
        return None
    return {one["label"]: one.get("enabled") is not False for one in found[:MOST]
            if isinstance(one, dict) and name_ok(one.get("label"))}


def machine_runs(call, label):
    """On a job's thread: what runs on machine LABEL as herdr's own list tells (its workspaces, its agents' states and
    since when each waits on you, its AI Sessions' token: wait_since()); None where herdr cannot tell."""
    try:
        spaces = call("--machine", label, "workspace", "list").get("workspaces")
        agents = call("--machine", label, "agent", "list").get("agents")
    except RuntimeError:
        return None
    return {"spaces": len(listed(spaces)), "agents": [(one.get("agent"), one.get("agent_status"), wait_since(one))
                                                      for one in listed(agents) if isinstance(one, dict)]}


def run_names(found, held):
    """The machines herdr is asked what runs on: those it keeps (HELD) that nothing keeps away."""
    return [one["name"] for one in found["machines"] if not one["why"] and (held or {}).get(one["name"])]


def runs_on(call, names):
    """On a job's thread: what runs on each of NAMES, herdr asked about AT_ONCE at a time; where herdr told."""
    with concurrent.futures.ThreadPoolExecutor(AT_ONCE) as pool:
        found = dict(zip(names, pool.map(lambda name: machine_runs(call, name), names)))
    return {name: runs for name, runs in found.items() if runs}


def tree_spec(found, t, runs, held, icons, now):
    """How the machines connect, as the preview tab shows it: core's graph of FOUND (seen()'s) in T's words, with what
    RUNS there and the machines herdr keeps (HELD), drawn by layers.py as a tree (ICONS: the font's marks)."""
    return preview.machines_spec(tree_rows(graph(found, t, runs, held, now), icons=icons, now=now))


def machines_tree(folder, herdr, icons, beside=None, now=time.time):
    """On a job's thread: the tree g shows, read afresh as the view reads it (the sidebar's More › Machines graph):
    the look, herdr's machines and what runs there, then tree_spec()."""
    answer = read_machines(folder, beside or BESIDE, herdr)
    runs = runs_on(herdr.call, run_names(answer["found"], answer["kept"]))
    return tree_spec(answer["found"], catalog(folder), runs, answer["kept"], icons, now())


# --- how it says it (core/machine_graph.py's words, the graph's too)

def actions(one):
    """The buttons a machine's properties offer, [(id, words)]: core's (machine_actions()), ⋯ after them where it has a
    menu (menu_actions())."""
    made = machine_actions(one)
    return [(act["id"], act["label"]) for act in made if not act["menu"]] + [("more", MORE)] * any(
        act["menu"] for act in made)


def updates_offered(one):
    """Whether machine ONE's properties offer Update… (its updates wait, a command installs them)."""
    return any(act["id"] == "update" for act in machine_actions(one))


def menu_actions(one):
    """What ⋯ offers of a machine, [(id, words)]: Set up again, Remove…, Look around from here…."""
    return [(act["id"], act["label"]) for act in machine_actions(one) if act["menu"]]


def in_tab(herdr, workspace, folder, name, argv):
    """ARGV in a new tab of WORKSPACE in FOLDER, labeled NAME, shown; its pane named, so the dock leaves it a plain
    terminal, which stays open once the command ends (its words to read)."""
    made = herdr.call("tab", "create", "--workspace", workspace, "--cwd", folder, "--label",
                      preview.label(name)[:40], "--no-focus")
    pane = made["root_pane"]["pane_id"]
    herdr.call("pane", "rename", pane, "machines")
    herdr.call("pane", "run", pane, shlex.join(argv))
    herdr.call("tab", "focus", made["tab"]["tab_id"])


class MachinesView(Loop):
    def __init__(self, terminal, herdr, state_dir, clock=time.monotonic, beside=None, now=time.time, context=None):
        super().__init__(terminal, herdr, state_dir, clock)
        self.beside, self.now = beside or BESIDE, now
        self.context = context or {}           # where it was opened: herdr's workspace, tab and folder then
        self.folder = package(self.beside)
        self.t = catalog(self.folder) if self.folder else None
        self.icons = icons_on(state_dir)
        self.clipboard = fileops.system_clipboard(sys.platform)
        self.found = self.herdr_kept = None    # core's look, checked; the machines herdr keeps (None: not told)
        self.runs = {}                         # what runs on each machine herdr keeps, as its list tells
        self.failed = None                     # why the last look gave nothing
        self.checking = self.logged = False    # Refresh's logins running; the look shown logged in (no polling then)
        self.asked = self.next_now = None      # the machine Check now looks at, while it does; one asked meanwhile
        self.unfolded = set()                  # the machines whose updates' names show whole
        self.read_at = clock()
        self.at = None                         # the stop the keys are on: ("machine", name) or ("add", network)
        self.button = 0                        # the chosen machine's button the keys are on
        self.menu = self.confirm = None        # ⋯'s menu (Menu, y, x); Remove's question (Confirm, name)
        self.said = None                       # what an action did, or why it did not: (words, failed)
        self.pointed = None
        self.top, self.height, self.count, self.reveal = 0, 1, 0, True   # reveal: the chosen row brought into view
        self.more_at = (TOP, INSET)            # under ⋯ as drawn last, and its right edge: where its menu opens
        self.ask()

    # --- reading

    def ask(self, login=False, now=None):
        """The networks looked at on a job's thread, with the machines herdr keeps (LOGIN: Refresh's, a login to each;
        NOW: Check now's machine, its updates asked of the network); once more when asked while that runs."""
        self.read_at = self.clock()
        if not self.folder:
            return
        if "look" in self.running:
            self.again.add("look")
            self.next_now = now or self.next_now
            return
        folder, beside, herdr, self.checking, self.asked = self.folder, self.beside, self.herdr, login, now
        self.job("look", lambda: read_machines(folder, beside, herdr, login, now), self.got)

    def got(self, answer):
        """A look's ANSWER shown; the chosen row brought into view by the first alone, so a minute's look never takes
        the list back from where the wheel left it."""
        self.checking, self.asked = False, None
        if answer:
            self.reveal = self.reveal or self.found is None
            self.found, self.herdr_kept, self.failed = answer["found"], answer["kept"], None
            self.logged = answer["login"]
            self.ask_runs()
        if "look" in self.again:
            self.again.discard("look")
            now, self.next_now = self.next_now, None
            self.ask(now=now)

    def ask_runs(self):
        """What runs on each machine herdr keeps that nothing keeps away, herdr asked about AT_ONCE at a time."""
        names, call = run_names(self.found, self.herdr_kept), self.herdr.call
        if names and "runs" not in self.running:
            self.job("runs", lambda: runs_on(call, names), lambda found: setattr(self, "runs", found))

    def collect(self):
        """A look that failed says so in the list's place (Refresh and Check now done with it); an action's failure
        under its buttons."""
        answered = super().collect()
        if self.error:
            if "look" not in self.running:
                self.checking, self.asked = False, None
            if self.found is None:
                self.failed = self.error
            else:
                self.said = (self.error, True)
            self.error = None
        return answered

    def stops(self):
        """The rows the keys step through, in order: each machine's, each network's machines to add."""
        found = []
        for group in grouped(self.found) if self.found else ():
            found += [("add", group["network"])] if group["offered"] else []
            found += [("machine", one["name"]) for one, _ in group["machines"]]
        return found

    def stop_at(self, stops):
        """The stop the keys are on: the one chosen, else the first machine's; a row to add (its questions start a
        flow) only once chosen with a key or a click; None for none."""
        return self.at if self.at in stops else next((stop for stop in stops if stop[0] == "machine"), None)

    def chosen(self):
        """The machine the keys are on; None on a row to add, or none."""
        at = self.stop_at(self.stops())
        return next((one for one in self.found["machines"] if at == ("machine", one["name"])), None) if at else None

    # --- what it does

    def handle(self, event):
        if isinstance(event, Focus):
            self.quit = self.quit or not event.gained          # a click outside: the pane clicked has the keys now
        elif isinstance(event, Key):
            self.key(event)
        elif isinstance(event, Mouse):
            target = self.canvas.hit(event.x, event.y) if self.canvas else None
            if event.kind == "move":
                self.pointed = target
                if self.menu:
                    self.menu[0].point(target)
            elif event.kind in ("wheel_up", "wheel_down"):
                self.scroll(3 if event.kind == "wheel_down" else -3)
            elif event.kind == "press" and event.button == 0:
                self.press(target)

    def key(self, key):
        if self.confirm:
            answer = self.confirm[0].handle(key)
            if answer is not None:
                self.answer(answer)
            return
        if self.menu:
            choice = self.menu[0].handle(key)
            if choice is not None:
                self.menu = None
                self.chose(choice)
            return
        name = key.char if key.name == "char" and not (key.ctrl or key.alt) else key.name
        stops, one = self.stops(), self.chosen()
        at = self.stop_at(stops)
        if name in ("esc", "q") or (key.name == "char" and key.ctrl and key.char == "c"):
            self.quit = True
        elif name in ("up", "down") and stops:
            now = stops.index(at) if at else -1                 # none yet: either key takes the first stop
            self.choose(stops[max(0, min(len(stops) - 1, now + (1 if name == "down" else -1)))])
        elif name in ("left", "right") and one:
            self.button = max(0, min(len(actions(one)) - 1, self.button + (1 if name == "right" else -1)))
        elif name == "enter" and one:
            self.act(actions(one)[min(self.button, len(actions(one)) - 1)][0], one)
        elif name == "enter" and at and at[0] == "add":
            self.add(at[1])
        elif name in ("s", "r", "u", GRAPH_KEY):
            self.hint(name)
        elif name in ("pageup", "pagedown"):
            self.scroll(self.height if name == "pagedown" else -self.height)
        elif name in ("home", "end"):
            self.scroll(self.count if name == "end" else -self.count)

    def choose(self, stop):
        self.at, self.button, self.said, self.reveal = stop, 0, None, True

    def scroll(self, rows):
        self.top = max(0, min(self.top + rows, self.count - self.height))

    def press(self, target):
        if self.menu:
            choice = self.menu[0].choices[int(target[5:])] if str(target).startswith("menu:") else None
            self.menu = None
            self.chose(choice)
            return
        if self.confirm:
            if target in ("confirm:yes", "confirm:no"):
                self.answer(target == "confirm:yes")
            return
        kind, value = target if isinstance(target, tuple) else (target, None)
        if kind == "close":
            self.quit = True
        elif kind == "machine":
            self.choose(("machine", value))
        elif kind == "add":
            self.choose(("add", value))
            self.add(value)
        elif kind == "hint":
            self.hint(value)
        elif kind == "packages":
            self.unfolded ^= {value}
        elif kind == "button" and self.chosen():
            self.button = next((n for n, (id, _) in enumerate(actions(self.chosen())) if id == value), 0)
            self.act(value, self.chosen())

    def chose(self, words):
        """⋯'s line WORDS chosen: its action done to the chosen machine (act())."""
        one = self.chosen()
        found = next((id for id, label in menu_actions(one) if label == words), None) if one else None
        if found:
            self.act(found, one)

    def hint(self, key):
        """What KEY does, from the keys or its hint at the foot: g the tree once there is a look, r Refresh (a login to
        each), s the chosen machine's Status, u its Update… where it offers one, Esc closes."""
        one = self.chosen()
        if key == GRAPH_KEY and self.found is not None:
            self.show_tree()
        elif key == "r" and not self.checking:
            self.ask(login=True)
        elif key == "s" and one:
            self.launch("status", one)
        elif key == "u" and one and updates_offered(one):
            self.launch("update", one)
        elif key == "Esc":
            self.quit = True

    def show_tree(self):
        """How the machines connect, as a tree in the preview tab of the workspace it was opened from (tree_spec() of
        the last look; a new tab laid out as the one it was opened in), then out of the way."""
        workspace = self.context.get("workspace_id") or os.environ.get("HERDR_WORKSPACE_ID")
        if not workspace:
            self.said = (NO_TAB, True)
            return
        spec = tree_spec(self.found, self.t, self.runs, self.herdr_kept, self.icons, self.now())
        place = self.context.get("workspace_cwd") or os.path.expanduser("~")
        herdr, state, tab = self.herdr, self.state_dir, self.context.get("tab_id")

        def lay_out(made):
            kinds = panels.present(herdr.call("pane", "list").get("panes") or []).get(tab)
            panes.bring(herdr.call, made, kinds or set(panels.KINDS), state)

        self.said = None
        self.job("tree", lambda: preview.open_preview(herdr, workspace, place, spec, state, lay_out, tab),
                 lambda _: setattr(self, "quit", True))

    def act(self, what, one):
        """WHAT done to machine ONE from its properties: ⋯'s menu, a look again, its command copied, Remove asked
        first, the others ./machines.sh in a terminal tab."""
        if what == "more":                              # under ⋯, its right edge with the button's
            menu, (y, right) = Menu([label for _, label in menu_actions(one)]), self.more_at
            self.menu = (menu, y, right - menu.width())
        elif what == "check":
            self.said = None
            self.ask()
        elif what == "now" and one["name"] not in (self.asked, self.next_now):
            self.said = None
            self.ask(now=one["name"])
        elif what == "copy":
            words = first_command(one["why"])
            if words and not self.clipboard(words):        # no clipboard program: the terminal's own
                self.term.write("\x1b]52;c;" + base64.b64encode(words.encode("utf-8")).decode("ascii") + "\x07")
            self.said = (COPIED, False)
        elif what == "remove":
            self.confirm = (Confirm(f"Take {one['name']} off the list, and herdr-fold off it?", "Remove"),
                            one["name"])
        else:
            self.launch(what, one)

    def answer(self, yes):
        _, name = self.confirm
        self.confirm = None
        one = next((one for one in (self.found or {}).get("machines", ()) if one["name"] == name), None)
        if yes and one:
            self.launch("remove", one)

    def launch(self, what, one):
        """./machines.sh WHAT for machine ONE in a terminal tab on this Mac, its questions and fingerprints there."""
        if one and name_ok(one["name"]):
            self.in_tab(f"{TABS[what]} {one['name']}",
                        ["/bin/bash", os.path.join(self.folder, "machines.sh"), COMMANDS[what], one["name"]])

    def add(self, network):
        """A network's machines to add, asked about by ./machines.sh new NETWORK in a terminal tab, then those taken
        set up, as the app's row does."""
        if network in ("tailscale", "netbird"):
            self.in_tab(self.t(f"machines.network_{network}"),
                        ["/bin/bash", os.path.join(self.folder, "machines.sh"), "new", network])

    def in_tab(self, name, argv):
        workspace = os.environ.get("HERDR_WORKSPACE_ID")
        if not workspace:
            self.said = (NO_TAB, True)
            return
        herdr, folder = self.herdr, self.folder
        self.said = None
        self.job(f"tab-{argv[2]}", lambda: in_tab(herdr, workspace, folder, name, argv),
                 lambda _: setattr(self, "said", (OPENED, False)))

    # --- the loop's

    def tick(self):
        """The networks looked at again when due (not over a Refresh's logins, as the app's); the spinner's next frame
        while the first look runs."""
        if self.folder and self.clock() >= self.read_at + POLL and not self.confirm and not self.logged:
            self.ask()
        return bool(self.folder) and self.found is None and not self.failed

    def deadlines(self):
        spin = [self.clock() + SPIN] if self.folder and self.found is None and not self.failed else []
        return spin + [self.read_at + POLL]

    # --- drawing

    def draw(self):
        cells, rows = self.term.size()
        canvas = Canvas(cells, rows)
        corner, lit = cells - CLOSE_CELLS, self.pointed == "close"
        canvas.put(0, corner, f" {glyphs(self.icons)['close']} ", Style(fg="text" if lit else "subtext",
                                                                        bg="hover" if lit else None))
        canvas.region(0, corner, cells, "close")
        asked = self.confirm_canvas(cells, rows) if self.confirm else None
        lines = self.lines(cells)
        self.count, self.height = len(lines), max(1, rows - TOP - (asked.height + 1 if asked else 1))
        at = next((n for n, line in enumerate(lines) if getattr(line, "chosen", False)), None)
        if self.reveal and at is not None:               # the chosen row in view, its properties as far as they fit
            self.top, self.reveal = min(at, max(0, self.count - self.height)), False
        self.scroll(0)
        for n, line in enumerate(lines[self.top:self.top + self.height]):
            if getattr(line, "band", None):
                canvas.band(TOP + n, line.band)
            line.draw(canvas, TOP + n)
            if getattr(line, "more", None) is not None:
                self.more_at = (TOP + n + 1, line.more)
        if asked:
            y = rows - asked.height
            canvas.put(y - 1, INSET, "─" * (cells - 2 * INSET), Style(fg="muted"))
            canvas.paste(asked, y, 0)
        else:
            self.foot(canvas, rows - 1)
        if self.menu:
            menu, y, x = self.menu
            y, x, wide = menu.at(y, x, cells, TOP, rows, INSET)
            menu.draw(canvas, y, x, wide)
        self.canvas = canvas
        self.term.write(self.renderer.frame(canvas))
        self.term.flush()

    def foot(self, canvas, y):
        """Its keys at its foot, each the key bold and its word, a click doing it (hint()): g Graph once there is a
        look, r Refresh (Checking… while it runs), s Status while a machine is chosen, u Update while it offers one,
        Esc; one it cannot do muted."""
        x, one = INSET, self.chosen()
        for key, words in HINTS:
            able = {GRAPH_KEY: self.found is not None, "s": one is not None, "u": bool(one) and updates_offered(one),
                    "r": bool(self.folder) and not self.checking}.get(key, True)
            words = CHECKING if key == "r" and self.checking else words
            lit, start = able and self.pointed == ("hint", key), x
            x = canvas.put(y, x, key, Style(fg="text" if able else "muted", bold=able))
            if words:
                x = canvas.put(y, x + 1, words, Style(fg="text" if lit else "subtext" if able else "muted"))
            if able:
                canvas.region(y, start, x, ("hint", key))
            x += 3

    def confirm_canvas(self, cells, rows):
        """Remove's question with its two buttons, as the sidebar asks before something cannot be undone."""
        part = Canvas(cells, rows)
        used = self.confirm[0].draw(part, 0, 0, cells)
        made = Canvas(cells, used)
        made.paste(part)
        made.regions = [region for region in part.regions if region[0] < used]
        return made

    @staticmethod
    def words_row(cells, words, role, x=INSET):
        row = Row()
        row.put(x, truncate(words, cells - x - INSET), Style(fg=role))
        return row

    def lines(self, cells):
        """The networks' heads, each one's machines and what it offers to add, the chosen machine's properties under
        them; before a look, what stands in its place."""
        if not self.folder:
            return [self.words_row(cells, NO_PACKAGE, "muted")]
        if self.found is None:
            if self.failed:
                return [self.words_row(cells, f"{FAILED}: {self.failed}", "deleted")]
            return [self.words_row(cells, f"{SPINNER[int(self.clock() / SPIN) % len(SPINNER)]} {LOADING}", "muted")]
        groups = grouped(self.found)
        empty = [] if self.found["machines"] else [self.words_row(cells, self.t("machines.empty"), "muted")]
        if not groups:
            return empty + [self.words_row(cells, ADD_ONE, "muted")]
        stops, end, one = self.stops(), cells - CONTENT, self.chosen()
        at = self.stop_at(stops)
        x = INSET + 1 + len(after(self.icons))          # under a head's name: its machines' dots
        rows = [found for group in groups for found in group["machines"]]
        rights = {found["name"]: right_words(found, self.runs.get(found["name"]), self.now()) for found, _ in rows}
        signs = {found["name"]: None if found["why"] else update_sign(found) for found, _ in rows}
        system = max([width(found["os"]) for found, _ in rows] + [0])
        widest = max([width(words) + (width(signs[name][0]) + 2 if signs[name] else 0)
                      for name, (words, _) in rights.items()] + [0])
        natural = max([x + 4 * depth + 2 + width(found["name"]) for found, depth in rows] + [0]) + 2
        column = max(x + 4, min(natural, end - widest - 2 - system))     # the systems' column, the same for all
        lines = empty
        for group in groups:
            lines.append(self.head(group, x, end))
            if group["offered"]:
                lines.append(self.add_row(group, x, cells, at))
            elif not group["machines"]:
                lines.append(self.words_row(cells, BY_ADDRESS, "muted", x))
            for found, depth in group["machines"]:
                lines.append(self.machine_row(found, depth, x, column, end, cells, rights[found["name"]],
                                              at == ("machine", found["name"]), signs[found["name"]]))
        if one:
            lines += [Row()] + self.properties(one, x, end, cells)
        elif self.said:
            lines += [Row(), self.words_row(cells, self.said[0], "deleted" if self.said[1] else "muted")]
        return lines

    def head(self, group, x, end):
        """A network's head: its mark in its color, its name bold (dimmed while off), its state, its machines' count
        (none with none of its own)."""
        row, kind, net = Row(), group["network"], group["net"]
        mark = network_mark(kind, self.icons) if kind else None
        if mark:
            row.put(INSET, mark[0], Style(fg=mark[1]))
        said = state_words(kind, net, self.t) if kind else None
        quiet = net.get("installed") is False or net.get("state") == "off"
        at = row.put(x, self.t(f"machines.network_{kind}") if kind else OTHER, Style(fg="muted" if quiet else "text",
                                                                                     bold=True))
        if said:
            row.put(at + 2, said[0], Style(fg=ROLES[said[1]]))
        if group["machines"]:
            row.right(end, str(len(group["machines"])), Style(fg="muted"))
        return row

    def add_row(self, group, x, cells, at):
        """A network's machines to add, a stop: Enter or a click asks about each in a terminal tab."""
        row, stop = Row(), ("add", group["network"])
        row.chosen = at == stop
        row.band = bg = "selection" if row.chosen else "hover" if self.pointed == stop else None
        row.put(x, truncate("+ " + to_add(group["network"], len(group["offered"]), self.t), cells - x - CONTENT),
                Style(fg="muted_row" if bg else "muted", bg=bg))
        row.regions.append((0, cells, stop))
        return row

    def machine_row(self, one, depth, x, column, end, cells, right, chosen, sign=None):
        """A machine's row: └ behind another, its dot (● green, ○ away), its name, its system in one column for all,
        at its right its state or the way to it, its updates' SIGN before that (restart red, 4 updates muted); on its
        highlight while chosen, a cell in from each side."""
        row = Row()
        row.chosen = chosen
        row.band = bg = "selection" if chosen else "hover" if self.pointed == ("machine", one["name"]) else None
        faint, away, dot = "muted_row" if bg else "muted", bool(one["why"]), x + 4 * depth
        if depth:
            row.put(dot - 2, "└", Style(fg=faint, bg=bg))
        row.put(dot, "○" if away else "●", Style(fg=faint if away else "added", bg=bg))
        row.put(dot + 2, truncate(one["name"], max(1, column - 2 - dot - 2)), Style(fg=faint if away else "text",
                                                                                     bg=bg))
        row.put(column, one["os"], Style(fg=faint, bg=bg))
        words, tone = right
        row.right(end, words, Style(fg=faint if tone == "muted" else ROLES[tone], bg=bg))
        if sign:
            row.right(end - width(words) - 2 * bool(words), sign[0], Style(
                fg=faint if sign[1] == "muted" else ROLES[sign[1]], bg=bg))
        row.regions.append((0, cells, ("machine", one["name"])))
        return row

    def properties(self, one, x, end, cells):
        """ONE's properties under the list (core's machine_properties(), the graph's inspector's too), label left and
        value right in aligned columns: why it is away, its address or routes, user, network, the way behind another,
        key, when seen, what runs; its buttons."""
        props, value = machine_properties(one, self.found, self.t, self.runs, self.herdr_kept, self.now()), x + LABEL
        head = Row()
        head.put(INSET, truncate(one["name"], end - INSET - 16), Style(fg="text", bold=True))
        if props["state"]:
            head.right(end, props["state"]["text"], Style(fg=ROLES[props["state"]["tone"]]))
        lines = [head]
        for parts in props["why"]:
            if len(parts) == 1:
                words, tone = parts[0]
                for start, stop in wrap(words, max(1, end - x)) or [(0, 0)]:
                    lines.append(self.words_row(cells, words[start:stop].rstrip(), ROLES[tone], x))
            else:
                lines.append(self.property_row("", parts, [], None, x, x, end))
        if props["why"]:
            lines.append(Row())
        folded = props["packages"] or {}
        for n, (label, parts, right, mark) in enumerate(props["lines"]):
            if n == folded.get("at"):
                lines += self.packages_rows(one["name"], parts, folded["names"], value, end, cells)
            else:
                lines.append(self.property_row(label, parts, right, mark, x, value, end))
        lines.append(self.buttons(one, x, cells))
        if self.said:
            lines.append(self.words_row(cells, self.said[0], "deleted" if self.said[1] else "muted", x))
        return lines

    def packages_rows(self, name, parts, names, value, end, cells):
        """The names of machine NAME's updates under its Updates line: folded, its chevron and the first of them (core's
        PARTS: openssl, libssl3t64 and 21 more); unfolded, every one of NAMES, wrapped. A click folds or unfolds."""
        unfolded = name in self.unfolded
        glyph = glyphs(self.icons)["open" if unfolded else "closed"]
        words = ", ".join(names)
        pieces = [[words[start:stop].strip(), "text"] for start, stop in wrap(words, max(1, end - value - 2))] \
            if unfolded else None
        rows = []
        for n, shown in enumerate([[piece] for piece in pieces] if unfolded else [parts]):
            row = self.property_row("", shown, [], None, value + 2, value + 2, end)
            if not n:
                row.put(value, glyph, Style(fg="muted"))
            row.regions.append((0, cells, ("packages", name)))
            rows.append(row)
        return rows

    def property_row(self, label, parts, right, mark, x, value, end):
        """A property's row: its label, a route's network mark (MARK None: no mark's column), its words from VALUE on,
        what it says at its right (in use, standby)."""
        row, at = Row(), value
        if label:
            row.put(x, label, Style(fg="muted"))
        if mark is not None:
            glyph = network_mark(mark, self.icons)
            if glyph:
                row.put(value, glyph[0], Style(fg=glyph[1]))
            at = value + 1 + len(after(self.icons))
        for words, tone in parts:
            at = row.put(at, truncate(words, max(0, end - at)), Style(fg=ROLES[tone]))
        at = end - sum(width(words) for words, _ in right)
        for words, tone in right:
            at = row.put(at, words, Style(fg=ROLES[tone]))
        return row

    def buttons(self, one, x, cells):
        """Its buttons: the first the one Enter presses (the accent), the one the keys or the mouse are on lit."""
        row, at = Row(), x
        for n, (id, words) in enumerate(actions(one)):
            words = CHECKING if id == "now" and one["name"] in (self.asked, self.next_now) else words
            lit = n and (n == self.button or self.pointed == ("button", id))
            style = MAIN_BUTTON if not n else Style(
                fg="text" if lit else "subtext", bg="hover" if lit else "input")
            if id == "more":
                row.more = at + width(words) + 2
            row.put(at, f" {words} ", style)
            row.regions.append((at, at + width(words) + 2, ("button", id)))
            at += width(words) + 3
        return row


def main():
    try:
        context = json.loads(os.environ.get("HERDR_PLUGIN_CONTEXT_JSON") or "{}")
    except ValueError:
        context = {}
    state = theme.plugin_state()
    if os.name == "nt":
        from keys_windows import WindowsTerminal as Terminal
    else:
        from keys_unix import UnixTerminal as Terminal
    MachinesView(Terminal(), preview.Herdr(), state, context=context if isinstance(context, dict) else {}).run()


if __name__ == "__main__":
    main()
