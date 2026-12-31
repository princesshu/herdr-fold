"""The sidebar's controls: a list that keeps its selection in view, a text field (one line, or several for the commit
message), a drop-down menu and a confirmation. Plus Action, what a view asks the app to do: the views stay free of
side effects, so they are tested without a terminal."""
import re
import time
from dataclasses import dataclass, replace

from icons import glyphs
from screen import CHOSEN_ROW, MAIN_BUTTON, PLAIN, Style, char_width, truncate, width

DOUBLE_CLICK = 0.4            # seconds: a click on the same place sooner than this after one is a double (or triple)
TURN, TURNING = 0.08, "⌟"     # a fold's chevron turning: a terminal turns nothing, so a frame at 45° between › and ⌄


class Turns:
    """The folds turning now, by key: each one's chevron at its 45° frame for TURN seconds after it flipped."""

    def __init__(self, clock=time.monotonic):
        self.clock, self.since = clock, {}

    def turn(self, key):
        self.since[key] = self.clock()

    def mark(self, icons, key, opened):
        """KEY's chevron now: the turning frame while it turns, else open or closed (glyphs())."""
        start = self.since.get(key)
        return TURNING if start is not None and self.clock() < start + TURN else glyphs(icons)[
            "open" if opened else "closed"]

    def ended(self):
        """Whether a turn ended since the last ask (its chevron to draw at rest); the ended ones forgotten."""
        now = self.clock()
        done = [key for key, start in self.since.items() if start + TURN <= now]
        for key in done:
            del self.since[key]
        return bool(done)

    def deadline(self):
        """When the next turn ends; None while none turns."""
        return min(self.since.values()) + TURN if self.since else None


TURNS = Turns()               # the program's folds: one clock for all its views


@dataclass(frozen=True)
class Action:
    name: str
    args: tuple = ()


