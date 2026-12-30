"""A paste's question in herdr's popup (paste.py opens it): into another space than the one last written in it asks,
with the text's first lines; into a locked one it says so. A second Cmd+V pastes here, Tab in the space last written
in, U unlocks; Enter does nothing, as it follows a paste by habit. It reads the clipboard itself: no one hands it on."""
import os
import sys
import time
from dataclasses import dataclass

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clipboard  # noqa: E402
import column  # noqa: E402
import locks  # noqa: E402
import paste  # noqa: E402
import theme  # noqa: E402
import wire  # noqa: E402
from agent_setup import KNOWN  # noqa: E402
from herdr_cli import Herdr  # noqa: E402
from icons import MARK_TEXT, MARKS, glyphs  # noqa: E402
from panels import PLUGIN  # noqa: E402
from screen import Style, truncate, width  # noqa: E402
from spaces_view import letter  # noqa: E402
from widgets import wrap  # noqa: E402
from window import Window  # noqa: E402

ENTRY, INTO = "paste", "PASTE_INTO"       # its [[panes]] in herdr-plugin.toml; the pane it is about, all it is told
WIDE, WIDEST, FRAME = 56, 80, (3, 2)      # its cells inside herdr's frame, more for long names; the frame's own
LINES = 3                                 # the text's rows shown at most
SIDE, NAME = 2, 7                         # the first column; the question, after the space's mark
MARK, SAID, TEXT = 1, 3, 5                # the question's row, the sentence's, the first of the text's block
PASTE, TAB, UNLOCK, ESC = "⌘V", "Tab", "U", "Esc"
HELD = 0.4                                # seconds it takes a Cmd+V for the one that opened it, still held down
ALONE = 0.15                              # and those an answer has no other Cmd+V in: a held key's come closer


@dataclass(frozen=True)
class Words:
    """What the popup says of a paste SEEN (paste.look()): the question, the space's name and color, the branch and
    the agent there, the sentence under it and the space it names, the keys."""
    asks: str
    name: str
    color: str
    where: str
    said: str
    last: str
    keys: list


def words_for(state_dir, seen, found):
    """The Words for SEEN, by herdr's panes FOUND and its workspaces."""
    spaces = {one["workspace_id"]: one for one in wire.call("workspace.list", {}).get("workspaces") or []}
    names = {id: one.get("label") or "" for id, one in spaces.items()}
    marks, name = column.kept(state_dir).get("marks"), names.get(seen.space, "")
    pane = next((one for one in found if one.get("pane_id") == seen.pane), {})
    agent, branch = pane.get("agent"), (spaces.get(seen.space, {}).get("tokens") or {}).get("repo_branch")
    last, shut = names.get(seen.last) if seen.last != seen.space else None, seen.verdict == "locked"
    said = " ".join(filter(None, ("Nothing was pasted." if shut else "", "You last wrote in " if last else "")))
    return Words(f"{name} is locked" if shut else f"Paste into {name}?", name,
                 MARKS.get((marks if isinstance(marks, dict) else {}).get(name)) or next(iter(MARKS.values())),
                 " · ".join(filter(None, (branch, agent and KNOWN.get(agent, {}).get("name", agent)))),
                 said, last or "", [*([] if shut else [(PASTE, "Paste here", True)]),
                                    *([(TAB, f"Paste in {last}", True)] if last and seen.last_pane else []),
                                    *([(UNLOCK, "Unlock", True)] if shut else []), (ESC, "Cancel", True)])


def size(words, text):
    """The cells and rows WORDS need inside the frame, with TEXT's first lines where it is asked about (not None)."""
    foot = sum(width(key) + 1 + width(said) + 3 for key, said, _on in words.keys) - 3
    cells = min(WIDEST, max(WIDE, foot + 2 * SIDE, NAME + width(words.asks) + 2 + width(words.where) + SIDE,
                            width(words.said + words.last) + 2 * SIDE))
    return cells, TEXT + (len(first_lines(text, cells)) + 3 if text is not None else 0) + 2


def first_lines(text, cells):
    """TEXT's first LINES rows as they stand in a popup of CELLS, empty ones before it left out, … where it goes on."""
    cells -= 2 * SIDE + 2                                          # the block's own cell of air at each side
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip("\n")[:LINES * (cells + 1) * 2].expandtabs(4)
    rows = [text[start:end].rstrip() for start, end in wrap(text, cells)]
    return rows if len(rows) <= LINES else [*rows[:LINES - 1], truncate(rows[LINES - 1] + "…", cells)]


