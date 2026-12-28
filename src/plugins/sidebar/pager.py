"""The sidebar's pager: a file or a pipeline's output in color, with less's keys, or an image or a PDF drawn; q or Esc
closes the preview tab. It runs the pipeline itself so the keys stay the terminal's, and lets only colors through (no
cursor moves, titles or clipboard). Usage: HERDR_FOLD_SPEC_FILE=PATH pager.py (preview.py writes each spec there)."""
import atexit
import base64
import functools
import json
import math
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import connectors  # noqa: E402
import filekinds  # noqa: E402
import git  # noqa: E402
import media  # noqa: E402
import panes  # noqa: E402
import preview  # noqa: E402
import runs  # noqa: E402
from preview import Herdr  # noqa: E402
from screen import CHOSEN_CHIP, MAIN_BUTTON, Style, char_width, width  # noqa: E402
from theme import Theme, plugin_state  # noqa: E402
from vt import WHEEL, Key, Mouse  # noqa: E402

# any escape sequence: CSI, OSC (ended by BEL or ST, or by the line), DCS SOS PM APC (ended by ST), or ESC and one more
ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|[PX^_][^\x1b]*(?:\x1b\\)?|.?)", re.S)
# delta's numbers before a line: the old file's, the new one's; no two parts of it can take the same blanks, so a line
# of a million of them is read as fast as any
NUMBERED = re.compile(r" *(?:(\d+) *)?⋮ *(?:(\d+) *)?│")
SGR = re.compile(r"\x1b\[[0-9;:]*m")
CONTROL = {chr(c) for c in [*range(32), *range(0x7f, 0xa0)]}
LIMIT = 8_000_000             # bytes read at most: a huge file or an endless command does not stall the pager
CONTEXT = 3                   # lines shown above the line the pager opens at, or a search hit
WATCH = 0.3                   # seconds between looks at the spec's file: a new spec there is shown
SIDE = 10                     # an SVG's or a page's code and picture: the least columns a side keeps (rows: a third)
VIEWS = ("code", "split", "picture")   # an SVG's or a page's views, in its status row's order; c turns to the next
CHANGE_HINT = "  n: next change"      # n's part of a status row, where a file shown whole has more than one
CLOSE = "Close Preview"                     # a right click's menu: the tab closed
BELOW = -1073741825           # a picture's z in the Kitty graphics protocol: under a cell with a background of its own
WAIT = 30                     # seconds a pipeline may run (gh asking GitHub, a program that never ends): then stopped
PICTURE = 4271                # the picture's id in the Kitty graphics protocol: one at a time
CELL, CELL_PX = 2.1, 16       # a cell's height by its width, and its width in pixels, where the terminal says neither
GAP = 1                       # rows between two of a PDF's pages
TOLD = 0.4                    # seconds a first draw waits for where a picture came from, so it is not drawn twice
WAVE = 5                      # rows of audio's waveform
BLOCKS = " ▁▂▃▄▅▆▇█"          # a cell's eighths, filled from its foot
RATIOS = ((1, 1), (4, 3), (3, 2), (16, 9), (21, 9), (5, 4), (2, 3), (3, 4), (9, 16), (4, 5))
FINDER = "Show in Finder"
AGAIN = "Ask for Another"
STEPS = tuple(level / 100 for level in media.ZOOMS)                # the zoom's levels + and − step through
LEVELS = (None, *(level / 100 for level in media.ZOOM_MENU))       # its level's popup and the right click's: Fit first
NEAR = 1e-3                   # two levels this close are one (a level the wheel reached)
SETTLE = 0.25                 # seconds a zoom or a move stays before the part in view is drawn sharp (the app's FIT)
NOTCH = 1.25                  # a Ctrl + wheel notch's zoom
# cells an arrow (h j k l) and a wheel's notch move a zoomed picture or a text: across, down
PAN, WHEELED = (2, 1), (6, 3)
SHARP_ENOUGH = 0.98           # a PNG this sharp of what the pane shows needs no sharper part
PAST = 0.25                   # of what shows, each side, a sharp part is drawn past it: a short move needs no new one
ZOOM_KEYS = {"+", "=", "-", "0", "1"}


def stop(proc):
    """PROC and whatever it started (its own session): a child of it may hold the output open."""
    try:
        if os.name == "nt":
            proc.kill()
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass


