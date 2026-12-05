"""Waiting for you in herdr's popup (Cmd+Shift+A, More's Waiting for you…), as navigation.html's TUI frames: every
agent waiting on you here and on the machines herdr keeps, by core/words.py's one rule, the blocked first, the oldest
first; Enter or a click goes to one; each machine's rows come with its answer. Usage: waiting_view.py [--open]"""
import os
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview  # noqa: E402
import theme  # noqa: E402
from agent_setup import KNOWN  # noqa: E402
from chat_list import mark  # noqa: E402
from icons import glyphs  # noqa: E402
from loop import Loop  # noqa: E402
from machine_graph import clean, listed  # noqa: E402
from machines_view import kept  # noqa: E402
from screen import BAND, Canvas, Style, icons_on, truncate, width  # noqa: E402
from settings import CLOSE_CELLS, CLOSE_TIP, RIGHT, TIP_DELAY  # noqa: E402
from vt import Focus, Key, Mouse  # noqa: E402
from words import GENERIC_TITLES, WAIT, WAITING, wait_order, wait_since, waited, why_waits, why_words  # noqa: E402

LINE = f"{WAITING['title']}…"  # the sidebar's More line that opens it, first of herdr-fold's windows (every machine)
PANE = ("plugin", "pane", "open", "--plugin", "herdr-fold.sidebar", "--entrypoint", "waiting", "--focus")
LOCAL, REMOTE = 5.0, 60.0     # seconds between two looks while open: this computer's herdr, the machines' (a login)
TOP = 1                       # the first agent's row: the close button's row above it
MARK, NAME = 2, 4             # an agent's state mark, its title (and under it why it waits, where, on which machine)
GO = ("Enter", "Go to agent")  # its foot: the key and its word, a click doing it; then Esc


def open_popup(call):
    """The popup opened over the space in front (More's line, Cmd+Shift+A's action), as Settings opens."""
    return call(*PANE)


# --- what it reads

def title_of(pane):
    """A waiting agent's chat's name as its PANE (herdr's) tells it: its label (AI Sessions names it after the chat),
    else its terminal's title; None for a fresh agent's (the agent's key, GENERIC_TITLES), its agent's name standing
    there instead."""
    for told in (pane.get("label"), pane.get("terminal_title_stripped")):
        said = clean(told).strip() if isinstance(told, str) else ""
        if said and said.lower() not in GENERIC_TITLES and said != pane.get("agent"):
            return said
    return None


def machine_waits(call, machine=None):
    """On a job's thread: the agents waiting on you on MACHINE (None: this computer), as its herdr lists its panes (each
    one's agent, its state, its AI Sessions' token: since when) and their workspaces; None where herdr cannot tell."""
    on = ("--machine", machine) if machine else ()
    try:
        panes = call(*on, "pane", "list").get("panes")
        spaces = call(*on, "workspace", "list").get("workspaces")
    except RuntimeError:
        return None
    names = {one.get("workspace_id"): clean(one.get("label") or "") for one in listed(spaces) if isinstance(one, dict)}
    found = []
    for one in (one for one in listed(panes) if isinstance(one, dict) and isinstance(one.get("agent"), str)):
        since, status = wait_since(one), one.get("agent_status")
        why = why_waits(status, since)
        if why and isinstance(one.get("pane_id"), str):
            found.append({"machine": machine, "pane": one["pane_id"], "agent": clean(one["agent"], 32),
                          "state": status, "why": why, "since": since, "title": title_of(one),
                          "space": names.get(one.get("workspace_id")) or ""})
    return found


def ordered(found):
    """FOUND ({machine: its agents waiting}) in one list: the blocked first, then the done and the unread, each the
    oldest wait first (core's wait_order)."""
    return sorted((one for rows in found.values() for one in rows),
                  key=lambda one: wait_order(one["why"], one["since"]))


def agent_name(one):
    return KNOWN.get(one["agent"], {}).get("name") or one["agent"]


