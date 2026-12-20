"""The folder picker for a new workspace, opened by the Spaces plugin after herdr's "new" button: herdr alone would
reuse the active workspace's folder. herdr_layout.py builds the chosen folder's workspace (or it jumps to an existing
one), and the empty one is closed."""
import collections
import os
import shutil
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from herdr_layout import LayoutError, build  # noqa: E402
from herdrlib import AGENTS, PLUGIN_STATE, free_label, herdr, project_folders  # noqa: E402
from panes import last_agent, remember_agent  # noqa: E402  the sidebar's, on the path herdrlib gives
from i18n import line, t  # noqa: E402
from projects import repositories, start  # noqa: E402
import widgets  # noqa: E402  the sidebar's, on the path herdrlib gives
from icons import icon  # noqa: E402  the sidebar's, on the path herdrlib gives
from screen import after, icons_on, truncate  # noqa: E402  the sidebar's, on the path herdrlib gives
from tui import (BOLD, CHOSEN, CLOSE_ROOM, CLOSED, FAINT, GAP, LOOK, MARGIN, RESET, RIGHT, button_at,  # noqa: E402
                 buttons, clicked, close_button, mouse, printable, read_key, wait_and_exit)

HOME = os.path.expanduser("~")
FIRST_ROW = 3              # the tree's first row on screen, under the title and the filter
DOUBLE = 0.4               # seconds within which a second click on a row opens it
ADD_MACHINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "add_machine.py")    # Add machine…'s popup
TAGS_CELLS = 8             # "git open", at a row's right end
TITLE_LEAST = 12           # a title's cells the whole agent toggle leaves at least: in less, it shows the chosen one

Row = collections.namedtuple("Row", "path name depth open")


def subfolders(path):
    """The folder's subfolders; hidden ones go at the end of the list (shown in gray)."""
    try:
        names = [e.name for e in os.scandir(path) if e.is_dir()]
    except OSError:
        return []
    return sorted(names, key=lambda n: (n.startswith("."), n.lower()))


def tree(root, opened, filt):
    """ROOT on top, open, and each open folder's subfolders under it (OPENED: the open ones), as the sidebar's Files
    view shows a folder; typing keeps the rows whose name has it (ROOT goes)."""
    rows = [Row(root, "~" if root == HOME else os.path.basename(root.rstrip(os.sep)) or root, 0, True)]

    def under(folder, depth):
        for name in subfolders(folder):
            path = os.path.join(folder, name)
            rows.append(Row(path, name, depth, path in opened))
            if path in opened:
                under(path, depth + 1)
    under(root, 1)
    return [row for row in rows[1:] if filt.lower() in row.name.lower()] if filt else rows


def indent(depth):
    """What goes before a row's mark: the top one none, the ones under it a step in, deeper ones Files' guide lines."""
    return "" if not depth else "  " + "│ " * (depth - 1)


def cells(agents):
    """The cells of a toggle of AGENTS."""
    return len(" │ ".join(f" {a} " for a in agents))


def toggled(agent, width):
    """The agents the toggle shows on a title row of WIDTH cells: all of AGENTS where they leave the title TITLE_LEAST
    cells, else the chosen AGENT alone (a click on it, as Tab, steps to the next)."""
    return AGENTS if width - MARGIN - RIGHT - CLOSE_ROOM - cells(AGENTS) - 1 >= TITLE_LEAST else (agent,)


def title_of(folder, width, agents):
    """FOLDER as the title row names it in WIDTH cells: from ~, cut with "…" where the toggle of AGENTS needs the
    room."""
    return truncate(printable(folder.replace(HOME, "~", 1)), width - MARGIN - RIGHT - CLOSE_ROOM - cells(agents) - 1)


def toggle_start(title, width, agents):
    """The toggle's first column (0-based) on the title row: at its right end, before the close button, a cell from
    the title at least."""
    return MARGIN + len(title) + max(1, width - MARGIN - RIGHT - CLOSE_ROOM - len(title) - cells(agents))


def picker_buttons(width):
    """The last row: the keys a click cannot show (where they fit), then Add machine… (as Ctrl+B, Shift+M adds one),
    Cancel and Open (Enter's)."""
    labels, keys = [t("picker.add_machine"), t("common.cancel"), t("common.open")], t("picker.keys")
    room = width - MARGIN - RIGHT - sum(len(label) + 2 + GAP for label in labels)
    return buttons(labels, width, keys if len(keys) < room else "")