class ListView:
    def __init__(self, height=None):
        self.height = None if height is None else max(1, height)     # None until drawn: nothing scrolls before
        self.items, self.index, self.top = [], 0, 0

    def set(self, items):
        self.items = list(items)
        self.index = min(self.index, max(0, len(self.items) - 1))
        self.fit()

    def resize(self, height):
        self.height = max(1, height)
        self.fit()

    def fit(self):
        """No empty rows below the end while items are hidden above, and the selection in view."""
        if self.height is not None:
            self.top = min(self.top, max(0, len(self.items) - self.height))
            self.keep_visible()

    def selected(self):
        return self.items[self.index] if self.items else None

    def move(self, delta):
        if self.items:
            self.index = max(0, min(len(self.items) - 1, self.index + delta))
            self.keep_visible()

    def page(self, delta):
        self.move(delta * (self.height or 1))

    def scroll(self, delta):
        """The wheel: the view moves, the selection stays."""
        self.top = max(0, min(max(0, len(self.items) - (self.height or 1)), self.top + delta))

    def keep_visible(self):
        if self.height is None:
            return
        if self.index < self.top:
            self.top = self.index
        elif self.index >= self.top + self.height:
            self.top = self.index - self.height + 1

    def thumb(self):
        """The rows of the view a scrollbar's thumb takes, their share the shown items'; none with every item shown."""
        rows, items = self.height or 0, len(self.items)
        if not rows or items <= rows:
            return range(0)
        size = max(1, rows * rows // items)
        first = round(self.top * (rows - size) / (items - rows))
        return range(first, first + size)

    def at(self, row):
        """The item index shown on ROW of the view, or None."""
        index = self.top + row
        return index if 0 <= row < (self.height or 0) and index < len(self.items) else None


class TextInput:
    def __init__(self, multiline=False, placeholder=""):
        self.multiline, self.placeholder = multiline, placeholder
        self.text, self.cursor = "", 0
        self.anchor = None            # the selection's other end (the cursor is the one that moves), or None
        self.top = 0                  # the first row shown: a text taller than the field shows from here
        self.followed = None          # the cursor and text at the last draw: the rows follow the cursor once it moves
        self.place = None             # where it was last drawn, for a click: (row, column, cells, rows)
        self.clicks = (None, 0, 0)    # the last click: when, at which index, how many in a row

    def clear(self):
        self.text, self.cursor, self.top, self.anchor = "", 0, 0, None

    def scroll(self, delta):
        """The rows shown moved by DELTA (the wheel's), the cursor where it is; the next draw keeps them on the text."""
        self.top = max(0, self.top + delta)

    def span(self):
        """The selection's (start, end), or None."""
        if self.anchor is None or self.anchor == self.cursor:
            return None
        return min(self.anchor, self.cursor), max(self.anchor, self.cursor)

    def selected(self):
        span = self.span()
        return self.text[span[0]:span[1]] if span else ""

    def cut(self):
        """The selection taken out of the text; whether there was one."""
        span, self.anchor = self.span(), None
        if span:
            self.text, self.cursor = self.text[:span[0]] + self.text[span[1]:], span[0]
        return bool(span)

    def insert(self, text):
        self.cut()
        self.text = self.text[:self.cursor] + text + self.text[self.cursor:]
        self.cursor += len(text)

    def line_start(self):
        return self.text.rfind("\n", 0, self.cursor) + 1

    def line_end(self):
        end = self.text.find("\n", self.cursor)
        return len(self.text) if end < 0 else end

    def word_start(self):
        """Where the word before the cursor starts, the spaces between them taken with it."""
        i = self.cursor
        while i and self.text[i - 1].isspace():
            i -= 1
        while i and not self.text[i - 1].isspace():
            i -= 1
        return i

    def word_at(self, i):
        """(start, end) of the word at index I (letters, digits and _), or of the one character there."""
        i = min(i, len(self.text) - 1)
        if i < 0:
            return 0, 0
        def is_word(ch):
            return ch.isalnum() or ch == "_"
        if not is_word(self.text[i]):
            return i, i + 1
        start, end = i, i + 1
        while start and is_word(self.text[start - 1]):
            start -= 1
        while end < len(self.text) and is_word(self.text[end]):
            end += 1
        return start, end

    def handle(self, key):
        """Edit by KEY; False if the key is not the field's (the view handles it)."""
        name = key.name
        if name in ("left", "right", "home", "end", "up", "down") or (name == "char" and key.ctrl and key.char in "ae"):
            return self.move(key)
        if name == "char" and key.ctrl:
            if key.char != "u":
                return False
            if not self.cut():
                start = self.line_start()
                self.text, self.cursor = self.text[:start] + self.text[self.cursor:], start
        elif name == "char" and not key.alt:
            self.insert(key.char)
        elif name == "paste":
            self.insert(key.char if self.multiline else key.char.replace("\r\n", " ").replace("\n", " "))
        elif name == "enter" and self.multiline:
            self.insert("\n")
        elif name == "f8":                     # what herdr sends a sidebar that has the keys for Cmd + A (cmd_keys.py)
            self.anchor, self.cursor = 0, len(self.text)
        elif name in ("backspace", "delete"):
            if self.cut():
                pass
            elif name == "backspace" and key.alt:                     # Option + Backspace: the word before
                start = self.word_start()
                self.text, self.cursor = self.text[:start] + self.text[self.cursor:], start
            elif name == "backspace" and self.cursor:
                self.text, self.cursor = self.text[:self.cursor - 1] + self.text[self.cursor:], self.cursor - 1
            elif name == "delete" and self.cursor < len(self.text):
                self.text = self.text[:self.cursor] + self.text[self.cursor + 1:]
        else:
            return False
        return True

    def move(self, key):
        """A cursor key (Ctrl + A and E too): with Shift the selection follows the cursor; without, Left or Right
        leaves a selection at that side, any other drops it."""
        span = self.span()
        if key.shift:
            self.anchor = self.cursor if self.anchor is None else self.anchor
        elif span and key.name in ("left", "right"):
            self.cursor, self.anchor = span[0] if key.name == "left" else span[1], None
            return True
        else:
            self.anchor = None
        name = {"a": "home", "e": "end"}[key.char] if key.name == "char" else key.name
        if name == "left":
            self.cursor = max(0, self.cursor - 1)
        elif name == "right":
            self.cursor = min(len(self.text), self.cursor + 1)
        elif name == "home":
            self.cursor = self.line_start()
        elif name == "end":
            self.cursor = self.line_end()
        elif self.multiline:
            column = self.cursor - self.line_start()
            if name == "up" and self.line_start() > 0:
                start = self.text.rfind("\n", 0, self.line_start() - 1) + 1
                self.cursor = min(start + column, self.line_start() - 1)
            elif name == "down" and self.line_end() < len(self.text):
                start = self.line_end() + 1
                end = self.text.find("\n", start)
                self.cursor = min(start + column, len(self.text) if end < 0 else end)
            else:
                return False
        else:
            return False
        return True

    def index_at(self, x, y):
        """The text's index at column X, row Y of the canvas where the field was last drawn: past a row's text its end,
        above or below the field the row next to it (a drag there scrolls, the rows following the cursor)."""
        if not self.place or not self.text:
            return len(self.text)
        row0, column0, cells, rows = self.place
        spans = wrap(self.text, cells)
        row = max(0, self.top + min(max(y - row0, -1), rows))
        if row >= len(spans):
            return len(self.text)
        start, end = spans[row]
        i, used = start, 0
        while i < end and used + char_width(self.text[i]) <= x - column0:
            used += char_width(self.text[i])
            i += 1
        soft_break = row + 1 < len(spans) and spans[row + 1][0] == end
        return i - 1 if soft_break and i == end else i       # the break's end shows on the next row

    def press(self, x, y, now=None):
        """A click at column X, row Y: the cursor there, where a drag selects from; a second one there soon after
        selects its word, a third the whole text."""
        now = time.monotonic() if now is None else now
        at = self.index_at(x, y)
        last, where, count = self.clicks
        count = count + 1 if last is not None and now - last <= DOUBLE_CLICK and where == at else 1
        self.clicks = (now, at, count)
        if count == 1:
            self.anchor = self.cursor = at
        elif count == 2:
            self.anchor, self.cursor = self.word_at(at)
        else:
            self.anchor, self.cursor = 0, len(self.text)

    def drag(self, x, y):
        """The mouse dragged to column X, row Y: the selection from where it was pressed to there."""
        self.anchor = self.cursor if self.anchor is None else self.anchor
        self.cursor = self.index_at(x, y)

    def lines(self, cells):
        """The text wrapped to CELLS wide rows (an empty field is one empty row)."""
        return [self.text[start:end] for start, end in wrap(self.text, cells)]

    def cursor_cell(self, cells):
        """(row, column) of the cursor in lines(CELLS): at a row's soft break it stands at the start of the next row."""
        rows = wrap(self.text, cells)
        for row, (start, end) in enumerate(rows):
            soft_break = row + 1 < len(rows) and rows[row + 1][0] == end
            if start <= self.cursor < end or (self.cursor == end and not soft_break):
                return row, width(self.text[start:self.cursor])
        return len(rows) - 1, 0

    def draw(self, canvas, y, x, cells, height, style=Style(bg="input"), focused=False):
        """Paint the field (or its placeholder) in HEIGHT rows, its selection lit; when FOCUSED, its cursor's place goes
        to the canvas, for the terminal's own cursor. Returns the rows used."""
        self.place = (y, x, cells, height)
        spans = wrap(self.text, cells)
        rows = [self.text[start:end] for start, end in spans] if self.text else [self.placeholder]
        row, column = self.cursor_cell(cells)
        # the rows at the cursor show once it moves (a key, a click, typing); until then they stay as scrolled
        if focused and (self.cursor, self.text) != self.followed:
            self.top = min(self.top, row) if row < self.top + height else row - height + 1
        self.followed = (self.cursor, self.text)
        self.top = max(0, min(self.top, len(rows) - height))
        shown, span = rows[self.top:self.top + height], self.span()
        for i in range(height):
            canvas.put(y + i, x, " " * cells, style)
        for i, text in enumerate(shown):
            text_style = style if self.text else Style(fg="muted", bg=style.bg)
            canvas.put(y + i, x, truncate(text.rstrip(" "), cells), text_style)   # the break's spaces lie past the edge
            start, end = spans[self.top + i]
            a, b = (max(start, span[0]), min(end, span[1])) if span else (0, 0)       # the row's part of it
            if a < b:
                before = width(self.text[start:a])
                canvas.put(y + i, x + before, truncate(self.text[a:b].rstrip(" "), cells - before),
                           Style(fg=style.fg, bg="selection"))
        if focused and self.top <= row < self.top + height:
            canvas.cursor = (y + row - self.top, x + min(column, cells - 1))
        canvas.region(y, x, x + cells, "input")
        return max(1, min(height, len(shown)))


def wrap(text, cells, breaks=" "):
    """TEXT's rows CELLS wide, as (start, end) index pairs: each of its lines starts a row, a row breaks after the last
    of BREAKS that fits (spaces at a break stay at its end, past the edge), a word wider than a row inside it."""
    rows, start = [], 0
    for logical in text.split("\n"):
        end = start + len(logical)
        row, used, after_space, i = start, 0, None, start
        while i < end:
            ch = text[i]
            if ch != " " and used + char_width(ch) > cells and i > row:
                row_end = after_space if after_space is not None and after_space > row else i
                rows.append((row, row_end))
                row, after_space = row_end, None
                used = width(text[row:i])
                continue
            used += char_width(ch)
            if ch in breaks:
                after_space = i + 1
            i += 1
        rows.append((row, end))
        start = end + 1
    return rows


MENU_WIDEST = 14              # a menu's cells at least, as herdr's own


def draw_tip(canvas, tip, x, y, inset=0, middle=False, breaks=" /"):
    """TIP under row Y (above it where the rows below are too few) from column X, or with its MIDDLE there, whole inside
    INSET cells from the pane's sides, a cell of air round it where its words have room; one too wide for a row goes on
    in the next after one of BREAKS (a path after a /, a count's dot with its count)."""
    room = max(1, canvas.width - 2 * inset)
    air = int(max(width(word) for word in re.split(f"[{re.escape(breaks)}]", tip)) + 2 <= room)
    glued = tip.replace(" · ", " ·\u00a0")                                  # "Changes · 2" breaks before its dot
    lines = [glued[start:end].rstrip().replace("\u00a0", " ")
             for start, end in wrap(glued, max(1, room - 2 * air), breaks=breaks)]
    cells = max(width(line) for line in lines) + 2 * air
    top = y + 1 if y + len(lines) < canvas.height else max(0, y - len(lines))
    left = max(inset, min(x - (cells - 1) // 2 if middle else x, canvas.width - inset - cells))
    for row, line in enumerate(lines):
        label = truncate(" " * air + line + " " * air, room)
        canvas.put(top + row, left, label + " " * (cells - width(label)), CHOSEN_ROW)


class Keyed(str):
    """A menu's line that a key does too: the line's words, KEY dim at its right."""

    def __new__(cls, words, key):
        made = super().__new__(cls, words)
        made.key = key
        return made


class Row(str):
    """A menu's choice in columns (a filter's value): ON its check (None: no column), MARK (glyph, role) in its slot,
    ROLE its words' color, COUNT dim at its right, FAINT all dim (nothing would stay with it on, still chosen), WIDE
    its words from the mark's column (No priority, the choice of none)."""

    def __new__(cls, words, on=None, mark=None, role=None, count=None, faint=False, wide=False):
        made = super().__new__(cls, words)
        made.on, made.mark, made.role, made.count, made.faint, made.wide = on, mark, role, count, faint, wide
        return made


class Heading(str):
    """A menu's line never chosen: a group's name (dim, where the checks stand), or with HEAD what the menu acts on
    (muted, its NOTE at its right)."""

    def __new__(cls, words, note="", head=False):
        made = super().__new__(cls, words)
        made.note, made.head = note, head
        return made


TYPED = object()              # what a Menu's key answers when it changed the words in its find field


class Menu:
    """A choice a row: ↑ ↓ and Enter, or a click; drawn as herdr's own menus (an accent frame on the panel, the chosen
    row lit), a Keyed line's key dim at its right; None a rule and a Heading never chosen; Rows in columns where any has
    one; FIND a field on its first row that typing goes to (TYPED back when its words changed)."""

    def __init__(self, choices, find=None):
        self.choices, self.find = list(choices), find
        self.index = next((n for n, choice in enumerate(self.choices) if self.choosable(choice)), 0)
        self.hover = None             # the choice under the mouse: its line on the hover background, as a row's

    @staticmethod
    def choosable(choice):
        return choice is not None and not isinstance(choice, Heading)

    def columns(self):
        """The cells before a Row's words: its check's (2, the ✓ and air) where any has one, its mark's (2) too."""
        rows = [choice for choice in self.choices if isinstance(choice, Row)]
        return 2 * any(row.on is not None for row in rows), 2 * any(row.mark for row in rows)

    def point(self, target):
        """The mouse on what answers TARGET where it was last drawn: its line ("menu:N"), or none of them."""
        self.hover = int(target[5:]) if isinstance(target, str) and target.startswith("menu:") else None

    def cells(self, choice):
        """CHOICE's cells inside the menu's air: a Row's columns, words and count, a key or a note after two cells."""
        if isinstance(choice, Row):
            return sum(self.columns()) + width(choice) + (2 + width(str(choice.count)) if choice.count is not None
                                                          else 0)
        after = choice.key if isinstance(choice, Keyed) else choice.note if isinstance(choice, Heading) else ""
        return width(choice) + (2 + width(after) if after else 0)

    def width(self):
        """The cells it takes, as herdr's own: its widest choice and four more (the frame, a cell of air each side)."""
        return max(MENU_WIDEST, max(self.cells(choice) for choice in self.choices if choice is not None) + 4)

    def height(self):
        return len(self.choices) + 2 + bool(self.find)

    def at(self, y, x, cells, top, bottom, inset=0):
        """Where it goes for a click at Y, X between rows TOP and BOTTOM in a pane CELLS wide, INSET cells in from its
        sides (a view's content's: screen.PAD in its own cells): its corner there where it fits, else right above row
        Y, else moved in as far as it must; (y, x, its width)."""
        wide, high = max(1, min(cells - 2 * inset, self.width())), self.height()
        if y + high > bottom:
            y = y - high if top <= y - high and y <= bottom else bottom - high
        return max(top, y), max(inset, min(x, cells - inset - wide)), wide

    def handle(self, key):
        if key.name in ("up", "down"):
            if not any(self.choosable(choice) for choice in self.choices):
                return None
            step = 1 if key.name == "down" else -1
            self.index = (self.index + step) % len(self.choices)
            while not self.choosable(self.choices[self.index]):     # a rule or a heading: on to the next choice
                self.index = (self.index + step) % len(self.choices)
        elif key.name == "enter":
            return self.choices[self.index] if self.choosable(self.choices[self.index]) else None
        elif key.name == "esc":
            return "cancel"
        elif self.find is not None and key.name in ("char", "paste", "backspace", "delete", "left", "right"):
            before = self.find.text
            self.find.handle(key)
            return TYPED if self.find.text != before else None
        return None

    def draw(self, canvas, y, x, cells):
        frame = Style(fg="accent", bg="panel")
        canvas.put(y, x, "┌" + "─" * (cells - 2) + "┐", frame)
        if self.find is not None:
            y += 1
            canvas.put(y, x, "│ ", frame)
            canvas.put(y, x + cells - 2, " │", frame)
            self.find.draw(canvas, y, x + 2, cells - 4, 1, Style(bg="input"), focused=True)
        for i, choice in enumerate(self.choices, 1):
            if choice is None:
                canvas.put(y + i, x, "├" + "─" * (cells - 2) + "┤", frame)
                continue
            chosen = i - 1 == self.index and self.choosable(choice)
            style = (MAIN_BUTTON if chosen
                     else Style(fg="text", bg="hover" if i - 1 == self.hover and self.choosable(choice) else "panel"))
            canvas.put(y + i, x, "│", frame)                 # lit from frame to frame, a cell of air round its text
            canvas.put(y + i, x + 1, " " * (cells - 2), style)
            if isinstance(choice, Row):
                self.draw_row(canvas, y + i, x + 2, cells - 4, choice, style, chosen)
            else:
                faded = replace(style, fg="dim" if isinstance(choice, Heading) and not choice.head else "muted")
                after = choice.key if isinstance(choice, Keyed) else choice.note if isinstance(choice, Heading) else ""
                text = truncate(choice, max(0, cells - 4))
                canvas.put(y + i, x + 2, text, faded if isinstance(choice, Heading) else style)
                if text.startswith("✓ ") and not chosen and not isinstance(choice, Heading):    # a line on: its ✓
                    canvas.put(y + i, x + 2, "✓", replace(style, fg="accent"))
                if after and width(text) + 2 + width(after) <= cells - 4:
                    canvas.put(y + i, x + cells - 2 - width(after), after, style if chosen else faded)
            canvas.put(y + i, x + cells - 1, "│", frame)
            if self.choosable(choice):
                canvas.region(y + i, x + 1, x + cells - 1, f"menu:{i - 1}")
        canvas.put(y + len(self.choices) + 1, x, "└" + "─" * (cells - 2) + "┘", frame)
        return self.height()

    def draw_row(self, canvas, y, x, cells, row, style, chosen):
        """ROW from column X, CELLS wide: its check, its mark, its words, its count at the right edge."""
        check, slot = self.columns()
        tone = (lambda role: style) if chosen else (lambda role: replace(style, fg="dim" if row.faint else role))
        count = "" if row.count is None else str(row.count)
        if check and row.on:
            canvas.put(y, x, "✓", tone("accent"))
        if slot and row.mark:
            canvas.put(y, x + check, row.mark[0], tone(row.mark[1]))
        start = x + check + (0 if row.wide else slot)
        room = x + cells - start - (width(count) + 2 if count else 0)
        canvas.put(y, start, truncate(row, max(0, room)), tone(row.role or "text"))
        if count:
            canvas.put(y, x + cells - width(count), count, tone("dim"))


@dataclass
class Popup:
    """A Menu open at Y, X over a view, and what it was opened ON: a row's item, a tree's node (None: its empty space)
    or what each choice does."""
    menu: Menu
    on: object
    y: int
    x: int


class Confirm:
    """A question with Cancel, then its yes button, as the app asks; Enter presses the chosen one, which is Cancel
    until Tab or ← → chooses the other."""

    def __init__(self, question, yes):
        self.question, self.yes, self.choice = question, yes, "no"

    def handle(self, key):
        if key.name in ("tab", "backtab", "left", "right"):
            self.choice = "yes" if self.choice == "no" else "no"
        elif key.name == "enter":
            return self.choice == "yes"
        elif key.name == "char" and key.char in ("y", "Y"):
            return True
        elif key.name == "esc" or (key.name == "char" and key.char in ("n", "N")):
            return False
        return None

    def draw(self, canvas, y, x, cells):
        words, row = self.question.split(), 0
        line = ""
        for word in words:
            if line and width(line) + 1 + width(word) > cells - 2:
                canvas.put(y + row, x + 1, line, PLAIN)
                row, line = row + 1, word
            else:
                line = f"{line} {word}".strip()
        canvas.put(y + row, x + 1, truncate(line, cells - 2), PLAIN)
        row += 2
        col = x + 1
        for name, label in (("no", "Cancel"), ("yes", self.yes)):
            chosen = self.choice == name
            style = MAIN_BUTTON if chosen else Style(bg="input")
            text = f" {label} "
            end = canvas.put(y + row, col, text, style)
            canvas.region(y + row, col, end, f"confirm:{name}")
            col = end + 1
        return row + 1
