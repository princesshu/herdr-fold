"""Open a file the focused pane's output names (Cmd+Shift+L, in a herdr popup): the files its recent lines name that are
there, the newest first, each with the line it gives; Open puts text at that line in the user's editor, in a tab of its
own, and anything else in the sidebar's preview tab."""
import os
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from herdrlib import HERDR, PLUGIN_STATE  # noqa: E402
import panes  # noqa: E402  the sidebar's, on the path herdrlib gives
from named_files import LINES, folders, named, shown  # noqa: E402  the files' rules (core/named_files.py)
import panels  # noqa: E402
import preview  # noqa: E402
import statefile  # noqa: E402
from i18n import line, t  # noqa: E402
from icons import icon  # noqa: E402
from screen import after, icons_on  # noqa: E402
from tui import (BOLD, CHOSEN, CLOSE_ROOM, CLOSED, FAINT, LOOK, MARGIN, RESET, RIGHT, button_at, buttons,  # noqa: E402
                 clicked, close_button, mouse, printable, read_key, wait_and_exit)

HOME = os.path.expanduser("~")
FIRST_ROW = 3              # the list's first row on screen, under the title and the filter
DOUBLE = 0.4               # seconds within which a second click on a row opens it


class Picker:
    """The files, narrowed by what is typed; the keys and the mouse as in the folder picker."""

    def __init__(self, files, root):
        self.files, self.root, self.filt = files, root, ""
        self.chosen = self.top = 0
        self.last = None                          # the click before: its time and row (a second one there opens)

    def rows(self):
        return [one for one in self.files if self.filt.lower() in shown(one, self.root).lower()]

    def chosen_file(self):
        rows = self.rows()
        return rows[min(self.chosen, len(rows) - 1)] if rows else None

    def fit(self, height):
        """The rows on screen, HEIGHT at most, the chosen one among them."""
        rows = self.rows()
        self.chosen = min(self.chosen, max(len(rows) - 1, 0))
        self.top = min(max(self.top, self.chosen - height + 1), self.chosen)
        return rows[self.top:self.top + height]

    def press(self, key, height):
        """KEY's effect; "open", "cancel" or None."""
        if key == "\x1b[A":
            self.chosen = max(self.chosen - 1, 0)
        elif key == "\x1b[B":
            self.chosen += 1
        elif key in ("\x1b[5~", "\x1b[6~"):
            self.chosen = max(self.chosen + (height if key == "\x1b[6~" else -height), 0)
        elif key in ("\r", "\n"):
            return "open" if self.chosen_file() else None
        elif key == "\x1b" and self.filt:
            self.filt, self.chosen = "", 0
        elif key in ("\x1b", "\x03"):
            return "cancel"
        elif key in ("\x7f", "\x08"):
            self.filt, self.chosen = self.filt[:-1], 0
        elif len(key) == 1 and key.isprintable():
            self.filt, self.chosen, self.top = self.filt + key, 0, 0
        return None

    def click(self, event, now, width, height):
        """A mouse EVENT (tui.clicked()): a click chooses a row, the same one again within DOUBLE seconds opens it, a
        button opens or cancels, the wheel moves. "open", "cancel" or None."""
        button, column, at, pressed = event
        if button in (64, 65):
            self.chosen = max(min(self.chosen + (1 if button == 65 else -1), len(self.rows()) - 1), 0)
            return None
        if button != 0 or not pressed:
            return None
        shown_rows = self.fit(height)
        if at == FIRST_ROW + max(len(shown_rows), not self.files) + 1:
            label = button_at(column, picker_buttons(width, bool(self.files))[1])
            return label and ("open" if label == t("common.open") else "cancel")
        if not FIRST_ROW <= at < FIRST_ROW + len(shown_rows):
            return None
        self.chosen = self.top + at - FIRST_ROW
        if self.last and self.last[1] == self.chosen and now - self.last[0] <= DOUBLE:
            self.last = None
            return "open"
        self.last = (now, self.chosen)
        return None


def picker_buttons(width, any_file):
    """The last row: Cancel, and Open (Enter's) while there is a file to open."""
    return buttons([t("common.cancel")] + ([t("common.open")] if any_file else []), width)