class Picker:
    """The tree in the picker and what the keys and the mouse do with it, as in the sidebar's Files view: → opens a
    folder or steps into an open one, ← closes one or steps to its parent, and on the top row goes up a folder."""

    def __init__(self, root, target=None, agent=None):
        self.root, self.opened, self.filt = root, set(), ""
        self.agent = agent if agent in AGENTS else AGENTS[0]      # the toggle on the agent started last
        self.chosen = self.top = 0
        self.last = None                          # the click before: its time and row (a second one there opens)
        if target and os.path.isdir(target):      # the sidebar's New Space: on that folder, in its parent
            self.root = os.path.dirname(target.rstrip(os.sep)) or target
            self.choose(target)

    def rows(self):
        return tree(self.root, self.opened, self.filt)

    def choose(self, path):
        self.chosen = next((n for n, row in enumerate(self.rows()) if row.path == path), 0)

    def chosen_path(self):
        rows = self.rows()
        return rows[min(self.chosen, len(rows) - 1)].path if rows else None

    def fit(self, height):
        """The rows on screen, HEIGHT at most, the chosen one among them."""
        rows = self.rows()
        self.chosen = min(self.chosen, max(len(rows) - 1, 0))
        self.top = min(max(self.top, self.chosen - height + 1), self.chosen)
        return rows[self.top:self.top + height]

    def press(self, key, height):
        """KEY's effect; "open", "cancel" or None."""
        rows = self.rows()
        row = rows[self.chosen] if self.chosen < len(rows) else None
        if key == "\x1b[A":
            self.chosen = max(self.chosen - 1, 0)
        elif key == "\x1b[B":
            self.chosen += 1
        elif key in ("\x1b[5~", "\x1b[6~"):
            self.chosen = max(self.chosen + (height if key == "\x1b[6~" else -height), 0)
        elif key == "\x1b[C" and row:
            self.open_or_enter(rows, row)
        elif key == "\x1b[D" or (key in ("\x7f", "\x08") and not self.filt):
            self.close_or_up(rows, row)
        elif key in ("\x7f", "\x08"):
            self.filt, self.chosen = self.filt[:-1], 0
        elif key == "\t":
            self.step()
        elif key in ("\r", "\n") and row:
            return "open"
        elif key == "\x1b" and self.filt:
            self.filt, self.chosen = "", 0
        elif key in ("\x1b", "\x03"):
            return "cancel"
        elif len(key) == 1 and key.isprintable():
            self.filt, self.chosen, self.top = self.filt + key, 0, 0
        return None

    def shown(self, path, opened):
        """The folder at PATH opened (OPENED) or shut, its chevron turning."""
        (self.opened.add if opened else self.opened.discard)(path)
        widgets.TURNS.turn(("folder", path))

    def open_or_enter(self, rows, row):
        if not row.open:
            self.shown(row.path, True)
        elif self.chosen + 1 < len(rows) and rows[self.chosen + 1].depth > row.depth:
            self.chosen += 1

    def close_or_up(self, rows, row):
        if row is None:
            return
        if row.depth and row.open:
            self.shown(row.path, False)
        elif row.depth:
            self.chosen = next((n for n in range(self.chosen - 1, -1, -1) if rows[n].depth < row.depth), self.chosen)
        elif os.path.dirname(self.root) != self.root:    # the top row: up a folder, this one open and chosen
            below, self.root, self.top = self.root, os.path.dirname(self.root), 0
            self.opened.add(below)
            self.choose(below)

    def step(self):
        """The toggle on the next agent, the first after the last."""
        self.agent = AGENTS[(AGENTS.index(self.agent) + 1) % len(AGENTS)]

    def click(self, event, now, width, height):
        """A mouse EVENT (tui.clicked()): a click chooses a row, the same one again within DOUBLE seconds opens it, a
        click on its mark opens or closes it, the toggle chooses the agent, a button opens or cancels, the wheel moves.
        "open", "cancel", "machine" or None."""
        button, column, at, pressed = event
        if button in (64, 65):
            self.chosen = max(self.chosen - 1, 0) if button == 64 else self.chosen + 1
            return None
        if button != 0 or not pressed:
            return None
        shown = self.fit(height)
        if at == 1:
            agents = toggled(self.agent, width)
            x, start = column - 1 - toggle_start(title_of(self.root, width, agents), width, agents), 0
            for agent in agents:
                if start <= x < start + len(agent) + 2:
                    self.agent = agent
                    if len(agents) == 1:
                        self.step()
                start += len(agent) + 2 + len(" │ ")
            return None
        if at == FIRST_ROW + len(shown) + 1:
            label = button_at(column, picker_buttons(width)[1])
            return label and {t("common.open"): "open", t("picker.add_machine"): "machine"}.get(label, "cancel")
        if not FIRST_ROW <= at < FIRST_ROW + len(shown):
            return None
        row, self.chosen = shown[at - FIRST_ROW], self.top + at - FIRST_ROW
        mark = 2 + MARGIN + len(indent(row.depth))
        if row.depth and mark <= column <= mark + 1:
            self.shown(row.path, row.path not in self.opened)
            self.last = None
        elif self.last and self.last[1] == self.chosen and now - self.last[0] <= DOUBLE:
            self.last = None
            return "open"
        else:
            self.last = (now, self.chosen)
        return None


def open_workspaces(placeholder):
    """folder → workspace: every workspace's own folder (project_folders()), an agent in it or not; the "new" button's
    PLACEHOLDER is none."""
    folders = project_folders(herdr("pane", "list")["panes"])
    return {folder: ws for ws, folder in folders.items() if folder and ws != placeholder}


def is_repo(path):
    return os.path.exists(os.path.join(path, ".git"))