class WaitingView(Loop):
    def __init__(self, terminal, herdr, state_dir, clock=time.monotonic, now=time.time):
        super().__init__(terminal, herdr, state_dir, clock)
        self.now = now
        self.icons = icons_on(state_dir)
        self.found = {}                   # each machine's agents waiting on you (None: this computer), as last told
        self.asked = {"here": False, "machines": False}       # whether each has answered once
        self.here_at = self.machines_at = clock()
        self.at = 0                       # the agent the keys are on, its place in the list
        self.key = None                   # (machine, pane) of it: the keys stay on their agent, gone the next
        self.top = 0                      # the first agent in sight
        self.pointed = None
        self.over, self.tip = None, False     # since when the mouse rests on the close button; its tip drawn
        self.look_here()
        self.look_machines()

    # --- reading

    def look_here(self):
        """This computer's agents waiting, asked on a job's thread."""
        self.here_at = self.clock()
        if "here" not in self.running:
            call = self.herdr.call
            self.job("here", lambda: machine_waits(call), lambda rows: self.got(None, rows))

    def look_machines(self):
        """The machines herdr keeps (enabled) asked on a job's thread, then each one's agents on one of its own."""
        self.machines_at = self.clock()
        if "machines" not in self.running:
            herdr = self.herdr
            self.job("machines", lambda: kept(herdr.text("machine", "list", "--json")) or {}, self.got_machines)

    def got_machines(self, held):
        self.asked["machines"] = True
        names = [name for name, on in held.items() if on]
        for gone in [name for name in self.found if name and name not in names]:
            del self.found[gone]
        call = self.herdr.call
        for name in names:
            if f"machine:{name}" not in self.running:
                self.job(f"machine:{name}", lambda name=name: machine_waits(call, name),
                         lambda rows, name=name: self.got(name, rows))

    def got(self, machine, rows):
        """MACHINE's agents waiting (None: herdr could not tell, the machine's left out), the keys kept on theirs."""
        if machine is None:
            self.asked["here"] = True
        if rows is None:
            self.found.pop(machine, None)
        else:
            self.found[machine] = rows
        self.keep_keys()

    def keep_keys(self):
        shown = self.rows()
        keys = [(one["machine"], one["pane"]) for one in shown]
        self.at = keys.index(self.key) if self.key in keys else min(self.at, max(0, len(shown) - 1))
        self.key = keys[self.at] if shown else None

    def rows(self):
        return ordered(self.found)

    # --- what it does

    def handle(self, event):
        if isinstance(event, Focus):
            self.quit = self.quit or not event.gained          # a click outside: the pane clicked has the keys now
        elif isinstance(event, Key):
            self.key_pressed(event)
        elif isinstance(event, Mouse):
            target = self.canvas.hit(event.x, event.y) if self.canvas else None
            if event.kind == "move":
                if (target == "close") != (self.pointed == "close"):
                    self.over, self.tip = (self.clock() if target == "close" else None), False
                self.pointed = target
            elif event.kind in ("wheel_up", "wheel_down"):
                self.top = max(0, self.top + (1 if event.kind == "wheel_down" else -1))
            elif event.kind == "press" and event.button == 0 and target:
                self.press(target)

    def key_pressed(self, key):
        shown = self.rows()
        if key.name == "esc" or (key.name == "char" and (key.char == "q" or key.ctrl and key.char == "c")):
            self.quit = True
        elif key.name in ("up", "down") and shown:          # the list's ends hold
            self.choose(max(0, min(len(shown) - 1, self.at + (1 if key.name == "down" else -1))))
        elif key.name == "enter" and shown:
            self.go(shown[self.at])

    def choose(self, n):
        shown = self.rows()
        self.at, self.key = n, (shown[n]["machine"], shown[n]["pane"])

    def press(self, target):
        shown = self.rows()
        if target in ("close", ("hint", "esc")):
            self.quit = True
        elif target == ("hint", "enter") and shown:
            self.go(shown[self.at])
        elif isinstance(target, tuple) and target[0] == "row" and target[1] < len(shown):
            self.go(shown[target[1]])

    def go(self, one):
        """ONE's agent shown, its workspace, tab and pane (herdr's agent focus, on its machine: a done one is seen
        then), and the popup gone."""
        on = ("--machine", one["machine"]) if one["machine"] else ()
        call = self.herdr.call
        self.job("go", lambda: call(*on, "agent", "focus", one["pane"]), lambda _: setattr(self, "quit", True))

    # --- the loop's

    def tick(self):
        """This computer looked at again every LOCAL seconds, the machines every REMOTE; the close button's tip."""
        now = self.clock()
        if now >= self.here_at + LOCAL:
            self.look_here()
        if now >= self.machines_at + REMOTE:
            self.look_machines()
        due = self.over is not None and not self.tip and now >= self.over + TIP_DELAY
        self.tip = self.tip or due
        return due

    def deadlines(self):
        tip = [self.over + TIP_DELAY] if self.over is not None and not self.tip else []
        return tip + [self.here_at + LOCAL, self.machines_at + REMOTE]

    # --- drawing

    def draw(self):
        cells, rows = self.term.size()
        canvas, corner = Canvas(cells, rows), cells - RIGHT - CLOSE_CELLS
        lit = self.pointed == "close"
        canvas.put(0, corner, f" {glyphs(self.icons)['close']} ", Style(fg="text" if lit else "subtext",
                                                                        bg="hover" if lit else None))
        canvas.region(0, corner, corner + CLOSE_CELLS, "close")
        shown, now = self.rows(), self.now()
        seen = max(1, (rows - TOP - 1) // 2)               # agents in sight, two rows each, over the foot
        self.top = max(0, min(self.top, len(shown) - seen))
        if self.at < self.top or self.at >= self.top + seen:
            self.top = max(0, min(self.at, len(shown) - seen))
        if not shown:
            said = self.error or (WAITING["none"] if self.asked["here"] else "")
            canvas.put(TOP, MARK, truncate(said, cells - MARK - BAND - RIGHT), Style(fg="muted"))
        names = [agent_name(one) for one in shown if one["title"]]
        columns = (max(map(width, names), default=0), max((width(self.wait(one, now)) for one in shown), default=0))
        for n, one in enumerate(shown[self.top:self.top + seen]):
            self.draw_row(canvas, TOP + 2 * n, self.top + n, one, columns, now)
        if self.error and shown:                      # going to one failed: herdr's words where its keys were
            canvas.put(rows - 1, BAND, truncate(self.error, cells - 2 * BAND), Style(fg="deleted"))
        else:
            self.foot(canvas, rows - 1, bool(shown))
        if self.tip:                                  # under the button at its right edge, as Settings' tip
            words = f" {CLOSE_TIP} "
            canvas.put(TOP, corner + CLOSE_CELLS - len(words), words, Style(fg="text", bg="selection"))
        self.canvas = canvas
        self.term.write(self.renderer.frame(canvas))
        self.term.flush()

    @staticmethod
    def wait(one, now):
        """How long ONE waits, as a Space row says it; the word alone where no one told since when."""
        return WAIT["word"] if one["since"] is None else waited(now - one["since"])

    def draw_row(self, canvas, y, index, one, columns, now):
        """Agent ONE on rows Y and Y+1, as herdr's Agents panel has one: its state's mark, its chat's name (none: the
        agent's), the agent's column (COLUMNS: its and the waits' cells), how long in yellow; under it why it waits,
        where, on which machine, muted. The keys' row on the selection, the mouse's on the hover, a cell in."""
        cells, (agent, longest) = canvas.width, columns
        bg = "selection" if index == self.at else "hover" if self.pointed == ("row", index) else None
        faint = "muted_row" if bg else "muted"
        for row in (y, y + 1):
            if bg:
                canvas.put(row, BAND, " " * (cells - BAND - RIGHT), Style(bg=bg))
            canvas.region(row, 0, cells, ("row", index))
        glyph, role = mark(one["state"])
        canvas.put(y, MARK, glyph, Style(fg=role, bg=bg))
        wait, end = self.wait(one, now), cells - BAND - RIGHT
        canvas.put(y, end - width(wait), wait, Style(fg="modified", bg=bg))
        start = end - longest - 2 - agent
        if one["title"]:
            name = agent_name(one)
            canvas.put(y, start + agent - width(name), name, Style(fg=faint, bg=bg))
        title = one["title"] or agent_name(one)
        canvas.put(y, NAME, truncate(title, max(1, start - 2 - NAME)), Style(fg="text", bg=bg))
        where = why_words(one["why"], one["space"], one["machine"])
        canvas.put(y + 1, NAME, truncate(where, max(1, end - NAME)), Style(fg=faint, bg=bg))

    def foot(self, canvas, y, able):
        """Its keys at its foot, each the key bold and its word, a click doing it: Enter Go to agent (muted with none
        waiting), Esc."""
        x = BAND
        for key, words in (GO, ("Esc", "")):
            on, start = able or key == "Esc", x
            lit = on and self.pointed == ("hint", key.lower())
            x = canvas.put(y, x, key, Style(fg="text" if on else "muted", bold=on))
            if words:
                x = canvas.put(y, x + 1, words, Style(fg="text" if lit else "subtext" if on else "muted"))
            if on:
                canvas.region(y, start, x, ("hint", key.lower()))
            x += 3


def main():
    herdr = preview.Herdr()
    if sys.argv[1:] == ["--open"]:                  # Cmd+Shift+A's action: the popup over the space in front
        try:
            return open_popup(herdr.call)
        except RuntimeError as err:                 # another popup open: herdr's own words
            sys.exit(str(err))
    if os.name == "nt":
        from keys_windows import WindowsTerminal as Terminal
    else:
        from keys_unix import UnixTerminal as Terminal
    WaitingView(Terminal(), herdr, theme.plugin_state()).run()


if __name__ == "__main__":
    main()
