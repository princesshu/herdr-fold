"""The left bar: Spaces and Sessions in a pane of its own left of every tab's agent, as herdr's own bar shows them: open
the names, folded a rail of each space's letter on its color, as the app's; its fold button at the top, as the dock's.
The same in every tab (leftbar.py). Usage: spaces_view.py"""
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
import locks  # noqa: E402
import panels  # noqa: E402
import paste  # noqa: E402
import stack  # noqa: E402
import theme  # noqa: E402
import wire  # noqa: E402
from herdr_cli import Herdr, title_of  # noqa: E402
from icons import MARK_TEXT, MARKS, glyphs  # noqa: E402
from loop import Loop  # noqa: E402
from screen import BAND, CONTENT, INSET, Canvas, Style, icons_on, truncate, width  # noqa: E402
from vt import Focus, Key, Mouse, Resize  # noqa: E402
from widgets import Confirm, Heading, Menu, draw_tip  # noqa: E402
from words import counted  # noqa: E402

SPACES, SESSIONS, NEW = "Spaces", "Sessions", "+"
OPEN, FOLD = "»", "«"         # at the left: » opens the rail, « folds the bar to it, the dock's the other way
HEAD, LIST = 1, 3             # the head's row, the list's first
NAME = CONTENT + 2            # where a name starts, its state's mark two cells before it
RAIL = stack.ROW + 3          # the first mark's row on the rail, the next ones three rows on: the dock's rail's own
FOOT = 3                      # the foot's rows: the menu's word, a blank row above and under it
NO_CHATS = "No chats in this space"
MENU, RELOAD = "Menu", "Reload config"          # herdr's own: its bar, put away, had it at its foot
CLIENTS = {"Settings": "settings", "Keybinds": "help", "Detach": "detach"}     # that menu's others: a key's alone
CHAT = "has_session"          # the token AI Sessions gives an agent's pane that holds a chat
# what changes what is shown, as herdr's socket names it; a pane.updated is an agent's state or its chat's name
EVENTS = ("workspace.created", "workspace.closed", "workspace.renamed", "workspace.moved", "workspace.reordered",
          "workspace.updated", "workspace.metadata_updated", "workspace.focused", "tab.focused", "pane.focused",
          "pane.updated", "pane.agent_detected", "pane.closed", "pane.exited", "pane.moved")
GAP = (0.2, 2.0)              # seconds between two looks at most, while herdr tells of changes: in front, behind
IDLE, AGAIN = 30.0, 2.0       # seconds to a look nothing asked for; to a new line to herdr once one broke
GROUND = "bar"                # its background: herdr's own bar's
MACHINES = 60.0               # seconds between two looks for a machine saved meanwhile (then herdr's own bar is back)
POLL = 5.0                    # seconds between two looks for a new theme, a new version
TIP_DELAY = 0.5
STILL = 3.0                   # seconds a mark stays lit after the mouse's last move: herdr tells no pane it left it
KEYS = {"w": -1, "s": 1}      # as herdr's own list has them, ↑ and ↓ too (config/herdr/config.toml)
MOVES = {"Move up": -1, "Move down": 2}        # herdr puts a space before the one at the index, itself counted
CLOSE = "Close space…"
LOCKS = {"Lock": True, "Unlock": False}         # nothing can be pasted into a locked space (paste.py)
REST, LIT = 0.82, 0.35        # how far a mark's color goes toward the background: at rest, under the mouse or the keys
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


def space_lines(space):
    """SPACE's lines as herdr's own bar has them: its name with its agent's wait at the right; its repository where
    that is named apart, deleted where its folder is gone; its branch, the commits to push and to pull by it. Each
    line's pieces [(text, role)], its first the name."""
    said = space.get("tokens") or {}
    lines = [[(space.get("label") or "", "text")] + ([(said["waiting"], "modified")] if said.get("waiting") else [])]
    second = [(said[name], role) for name, role in (("repo", "text"), ("folder", "deleted")) if said.get(name)]
    third = [(said[name], role) for name, role in (("repo_branch", "muted"), ("repo_ahead", "added"),
                                                   ("repo_behind", "deleted")) if said.get(name)]
    return lines + [line for line in (second, third) if line]