def row(found, root, chosen, width, icons):
    """A file's row: its folder faint, its name, its line faint; the chosen one lit across, as the sidebar's (its faint
    parts in muted_row); a name too long for it cut at its start."""
    text = printable(shown(found, root))
    mark = icon(os.path.basename(found.path)) + after(True) if icons else ""
    cells = width - MARGIN - RIGHT - 2 - len(mark)
    text = text if len(text) <= cells else "…" + text[len(text) - cells + 1:]
    folder, _, rest = text.rpartition("/")
    name, colon, at = rest.partition(":")
    lit, faint = (CHOSEN, LOOK["faint_lit"]) if chosen else ("", FAINT)
    plain = RESET + lit                                  # back to the row's own colors after a faint part
    body = f"{faint}{folder + '/' if folder else ''}{plain}{name}{faint}{colon}{at}{plain}"
    return " " * MARGIN + f"{lit} {mark}{body}{' ' * (cells - len(text))} {RESET}"


def screen(picker, height, width):
    """The popup: the pane's folder as the title, what you type to filter by (only then), the files, Cancel and Open."""
    rows, icons, room = picker.fit(height), icons_on(PLUGIN_STATE), width - MARGIN - RIGHT - CLOSE_ROOM
    title = printable(picker.root.replace(HOME, "~", 1))
    lines = [" " * MARGIN + f"{BOLD}{title if len(title) <= room else title[:max(0, room - 1)] + '…'}{RESET}",
             " " * MARGIN + f"{picker.filt}▏" if picker.filt else ""]
    lines += [row(one, picker.root, n == picker.chosen, width, icons) for n, one in enumerate(rows, picker.top)]
    if not picker.files:
        lines.append(" " * MARGIN + FAINT + t("named.none") + RESET)
    lines += ["", picker_buttons(width, bool(picker.files))[0]]
    return "\x1b[2J\x1b[H" + "\n".join(lines)


def output(pane):
    """PANE's recent rows, as text, wrapped lines joined back."""
    try:
        out = subprocess.run([HERDR, "pane", "read", pane, "--source", "recent-unwrapped", "--lines", str(LINES)],
                             capture_output=True, text=True)
    except OSError:
        return ""
    return out.stdout if out.returncode == 0 else ""


def open_found(h, found, root, pane, state_dir=PLUGIN_STATE):
    """FOUND at its line: text in the user's editor (H: preview.Herdr), else in PANE's workspace's preview tab; a new
    one gets the panes of the plugin's PANE's tab has, its sidebar's Files view the file chosen, its folders open."""
    info = h.call("pane", "get", pane)["pane"]
    place = root if found.path.startswith(root.rstrip(os.sep) + os.sep) else os.path.dirname(found.path)
    argv = preview.editable(found.path, place) and preview.editor(found.line)
    if argv:
        return preview.open_editor(h, info["workspace_id"], place, found.path, argv)
    kinds = panels.present(h.call("pane", "list").get("panes") or []).get(info["tab_id"]) or set(panels.KINDS)
    opened, up = [], os.path.dirname(found.path)
    while up != place and up.startswith(place):
        opened.insert(0, up)
        up = os.path.dirname(up)
    seed = {"show": "files", "selected": found.path, "expanded": opened}

    def lay_out(tab):
        statefile.write(preview.seed_file(state_dir, tab), seed)
        panes.bring(h.call, tab, kinds, state_dir)

    preview.open_preview(h, info["workspace_id"], place, preview.file_spec(place, found.path, found.line), state_dir,
                         lay_out, info["tab_id"])


def main():
    pane = os.environ.get("HERDR_ACTIVE_PANE_ID")
    if not pane:
        print(line("fail", t("common.not_in_herdr")))
        wait_and_exit(1)
    root = os.environ.get("HERDR_ACTIVE_PANE_CWD") or os.getcwd()
    picker, close = Picker(named(output(pane), folders(root)), root), close_button()
    mouse(True, moves=True)
    while True:
        height, width = max(3, os.get_terminal_size().lines - 4), os.get_terminal_size().columns

        def draw():
            print(screen(picker, height, width) + close.overlay(width), end="", flush=True)

        draw()
        key = read_key(close, width, draw)
        if key == CLOSED:                             # whatever was typed: the popup goes, as Cancel
            return
        event = clicked(key)
        action = picker.click(event, time.monotonic(), width, height) if event else picker.press(key, height)
        if action == "open" and picker.chosen_file():
            return open_found(preview.Herdr(), picker.chosen_file(), root, pane)
        if action == "cancel":
            return


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except RuntimeError as err:
        print(line("fail", str(err)))
        wait_and_exit(1)