def open_popup(state_dir, seen, found, text):
    """The popup for SEEN, a paste of TEXT, as large as its words; OSError in herdr's own where it opens none."""
    cells, rows = size(words_for(state_dir, seen, found), text if seen.verdict == "ask" else None)
    wire.call("plugin.pane.open", {
        "plugin_id": PLUGIN, "entrypoint": ENTRY, "placement": "popup", "focus": True, "env": {INTO: seen.pane},
        "width": cells + FRAME[0], "height": rows + FRAME[1]})


class PasteView(Window):
    def __init__(self, terminal, herdr, state_dir, pane, clock=time.monotonic):
        super().__init__(terminal, herdr, state_dir, clock)
        self.text = clipboard.read()                  # what is shown is what goes in, whatever is copied meanwhile
        found = wire.call("pane.list", {}).get("panes") or []
        self.seen = paste.look(state_dir, found, pane)
        self.quit = not (self.text and self.seen)     # the pane closed, or the clipboard emptied, since
        self.words = None if self.quit else words_for(state_dir, self.seen, found)
        self.answers_from = clock() + HELD
        self.last, self.due = None, None              # the last Cmd+V; when it is an answer, with none after it

    def key(self, key):
        now = self.clock()
        if key.name == "cmd+v":
            alone = now >= self.answers_from and (self.last is None or now >= self.last + ALONE)
            self.last, self.due = now, now + ALONE if alone else None
        elif key.name == "tab":
            self.press(("key", TAB))
        elif key.name == "char" and key.char in "uU" and not (key.ctrl or key.alt):
            self.press(("key", UNLOCK))

    def press(self, target):
        """A key of the foot, by hand or the mouse; one it does not show does nothing."""
        seen, name = self.seen, target[1]
        if name not in [key for key, *_ in self.words.keys] or self.running & {"answer"}:
            return
        self.error = None
        if name == PASTE:
            self.answer(lambda: self.put(seen.space, seen.pane))
        elif name == TAB:
            self.answer(lambda: (wire.call("pane.focus", {"pane_id": seen.last_pane}),
                                 self.put(seen.last, seen.last_pane)))
        elif name == UNLOCK:
            self.answer(lambda: locks.lock(None, seen.folder, False))

    def answer(self, work):
        self.job("answer", work, lambda _: setattr(self, "quit", True))

    def put(self, space, pane):
        """The text into PANE, whose SPACE is then the one last written in."""
        paste.send(pane, self.text)
        paste.wrote(self.state_dir, space, pane)

    def tick(self):
        changed = super().tick()
        if self.due is not None and self.clock() >= self.due:
            self.due = None
            self.press(("key", PASTE))
        return changed

    def deadlines(self):
        return super().deadlines() + ([self.due] if self.due is not None else [])

    def draw(self):
        canvas, words = self.blank(), self.words
        cells, shut = canvas.width, self.seen.verdict == "locked"
        if shut:
            canvas.put(MARK, SIDE, f" {glyphs(self.icons)['lock']} ", Style(fg="muted", bg="input"))
        else:
            canvas.put(MARK, SIDE, f" {letter(words.name)} ", Style(fg=MARK_TEXT, bg=words.color, bold=True))
        x = canvas.put(MARK, NAME, truncate(words.asks, max(1, cells - NAME - SIDE)), Style(fg="text", bold=True)) + 2
        canvas.put(MARK, x, truncate(words.where, max(0, cells - x - SIDE)), Style(fg="muted"))
        x = canvas.put(SAID, SIDE, words.said, Style(fg="muted"))
        canvas.put(SAID, x, truncate(words.last, max(0, cells - x - SIDE)), Style(fg="text"))
        foot = TEXT
        if not shut:
            lines = first_lines(self.text, cells)
            canvas.shape(TEXT, SIDE, cells - 2 * SIDE, len(lines), "input")
            for y, line in enumerate(lines, TEXT + 1):
                canvas.put(y, SIDE + 1, line, Style(fg="text", bg="input"))
            foot += len(lines) + 3
        if self.error:
            canvas.put(foot, SIDE, truncate(self.error, cells - 2 * SIDE), Style(fg="deleted"))
        else:
            self.foot(canvas, foot, SIDE, words.keys)
        self.put_up(canvas)


def main():
    from keys_unix import UnixTerminal
    PasteView(UnixTerminal(), Herdr(), theme.plugin_state(), os.environ.get(INTO)).run()


if __name__ == "__main__":
    main()