class SpacesView(Loop):
    def __init__(self, terminal, herdr, state_dir, clock=time.monotonic, pane=None):
        super().__init__(terminal, herdr, state_dir, clock)
        self.pane = pane or os.environ.get("HERDR_PANE_ID")
        self.held = leftbar.kept(state_dir)               # folded or open, and how wide, as every tab's
        self.seen = None                                  # this tab's bar as it last settled
        self.spaces, self.sessions = [], []               # herdr's workspaces, this space's agents' panes with a chat
        self.space = self.tab = None                      # this tab's own, the space lit
        self.beside = None                                # the tab's pane that had the keys last: they go back to it
        self.front, self.stale = True, True
        self.looked = clock() - IDLE
        self.machines_at = clock() + MACHINES
        self.marks_kept, self.marks = column.kept(state_dir).get("marks"), {}
        self.folders, self.locked = {}, self.locks_kept()  # each space's folder; the locks, None where none counts
        self.working = None                               # this space's agents at work as it last looked
        self.icons = icons_on(state_dir)
        self.top = {"spaces": 0, "sessions": 0, "rail": 0}        # each list's first row in sight
        self.places = {}                                  # each list's rows on screen, for the wheel
        self.at = None                                    # what the keys are on, once ↑ or ↓ was pressed
        self.pointed = self.menu = self.confirm = self.tip = None
        self.moved = 0.0                                  # when the mouse last moved over the bar
        self.listening = False

    # --- what it reads

    def listen(self):
        """herdr's own word of each change, on a thread of its own as long as the bar runs: a look for each."""
        self.listening = True
        threading.Thread(target=self.hear, name="spaces-events", daemon=True).start()

    def hear(self):
        asked = {"id": "left", "method": "events.subscribe",
                 "params": {"subscriptions": [{"type": name} for name in EVENTS]}}
        while not self.quit:
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as line:
                    line.connect(wire.socket_path())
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
        """herdr's workspaces and the panes with a chat, asked on a job's thread."""
        self.looked, self.stale = self.clock(), False
        if "look" in self.running:
            self.stale = True
            return

        def work():
            return (column.call("workspace.list", {}).get("workspaces") or [],
                    column.call("pane.list", {}).get("panes") or [])
        self.job("look", work, self.got)

    @staticmethod
    def locks_kept():
        return locks.kept()["locked"] if paste.guards() else None

    def shut(self, space):
        """Whether SPACE (its id) is locked."""
        return bool(self.locked) and locks.is_locked(self.locked, None, self.folders.get(space))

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
        self.sessions = [pane for pane in panes if pane.get("agent") and pane.get("workspace_id") == self.space
                         and CHAT in (pane.get("tokens") or {})]
        front = next((one for one in spaces if one.get("focused")), {})
        was, self.front = self.front, front.get("workspace_id") == self.space and front.get("active_tab_id") == self.tab
        self.folders, self.locked = wire.project_folders(panes), self.locks_kept()
        self.follow_work(panes, was and self.front)
        labels = [one.get("label") or "" for one in spaces if one.get("label") != leftbar.PLACEHOLDER]
        kept = self.marks_kept if isinstance(self.marks_kept, dict) else {}
        self.marks = colored(labels, kept)
        if self.marks != kept and self.front:            # every tab's the same: one writes them
            self.marks_kept = self.marks
            column.keep(self.state_dir, {"marks": self.marks})

    def follow_work(self, panes, seen):
        """An agent of this space gone to work while it was in front (SEEN): what was written to it, so a paste here
        asks nothing."""
        now = {pane["pane_id"] for pane in panes
               if pane.get("workspace_id") == self.space and pane.get("agent_status") == "working"}
        fresh = now - self.working if self.working is not None else ()
        self.working = now
        if fresh and seen and self.locked is not None:
            paste.wrote(self.state_dir, self.space, min(fresh))

    def look_machines(self):
        """A machine saved in herdr since: its spaces show in herdr's own bar alone, so that comes back (fold_spaces.py,
        which closes every left bar, this one too)."""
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
                    subprocess.Popen([sys.executable, "-B", leftbar.SETTLER, "settle"], stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            self.job("machines", work, then)

    # --- the loop's

    def tick(self):
        now, changed = self.clock(), False
        if not self.listening:
            self.listen()
            self.resized()
        if now >= self.next_poll:
            self.next_poll = now + POLL
            changed, held = self.follow(now), (self.locked, self.icons)
            self.locked, self.icons = self.locks_kept(), icons_on(self.state_dir)      # locked elsewhere, or in the app
            changed = changed or (self.locked, self.icons) != held
        if now >= self.due():
            self.look()
        if now >= self.machines_at:
            self.look_machines()
        if self.tip and not self.tip[-1] and now >= self.tip[4]:
            changed, self.tip = True, (*self.tip[:5], True)
        if self.pointed and now >= self.moved + STILL:
            changed, self.pointed, self.tip = True, None, None
        return changed

    def due(self):
        return self.looked + (GAP[0 if self.front else 1] if self.stale else IDLE)

    def deadlines(self):
        return ([self.next_poll, self.machines_at, self.due()] + ([self.moved + STILL] if self.pointed else [])
                + ([self.tip[4]] if self.tip and not self.tip[-1] else []))

    def resized(self):
        """The pane changed size: dragged, or its window or the right column changed (leftbar.settle())."""
        self.held = leftbar.kept(self.state_dir)
        if not self.pane:
            return
        if "bar" in self.running:
            self.again.add("bar")
            return
        state_dir, pane, seen = self.state_dir, self.pane, self.seen

        def then(bar):
            self.seen, self.held = bar or seen, leftbar.kept(state_dir)
            if "bar" in self.again:
                self.again.discard("bar")
                self.resized()
        self.job("bar", lambda: leftbar.settle(state_dir, pane, seen), then)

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
                self.menu = self.confirm = self.at = None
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
                    self.tip = (words, event.x, self.under(target, event.y), target, self.clock() + TIP_DELAY, False)
        elif event.rows:
            name = next((name for name, (first, end) in self.places.items() if first <= event.y < end), None)
            if name:
                self.top[name] = max(0, self.top[name] + event.rows)
        elif event.kind == "press":
            if self.menu or self.confirm:
                self.answer(target)
            elif event.button == 2:
                self.open_menu(target, event)
            elif event.button == 0 and target:
                self.press(target)

    def key(self, key):
        if self.confirm:
            self.settle_confirm(self.confirm[0].handle(key))
        elif self.menu:
            choice = self.menu[0].handle(key)
            if choice is not None:
                self.choose(choice)
        elif key.name in ("up", "down") or key.char in KEYS:
            step = KEYS.get(key.char) or (1 if key.name == "down" else -1)
            order = [("space", one["workspace_id"]) for one in self.spaces]
            order += [("session", one["pane_id"]) for one in self.sessions] if not self.railed() else []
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

    def answer(self, target):
        """A press with a menu or a question open: its line or button TARGET, else it goes."""
        name, _, which = target.partition(":") if isinstance(target, str) else ("", "", "")
        if self.confirm:
            self.settle_confirm(which == "yes" if name == "confirm" else False)
        else:
            self.choose(self.menu[0].choices[int(which)] if name == "menu" else "cancel")

    def press(self, target):
        """A click, or Enter: a space or a session shown, New space, the bar folded or opened, herdr's menu: what only
        its own window can do (CLIENTS) as the keys that do it."""
        if target == "fold":
            self.fold(not self.railed())
        elif target == "herdr":
            menu = Menu([RELOAD, None, *(Heading(words, note=leftbar.chord(name), head=True)
                                         for words, name in CLIENTS.items())])
            self.menu = (menu, self.canvas.height - FOOT, self.canvas.width - BAND - menu.width(), None)
        elif target == "new":                             # as herdr's own New: its folder picker opens in it (Spaces)
            self.ask("workspace.create", focus=True)
        elif target[0] == "space":
            self.ask("workspace.focus", workspace_id=target[1])
        elif target[0] == "session":
            self.ask("agent.focus", target=target[1])

    def ask(self, method, **params):
        def work():
            self.back()
            return column.call(method, params)
        self.job(method, work)

    def back(self):
        """The keys to the tab's pane that had them before the bar, which a click or Ctrl+B, w gave them: on a return
        to the tab they are the agent's."""
        if self.beside:
            try:
                column.call("pane.focus", {"pane_id": self.beside})
            except OSError:
                pass                                      # closed meanwhile

    def fold(self, rail):
        """The bar a rail (RAIL) or open, in every tab: this one's drawn so at once, its cells and the others' next."""
        state_dir, pane = self.state_dir, self.pane
        self.held = {**self.held, "rail": rail}
        self.job("fold", lambda: (self.back(), leftbar.fold(state_dir, rail, pane)),
                 lambda _: setattr(self, "held", leftbar.kept(state_dir)))

    def open_menu(self, target, event):
        """A right click on a space: its place in the list, Lock and Close; on home and root, which stay first, Lock
        alone. On the rail, too narrow to ask before it closes one, the place in short, and Lock."""
        if not isinstance(target, tuple) or target[0] != "space":
            return
        at = next((n for n, one in enumerate(self.spaces) if one["workspace_id"] == target[1]), None)
        if at is None:
            return
        own, first = (self.spaces[n].get("label") in OWN_PLACES for n in (at, 0))
        moves = [name for name, step in MOVES.items() if not own and first <= at + step <= len(self.spaces)]
        lock = [name for name, on in LOCKS.items() if self.locked is not None and self.folders.get(target[1])
                and on != self.shut(target[1])]
        rest = lock if own or self.railed() else lock + [CLOSE]
        if self.railed():
            moves = [name.split()[-1].capitalize() for name in moves]
        choices = moves + [None] * bool(moves and rest) + rest
        if choices:
            self.menu = (Menu(choices), event.y, event.x, target[1])

    def choose(self, choice):
        _menu, _y, _x, space = self.menu
        self.menu = None
        if choice == RELOAD:
            self.ask("server.reload_config")
        at = next((n for n, one in enumerate(self.spaces) if one["workspace_id"] == space), None)
        if at is None:
            return
        step = next((step for name, step in MOVES.items() if name.lower().endswith(choice.lower())), None)
        if step:
            self.ask("workspace.move", workspace_id=space, insert_index=at + step)
        elif choice in LOCKS:
            folder = self.folders.get(space)
            self.job("lock", lambda: (locks.lock(None, folder, LOCKS[choice]), self.back())[0],
                     lambda held: setattr(self, "locked", held["locked"]))
        elif choice == CLOSE:
            one = self.spaces[at]
            asked = f"Close {one['label']} and its {counted(one['tab_count'], 'tab')}?"
            self.confirm = (Confirm(asked, "Close"), space)

    def settle_confirm(self, answer):
        if answer is not None:
            space, self.confirm = self.confirm[1], None
            if answer:
                self.ask("workspace.close", workspace_id=space)

    def tip_for(self, target):
        """What TARGET says under the mouse: on the rail the name its letter stands for, with its agent's wait."""
        if target == "fold":
            return "Open Spaces" if self.railed() else "Fold to letters"
        if target == "new":
            return "New space"
        if self.railed() and isinstance(target, tuple):
            one = next((one for one in self.spaces if one["workspace_id"] == target[1]), None)
            return one and " · ".join(filter(None, (one["label"], self.shut(target[1]) and "locked",
                                                    (one.get("tokens") or {}).get("waiting"))))
        return None

    def under(self, target, y):
        """The row a tip of TARGET, pointed at on row Y, goes under: its last, on the rail its half row's."""
        return max((row for row, _x0, _x1, one in self.canvas.regions if one == target), default=y)

    # --- drawing

    def railed(self):
        """Whether it draws the rail: folded, or its pane not opened to its cells yet."""
        return self.held["rail"] or self.term.size()[0] < leftbar.LEAST

    def draw(self):
        cells, rows = self.term.size()
        canvas = Canvas(cells, rows)
        self.places = {}
        if self.railed():
            self.draw_rail(canvas)
        else:
            self.draw_open(canvas)
        if self.error:
            canvas.put(rows - 1, INSET, truncate(self.error, cells - 2 * INSET), Style(fg="deleted"))
        if self.confirm:
            self.draw_confirm(canvas)
        elif self.menu:
            menu, y, x, _space = self.menu
            menu.draw(canvas, *menu.at(y, x, cells, 0, rows))
        elif self.tip and self.tip[-1]:
            words, x, y, _target, *_ = self.tip
            if self.railed():                             # under its mark's half row, on the marks' column
                draw_tip(canvas, words, stack.rail_column(cells), y, middle=True, breaks=" /-")
            else:
                draw_tip(canvas, words, x, y, INSET)
        canvas.ground(GROUND)
        self.canvas = canvas
        self.term.write(self.renderer.frame(canvas))
        self.term.flush()

    def draw_confirm(self, canvas):
        part = Canvas(canvas.width, min(canvas.height, 8))
        high = self.confirm[0].draw(part, 1, BAND, canvas.width - 2 * BAND)
        for y in range(high + 2):
            part.tint(y, 0, part.width, "panel")
        top = max(0, (canvas.height - high) // 3)
        for y in range(min(high + 2, part.height)):
            canvas.rows[top + y] = part.rows[y]
        canvas.regions += [(y + top, x0, x1, target) for y, x0, x1, target in part.regions]

    def draw_open(self, canvas):
        """Spaces under its head and its buttons, this space's Sessions under a line in the lower half, as in herdr's
        own bar, herdr's menu at the foot; more spaces than fit over the line take what the sessions leave."""
        cells, foot = canvas.width, canvas.height - FOOT
        canvas.put(HEAD, CONTENT, SPACES, Style(fg="text", bold=True))
        fold = stack.corner(cells) + stack.ICON_BUTTON // 2
        for x, glyph, target in ((fold, FOLD, "fold"), (fold - stack.ICON_BUTTON, NEW, "new")):
            stack.head_button(canvas, HEAD, x, glyph, target, self.pointed == target)
        spaces = self.blocks([(("space", one["workspace_id"]), one.get("agent_status"), space_lines(one))
                              for one in self.spaces])
        sessions = self.blocks([(("session", one["pane_id"]), one.get("agent_status"),
                                 [[(title_of(one) or one["agent"], "text")],
                                  [(one["agent_status"], theme.mark(one["agent_status"])[1]), ("·", "muted"),
                                   (one["agent"], "muted")]]) for one in self.sessions])
        under = LIST + 1                                  # its line, a blank row, its head, a blank row
        line = max(canvas.height // 2, min(LIST + len(spaces) + 1, foot - under - max(1, len(sessions))))
        self.draw_list(canvas, "spaces", LIST, max(0, line - 1 - LIST), spaces)
        canvas.put(line, 0, "─" * cells, Style(fg="guide"))
        canvas.put(line + 2, CONTENT, SESSIONS, Style(fg="text", bold=True))
        self.draw_list(canvas, "sessions", line + under, max(0, foot - line - under), sessions)
        if not sessions:
            canvas.put(line + under, CONTENT, truncate(NO_CHATS, cells - 2 * CONTENT), Style(fg="muted"))
        x = cells - CONTENT - width(MENU)                 # at the right, as the waits end
        canvas.put(foot + 1, x, MENU, Style(fg="text" if self.pointed == "herdr" else "subtext"))
        for row in range(foot, canvas.height):
            canvas.region(row, x - CONTENT, cells, "herdr")

    @staticmethod
    def blocks(found):
        """FOUND's (target, state, lines) as the list's rows: each line with its place in its block."""
        return [(target, state if n == 0 else None, line, n) for target, state, lines in found
                for n, line in enumerate(lines)]

    def draw_list(self, canvas, name, first, high, rows):
        """ROWS (blocks()) from row FIRST in HIGH rows, turned to where the wheel, or the keys' one, has them: the tab's
        own space and chat on the selection, the one under the mouse or the keys on the hover, a cell in from the
        sides."""
        own = {("space", self.space)} | {("session", one["pane_id"]) for one in self.sessions
                                         if one.get("tab_id") == self.tab}
        self.places[name] = (first, first + high)
        at = next((n for n, row in enumerate(rows) if row[0] == self.at), None)
        if at is not None and not self.top[name] <= at < self.top[name] + high:
            self.top[name] = at
        self.top[name] = max(0, min(self.top[name], len(rows) - high))
        end = canvas.width - CONTENT
        for y, row in enumerate(rows[self.top[name]:self.top[name] + high], first):
            target, state, line, n = row
            bg = ("selection" if target in own else
                  "hover" if target in (self.pointed, self.at) else None)
            if bg:
                canvas.band(y, bg)
            canvas.region(y, 0, canvas.width, target)
            tone = lambda role: "muted_row" if bg and role == "muted" else role             # noqa: B023, E731
            if n == 0:
                shut = target[0] == "space" and self.shut(target[1])
                mark, role = (glyphs(self.icons)["lock"], "muted") if shut else theme.mark(state)
                canvas.put(y, CONTENT, mark, Style(fg=tone(role), bg=bg))
                (text, role), *after = line
                role = tone("muted") if shut and target not in own else role
                wait = after[0] if after else None
                room = end - NAME - (width(wait[0]) + 2 if wait else 0)
                canvas.put(y, NAME, truncate(text, max(1, room)), Style(fg=role, bg=bg, bold=True))
                if wait:
                    canvas.put(y, end - width(wait[0]), wait[0], Style(fg=wait[1], bg=bg))
                continue
            x = NAME
            for k, (text, role) in enumerate(line):      # what follows the first keeps its room: ↑2 beside a branch
                kept = sum(width(more) + 1 for more, _ in line[k + 1:])
                x = canvas.put(y, x, truncate(text, max(1, end - x - kept)), Style(fg=tone(role), bg=bg)) + 1

    def draw_rail(self, canvas):
        """Folded: » at the top as the dock's «, then each space's letter on a square of its color, three rows apart as
        the dock's rail's icons: this tab's in full color, the others faint, stronger under the mouse or the keys, a
        locked one's gray, its lock beside the letter; + last."""
        x, cells = stack.rail_column(canvas.width), canvas.width
        first, end = stack.block(x, cells)
        stack.head_button(canvas, stack.ROW, x, OPEN, "fold", self.pointed == "fold", True)
        room = max(1, (canvas.height - RAIL + 1) // 3)
        items = [*self.spaces, None]
        self.top["rail"] = max(0, min(self.top["rail"], len(items) - room))
        self.places["rail"] = (RAIL - 1, canvas.height)
        for n, one in enumerate(items[self.top["rail"]:self.top["rail"] + room]):
            y = RAIL + 3 * n
            target = ("space", one["workspace_id"]) if one else "new"
            lit = target in (self.pointed, self.at)
            if one:
                label = one.get("label") or ""
                color = MARKS[self.marks.get(label) or next(iter(MARKS))]
                own, shut = one["workspace_id"] == self.space, self.shut(one["workspace_id"])
                if shut and not own:
                    bg, style = "hover" if lit else "input", "text" if lit else "muted"
                else:
                    bg = color if own else self.renderer.theme.paler(color, LIT if lit else REST)
                    style = MARK_TEXT if own or lit else "text"
                stack.hover(canvas, (y,), first, end, bg)
                style = Style(fg=style, bg=bg, bold=own)
                canvas.put(y, x - shut, letter(label), style)
                if shut:
                    canvas.put(y, x + 1, glyphs(self.icons)["lock"], style)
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