def read(spec):
    """At most LIMIT + 1 bytes: the pipeline's output (its errors too), what it gave within WAIT, or the file's, a plain
    file only (a pipe or a device may never end). A string is a failure, SPEC's own too. The pipeline's programs have
    no terminal to open (a repository's config could name /dev/tty for git to read the keys from)."""
    if spec.get("failure"):
        return spec["failure"]
    if not spec.get("pipeline"):
        try:
            fd = os.open(spec["file"], os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        except OSError as err:
            return str(err)
        with os.fdopen(fd, "rb") as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                return "not a plain file: a pipe or a device is not shown"
            return f.read(LIMIT + 1)
    procs, env = [], dict(os.environ, **(spec.get("env") or {}))
    timer = threading.Timer(WAIT, lambda: [stop(proc) for proc in procs])
    try:
        for argv in spec["pipeline"]:
            stdin = procs[-1].stdout if procs else subprocess.DEVNULL
            procs.append(subprocess.Popen(argv, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                          env=env, start_new_session=True))
            if stdin is not subprocess.DEVNULL:
                stdin.close()                       # the next command owns it now
        timer.start()
        return procs[-1].stdout.read(LIMIT + 1)
    except OSError as err:
        return f"cannot run {argv[0]}: {err}"
    finally:
        timer.cancel()
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdout.close()


def load(spec):
    """The lines to show — a line is what ends in a newline, as editors and git count, so the line a search found is
    the line shown; a cut ends with an ellipsis line."""
    data = read(spec)
    if isinstance(data, str):
        return [data]
    if not spec.get("pipeline") and b"\0" in data[:8192]:
        return ["binary file"]
    cut = len(data) > LIMIT
    if cut:
        data = data[:data.rfind(b"\n", 0, LIMIT) + 1]
    lines = [line.rstrip("\r") for line in data.decode("utf-8", "replace").expandtabs(4).split("\n")]
    if len(lines) > 1 and lines[-1] == "":
        lines.pop()
    return lines + ["…"] if cut else lines


def changes(lines):
    """Where each run of changed lines starts in LINES, a file's whole diff as delta numbers it (one of a line's two
    numbers missing) or as git has it (+ or - first, after the hunk's @@)."""
    found, before, body = [], False, False
    for n, line in enumerate(map(plain, lines)):
        numbers = NUMBERED.match(line)
        changed = bool(numbers) and not all(numbers.groups()) or body and line[:1] in ("+", "-")
        if changed and not before:
            found.append(n)
        before, body = changed, body or line.startswith("@@")
    return found


def plain(line):
    return "".join(ch for ch in ESCAPE.sub("", line) if ch not in CONTROL)


def shown(sgr):
    """SGR without 8, conceal: a file could hide a line from the preview with it. A color's own numbers (38;5;8, the
    r;g;b of 38;2) stay; nothing is left of one that only concealed."""
    params, kept, i = sgr[2:-1].split(";"), [], 0
    while i < len(params):
        size = 1
        if params[i] in ("38", "48", "58") and i + 1 < len(params):     # a color, its numbers after it
            size += {"5": 2, "2": 4}.get(params[i + 1], 1)
        part, i = params[i:i + size], i + size
        head = part[0].split(":")[0]
        if not (size == 1 and head.isdigit() and int(head) == 8):
            kept += part
    return f"\x1b[{';'.join(kept)}m" if kept else ""


KEY_HINT = re.compile(r"  \S: [^:]*$")    # a status row's last key hint, left out where the row has no room for it
SIDE_BY_SIDE, STACKED = "Side by side", "Stacked"     # a diff's two ways, its menu's words
TURN = {False: ("\ueb57", STACKED), True: ("\ueb56", SIDE_BY_SIDE)}     # the turn's glyph and word: where it goes
NAME = 8                     # cells a status row keeps for its file's name before the turn's word gives way


def look(colors):
    """The pager's colors from COLORS (a Theme), the sidebar's: its last row a badge, a chosen control a chosen chip, a
    menu's lit row the default button, faint words muted, dividers guides, a waveform and a menu's frame in the accent,
    the menu on the panel's fill (a picture lies under its own), the line a file was opened at on an input's."""
    reset = "\x1b[0m"
    return (colors.sgr(Style(fg="badge_text", bg="badge")), colors.sgr(CHOSEN_CHIP), colors.sgr(MAIN_BUTTON),
            colors.sgr(Style(fg="muted")), colors.sgr(Style(fg="guide")), colors.sgr(Style(fg="accent")),
            reset + colors.sgr(Style(fg="text", bg="panel")), reset + colors.sgr(Style(fg="accent", bg="panel")),
            colors.sgr(Style(bg="input")))


BAR, CHOSEN, LIT, FAINT, GUIDE, ACCENT, MENU, FRAME, MARKED = look(Theme.load())


def last_row(row, text):
    """TEXT as the pane's last ROW, on its colors (BAR)."""
    return f"\x1b[{row};1H\x1b[0m{BAR}{text}\x1b[0m"


def browse(path):
    """The right click's item that opens PATH as o does: in the browser, or in Preview (media.opener())."""
    return f"Open in {media.opener(path)}"


def browse_hint(path):
    """o's part of a status row, for PATH."""
    return f"  o: open in {media.opener(path).lower()}"


def shut(path):
    """PATH opened as o opens it: None, else what kept it shut (a file named like a clip that is none, media.clip())."""
    if media.open_in_browser(path):
        return None
    return "Not opened: it is not a clip a player plays" if media.opener(path) == "Player" else \
        "No browser to open it in"


def ratio(pixels):
    """A picture's shape: its aspect as people say it (16:9) where it is a usual one, else its pixels."""
    wide, tall = pixels
    return next((f"{a}:{b}" for a, b in RATIOS if tall and abs(wide / tall - a / b) < 0.02), f"{wide}×{tall}")


def length(seconds):
    """A clip's length: 5 s, 1:05."""
    seconds = round(seconds)
    return f"{seconds} s" if seconds < 60 else f"{seconds // 60}:{seconds % 60:02d}"


def ask_again(origin):
    """ORIGIN's request for another typed into the chat that made it (not sent: the TUI's way), that chat shown; what
    happened, in herdr's words where it refused."""
    herdr = Herdr()
    try:
        agents = herdr.call("agent", "list").get("agents") or []
        pane = next((one.get("pane_id") for one in agents
                     if (one.get("agent_session") or {}).get("value") == origin["session"]), None)
        if not pane:
            return f"“{origin['title']}” is not open: Chats opens it"
        herdr.call("pane", "send-text", pane, origin["again"])
        herdr.call("agent", "focus", pane)
    except RuntimeError as err:
        return str(err)
    return "Typed into its chat: Enter sends it"


def bar(status, cells, lead=""):
    """STATUS as the pane's last row, CELLS wide, after LEAD (its controls, kept whole): its key hints left out, the
    last first, then its end cut short; spaces fill it out, as a terminal clears the rest without the row's colors."""
    room = cells - width(plain(lead))
    hint = KEY_HINT.search(status)
    while hint and width(" " + status) > room:
        status = status[:hint.start()]
        hint = KEY_HINT.search(status)
    status = " " + status
    if width(status) > room:
        status = visible(status, room - 1) + "…" if room > 1 else ""
    status = visible(status, room)
    return lead + status + " " * (room - width(status))


def controls(groups, cells):
    """A status row's controls in CELLS: GROUPS of a key and its items (label, short label, chosen, action), the chosen
    one in the accent; the short labels where the long ones leave the file's name under NAME cells. Gives them as
    written, and each item's cells and action for a click."""
    for short in (False, True):
        out, spans, at = [], [], 0
        for key, items in groups:
            out.append(f" {FAINT}{key}{BAR}")
            at += 2
            for label, brief, chosen, action in items:
                text = f" {brief if short else label} "
                out.append(f"{CHOSEN}{text}\x1b[22m{BAR}" if chosen else text)
                spans.append((at, at + width(text), action))
                at += width(text)
        if cells - at - 1 >= NAME:
            break
    return "".join(out), spans


def edit(path):
    """e: PATH in the user's editor, in a tab of its own laid out as this one (preview.open_editor(); on a thread, as
    herdr's calls take a moment); once saved, the preview draws it again (main())."""
    workspace, argv = os.environ.get("HERDR_WORKSPACE_ID"), preview.editor()

    def work():
        herdr, root, state = Herdr(), os.getcwd(), plugin_state()
        try:
            preview.open_editor(herdr, workspace, root, path, argv, state, preview.as_tab(
                herdr, preview.this_tab(herdr), root, path, state, panes.bring))
        except RuntimeError:
            pass                                    # herdr said no: the preview stays as it is
    if workspace and argv:
        threading.Thread(target=work, daemon=True).start()


def turn(stacking):
    """The status row's turn, after v: its glyph and word say where it goes."""
    glyph, word = TURN[stacking]
    return "v", [(f"{glyph} {word}", glyph, False, "turn")]


def clicked(event, row, spans):
    """The action of the status row's control EVENT presses (ROW: that row, SPANS: its controls' cells); else None."""
    if isinstance(event, Mouse) and event.kind == "press" and event.button == 0 and event.y == row:
        return next((action for first, last, action in spans if first <= event.x < last), None)
    return None


def visible(line, cells, skip=0):
    """LINE cut to CELLS columns from its SKIP-th on (scrolled sideways): its colors kept, every other escape sequence
    and control character dropped; a wide character SKIP cuts is a space."""
    out, used, pos = [], -skip, 0
    while pos < len(line):
        m = ESCAPE.match(line, pos)
        if m:
            if SGR.fullmatch(m.group(0)):
                out.append(shown(m.group(0)))
            pos = m.end()
            continue
        ch = line[pos]
        pos += 1
        if ch in CONTROL:
            continue
        w = char_width(ch)
        if used < 0:                                  # left of the view
            used += w
            out.append(" " * max(0, used))
            continue
        if used + w > cells:
            break
        out.append(ch)
        used += w
    return "".join(out)


def wheeled(event):
    """A wheel's EVENT as the cells it moves a view, (across, down): Shift or a sideways wheel across."""
    way = -1 if event.kind in ("wheel_up", "wheel_left") else 1
    return (way * WHEELED[0], 0) if event.shift or event.kind in WHEEL[2:] else (0, way * WHEELED[1])


HANG = re.compile(r" *(?:\d+ [-+ ] |┃ )")     # a review's gutter: a line's number and sign, or a thread's bar


def folded(line, cells):
    """LINE in rows of CELLS, as visible() keeps it, broken at a space where there is one: each next row starts under
    its text past its gutter (HANG), a thread's bar drawn again there in the gutter's colors."""
    gutter = HANG.match(plain(line))
    hang = re.sub(r"[^ ┃]", " ", gutter.group(0)) if gutter and 2 * width(gutter.group(0)) < cells else ""
    rows, row, used, lead, floor, pos = [], [], 0, "", None, 0        # row: its colors and its characters, one each
    color = ""                                                        # the colors a next row goes on in
    while pos < len(line):
        m = ESCAPE.match(line, pos)
        if m:
            if SGR.fullmatch(m.group(0)):
                row.append(shown(m.group(0)))
                lead = lead or row[-1]
            pos = m.end()
            continue
        ch, pos = line[pos], pos + 1
        if ch in CONTROL:
            continue
        if floor is None and used >= width(hang):
            floor = len(row)                                          # never broken in the gutter
        if used + char_width(ch) > cells:
            cut = next((i for i in range(len(row) - 1, floor - 1, -1) if row[i] == " "), len(row))
            color = next((part for part in reversed(row[:cut]) if SGR.fullmatch(part)), color)
            rows.append("".join(row[:cut]))
            row = [f"\x1b[0m{lead}{hang}\x1b[0m{color}", *row[cut + 1:]]
            floor, used = 1, width(hang) + sum(char_width(part) for part in row[1:] if not part.startswith("\x1b"))
        row.append(ch)
        used += char_width(ch)
    return rows + ["".join(row)]


class Pager:
    def __init__(self, lines, title, line=None, opens=None, changed=()):
        self.lines, self.title, self.opens = lines, title, opens      # opens: a page o opens in the browser
        self.changes, self.change = changed, 0                        # where each starts (changes()), the one gone to
        self.marked = line and line - 1                               # the line it was opened at, its row filled
        line = changed[0] + 1 if changed else line
        self.wrap = False                                             # a long line goes on in the next rows
        self.top = max(0, (line or 1) - 1 - CONTEXT)
        self.left = 0                                                 # cells scrolled sideways (none while wrapped)
        self.grab = None                                              # a drag: where pressed, and top and left then
        self.measured = (None, 0)                                     # the lines measured, and the widest's cells
        self.height = 24
        self.query = self.typing = self.hit = self.note = None
        self.lead = ""                                                # its status row's controls (PictureAndCode's)

    def shown(self):
        return self.top, self.left, self.typing, self.note

    def status(self):
        if self.typing is not None:
            return "/" + self.typing
        if self.note:
            return self.note
        hint = browse_hint(self.opens) if self.opens else CHANGE_HINT if len(self.changes) > 1 else ""
        return f"{self.title}  {self.top + 1}-{min(len(self.lines), self.top + self.height)}/{len(self.lines)}{hint}"

    def choices(self):
        """A right click's menu: the page in the browser where o opens it, and the tab closed."""
        return ([(browse(self.opens), None)] if self.opens else []) + [(CLOSE, None)]

    def choose(self, choice):
        """CHOICE of the menu done; False when the pager should end."""
        if self.opens and choice == browse(self.opens):
            self.note = None if media.open_in_browser(self.opens) else "No browser to open it in"
        return choice != CLOSE

    def rows(self, cells, rows):
        """The lines in view, ROWS of them cut to CELLS from LEFT on: each one's text, for its row; wrapped, the last
        line still reached, however many rows the lines before it take."""
        self.height = max(1, rows)
        if self.wrap:
            self.top, self.left = max(0, min(self.top, self.last_top(cells))), 0
            found = [row for line in self.lines[self.top:self.top + self.height] for row in folded(line, cells)]
            return (found + [""] * self.height)[:self.height]
        self.top = max(0, min(self.top, len(self.lines) - self.height))
        if self.left:                                 # measured once it scrolls: a long file pays nothing before
            self.left = max(0, min(self.left, self.widest() - cells))
        return [visible(self.lines[index], cells, self.left) if index < len(self.lines) else ""
                for index in range(self.top, self.top + self.height)]

    def last_top(self, cells):
        """The first line a wrapped view may stand at: the one from which the lines left fill its rows (CELLS wide)."""
        top, taken = len(self.lines), 0
        while top > 0:
            more = len(folded(self.lines[top - 1], cells))
            if taken + more > self.height:
                break
            top, taken = top - 1, taken + more
        return min(top, max(0, len(self.lines) - 1))

    def widest(self):
        """The widest line's cells, where a sideways scroll ends; counted once for the lines shown."""
        if self.measured[0] is not self.lines:
            self.measured = (self.lines, max((width(plain(line)) for line in self.lines), default=0))
        return self.measured[1]

    def draw(self, term):
        cells, height = term.size()
        out = []
        for row, text in enumerate(self.rows(cells, height - 1)):
            start = "\x1b[0m" + (MARKED if self.top + row == self.marked and not self.wrap else "")
            text = text.replace("\x1b[0m", start)                     # the fill goes on past the text's own resets
            out.append(f"\x1b[{row + 1};1H{start}{text}{start}\x1b[K")
        out.append(last_row(height, bar(self.status(), cells, self.lead)))
        term.write("".join(out))
        term.flush()

    def find(self, start, step):
        """Bring the first line after START (before it, for step -1) that holds the query into view."""
        needle = self.query.lower()
        for offset in range(1, len(self.lines) + 1):
            index = (start + offset * step) % len(self.lines)
            if needle in plain(self.lines[index]).lower():
                self.hit, self.top = index, max(0, index - CONTEXT)
                return
        self.note = f"not found: {self.query}"

    def handle(self, event):
        """React to EVENT; False when the pager should end. The wheel scrolls (Shift, a sideways one: across), a drag
        moves the text as a hand, in whole cells."""
        if isinstance(event, Mouse):
            if event.kind in WHEEL:
                across, down = wheeled(event)
                self.top, self.left = max(0, self.top + down), max(0, self.left + across)
            elif event.kind == "press" and event.button == 0:
                self.grab = (event.x, event.y, self.left, self.top)
            elif self.grab and event.kind == "move" and event.button == 0:
                x, y, left, top = self.grab
                self.left, self.top = max(0, left - (event.x - x)), max(0, top - (event.y - y))
            elif self.grab and event.kind in ("release", "move"):
                self.grab = None
            return True
        if not isinstance(event, Key):
            return True
        self.note = None
        if self.typing is not None:
            if event.name == "enter":
                self.query, self.typing = self.typing or self.query, None   # an empty search repeats the last one
                if self.query:
                    self.find(self.top - 1, 1)
            elif event.name == "esc":
                self.typing = None
            elif event.name == "backspace":
                self.typing = self.typing[:-1]
            elif event.name in ("char", "paste") and not event.ctrl:
                self.typing += event.char
            return True
        key = event.char if event.name == "char" else event.name
        if key in ("q", "esc") or (event.name == "char" and event.ctrl and event.char == "c"):
            return False
        moves = {"down": 1, "j": 1, "enter": 1, "up": -1, "k": -1, "pagedown": self.height, " ": self.height,
                 "f": self.height, "pageup": -self.height, "b": -self.height}
        across = {"right": PAN[0], "l": PAN[0], "left": -PAN[0], "h": -PAN[0]}
        if key in moves:
            self.top = max(0, self.top + moves[key])
        elif key in across:
            self.left = max(0, self.left + across[key])
        elif key in ("g", "home"):
            self.top = 0
        elif key in ("G", "end"):
            self.top = max(0, len(self.lines) - self.height)
        elif key == "/":
            self.typing = ""
        elif key in ("n", "N") and self.query:
            self.find(self.top + CONTEXT if self.hit is None else self.hit, 1 if key == "n" else -1)
        elif key in ("n", "N") and self.changes:
            self.change = (self.change + (1 if key == "n" else -1)) % len(self.changes)
            self.top = max(0, self.changes[self.change] - CONTEXT)
        elif key == "o" and self.opens:
            self.note = None if media.open_in_browser(self.opens) else "No browser to open it in"
        return True


class Views(Pager):
    """A text in several views (an agent's graph as a tree: Wiring, This chat), each its own lines: the status
    row's controls or a view's key (w, c) show it, from its top."""

    def __init__(self, spec):
        self.views = [view for view in spec["views"] if isinstance(view, dict) and isinstance(view.get("lines"), list)]
        self.view = next((view for view in self.views if view.get("key") == spec.get("view")), self.views[0])
        super().__init__([str(line) for line in self.view["lines"]], spec.get("title") or "", opens=spec.get("opens"))
        self.wrap = bool(self.view.get("wrap"))      # a review's: its comments read whole in a narrow pane
        self.row, self.spans = None, []              # the status row and its controls' cells, as last drawn

    def shown(self):
        return self.view.get("key"), super().shown()

    def show(self, key):
        found = next((view for view in self.views if view.get("key") == key), None)
        if found and found is not self.view:
            self.view, self.lines, self.top, self.hit = found, [str(line) for line in found["lines"]], 0, None
            self.wrap = bool(found.get("wrap"))

    def draw(self, term):
        columns, height = term.size()
        self.row = height - 1
        groups = [(str(view.get("key")), [(str(view.get("name")), str(view.get("name")), view is self.view,
                                           view.get("key"))]) for view in self.views]
        self.lead, self.spans = controls(groups, columns) if len(self.views) > 1 else ("", [])
        return super().draw(term)

    def handle(self, event):
        action = clicked(event, self.row, self.spans)
        if action is None and isinstance(event, Key) and event.name == "char" and not event.ctrl \
                and self.typing is None and any(view.get("key") == event.char for view in self.views):
            action = event.char
        if action is not None:
            self.show(action)
            return True
        return super().handle(event)

    def choices(self):
        """The views to switch between (one alone: none), then the pager's own."""
        views = [(str(view.get("name")), view is self.view) for view in self.views] if len(self.views) > 1 else []
        return views + super().choices()

    def choose(self, choice):
        found = next((view for view in self.views if str(view.get("name")) == choice), None)
        if found:
            self.show(found.get("key"))
            return True
        return super().choose(choice)


def cell(term):
    """A cell of TERM in pixels, (width, height): as the terminal says (herdr gives a pane's size in pixels), else the
    guess."""
    pixels, (columns, rows) = getattr(term, "pixels", lambda: None)(), term.size()
    return (pixels[0] / columns, pixels[1] / rows) if pixels else (CELL_PX, CELL_PX * CELL)


@functools.lru_cache(maxsize=None)
def density():
    """The screen's pixels a point (2 on a Retina screen), as macOS says it (AppKit, asked once; 2 where it says
    nothing), 1 elsewhere: a picture's 100% is a pixel a point and a PDF's a point a point, as in the Herdr app."""
    if sys.platform != "darwin":
        return 1.0
    done = media.run(["osascript", "-l", "JavaScript", "-e",
                      "ObjC.import('AppKit'); $.NSScreen.mainScreen.backingScaleFactor"], 5, text=True)
    try:
        return max(1.0, float(done.stdout)) if done and done.returncode == 0 else 2.0
    except ValueError:
        return 2.0


def label(level):
    """A zoom LEVEL's words: Fit (None), else its percent."""
    return "Fit" if level is None else f"{round(level * 100)}%"


LEVEL_OF = {label(one): one for one in LEVELS}                     # a popup's choice, its level


def stepped(level, fit, way):
    """The level + (WAY 1) or − (-1) leads to from LEVEL (None: Fit, which shows at FIT): the next step past it, 800%
    at most; below the steps over Fit, Fit."""
    now = fit if level is None else level
    if way > 0:
        return next((step for step in STEPS if step > now + NEAR), STEPS[-1])
    return None if level is None else next((step for step in reversed(STEPS) if fit + NEAR < step < now - NEAR), None)


def glided(level, fit, factor):
    """LEVEL (None: Fit, at FIT) times FACTOR, as Ctrl + wheel takes it: any level, Fit at the least, 800% at most."""
    to = (fit if level is None else level) * factor
    return None if to <= fit + NEAR else min(STEPS[-1], to)


def zoom_control(level, fit):
    """The status row's zoom: − (faint at Fit), the level (a click lists the levels), + (faint at 800%); its text and
    each part's cells and action, as controls() gives them."""
    out, into = level is not None, (fit if level is None else level) < STEPS[-1] - NEAR
    minus, plus = ("−" if out else f"{FAINT}−{BAR}"), ("+" if into else f"{FAINT}+{BAR}")
    return f" {minus} {label(level):<4} {plus} ", [(0, 3, "out"), (3, 7, "levels"), (7, 10, "in")]


def window(own, cells, size, scale, centre=None):
    """Where a picture of OWN size (its own units) shows in CELLS (columns, rows) of SIZE px at SCALE px a unit about
    CENTRE (None: its middle): its row, column, columns and rows, the part (x, y, w, h) they show, and the centre kept
    so its edges never leave the box's (an axis it does not fill: centred, as Fit has it)."""
    spots, part, kept = [], [], []
    for whole, count, px, at in zip(own, cells, size, centre or (own[0] / 2, own[1] / 2)):
        if whole * scale <= count * px + 0.5:
            used = min(count, max(1, round(whole * scale / px)))
            spots, part, kept = spots + [((count - used) // 2, used)], part + [(0, whole)], kept + [whole / 2]
        else:
            half = count * px / 2 / scale
            middle = min(max(at, half), whole - half)
            spots, part, kept = spots + [(0, count)], part + [(middle - half, 2 * half)], kept + [middle]
    (column, wide), (row, tall) = spots
    return row, column, wide, tall, (part[0][0], part[1][0], part[0][1], part[1][1]), tuple(kept)


def about(centre, at, view, old, new):
    """The centre that keeps what is at AT (px from the box's top left, of VIEW px) there, the scale going from OLD to
    NEW px a unit."""
    return tuple(middle + (point - span / 2) * (1 / old - 1 / new) for middle, point, span in zip(centre, at, view))


def crop(rect, part, shape):
    """RECT (own units) as the pixels (x, y, w, h, one at least) of a PNG of SHAPE that shows PART of the picture."""
    across, down = shape[0] / part[2], shape[1] / part[3]
    x, y = round((rect[0] - part[0]) * across), round((rect[1] - part[1]) * down)
    x, y = min(max(0, x), shape[0] - 1), min(max(0, y), shape[1] - 1)
    return x, y, max(1, min(shape[0] - x, round(rect[2] * across))), max(1, min(shape[1] - y, round(rect[3] * down)))


def inside(rect, part):
    """Whether RECT lies inside PART (both x, y, w, h)."""
    return part[0] <= rect[0] + NEAR and part[1] <= rect[1] + NEAR and rect[0] + rect[2] <= part[0] + part[2] + NEAR \
        and rect[1] + rect[3] <= part[1] + part[3] + NEAR


def wanted(rect, own, scale, raster):
    """The part to draw sharp for RECT (in view) of a picture of OWN size at SCALE px a unit: PAST of it more each
    side, inside it, whole units outward; and its PNG's px (an image's never past its pixels, LARGEST at most)."""
    more = (rect[2] * PAST, rect[3] * PAST)
    x, y = max(0, math.floor(rect[0] - more[0])), max(0, math.floor(rect[1] - more[1]))
    w = max(1, int(min(own[0], math.ceil(rect[0] + rect[2] + more[0]))) - x)
    h = max(1, int(min(own[1], math.ceil(rect[1] + rect[3] + more[1]))) - y)
    k = min(min(scale, 1) if raster else scale, media.LARGEST / max(w, h))
    return (x, y, w, h), (max(1, round(w * k)), max(1, round(h * k)))


def kitty(data, columns, rows, crop=None, image=PICTURE):
    """DATA (a PNG) as the Kitty graphics protocol's escapes, image IMAGE placed at the cursor COLUMNS wide, ROWS high
    or both, its part CROP (x, y, w, h in its pixels) alone; in chunks of 4096, q=2: the terminal answers nothing."""
    text = base64.b64encode(data).decode("ascii")
    chunks = [text[n:n + 4096] for n in range(0, len(text), 4096)] or [""]
    place = "".join(f"{key}={value}," for key, value in (("c", columns), ("r", rows)) if value)
    place += ("x={},y={},w={},h={},".format(*crop) if crop else "") + f"z={BELOW},"
    return "".join(f"\x1b_G{f'a=T,f=100,i={image},q=2,{place}' if n == 0 else ''}m={int(n < len(chunks) - 1)};"
                   f"{chunk}\x1b\\" for n, chunk in enumerate(chunks))


def gone(image=PICTURE):
    """Image IMAGE taken off the pane, its data with it."""
    return f"\x1b_Ga=d,d=I,i={image},q=2\x1b\\"


GONE = gone()


def opening(term, columns, height, what):
    """The pane cleared, saying WHAT opens: its first draw compiles a helper, a few seconds the first time."""
    term.write("\x1b[0m\x1b[2J" + last_row(height, visible(f" Opening the {what}…", columns) + "\x1b[K"))
    term.flush()


def width_px(columns, cw=CELL_PX):
    """The pixels a picture COLUMNS wide (cells CW pixels wide) is made with."""
    return min(2400, max(480, round(columns * cw)))


def work_folder(kind):
    """A new folder for a preview's files (KIND: in its name), gone with this program however it ends: known before it
    is made, so a tab closed at that very moment leaves none."""
    path = os.path.join(tempfile.gettempdir(), f"herdr-fold-{kind}.{os.urandom(4).hex()}")
    atexit.register(shutil.rmtree, path, ignore_errors=True)
    os.mkdir(path, 0o700)
    return path


class Picture:
    """An image, an SVG or a page drawn in the pane, at Fit fitted and centered, an image or an SVG zoomed and moved:
    o opening it in the browser, q or Esc closing the tab; an image an agent made (TOLD) with where it came from under
    it. Its PNGs are made in a folder of its own, gone at close()."""

    def __init__(self, path, title, image=PICTURE, told=False):
        self.path, self.title, self.note, self.image = path, title, None, image      # IMAGE: its id, one of two
        self.work = work_folder("picture")
        self.opens, self.lead = media.browsable(), ""
        kind = filekinds.kind_of(path)
        self.drawn = kind in ("svg", "html")                     # WebKit draws it, sharp at any width
        self.ready = not self.drawn                              # its helper compiled at its first draw
        self.cell = (CELL_PX, CELL_PX * CELL)                    # the pane's, as its terminal says at each draw
        self.origin = self.pixels = None                         # where it came from, asked on a thread (runs.py's)
        self.zooms, self.raster = kind in ("image", "svg"), kind == "image"
        self.level = self.centre = self.grab = self.owned = None     # its zoom (None: Fit), its middle, a drag
        self.fit, self.scale, self.moved, self.sharp = 1.0, None, 0.0, {}    # Fit's level, px a unit, a part drawn
        self.box, self.view, self.size, self.row, self.spans = (0, 0, 1, 1), (1, 1), (80, 24), None, []
        self.asking = threading.Thread(target=self.ask, daemon=True) if told else None
        if self.asking:
            self.asking.start()

    def ask(self):
        self.pixels = media.pixels(self.path)
        self.origin = runs.origin(self.path)

    def lines(self):
        """What is told under it: its model, shape, server, calls and skill on a line, then its prompt; none where no
        chat tells where it came from."""
        told = self.origin or {}
        calls, brand = told.get("calls"), connectors.BRANDS.get(connectors.brand(told.get("server")) or "", {})
        facts = [told.get("model"), *self.measures(), brand.get("name") or told.get("server"),
                 calls and f"{calls} call{'s' * (calls != 1)}", told.get("skill")]
        said = " · ".join(plain(one) for one in facts if one) if told or self.measured() else ""
        return [one for one in (said, plain(told.get("prompt") or "")) if one]

    def measures(self):
        return [ratio(self.pixels)] if self.pixels else []

    def measured(self):
        """Whether its shape is worth a line alone, where no chat tells more (a clip's length is)."""
        return False

    def shown(self):
        return self.note, self.origin, self.level, self.centre, self.settled()

    def settled(self):
        """Whether the zoom and the place have stayed SETTLE: what shows is drawn sharp then."""
        return time.monotonic() - self.moved >= SETTLE

    def status(self):
        if self.note:
            return self.note
        return f"{self.title}{browse_hint(self.path) if self.opens else ''}"

    def zoom_lead(self):
        """Its zoom at the status row's start, and its parts' cells; none where it does not zoom."""
        return zoom_control(self.level, self.fit) if self.zooms else ("", [])

    def own(self, shape):
        """Its own size, its zoom's 100%: an image's pixels, an SVG's own px (WebKit's), a page as drawn for the box
        (made of SHAPE px)."""
        kind = filekinds.kind_of(self.path)
        if kind == "html":
            return shape[0] / density(), shape[1] / density()
        if self.owned is None:
            told = media.pixels(self.path) if kind == "image" else media.own_size(self.path, self.work)
            self.owned = tuple(told) if told else (shape[0] / media.DENSITY, shape[1] / media.DENSITY) \
                if kind == "svg" else tuple(shape)
        return self.owned

    def png(self, columns, rows):
        """The picture as a PNG with the pixels COLUMNS x ROWS cells show: its longer side, the pane's height for a
        tall one."""
        width, high = width_px(columns, self.cell[0]), round(rows * self.cell[1])
        if self.drawn:                               # a page as a browser of the room's size shows it
            return media.drawn_png(self.path, width, self.work, high)
        return media.as_png(self.path, self.work, min(2400, max(width, high)))

    def draw(self, term):
        columns, height = term.size()
        self.prepare(term, columns, height)
        self.cell = cell(term)
        if self.asking:                                          # its first draw: where it came from, if quickly told
            self.asking.join(TOLD)
            self.asking = None
        lines = self.lines()
        room = max(1, height - 1 - (len(lines) + 1 if lines else 0))
        self.size, self.row = (columns, height), height - 1
        out = [self.taken(), "\x1b[0m\x1b[2J", self.place(columns, room)]
        out += [f"\x1b[{room + 2 + n};3H{FAINT}{visible(line, max(1, columns - 4))}\x1b[0m"
                for n, line in enumerate(lines)]
        lead, self.spans = self.zoom_lead()
        out.append(last_row(height, bar(self.status(), columns, lead + self.lead)))
        term.write("".join(out))
        term.flush()

    def taken(self):
        """What takes the picture off the pane."""
        return gone(self.image)

    def prepare(self, term, columns, height):
        """The first draw's wait, said in the pane: the helper that draws an SVG or a page compiled."""
        if not self.ready:
            opening(term, columns, height, "picture")
            media.helper("page-shot")
            self.ready = True

    def place(self, columns, rows, left=0, made_for=None, top=0):
        """The picture in COLUMNS x ROWS cells from column LEFT and row TOP, as escapes: at Fit fitted, never larger
        than it is, else at its level about its centre, cut at the box's edges; its PNG made for MADE_FOR (columns,
        rows) when given (a side, dragged: made once); "" where it cannot be shown."""
        made = self.png(*(made_for or (columns, rows)))
        shape = media.size(made) if made else None
        if not shape:
            self.note = self.note or f"{self.title}: cannot be shown here{browse_hint(self.path) if self.opens else ''}"
            return ""
        own, (cw, ch) = self.own(shape), self.cell
        fitted = min(density(), columns * cw / own[0], rows * ch / own[1])
        self.fit, self.box, self.view = fitted / density(), (left, top, columns, rows), (columns * cw, rows * ch)
        self.scale = fitted if self.level is None else self.level * density()
        row, column, wide, tall, rect, self.centre = window(own, (columns, rows), self.cell, self.scale, self.centre)
        png, part = self.source(0, rect, own, made, shape)
        with open(png, "rb") as f:
            return f"\x1b[{top + row + 1};{left + column + 1}H" + kitty(f.read(), wide, tall, part, self.image)

    def source(self, page, rect, own, made, shape):
        """The PNG to show RECT (own units) of PAGE from, and its crop (None: all of it): MADE (of SHAPE) at Fit or
        while the zoom moves, else a part drawn sharp (media.region()), kept while it serves."""
        need = min(self.scale, 1) if self.raster else self.scale
        part = crop(rect, (0, 0, *own), shape)
        if self.level is None or shape[0] / own[0] >= need * SHARP_ENOUGH:
            return made, None if part == (0, 0, *shape) else part
        had = self.sharp.get(page)
        if had and media.size(had[0]) and inside(rect, had[1]) and had[2][0] / had[1][2] >= need * SHARP_ENOUGH:
            return had[0], crop(rect, had[1], had[2])
        if self.settled():
            sharp, out = wanted(rect, own, self.scale, self.raster)
            drawn = media.region(self.path, page, sharp, out, self.work)
            if drawn:
                self.sharp[page] = (drawn, sharp, out)
                return drawn, crop(rect, sharp, out)
        return made, part

    def zoom_to(self, level, at=None):
        """LEVEL (None: Fit), what is at AT (px from the box's top left; None: its middle) kept there."""
        if self.scale and self.centre:
            new = (self.fit if level is None else level) * density()
            self.centre = about(self.centre, at or (self.view[0] / 2, self.view[1] / 2), self.view, self.scale, new)
        self.level, self.moved = level, time.monotonic()

    def pan(self, across, down):
        """What shows moved ACROSS and DOWN cells, never past its edges (place() keeps it inside)."""
        if self.scale and self.centre:
            self.centre = (self.centre[0] + across * self.cell[0] / self.scale,
                           self.centre[1] + down * self.cell[1] / self.scale)
            self.moved = time.monotonic()

    def act(self, action):
        """The status row's zoom pressed: − or + a step, the level its popup over it (returned for the loop)."""
        if action == "levels":
            return Popup(self.levels(), self.row, 3, *self.size)
        self.zoom_to(stepped(self.level, self.fit, -1 if action == "out" else 1))
        return None

    def zoom_key(self, event):
        """Whether EVENT, a key, zoomed or moved it: + or = in, − out, 0 Fit, 1 100%, arrows and h j k l a step,
        Space and the page keys a screen."""
        key = event.char if event.name == "char" else event.name
        screen = max(1, self.box[3] - 1)
        moves = {"left": (-PAN[0], 0), "h": (-PAN[0], 0), "right": (PAN[0], 0), "l": (PAN[0], 0), "up": (0, -PAN[1]),
                 "k": (0, -PAN[1]), "down": (0, PAN[1]), "j": (0, PAN[1]), " ": (0, screen), "pagedown": (0, screen),
                 "pageup": (0, -screen)}
        if event.ctrl or event.alt:
            return False
        if key in ("+", "="):
            self.zoom_to(stepped(self.level, self.fit, 1))
        elif key == "-":
            self.zoom_to(stepped(self.level, self.fit, -1))
        elif key in ("0", "1"):
            self.zoom_to(None if key == "0" else 1.0)
        elif key in moves:
            self.pan(*moves[key])
        else:
            return False
        return True

    def at(self, event):
        """EVENT's cell as px from the box's top left (its middle), and whether it is inside the box."""
        left, top, columns, rows = self.box
        x, y = event.x - left, event.y - top
        return ((x + 0.5) * self.cell[0], (y + 0.5) * self.cell[1]), 0 <= x < columns and 0 <= y < rows

    def mouse(self, event):
        """The mouse on it: Ctrl + wheel zooms about the pointer, the wheel moves it (Shift, a sideways one: across),
        a drag moves it in whole cells."""
        point, within = self.at(event)
        if event.kind in WHEEL and event.ctrl and event.kind in WHEEL[:2]:
            self.zoom_to(glided(self.level, self.fit, NOTCH if event.kind == "wheel_up" else 1 / NOTCH), point)
        elif event.kind in WHEEL:
            self.pan(*wheeled(event))
        elif event.kind == "press" and event.button == 0 and within:
            self.grab = (event.x, event.y, self.centre)
        elif self.grab and event.kind == "move" and event.button == 0 and self.scale:
            x, y, centre = self.grab
            self.centre = (centre[0] - (event.x - x) * self.cell[0] / self.scale,
                           centre[1] - (event.y - y) * self.cell[1] / self.scale)
            self.moved = time.monotonic()
        elif self.grab and event.kind in ("release", "move"):
            self.grab = None
        return True

    def handle(self, event):
        """React to EVENT; False when the pager should end, a Popup to open over it."""
        if isinstance(event, Mouse):
            action = clicked(event, self.row, self.spans)
            if action:
                return self.act(action) or True
            return self.mouse(event) if self.zooms else True
        if not isinstance(event, Key):
            return True
        self.note = None
        key = event.char if event.name == "char" else event.name
        if key in ("q", "esc") or (event.name == "char" and event.ctrl and event.char == "c"):
            return False
        if key == "o" and self.opens:
            self.note = shut(self.path)
        elif self.zooms:
            self.zoom_key(event)
        return True

    def levels(self):
        """The zoom's levels as a menu's choices, the one shown checked (a level between them: none)."""
        return [(label(one), self.level is None if one is None else self.level is not None
                 and abs(self.level - one) < NEAR) for one in LEVELS]

    def choices(self):
        """A right click's menu: its zoom's levels; where o opens it; an agent's picture in the Finder and another
        asked of its chat."""
        made = filekinds.kind_of(self.path) in ("image", "audio", "video") and self.opens
        return self.levels() * self.zooms + [(browse(self.path), None)] * bool(self.opens) + [(FINDER, None)] * bool(
            made and sys.platform == "darwin") + [(AGAIN, None)] * bool(self.origin) + [(CLOSE, None)]

    def choose(self, choice):
        if self.zooms and choice in LEVEL_OF:
            self.zoom_to(LEVEL_OF[choice])
        elif self.opens and choice == browse(self.path):
            self.note = shut(self.path)
        elif choice == FINDER:
            self.note = None if media.reveal(self.path) else "The Finder is not on this machine"
        elif choice == AGAIN and self.origin:
            self.note = ask_again(self.origin)
        return choice != CLOSE

    def close(self, term):
        """The picture taken off the pane (one already gone, a closed tab's: nothing to say) and its files away."""
        try:
            term.write(self.taken())
            term.flush()
        except OSError:
            pass
        shutil.rmtree(self.work, ignore_errors=True)


class Clip(Picture):
    """Audio or a video an agent may have made: a video's frame drawn as a picture is, audio's waveform in the
    accent's color, its shape and length under it with where it came from; o opens it in the player."""

    def __init__(self, path, title):
        super().__init__(path, title, told=True)
        self.clip, self.ready = None, False                      # media.still()'s, read at its first draw

    def read(self, columns):
        if self.clip is None:
            self.clip = media.still(self.path, self.work, width_px(columns, self.cell[0])) or {}
        return self.clip

    def measures(self):
        clip = self.clip or {}
        return ([ratio(clip["pixels"])] if clip.get("pixels") else []) + (
            [length(clip["seconds"])] if clip.get("seconds") else [])

    def measured(self):
        return bool(self.measures())

    def prepare(self, term, columns, height):
        """The first draw's wait, said in the pane: its helper compiled the first time, then the clip read."""
        if not self.ready:
            opening(term, columns, height, filekinds.kind_of(self.path))
            self.read(columns)
            self.ready = True

    def png(self, columns, rows):
        return self.read(columns).get("png")

    def own(self, shape):
        return tuple((self.clip or {}).get("pixels") or shape)

    def place(self, columns, rows, left=0, made_for=None, top=0):
        """A video as a picture is placed; audio's waveform WAVE rows high (its loudest step the whole height),
        centered in COLUMNS x ROWS cells."""
        levels = self.read(columns).get("levels")
        if not levels:
            return super().place(columns, rows, left, made_for, top)
        wide, tall, loudest = max(1, columns - 4), max(1, min(WAVE, rows)), max(levels) or 1
        bars = [max(levels[n * len(levels) // wide:max(n * len(levels) // wide + 1, (n + 1) * len(levels) // wide)])
                for n in range(wide)]
        first = top + (rows - tall) // 2 + 1
        return "".join(f"\x1b[{first + row};{left + 3}H{ACCENT}" + "".join(
            BLOCKS[min(8, max(0, max(1, round(level / loudest * tall * 8)) - (tall - 1 - row) * 8))] for level in bars)
            + "\x1b[0m" for row in range(tall))


def pdf_cells(sizes, scales, size):
    """Where a PDF's pages (SIZES, each width and height in points) go at SCALES (px a point, each page's) in cells of
    SIZE px, one under another a GAP apart, the narrower centred: each one's first row, rows, first column and
    columns, and the columns and rows they all take."""
    spans = [(max(1, round(wide * scale / size[0])), max(1, round(tall * scale / size[1])))
             for (wide, tall), scale in zip(sizes, scales)]
    columns, places, top = max([wide for wide, _ in spans] or [1]), [], 0
    for wide, tall in spans:
        places.append((top, tall, (columns - wide) // 2, wide))
        top += tall + GAP
    return places, columns, max(0, top - GAP)


def pdf_point(places, column, row):
    """The page at COLUMN, ROW of a PDF's cells (pdf_cells()' PLACES), else the nearest, and where from it, 0 to 1
    across and down (past them beside it)."""
    page = min(range(len(places)), key=lambda n: max(0, places[n][0] - row, row - places[n][0] - places[n][1]))
    top, tall, left, wide = places[page]
    return page, (column - left) / wide, (row - top) / tall


class Pdf(Picture):
    """A PDF's pages one under another a row apart, at Fit each as wide as the pane allows and never larger than it
    is, else all at the zoom's level; scrolled by the wheel and the pager's moves, moved across too where wider than
    the pane; o opens it in the browser, q or Esc closes the tab. Each page is made a PNG as it comes into view."""

    def __init__(self, path, title):
        super().__init__(path, title)
        self.top, self.left, self.rows, self.wide, self.sizes, self.alone, self.places = 0, 0, 1, 1, None, None, []
        self.total, self.columns, self.offset, self.placed = 0, 1, 0, 0     # its cells; where its first column shows
        self.zooms, self.ready = True, False                     # its pages measured at its first draw

    def shown(self):
        return self.top, self.left, self.note, self.level, self.settled()

    def page(self):
        """The page at the middle of the pane, from 0."""
        middle = self.top + self.rows // 2
        return max([n for n, (first, *_) in enumerate(self.places) if first <= middle] or [0])

    def status(self):
        if self.note:
            return self.note
        count = len(self.sizes) if self.sizes else "?"            # no helper: the first page alone, through sips
        return f"{self.title}  Page {self.page() + 1} of {count}{browse_hint(self.path) if self.opens else ''}"

    def prepare(self, term, columns, height):
        """The first draw's wait, said in the pane: each page's size asked for (the helper compiled the first time)."""
        if not self.ready:
            opening(term, columns, height, "PDF")
            self.sizes, self.ready = media.pages(self.path), True

    def taken(self):
        return "".join(gone(PICTURE + n) for n in range(self.placed))

    def laid(self, level):
        """Its pages' cells at LEVEL (None: Fit, each at most its own size and as wide as the pane's room)."""
        sizes = self.sizes or self.alone or []
        scales = [min(density(), self.wide * self.cell[0] / wide) if level is None else level * density()
                  for wide, _ in sizes]
        return pdf_cells(sizes, scales, self.cell), scales

    def place(self, columns, rows, left=0):
        """The pages in view, COLUMNS wide less a column of air each side, ROWS high, as escapes: a page cut by the
        pane's edges shows its part in view, made sharp once the zoom has stayed."""
        self.wide, self.rows = max(1, columns - 2), rows
        width = width_px(self.wide, self.cell[0])
        if not self.sizes and not self.alone:    # no helper: the first page alone, through sips, as wide as the room
            first = media.page_png(self.path, 0, width, self.work)
            self.alone = [[n / density() for n in media.size(first)]] if first else None
        (self.places, self.columns, self.total), scales = self.laid(self.level)
        self.fit = self.laid(None)[1][self.page()] / density() if self.places else 1.0
        self.top = max(0, min(self.top, self.total - rows))
        self.left = max(0, min(self.left, self.columns - self.wide))
        self.offset = (self.wide - self.columns) // 2 if self.columns <= self.wide else -self.left
        out, self.placed = [], 0
        for n, (start, tall, first, wide) in enumerate(self.places):
            seen, end = max(start, self.top), min(start + tall, self.top + rows)
            shown_from, shown_to = max(0, first + self.offset), min(self.wide, first + self.offset + wide)
            made = media.page_png(self.path, n, width, self.work) if seen < end and shown_from < shown_to else None
            shape = media.size(made) if made else None
            if not shape:
                continue
            own, self.scale = (self.sizes or self.alone)[n], scales[n]
            rect = ((shown_from - first - self.offset) / wide * own[0], (seen - start) / tall * own[1],
                    (shown_to - shown_from) / wide * own[0], (end - seen) / tall * own[1])
            png, part = self.source(n, rect, own, made, shape)
            with open(png, "rb") as f:
                out.append(f"\x1b[{seen - self.top + 1};{left + 2 + shown_from}H" + kitty(
                    f.read(), shown_to - shown_from, end - seen, part or (0, 0, *media.size(png)),
                    PICTURE + self.placed))
            self.placed += 1
        if not self.places:
            self.note = self.note or f"{self.title}: cannot be shown here{browse_hint(self.path) if self.opens else ''}"
        return "".join(out)

    def zoom_to(self, level, at=None):
        """LEVEL (None: Fit) for every page, what is at AT (px from the pages' room's top left; None: its middle) kept
        there: its page and where in it."""
        if self.places:
            column, row = (at[0] / self.cell[0], at[1] / self.cell[1]) if at else (self.wide / 2, self.rows / 2)
            page, across, down = pdf_point(self.places, column - self.offset, self.top + row)
            (places, columns, _), _ = self.laid(level)
            top, tall, first, wide = places[page]
            offset = (self.wide - columns) // 2 if columns <= self.wide else 0
            self.left = round(first + across * wide - column + offset) if columns > self.wide else 0
            self.top = max(0, round(top + down * tall - row))
        self.level, self.moved = level, time.monotonic()

    def pan(self, across, down):
        self.left = max(0, min(self.columns - self.wide, self.left + across))
        self.scroll(down)

    def at(self, event):
        """EVENT's cell as px from the pages' room's top left (a column in from the pane's), and whether it is in it."""
        x, y = event.x - 1, event.y
        return ((x + 0.5) * self.cell[0], (y + 0.5) * self.cell[1]), 0 <= x < self.wide and 0 <= y < self.rows

    def mouse(self, event):
        """The mouse on it: Ctrl + wheel zooms about the pointer, the wheel scrolls it (Shift, a sideways one:
        across), a drag moves it in whole cells."""
        if self.grab and event.kind == "move" and event.button == 0:
            x, y, (left, top) = self.grab
            self.left, self.top = left, top
            self.pan(x - event.x, y - event.y)
            self.moved = time.monotonic()
            return True
        if event.kind == "press" and event.button == 0 and self.at(event)[1]:
            self.grab = (event.x, event.y, (self.left, self.top))
            return True
        return super().mouse(event)

    def handle(self, event):
        """React to EVENT; False when the pager should end, a Popup to open over it."""
        if not isinstance(event, Key):
            return super().handle(event)
        key = event.char if event.name == "char" else event.name
        screen = max(1, self.rows - 1)
        moves = {"down": 1, "j": 1, "enter": 1, "up": -1, "k": -1, "pagedown": screen, " ": screen, "f": screen,
                 "pageup": -screen, "b": -screen, "g": -self.total, "home": -self.total, "G": self.total,
                 "end": self.total}
        if key in moves and not event.ctrl:
            self.note = None
            self.scroll(moves[key])
            return True
        return super().handle(event)

    def scroll(self, rows):
        self.top = max(0, min(self.total - self.rows, self.top + rows))


class PictureAndCode:
    """An SVG or a page, as VS Code's preview to the side: its code left and its picture right, or above and below where
    the pane is taller than wide (v, the status row's turn or the right click's menu turns them), the divider dragged,
    the picture fitted to its part; the status row's Code, Split and Picture, c or the menu choose what is shown."""

    def __init__(self, spec):
        title = spec.get("title") or ""
        self.picture, self.code = Picture(spec["picture"], title), Pager(load(spec), title, None, spec.get("open"))
        self.edits = spec.get("edit")                # the file e opens in the user's editor
        self.view, self.share, self.dragging, self.side = "split", 0.5, False, None
        self.stacked = None                          # chosen: code above the picture, or not; None: by the pane's shape
        self.size, self.stacking = (0, 0), False     # the pane's cells and its way, as last drawn
        self.row, self.spans = None, []              # the status row and its controls' cells, as last drawn

    def views(self):
        """The one shown alone, or the code beside the picture (its status)."""
        return self.picture if self.view == "picture" else self.code

    def switch(self, columns):
        """The status row's controls in COLUMNS, for the view drawn: the picture's zoom where it shows, the views after
        c; in Split, the turn after v; Edit after e."""
        zoom, spans = self.picture.zoom_lead() if self.view != "code" else ("", [])
        groups = [("c", [(view.title(), view.title(), view == self.view, view) for view in VIEWS])]
        groups += [turn(self.stacking)] if self.view == "split" else []
        lead, rest = controls(groups + ([("e", [("Edit", "Edit", False, "edit")])] if self.edits else []),
                              columns - width(plain(zoom)))
        self.spans = spans + [(first + width(plain(zoom)), last + width(plain(zoom)), action)
                              for first, last, action in rest]
        self.code.lead, self.picture.lead = zoom + lead, lead

    def following(self):
        return VIEWS[(VIEWS.index(self.view) + 1) % len(VIEWS)]

    def shown(self):
        return self.view, self.share, self.stacked, self.views().shown(), self.picture.shown()

    def status(self):
        return self.views().status()

    def divider(self, cells, least=SIDE):
        """The divider's column (or row, stacked) in CELLS: SHARE of them, each side LEAST at least."""
        return max(min(least, cells // 2), min(cells - least - 1, round(cells * self.share)))

    def draw(self, term):
        columns, height = term.size()
        rows = self.row = height - 1
        self.picture.size, self.picture.row = (columns, height), rows
        if self.view != "split":
            self.switch(columns)
            if self.view == "code":
                term.write(GONE)                     # the picture taken off for the lines
            return self.views().draw(term)
        self.picture.prepare(term, columns, height)
        size = self.picture.cell = cell(term)
        self.size, self.stacking = (columns, rows), self.stacked if self.stacked is not None \
            else columns * size[0] < rows * size[1]
        self.switch(columns)
        out = [GONE, "\x1b[0m\x1b[2J"]
        if self.stacking:
            at = self.divider(rows, max(1, rows // 3))
            for row, text in enumerate(self.code.rows(columns, at)):
                out.append(f"\x1b[{row + 1};1H\x1b[0m{text}\x1b[0m")
            out.append(f"\x1b[{at + 1};1H{GUIDE}{'─' * columns}\x1b[0m")
            box, left, top = (columns, rows - at - 1), 0, at + 1
        else:
            at = self.divider(columns)
            for row, text in enumerate(self.code.rows(at, rows)):
                out.append(f"\x1b[{row + 1};1H\x1b[0m{text}\x1b[0m")
            out += [f"\x1b[{row + 1};{at + 1}H{GUIDE}│\x1b[0m" for row in range(rows)]
            box, left, top = (columns - at - 1, rows), at + 1, 0
        if not self.dragging or self.side is None:   # made for its part once let go: fitted meanwhile, as made
            self.side = box
        out.append(self.picture.place(*box, left, self.side, top))
        out.append(last_row(height, bar(self.status(), columns, self.code.lead)))
        term.write("".join(out))
        term.flush()
        return None

    def handle(self, event):
        action = clicked(event, self.row, self.spans)
        if action in ("out", "levels", "in"):
            return self.picture.act(action) or True
        if action == "turn":
            self.stacked = not self.stacking
            return True
        if action == "edit":
            edit(self.edits)
            return True
        if action:
            self.view = action
            return True
        if isinstance(event, Mouse) and self.view == "split" and event.kind in ("press", "move", "release"):
            columns, rows = self.size
            at, cells = (event.y, rows) if self.stacking else (event.x, columns)
            least = max(1, rows // 3) if self.stacking else SIDE
            if event.kind == "press" and event.button == 0 and at == self.divider(cells, least):
                self.dragging = True
                return True
            if self.dragging:
                if event.kind == "move" and event.button == 0:
                    self.share = at / max(1, cells)
                self.dragging = event.kind != "release"
                return True
        if isinstance(event, Mouse) and self.view == "split" and (self.picture.grab or self.picture.at(event)[1]):
            return self.picture.mouse(event)                 # its picture zoomed and moved; the code's wheel its own
        if isinstance(event, Key) and self.view == "split" and event.name == "char" and event.char in ZOOM_KEYS \
                and self.code.typing is None:                # the picture's zoom; the arrows scroll the code
            return self.picture.zoom_key(event) or True
        if isinstance(event, Key) and event.name == "char" and event.char in ("c", "v", "e") and not event.ctrl \
                and self.code.typing is None:                # typed into a search, it is a letter
            if event.char == "c":
                self.view = self.following()
            elif event.char == "v":
                self.stacked = not self.stacking
            elif self.edits:
                edit(self.edits)
            return True
        return self.views().handle(event)

    def choices(self):
        """Its views, its two ways, the picture's levels where it shows, then the picture's own."""
        return [(view.title(), view == self.view) for view in VIEWS] + [
            (SIDE_BY_SIDE, not self.stacking), (STACKED, self.stacking)] + [
            choice for choice in self.picture.choices() if self.view != "code" or choice[0] not in LEVEL_OF]

    def choose(self, choice):
        if choice.lower() in VIEWS:
            self.view = choice.lower()
            return True
        if choice in (SIDE_BY_SIDE, STACKED):
            self.stacked = choice == STACKED
            self.stacking = self.stacked
            return True
        return self.picture.choose(choice)

    def close(self, term):
        self.picture.close(term)


SIDES = {False: ("Index", "Working Tree"), True: ("HEAD", "Index")}    # a change's before and after, staged or not


class PictureChange:
    """A changed picture as VS Code's image diff: its before and after side by side, or one above the other where the
    pane is taller than wide (v, the status row's turn or the right click turns them), each under its caption; a new
    one's after alone, a deleted one's before alone. git's copies of it live in a folder of its own, gone at close()."""

    def __init__(self, spec):
        change, self.title = spec["change"], spec.get("title") or ""
        root, path, staged = change["root"], change["path"], change["staged"]
        self.work = work_folder("change")
        found, here = [], os.path.join(root, path)
        for n, (label, at) in enumerate(zip(SIDES[staged], ("HEAD", "") if staged else ("", None))):
            out = os.path.join(self.work, f"{n}{os.path.splitext(path)[1]}")      # its extension kept: its kind
            if at is None:
                found.append((here if os.path.isfile(here) else None, label))
            else:
                found.append((out if git.committed(root, path, out, at) else None, label))
        self.sides = [(Picture(shown, self.title, PICTURE + n), label) for n, (shown, label) in enumerate(found)
                      if shown]
        self.stacked, self.stacking = None, False    # chosen: one above the other, or not; None: by the pane's shape
        self.row, self.spans = None, []              # the status row and its turn's cells, as last drawn

    def shown(self):
        return self.stacked, tuple(side.note for side, _ in self.sides)

    def status(self):
        note = next((side.note for side, _ in self.sides if side.note), None)
        return note or (self.title if self.sides else f"{self.title}: nothing to show")

    def draw(self, term):
        columns, height = term.size()
        rows, size = height - 1, cell(term)
        self.row, self.stacking = rows, self.stacked if self.stacked is not None else columns * size[0] < rows * size[1]
        lead, self.spans = controls([turn(self.stacking)], columns) if len(self.sides) == 2 else ("", [])
        out = [gone(PICTURE), gone(PICTURE + 1), "\x1b[0m\x1b[2J"]
        if len(self.sides) == 2 and self.stacking:
            at = rows // 2
            out.append(f"\x1b[{at + 1};1H{GUIDE}{'─' * columns}\x1b[0m")
            parts = [(0, 0, columns, at), (0, at + 1, columns, rows - at - 1)]
        elif len(self.sides) == 2:
            at = columns // 2
            out += [f"\x1b[{row + 1};{at + 1}H{GUIDE}│\x1b[0m" for row in range(rows)]
            parts = [(0, 0, at, rows), (at + 1, 0, columns - at - 1, rows)]
        else:
            parts = [(0, 0, columns, rows)]
        for (side, label), (left, top, wide, tall) in zip(self.sides, parts):
            side.cell, shape = size, media.pixels(side.path)
            caption = f"{label} · {shape[0]} × {shape[1]}" if shape else label
            out.append(f"\x1b[{top + 1};{left + 2}H{FAINT}{visible(caption, max(1, wide - 2))}\x1b[0m")
            out.append(side.place(wide, max(1, tall - 1), left, None, top + 1))
        out.append(last_row(height, bar(self.status(), columns, lead)))
        term.write("".join(out))
        term.flush()
        return None

    def handle(self, event):
        """React to EVENT; False when the pager should end."""
        if clicked(event, self.row, self.spans) == "turn":
            self.stacked = not self.stacking
        if not isinstance(event, Key):
            return True
        key = event.char if event.name == "char" else event.name
        if key in ("q", "esc") or (event.name == "char" and event.ctrl and event.char == "c"):
            return False
        if key == "v" and not event.ctrl and len(self.sides) == 2:
            self.stacked = not self.stacking
        return True

    def choices(self):
        two = len(self.sides) == 2
        return [(SIDE_BY_SIDE, not self.stacking), (STACKED, self.stacking)] * two + [(CLOSE, None)]

    def choose(self, choice):
        if choice in (SIDE_BY_SIDE, STACKED):
            self.stacked = self.stacking = choice == STACKED
        return choice != CLOSE

    def close(self, term):
        for side, _ in self.sides:
            side.close(term)
        shutil.rmtree(self.work, ignore_errors=True)


class Popup:
    """A right click's menu, at the pointer and inside the pane: CHOICES a row each, (label, whether it is the one on,
    None: no check), Enter or a click picking one, Esc or a click outside dropping it."""

    def __init__(self, choices, y, x, columns, rows):
        self.choices, self.index = choices, 0
        self.checks = any(on is not None for _, on in choices)
        self.wide = max(width(label) for label, _ in choices) + (6 if self.checks else 4)
        self.top = max(0, min(y, rows - 3 - len(choices)))
        self.left = max(0, min(x, columns - self.wide))

    def draw(self):
        """The menu as escapes: a box over the pane (a background of its own, over a picture), the chosen row lit."""
        rows = [f"{FRAME}┌{'─' * (self.wide - 2)}┐"]
        for n, (label, on) in enumerate(self.choices):
            ground = LIT if n == self.index else MENU
            mark = ("✓ " if on else "  ") if self.checks else ""
            text = f" {mark}{label}".ljust(self.wide - 2)
            if on and self.checks and n != self.index:                  # its ✓ in the accent, every check's colour
                text = f" {ACCENT}✓{ground} {text[3:]}"
            rows.append(f"{FRAME}│{ground}{text}{FRAME}│")
        rows.append(f"{FRAME}└{'─' * (self.wide - 2)}┘")
        return "".join(f"\x1b[{self.top + n + 1};{self.left + 1}H{row}\x1b[0m" for n, row in enumerate(rows))

    def handle(self, event):
        """EVENT on the menu: the choice's label, "" when it is dropped, None while it stays."""
        if isinstance(event, Key):
            if event.name in ("up", "down"):
                self.index = (self.index + (1 if event.name == "down" else -1)) % len(self.choices)
            elif event.name == "enter":
                return self.choices[self.index][0]
            elif event.name == "esc" or event.name == "char" and event.char == "q":
                return ""
            return None
        if not isinstance(event, Mouse) or event.kind not in ("press", "move"):
            return None
        row = event.y - self.top - 1
        inside = 0 <= row < len(self.choices) and self.left <= event.x < self.left + self.wide
        if event.kind == "move":
            self.index = row if inside else self.index
            return None
        return self.choices[row][0] if inside else ""


def viewer(spec):
    """SPEC's view: a changed picture's before and after, an SVG or a page as its code and its picture, an image, a
    PDF, audio or a video drawn, else the pager over its lines."""
    if spec.get("change"):
        return PictureChange(spec)
    if isinstance(spec.get("views"), list) and any(isinstance(view, dict) and isinstance(view.get("lines"), list)
                                                   for view in spec["views"]):
        return Views(spec)
    if spec.get("picture") and filekinds.kind_of(spec["picture"]) in ("svg", "html"):
        return PictureAndCode(spec)
    if spec.get("picture") and filekinds.kind_of(spec["picture"]) == "pdf":
        return Pdf(spec["picture"], spec.get("title") or "")
    if spec.get("picture") and filekinds.kind_of(spec["picture"]) in ("audio", "video"):
        return Clip(spec["picture"], spec.get("title") or "")
    if spec.get("picture"):
        return Picture(spec["picture"], spec.get("title") or "", told=True)
    lines = load(spec)
    return Pager(lines, spec.get("title") or "", spec.get("line"), spec.get("open"),
                 changes(lines) if spec.get("changes") else ())


def redraw(view, term, drawn):
    """VIEW drawn again where it or the pane's size changed since DRAWN; what it is drawn for now. The size is the one
    before it draws: a pane resized while a picture is made (a moment) is drawn again at the next look."""
    size = term.size()
    if (view, view.shown(), size) != drawn:
        view.draw(term)
        drawn = (view, view.shown(), size)
    return drawn


def stamp(path):
    """What tells a spec written to PATH from the one before (written whole, in a new file put in place)."""
    try:
        info = os.stat(path)
    except OSError:
        return None
    return info.st_mtime_ns, info.st_size, info.st_ino


def spec_at(path):
    """The spec in PATH, or None."""
    try:
        with open(path, encoding="utf-8") as f:
            spec = json.load(f)
    except (OSError, ValueError):
        return None
    return spec if isinstance(spec, dict) else None


def again(old, spec, term):
    """SPEC's view anew, its file saved in the user's editor (e): as OLD showed it, the same view, divider and way."""
    old.close(term)
    fresh = viewer(spec)
    fresh.view, fresh.share, fresh.stacked = old.view, old.share, old.stacked
    fresh.picture.level, fresh.picture.centre = old.picture.level, old.picture.centre
    return fresh


def forget(path, seen):
    """What the pager showed forgotten (its spec at PATH, as SEEN), not the next one a sidebar wrote there meanwhile."""
    if stamp(path) == seen:
        try:
            os.remove(path)
        except OSError:
            pass


def close():
    """q: the preview tab closes, the panes beside it with it."""
    tab = os.environ.get("HERDR_TAB_ID")
    if tab:
        try:
            Herdr().call("tab", "close", tab)
        except RuntimeError:
            pass                                    # the pane closes with its shell then


def main():
    path = os.environ["HERDR_FOLD_SPEC_FILE"]
    seen, spec = stamp(path), spec_at(path)
    if spec is None:
        print(f"nothing to show: {path}")
        return 1
    if os.name == "nt":
        from keys_windows import WindowsTerminal as Terminal
    else:
        from keys_unix import UnixTerminal as Terminal
    for name in ("SIGHUP", "SIGTERM"):                # a closed tab's pane ends so: the picture's files go too
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), lambda *_: sys.exit(0))
    try:
        pager = viewer(spec)
        with Terminal() as term:
            drawn, menu, going, saved = None, None, True, stamp(spec["edit"]) if spec.get("edit") else None
            try:
                while going:
                    if stamp(path) not in (seen, None):     # the next preview, written by a sidebar
                        seen, spec = stamp(path), spec_at(path)
                        if spec is not None:
                            if isinstance(pager, (Picture, PictureAndCode)):
                                pager.close(term)
                            pager, drawn, menu = viewer(spec), None, None
                            saved = stamp(spec["edit"]) if spec.get("edit") else None
                    elif isinstance(pager, PictureAndCode) and pager.edits and stamp(pager.edits) not in (saved, None):
                        # its file saved in the user's editor (e): drawn anew
                        saved, pager, drawn, menu = stamp(pager.edits), again(pager, spec, term), None, None
                    drawn = redraw(pager, term, drawn)      # a mouse move changes nothing: no redraw
                    if menu:
                        term.write(menu.draw())
                        term.flush()
                    for event in term.read(WATCH):
                        if menu:                            # the right click's menu takes every event while it is open
                            chosen = menu.handle(event)
                            if chosen is not None:
                                menu, drawn = None, None     # its box goes with a draw anew
                                going = not chosen or pager.choose(chosen)
                        elif isinstance(event, Mouse) and event.kind == "press" and event.button == 2:
                            menu = Popup(pager.choices(), event.y, event.x, *term.size())
                        else:
                            going = pager.handle(event)
                            if isinstance(going, Popup):     # the zoom's level pressed: its levels over it
                                menu, going = going, True
                        if not going:
                            break
            finally:
                if isinstance(pager, (Picture, PictureAndCode)):
                    pager.close(term)
    finally:
        forget(path, seen)                          # q, or the tab closed otherwise (a hang-up)
    close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
