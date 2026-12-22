"""The left rail: herdr's own bar folded (Cmd+B), each space its letter on its color, as the app's, in a pane left of
the agent (leftbar.py); » at its top, as the dock's rail's «, opens herdr's bar again. Usage: spaces_view.py"""
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import column  # noqa: E402
import leftbar  # noqa: E402
import panels  # noqa: E402
import stack  # noqa: E402
import theme  # noqa: E402
from herdr_cli import Herdr  # noqa: E402
from icons import MARK_TEXT, MARKS  # noqa: E402
from loop import Loop  # noqa: E402
from screen import Canvas, Style, truncate  # noqa: E402
from vt import Focus, Key, Mouse, Resize  # noqa: E402
from widgets import Menu, draw_tip  # noqa: E402

OPEN, NEW = "»", "+"
FIRST = stack.ROW + 3         # the first mark's row, the next ones three rows on: the dock's rail's own
GROUND = "bar"                # its background: herdr's own bar's
# what changes what is shown, as herdr's socket names it
EVENTS = ("workspace.created", "workspace.closed", "workspace.renamed", "workspace.moved", "workspace.reordered",
          "workspace.updated", "workspace.metadata_updated", "workspace.focused", "tab.focused", "pane.focused")
GAP = (0.2, 2.0)              # seconds between two looks at most, while herdr tells of changes: in front, behind
IDLE, AGAIN = 30.0, 2.0       # seconds to a look nothing asked for; to a new line to herdr once one broke
MACHINES = 60.0               # seconds between two looks for a machine saved meanwhile (then herdr's own bar is back)
POLL = 5.0                    # seconds between two looks for a new theme, a new version
TIP_DELAY = 0.5
STILL = 3.0                   # seconds a mark stays lit after the mouse's last move: herdr tells no pane it left it
KEYS = {"w": -1, "s": 1}      # as herdr's own list has them, ↑ and ↓ too (config/herdr/config.toml)
MOVES = {"Up": -1, "Down": 2}         # herdr puts a space before the one at the index, itself counted
FOLDER = os.path.join(HERE, "..", "..", "fold_spaces.py")
OWN_PLACES = {"home": "~", "root": "/"}         # a machine's own places' letters, as the app's
DRIVE = re.compile(r"[A-Za-z]:")


def letter(label):
    """The letter a space named LABEL shows on the rail."""
    return OWN_PLACES.get(label) or label[:1].upper() or "?"


def colored(labels, kept):
    """The mark's color (MARKS) of each space of LABELS, in the list's order, by the app's rule (logic.js's
    spaceColors): a machine's own places the first; a project the one KEPT, else the one fewest use."""
    own, *others = MARKS
    found = {name: kept[name] for name in labels if kept.get(name) in others}
    for name in labels:
        if name in OWN_PLACES or DRIVE.fullmatch(name):
            found[name] = own
        elif name not in found:
            uses = list(found.values())
            found[name] = min(others, key=uses.count)
    return found