def close_placeholder(ws, back=False):
    """The empty workspace created by the "new" button; the last workspace is never closed. BACK (Esc): the one in
    front before it first, as herdr alone would show a neighbour of the closed one."""
    if ws and len(herdr("workspace", "list")["workspaces"]) > 1:
        came = os.environ.get("HERDR_CAME_FROM")
        if back and came and came != ws:
            herdr("workspace", "focus", came, check=False)
        herdr("workspace", "close", ws, check=False)


def open_folder(path, agent, placeholder):
    try:
        remember_agent(PLUGIN_STATE, agent)              # the next picker's, and a new agent's (Issues' To the agent)
    except OSError:
        pass                                            # the toggle starts on the first one next time
    ws = open_workspaces(placeholder).get(path)
    if not ws:
        workspaces = herdr("workspace", "list")["workspaces"]
        label = printable(free_label(path, {w["label"] for w in workspaces if w["workspace_id"] != placeholder}, HOME))
        print("\n" + t("picker.setting_up", label, agent))
        try:
            print("\n".join(build(None, agent, path, label)))
        except (LayoutError, RuntimeError) as err:
            print(line("fail", str(err)))
            wait_and_exit(1)
        ws = next((w["workspace_id"] for w in herdr("workspace", "list")["workspaces"] if w["label"] == label), None)
        if not ws:
            wait_and_exit(1)
    herdr("workspace", "focus", ws)
    close_placeholder(placeholder)


def screen(picker, opened, height, width):
    """The picker: the folder as the title with the agent toggle on its right, what you type to filter by (only then),
    the tree, and the keys that are not obvious with Cancel and Open."""
    rows, icons = picker.fit(height), icons_on(PLUGIN_STATE)
    cells = max(1, width - MARGIN - RIGHT - TAGS_CELLS - 3)     # a row across, its tags at the end, as the sidebar's
    agents = toggled(picker.agent, width)
    toggle = f" {FAINT}│{RESET} ".join(f"{LOOK['chip'] if a == picker.agent else LOOK['chip_off']} {a} {RESET}"
                                         for a in agents)
    title = title_of(picker.root, width, agents)
    lines = [" " * MARGIN + f"{BOLD}{title}{RESET}" + " " * (toggle_start(title, width, agents) - MARGIN - len(title))
             + toggle
             + " " * (CLOSE_ROOM + RIGHT), " " * MARGIN + f"{picker.filt}▏" if picker.filt else ""]
    for n, row in enumerate(rows, picker.top):
        mark = widgets.TURNS.mark(icons, ("folder", row.path), row.open) + after(icons)
        folder = icon(row.name, True, row.open) + after(True) if icons else ""
        cell = indent(row.depth) + mark + folder + printable(row.name)
        tags = " ".join(tag for tag, on in (("git", is_repo(row.path)), ("open", row.path in opened)) if on)
        chosen = n == picker.chosen
        color = CHOSEN if chosen else FAINT if row.depth and row.name.startswith(".") else ""
        faint = LOOK["faint_lit"] if chosen else FAINT
        lines.append(" " * MARGIN + f"{color} {cell[:cells]:{cells}} {faint}{tags:>{TAGS_CELLS}} {RESET}")
    lines += ["", picker_buttons(width)[0]]
    return "\x1b[2J\x1b[H" + "\n".join(lines)


def main():
    placeholder = os.environ.get("HERDR_NEW_WORKSPACE")
    for ended in (signal.SIGHUP, signal.SIGTERM):   # the popup closed from outside: the empty space goes too
        signal.signal(ended, lambda *_: (close_placeholder(placeholder, back=True), os._exit(0)))
    picker = Picker(start(repositories()), os.environ.get("HERDR_NEW_WORKSPACE_FOLDER"), last_agent(PLUGIN_STATE))
    opened, close = set(open_workspaces(placeholder)), close_button()
    mouse(True, moves=True)
    while True:
        height, width = max(3, os.get_terminal_size().lines - 6), shutil.get_terminal_size().columns

        def draw():
            print(screen(picker, opened, height, width) + close.overlay(width), end="", flush=True)

        draw()
        turning = widgets.TURNS.deadline()                 # a folder's chevron at rest again: drawn anew
        key = read_key(close, width, draw, None if turning is None else max(0.0, turning - time.monotonic()))
        if key is None:
            widgets.TURNS.ended()
            continue
        if key == CLOSED:                                  # whatever was typed: back, as Cancel
            close_placeholder(placeholder, back=True)
            return
        event = clicked(key)
        action = picker.click(event, time.monotonic(), width, height) if event else picker.press(key, height)
        if action == "open" and picker.chosen_path():
            return open_folder(picker.chosen_path(), picker.agent, placeholder)
        if action == "cancel":
            close_placeholder(placeholder, back=True)
            return
        if action == "machine":                            # Add a machine over the space you came from, once
            subprocess.Popen([sys.executable, ADD_MACHINE, "--open", str(os.getpid())], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            close_placeholder(placeholder, back=True)      # this popup gone with it: herdr shows one at a time
            return


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except RuntimeError as err:
        print(line("fail", str(err)))
        wait_and_exit(1)