class SpacesView(Loop):
    def __init__(self, terminal, herdr, state_dir, clock=time.monotonic, pane=None):
        super().__init__(terminal, herdr, state_dir, clock)
        self.pane = pane or os.environ.get("HERDR_PANE_ID")
        self.spaces = []                                  # herdr's workspaces
        self.space = self.tab = None                      # this tab's own, the space lit
        self.beside = None                                # the tab's pane that had the keys last: they go back to it
        self.front, self.stale = True, True
        self.looked = clock() - IDLE
        self.machines_at = clock() + MACHINES
        self.marks_kept, self.marks = column.kept(state_dir).get("marks"), {}
        self.top = 0                                      # the first of them in sight
        self.at = None                                    # what the keys are on, once ↑ or ↓ was pressed
        self.pointed = self.menu = None
        self.tip = None                                   # what the mouse is on says: (words, row, when due, shown)
        self.moved = 0.0                                  # when the mouse last moved over the rail
        self.listening = False

    # --- what it reads

    def listen(self):
        """herdr's own word of each change, on a thread of its own as long as the rail runs: a look for each."""
        self.listening = True
        threading.Thread(target=self.hear, name="spaces-events", daemon=True).start()

    def hear(self):
        asked = {"id": "left", "method": "events.subscribe",
                 "params": {"subscriptions": [{"type": name} for name in EVENTS]}}
        while not self.quit:
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as line:
                    line.connect(column.socket_path())
                    line.sendall((json.dumps(asked) + "\n").encode())
                    for told in line.makefile("rb"):
                        self.answers.put(("told", self.told, told, None))
                        self.term.wake()
            except OSError:
                pass                                      # herdr stopping, or too old for it: the idle looks stay
            time.sleep(AGAIN)

    def told(self, line):
        """On the main thread: one of herdr's events: looked at soon, at once where this tab comes to the front."""
        try:
            data = json.loads(line).get("data") or {}
        except (ValueError, AttributeError):
            return
        self.stale = True
        if data.get("type") in ("workspace_focused", "tab_focused"):
            self.front = data.get("workspace_id") == self.space or data.get("tab_id") == self.tab

    def look(self):
        """herdr's workspaces and its panes, asked on a job's thread."""
        self.looked, self.stale = self.clock(), False
        if "look" in self.running:
            self.stale = True
            return

        def work():
            return (column.call("workspace.list", {}).get("workspaces") or [],
                    column.call("pane.list", {}).get("panes") or [])
        self.job("look", work, self.got)

    def got(self, found):
        self.error = None
        spaces, panes = found
        mine = next((pane for pane in panes if pane.get("pane_id") == self.pane), {})
        self.space, self.tab = mine.get("workspace_id"), mine.get("tab_id")
        self.spaces = spaces
        others = [pane for pane in panes if pane.get("tab_id") == self.tab and pane is not mine]
        last = [pane for pane in others if pane.get("focused")] or \
            [pane for pane in others if pane["pane_id"] == self.beside] or \
            [pane for pane in others if pane.get("label") not in panels.ALL]
        self.beside = last[0]["pane_id"] if last else None
        front = next((one for one in spaces if one.get("focused")), {})
        self.front = front.get("workspace_id") == self.space and front.get("active_tab_id") == self.tab
        labels = [one.get("label") or "" for one in spaces if one.get("label") != leftbar.PLACEHOLDER]
        kept = self.marks_kept if isinstance(self.marks_kept, dict) else {}
        self.marks = colored(labels, kept)
        if self.marks != kept and self.front:            # every tab's the same: one writes them
            self.marks_kept = self.marks
            column.keep(self.state_dir, {"marks": self.marks})

    def look_machines(self):
        """A machine saved in herdr since: its spaces show in herdr's own bar alone, so that comes back."""
        self.machines_at = self.clock() + MACHINES
        if self.front and "machines" not in self.running:
            herdr = self.herdr

            def work():
                try:
                    return bool(json.loads(herdr.text("machine", "list", "--json") or "[]"))
                except ValueError:
                    return False

            def then(some):
                if some:
                    self.herdrs_bar("settle")
            self.job("machines", work, then)

    @staticmethod
    def herdrs_bar(*how):
        """fold_spaces.py run HOW, on its own: it closes every rail, this one too."""
        subprocess.Popen([sys.executable, "-B", FOLDER, *how], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)

    # --- the loop's

    def tick(self):
        now, changed = self.clock(), False
        if not self.listening:
            self.listen()
            self.resized()
        if now >= self.next_poll:
            self.next_poll = now + POLL
            changed = self.follow(now)
        if now >= self.due():
            self.look()
        if now >= self.machines_at:
            self.look_machines()
        if self.tip and not self.tip[-1] and now >= self.tip[2]:
            changed, self.tip = True, (*self.tip[:3], True)
        if self.pointed and now >= self.moved + STILL:
            changed, self.pointed, self.tip = True, None, None
        return changed

    def due(self):
        return self.looked + (GAP[0 if self.front else 1] if self.stale else IDLE)

    def deadlines(self):
        return ([self.next_poll, self.machines_at, self.due()] + ([self.moved + STILL] if self.pointed else [])
                + ([self.tip[2]] if self.tip and not self.tip[-1] else []))

    def resized(self):
        """The pane changed size: the rail set to its cells again (leftbar.settle())."""
        if "bar" in self.running:
            self.again.add("bar")
        elif self.pane:
            self.job("bar", lambda: leftbar.settle(self.pane), self.settled)

    def settled(self, _):
        if "bar" in self.again:
            self.again.discard("bar")
            self.resized()

    # --- what it does

    def handle(self, event):
        if not (isinstance(event, Mouse) and event.kind == "move"):
            self.tip = None
        if isinstance(event, Resize):
            self.renderer.reset()
            self.pointed = None
            self.resized()
        elif isinstance(event, Focus):
            if not event.gained:
                self.menu = self.at = None
        elif isinstance(event, Key):
            self.key(event)
        elif isinstance(event, Mouse):
            self.mouse(event)

    def mouse(self, event):
        target = self.canvas.hit(event.x, event.y) if self.canvas else None
        if event.kind == "move":
            self.moved = self.clock()
            if self.menu:
                self.menu[0].point(target)
            if target != self.pointed:
                self.pointed, self.tip = target, None
                words = self.tip_for(target)
                if words:
                    self.tip = (words, self.under(target, event.y), self.clock() + TIP_DELAY, False)
        elif event.rows:
            self.top = max(0, self.top + event.rows)
        elif event.kind == "press":
            if self.menu:
                line = target.partition("menu:")[2] if isinstance(target, str) else ""
                self.choose(self.menu[0].choices[int(line)] if line else None)
            elif event.button == 2:
                self.open_menu(target, event)
            elif event.button == 0 and target:
                self.press(target)

    def key(self, key):
        if self.menu:
            choice = self.menu[0].handle(key)
            if choice is not None:
                self.choose(choice)
        elif key.name in ("up", "down") or key.char in KEYS:
            step = KEYS.get(key.char) or (1 if key.name == "down" else -1)
            order = [("space", one["workspace_id"]) for one in self.spaces]
            if order:
                now = self.at if self.at in order else ("space", self.space)
                at = order.index(now) if now in order else 0
                self.at = order[max(0, min(len(order) - 1, at + step))]
        elif key.name == "enter" and self.at:
            self.press(self.at)
        elif key.char.isdecimal() and 0 < int(key.char) <= len(self.spaces):
            self.press(("space", self.spaces[int(key.char) - 1]["workspace_id"]))
        elif key.name == "esc":
            self.at = None
            self.job("back", self.back)

    def press(self, target):
        """A click, or Enter: a space shown, New space, herdr's own bar opened again."""
        if target == "open":
            self.herdrs_bar()
        elif target == "new":                             # as herdr's own New: its folder picker opens in it (Spaces)
            self.ask("workspace.create", focus=True)
        else:
            self.ask("workspace.focus", workspace_id=target[1])

    def ask(self, method, **params):
        def work():
            self.back()
            return column.call(method, params)
        self.job(method, work)

    def back(self):
        """The keys to the tab's pane that had them before the rail, which a click or Ctrl+B, w gave them: on a return
        to the tab they are the agent's."""
        if self.beside:
            try:
                column.call("pane.focus", {"pane_id": self.beside})
            except OSError:
                pass                                      # closed meanwhile

    def open_menu(self, target, event):
        """A right click on a space: its place in the list, home staying first (Close asks first: herdr's own bar)."""
        if not isinstance(target, tuple) or target[0] != "space":
            return
        at = next((n for n, one in enumerate(self.spaces) if one["workspace_id"] == target[1]), None)
        if at is None or self.spaces[at].get("label") in OWN_PLACES:
            return
        first = int(self.spaces[0].get("label") in OWN_PLACES)
        moves = [name for name, step in MOVES.items() if first <= at + step <= len(self.spaces)]
        if moves:
            self.menu = (Menu(moves), event.y, event.x, target[1])

    def choose(self, choice):
        _menu, _y, _x, space = self.menu
        self.menu = None
        at = next((n for n, one in enumerate(self.spaces) if one["workspace_id"] == space), None)
        if at is not None and choice in MOVES:
            self.ask("workspace.move", workspace_id=space, insert_index=at + MOVES[choice])

    def tip_for(self, target):
        """What TARGET says under the mouse: a space the name its letter stands for, with its agent's wait."""
        if target == "open":
            return "Open Spaces"
        if target == "new":
            return "New space"
        if isinstance(target, tuple):
            one = next((one for one in self.spaces if one["workspace_id"] == target[1]), None)
            return one and " · ".join(filter(None, (one["label"], (one.get("tokens") or {}).get("waiting"))))
        return None

    def under(self, target, y):
        """The row a tip of TARGET, pointed at on row Y, goes under: its half row's."""
        return max((row for row, _x0, _x1, one in self.canvas.regions if one == target), default=y)

    # --- drawing

    def draw(self):
        cells, rows = self.term.size()
        canvas = Canvas(cells, rows)
        self.draw_rail(canvas)
        if self.error:
            canvas.put(rows - 1, 0, truncate(self.error, cells), Style(fg="deleted"))
        if self.menu:
            menu, y, x, _space = self.menu
            menu.draw(canvas, *menu.at(y, x, cells, 0, rows))
        elif self.tip and self.tip[-1]:                   # under its mark's half row, on the marks' column
            draw_tip(canvas, self.tip[0], stack.rail_column(cells), self.tip[1], middle=True, breaks=" /-")
        canvas.ground(GROUND)
        self.canvas = canvas
        self.term.write(self.renderer.frame(canvas))
        self.term.flush()

    def draw_rail(self, canvas):
        """» at the top as the dock's «, then each space's letter on a square of its color, three rows apart as the
        dock's rail's icons, paler but under the mouse or the keys; this tab's on the selection; + last."""
        x, cells = stack.rail_column(canvas.width), canvas.width
        first, end = stack.block(x, cells)
        stack.head_button(canvas, stack.ROW, x, OPEN, "open", self.pointed == "open", True)
        room = max(1, (canvas.height - FIRST + 1) // 3)
        items = [*self.spaces, None]
        self.top = max(0, min(self.top, len(items) - room))
        for n, one in enumerate(items[self.top:self.top + room]):
            y = FIRST + 3 * n
            target = ("space", one["workspace_id"]) if one else "new"
            lit = target in (self.pointed, self.at)
            if one:
                label = one.get("label") or ""
                color = MARKS[self.marks.get(label) or next(iter(MARKS))]
                own = one["workspace_id"] == self.space and not lit
                bg = "selection" if own else color if lit else self.renderer.theme.paler(color)
                stack.hover(canvas, (y,), first, end, bg)
                canvas.put(y, x, letter(label), Style(fg="text" if own else MARK_TEXT, bg=bg, bold=True))
            else:
                canvas.put(y, x, NEW, Style(fg="text" if lit else "subtext"))
            for row in (y - 1, y + 1, y):
                canvas.region(row, 0, cells, target)


def main():
    from keys_unix import UnixTerminal
    if SpacesView(UnixTerminal(), Herdr(), theme.plugin_state()).run():       # a new version: it, in this pane
        os.execv(sys.executable, [sys.executable, "-B", os.path.abspath(__file__)])


if __name__ == "__main__":
    main()
