"""herdr-fold's Usage view in the TUI, opened over the tab from the Agent view's Usage (an account's, a window's):
core's report in cells, the chips, a chats filter, summary, days, a month, projects, chats, models; a window's blocks.
↑ ↓ choose a row, Enter unfolds it or opens a preview (no row: the budget), Page Up and Down scroll, Esc closes."""
import os
import sys
import time
from dataclasses import replace

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent_state  # noqa: E402
import panes  # noqa: E402
import preview  # noqa: E402
import report  # noqa: E402
import statefile  # noqa: E402
import theme  # noqa: E402
import tokens  # noqa: E402
import usage  # noqa: E402
from icons import glyphs  # noqa: E402
from layers import SWATCH, figures as meters  # noqa: E402
from loop import Loop  # noqa: E402
from prices import money  # noqa: E402
from screen import CHOSEN_CHIP, CHOSEN_ROW, INSET, SPIN, SPINNER, Canvas, Style, icons_on, truncate, width  # noqa: E402
from settings import CLOSE_CELLS, CLOSE_TIP, TIP_DELAY  # noqa: E402
from vt import Focus, Key, Mouse  # noqa: E402
from words import tokens as short  # noqa: E402
from chat_list import FILTER  # noqa: E402
from widgets import TextInput, wrap  # noqa: E402

POLL = 60.0                   # seconds between two reads while open
ALL = "All agents"            # the first account chip's words before core's report tells them
ACCOUNT = "HERDR_FOLD_USAGE_ACCOUNT"          # the account the view opens filtered to (agent_panel.py's Open Usage)
OPENS = "HERDR_FOLD_USAGE_PERIOD"             # the period it opens on: a window's, from the Agent view's meter of it
LOADING, FAILED, READING = "Loading usage…", "Couldn't read the usage", "Reading chats…"
FILES_READING, FILES_FAILED = "Reading files…", "Couldn't read its files"
SHUT, OPEN = "›", "⌄"         # a chat's row or a list's fold, folded and unfolded
KEYS = ("q", "a", "/")        # the characters the view takes as keys: another starts the filter, as `/` does
ABOUT = "~"                   # before an estimated figure: a file's tokens (core's prices.ABOUT, a dollar figure's)
CHART = 5                     # rows of a day's column, an eighth of a row its least step
SPARK = " ▁▂▃▄▅▆▇█"           # a cell of a day's column by the eighths of it filled
MONTH = 24                    # cells of a month's bar: its budget, or its pace where that is more
PACE = "│"                    # where the month's pace ends, on its bar
DAY_STEPS = (1, 2, 5, 10, 15)  # days between two of a month's named days: the smallest that fits
NAME, SPACE, AGENT = 20, 14, 20               # cells a project's name, a chat's space, a model's agent keep
WIDE = 90                     # cells from which the tables show every column
WINDOW_WIDE = 80              # cells from which a window's chats show their space, model and turns
BUDGET, PER_MONTH = "Monthly budget", "a month"     # the budget's form, as the Herdr app's
SAVE, CANCEL = "Save", "Cancel"
AMOUNT = 12                   # cells of a budget's field
TEXTS = ("Space", "Model", "Agent")    # core's columns of names, left-aligned: every other is a figure


def figures(period, agents, theme, home, account=None, state=None):
    """On a job's thread: what the accounts cost in PERIOD (ACCOUNT's alone), {"report": core's, "left": the bytes of
    chats still to read}: the token index brought on by one look (core bounds it), then the report from it;
    AGENTS the agents' list (their plans), THEME the pane's ground and text (the models' colors)."""
    state = state or statefile.folder()
    left = tokens.index(state, home)["left"]
    return {"report": report.report(state, home, period, account, agents=agents, theme=theme), "left": left}


def chat_files(period, agent, session, account, home, state=None):
    """On a job's thread: what a chat's files cost it in PERIOD (ACCOUNT's window), core's chat_files()."""
    return report.chat_files(state or statefile.folder(), home, period, agent, session, account)


def period_said(period, short=False):
    """PERIOD's words on its chip, as core says them: Today, 7 days, 30 days, the month in full (SHORT: Nov), 5h
    limit, Week limit."""
    month = report.MONTHS[time.localtime().tm_mon - 1]
    return report.WINDOWS[period] if period in report.WINDOWS else report.PERIODS[period][1] or (
        month[:3] if short else month)


def tail(path, cells):
    """PATH in CELLS, its end kept from a folder's edge where one fits (…/routes/shelves.py), else by its letters."""
    if width(path) <= cells:
        return path
    cut = next((n for n, ch in enumerate(path) if ch == os.sep and width(path[n:]) < cells), None)
    while cut is None and width(path) > cells > 1:
        path = "…" + path[2:] if path.startswith("…") else "…" + path[1:]
    return "…" + path[cut:] if cut is not None else path if width(path) <= cells else ""


def day_color(day):
    """The color of the model DAY cost the most in, None for a day with no cost."""
    return max(day["models"], key=lambda one: one["cost"])["color"] if day["models"] else None


def chart(daily, rows=CHART):
    """DAILY (the report's) as columns of ROWS cells, the lowest first, each (block, its color, the color over it):
    a day's models stacked in the legend's order, the costliest day ROWS high, a day with any cost never empty."""
    top, units, found = max([day["total"] for day in daily] + [0]), rows * 8, []
    for day in daily:
        spans, sum_, before = [], 0.0, 0
        for one in day["models"]:
            sum_ += one["cost"]
            upto = round(units * sum_ / top) if top else 0
            if upto > before:
                spans.append((before, upto, one["color"]))
                before = upto
        if day["total"] > 0 and not spans:
            spans = [(0, 1, day_color(day))]
        column, whole = [], spans[-1][1] if spans else 0
        for n in range(rows):
            low, high = 8 * n, min(whole, 8 * n + 8)
            inside = [(max(a, low), min(b, high), color) for a, b, color in spans if a < high and b > low]
            if not inside:
                column.append((" ", None, None))
            elif len(inside) == 1:
                column.append((SPARK[high - low], inside[0][2], None))
            elif high - low == 8:                       # two models meet in a whole cell: the upper one its ground
                column.append((SPARK[inside[0][1] - low], inside[0][2], inside[1][2]))
            else:                                       # in the column's top cell: the larger part's color
                column.append((SPARK[high - low], max(inside, key=lambda one: one[1] - one[0])[2], None))
        found.append(column)
    return found


def day_labels(daily, pitch):
    """The days' numbers under their columns PITCH cells apart, [(column, number)], as the app's axisLabels: the last
    day, the first and each month's 1st always; between them a month's days at the smallest of DAY_STEPS that fits
    (1 3 5, 1 5 10 15); each a cell clear of the next, the one named first giving way last."""
    numbers = [day["label"].split()[-1] for day in daily]
    clear = max([len(number) for number in numbers] + [1]) + 1
    step = next((step for step in DAY_STEPS if step * pitch >= clear), None)
    ends = {len(numbers) - 1: 0, 0: 1}
    ranked = sorted(range(len(numbers)), key=lambda n: (ends.get(n, 2 if numbers[n] == "1" else 3), n))
    found = {}
    for n in ranked:
        if n not in ends and numbers[n] != "1" and not (step and numbers[n].isdigit()
                                                        and int(numbers[n]) % step == (step == 2)):
            continue
        if all((n - other) * pitch > len(numbers[other]) if other < n else (other - n) * pitch > len(numbers[n])
               for other in found):
            found[n] = (n * pitch, numbers[n])
    return [found[n] for n in sorted(found)]


def pace_bar(month, cells=MONTH):
    """A month against its budget in CELLS: (the cells spent, the cells the budget takes, the cell its pace ends in,
    None before core tells one), the whole the budget, or the pace where that is more."""
    paced = month.get("paced", True)
    scale = max(month["budget"], month["pace"] if paced else 0, month["today"])
    spent = min(cells, max(1 if month["today"] > 0 else 0, round(cells * month["today"] / scale)))
    pace = min(cells - 1, int(cells * month["pace"] / scale)) if paced else None
    return spent, max(1, round(cells * month["budget"] / scale)), pace


class Row:
    """A line of the view: what it puts where, what answers a press there, the key it is for ↑ ↓ and its band."""

    def __init__(self):
        self.parts, self.regions, self.field, self.key, self.band = [], [], None, None, None

    def put(self, x, words, style=Style(fg="text")):
        self.parts.append((x, words, style))
        return x + width(words)

    def right(self, end, words, style=Style(fg="text")):
        self.parts.append((end - width(words), words, style))
        return end - width(words)

    def draw(self, canvas, y):
        if self.band:                       # a chosen row: its words on its band, the dim ones readable there
            canvas.band(y, self.band)
        for x, words, style in self.parts:
            canvas.put(y, x, words, replace(style, bg=style.bg or self.band, fg="muted_row" if self.band
                                            and style.fg == "muted" else style.fg) if self.band else style)
        for x0, x1, target in self.regions:
            canvas.region(y, x0, x1, target)
        if self.field:
            field, x, focused = self.field
            field.draw(canvas, y, x, AMOUNT, 1, Style(fg="text", bg="input"), focused)


class UsageView(Loop):
    def __init__(self, terminal, herdr, state_dir, clock=time.monotonic, home=None, state=None):
        super().__init__(terminal, herdr, state_dir, clock)
        opens = os.environ.get(OPENS, "")
        self.period = opens if opens in report.PERIODS or opens in report.WINDOWS else report.PERIOD
        asked = os.environ.get(ACCOUNT, "")
        self.agent = asked if usage.KEY.fullmatch(asked) else None     # the account it is narrowed to: None for all
        self.home, self.state = home or os.path.expanduser("~"), state or statefile.folder()
        self.icons = icons_on(state_dir)
        self.report = self.agents = None  # core's report and agents' list, as last read
        self.reading = False              # chats still being read
        self.failed = None                # why the last read gave nothing
        self.read_at = None
        self.top = 0                      # the first line shown under the chips
        self.form = None                  # the budget's form: {"fields": {account: TextInput}, "at", "error"}
        self.chosen = None                # the row the keys are on: ("chat", account, agent, session), ("file", …)
        self.unfolded = {}                # the chats unfolded, (agent, session): its window's account (None)
        self.files = {}                   # their files as core read them, by (agent, session); None while read
        self.stops = []                   # the rows ↑ ↓ stop on, as last drawn: (line, key)
        self.twelve = False               # hours as 12 with AM and PM (the status line's word for this machine)
        self.more = set()                 # the lists unfolded past their first rows: "chats", ("window", …)…
        self.field = TextInput(placeholder=FILTER)        # the chats' filter, as Chats' own
        self.finding = False              # the keys typing into it
        self.pointed = None
        self.over, self.tip = None, False      # since when the mouse rests on the close button; its tip drawn
        self.height, self.count = 1, 0    # the body's rows and its lines, as last drawn
        self.ask()

    # --- reading

    def ask(self):
        """The report read on a job's thread (the agents told once, kept by core); once more when asked while that
        runs, so the last choice lands last."""
        self.read_at = self.clock()
        if "report" in self.running:
            self.again.add("report")
            return
        period, agent, home, state, agents = self.period, self.agent, self.home, self.state, self.agents
        colors = self.renderer.theme.colors            # button_text is the pane's own ground (the theme setter's)
        theme = (colors.get("button_text"), colors.get("text"))

        def work():
            told = agents or agent_state.machine_agents(home)
            return {**figures(period, told, theme, home, agent, state), "agents": told, "asked": (period, agent),
                    "twelve": usage.twelve_hours(home)}

        self.job("report", work, self.got)

    def got(self, found):
        again = "report" in self.again
        self.again.discard("report")
        if found and found["asked"] == (self.period, self.agent):
            self.report, self.agents, self.twelve = found["report"], found["agents"], found["twelve"]
            self.period = self.report["period"]["id"]     # a window no account in scope tells: core's opening one
            self.reading, self.failed = bool(found["left"]), None
            for chat in self.unfolded:
                self.ask_files(chat)
        if again or found and found["left"]:
            self.ask()

    def ask_files(self, chat):
        """CHAT's files ((agent, session), unfolded) read by core on a job's thread; a failure said in their place."""
        name, (agent, session) = f"files {chat}", chat
        if name in self.running:
            return
        period, account, home, state = self.period, self.unfolded[chat], self.home, self.state

        def work():
            try:
                return {"files": chat_files(period, agent, session, account, home, state), "asked": (period, chat)}
            except (OSError, ValueError) as err:
                return {"files": {"error": str(err) or type(err).__name__}, "asked": (period, chat)}

        def got(found):
            if found["asked"] == (self.period, chat) and chat in self.unfolded:
                self.files[chat] = found["files"]
        self.job(name, work, got)

    def collect(self):
        """A read that failed says so in the report's place (the loop's error line is the sidebar's)."""
        answered = super().collect()
        if self.error:
            self.failed, self.error = self.error, None
        return answered

    def keyed(self):
        """The accounts a budget can be set for, as core's report tells them: those on an API key, each its key, name
        and budget; none under a window, which shows no month."""
        return [] if (self.report or {}).get("windows") is not None else (self.report or {}).get("budgets") or []

    def periods(self):
        """The periods' chips, as core's report lists them (a window's where an account in scope tells it); before a
        report, the calendar's."""
        told = (self.report or {}).get("filters", {}).get("periods")
        return [one["id"] for one in told] if told else list(report.PERIODS)

    def accounts(self):
        """The accounts' chips, [(key, name)], as core's report names them: every one, then each; before a report, the
        default ones."""
        told = (self.report or {}).get("filters", {}).get("agents")
        return [(one["id"], one["label"]) for one in told] if told else [(None, ALL)] + [
            (agent, usage.NAMES[agent]) for agent in usage.AGENTS]

    # --- what it does

    def handle(self, event):
        if isinstance(event, Focus):
            self.quit = self.quit or not event.gained    # a click outside: the pane clicked has the keys now
        elif isinstance(event, Key):
            self.key(event)
        elif isinstance(event, Mouse):
            target = self.canvas.hit(event.x, event.y) if self.canvas else None
            if event.kind == "move":
                if (target == "close") != (self.pointed == "close"):
                    self.over, self.tip = (self.clock() if target == "close" else None), False
                self.pointed = target
            elif event.kind in ("wheel_up", "wheel_down"):
                self.scroll(3 if event.kind == "wheel_down" else -3)
            elif event.kind == "press" and event.button == 0 and target:
                self.press(target)

    def key(self, key):
        if self.form:
            return self.form_key(key)
        name = key.char if key.name == "char" and not (key.ctrl or key.alt) else key.name
        typed = key.name == "char" and not (key.ctrl or key.alt) and key.char.isprintable()
        if typed and (self.finding or key.char not in KEYS) or name == "backspace" and self.field.text:
            self.find(key)
        elif name == "/":
            self.finding = True
        elif name == "esc" and (self.field.text or self.finding):
            self.field.clear()                          # the filter's words first, as Chats'
            self.finding, self.top = False, 0
        elif name in ("esc", "q") or (key.name == "char" and key.ctrl and key.char == "c"):
            self.quit = True
        elif name in ("tab", "backtab"):
            step, keys = -1 if name == "backtab" else 1, self.periods()
            self.choose(period=keys[(keys.index(self.period) + step) % len(keys) if self.period in keys else 0])
        elif name == "a":
            keys = [key for key, _ in self.accounts()]
            self.choose(agent=keys[(keys.index(self.agent) + 1) % len(keys) if self.agent in keys else 0])
        elif name in ("up", "down"):
            self.step(-1 if name == "up" else 1)
        elif name in ("pageup", "pagedown", "home", "end"):
            self.scroll({"pageup": -self.height, "pagedown": self.height, "home": -self.count, "end": self.count}[name])
        elif name == "enter" and self.chosen:
            self.act(self.chosen)
        elif name == "enter" and self.keyed():
            self.open_form()
        return None

    def find(self, key):
        """KEY typed into the chats' filter, the keys staying in it; another filter shows from the top."""
        was, self.finding = self.field.text, True
        self.field.handle(key)
        if self.field.text != was:
            self.top = 0

    def listed(self, rows, cut, fold, filtered=True):
        """ROWS (a list in its own order) as shown: with a filter typed, those it finds (core's found_in()), no fold;
        else, folded past its first (core's CUT), they, None for the fold's row, and the rest where FOLD is open."""
        typed = self.field.text.strip()
        if filtered and typed:
            return [one for one in rows if report.found_in(one, typed)]
        if not cut:
            return rows
        return rows[:cut["after"]] + [None] + (rows[cut["after"]:] if fold in self.more else [])

    def fold_row(self, cut, fold, pad=None):
        """A list's fold as table() takes it: its chevron and core's words, dim, pressable (after PAD)."""
        return ([pad] * bool(pad) + [(OPEN if fold in self.more else SHUT, Style(fg="muted")),
                                     (cut["words"], Style(fg="muted"))], [], ("more", fold))

    def choose(self, **chosen):
        """Another period or agent: its report read, from its top, every chat folded."""
        for name, value in chosen.items():
            setattr(self, name, value)
        self.top, self.chosen, self.unfolded, self.files, self.more = 0, None, {}, {}, set()
        self.ask()

    def scroll(self, rows):
        self.top = max(0, min(self.top + rows, self.count - self.height))

    def step(self, by):
        """↑ ↓: the next row the keys stop on (a chat's, a file's), kept in view; from none, the first or last one in
        view; past the first (the keys let go) or the last, or with none in view, the view scrolls."""
        keys, lines = [key for _, key in self.stops], dict((key, n) for n, key in self.stops)
        if self.chosen in lines:
            at = keys.index(self.chosen) + by
            if not 0 <= at < len(keys):
                self.chosen = self.chosen if by > 0 else None
                return self.scroll(by)
            self.chosen, line = keys[at], lines[keys[at]]
            self.top = min(line, max(self.top, line - self.height + 1))
            return None
        shown = [key for n, key in self.stops if self.top <= n < self.top + self.height]
        if shown:
            self.chosen = shown[0] if by > 0 else shown[-1]
            return None
        return self.scroll(by)

    def act(self, key):
        """Enter or a press on the row of KEY: a chat unfolded to its files, or folded; a file in the preview tab."""
        self.chosen = key
        if key[0] == "more":
            self.more ^= {key[1]}
        elif key[0] == "chat":
            chat = key[2:4]
            if chat in self.unfolded:
                del self.unfolded[chat]
                self.files.pop(chat, None)
            else:
                self.unfolded[chat] = key[1]
                self.ask_files(chat)
        elif key[0] == "file":
            self.show(key[4], key[5])

    def show(self, path, folder):
        """PATH in the workspace's preview tab (preview.show_file()), on a job's thread: one a new tab gets this tab's
        panes of the plugin's."""
        workspace, herdr, state_dir = os.environ.get("HERDR_WORKSPACE_ID"), self.herdr, self.state_dir
        if not workspace:
            return
        root = folder if folder and path.startswith(folder.rstrip(os.sep) + os.sep) else os.path.dirname(path)
        self.job("show", lambda: preview.show_file(herdr, workspace, preview.this_tab(herdr), root, path, None,
                                                   state_dir, panes.bring))

    def press(self, target):
        if target == "close":
            self.quit = True
        elif target == "budget":
            self.open_form()
        elif isinstance(target, tuple) and target[0] in ("chat", "file", "more"):
            self.act(target)
        elif target == "find":
            self.finding = True
        elif isinstance(target, tuple) and target[0] == "period" and target[1] != self.period:
            self.choose(period=target[1])
        elif isinstance(target, tuple) and target[0] == "agent" and target[1] != self.agent:
            self.choose(agent=target[1])
        elif isinstance(target, tuple) and target[0] == "form" and self.form:
            if target[1] == "save":
                self.save()
            elif target[1] == "cancel":
                self.form = None
            else:
                self.form["at"] = target[1]

    # --- the budget (kept in herdr-fold's own state: nothing of an agent's is written)

    def open_form(self):
        """The budget's form in the month's place: a field for each account on an API key, with what core keeps."""
        fields = {}
        for one in self.keyed():
            kept, fields[one["key"]] = one["budget"], TextInput()
            fields[one["key"]].insert("" if not kept else str(kept) if kept == int(kept) else f"{kept:.2f}")
        if fields:
            self.form = {"fields": fields, "at": next(iter(fields)), "error": None, "shown": False}

    def form_key(self, key):
        """A key in the form: Tab and ↓ step on, Shift+Tab and ↑ back; a field takes what is typed; Enter saves (on
        Cancel: leaves); Esc leaves."""
        form, at = self.form, self.form["at"]
        stops = [*form["fields"], "save", "cancel"]
        if key.name == "esc" or (key.name == "enter" and at == "cancel"):
            self.form = None
        elif key.name in ("tab", "down", "backtab", "up"):
            form["at"] = stops[(stops.index(at) + (1 if key.name in ("tab", "down") else -1)) % len(stops)]
        elif key.name == "enter":
            self.save()
        elif at in form["fields"] and form["fields"][at].handle(key):
            form["error"] = None
        return None

    def save(self):
        """The form's amounts kept by core (an empty field: no budget); one that is no amount said under them."""
        typed = {agent: field.text.strip() for agent, field in self.form["fields"].items()}
        names = {one["key"]: one["name"] for one in self.keyed()}
        for agent, text in typed.items():
            if text and not report.AMOUNT.fullmatch(text):
                self.form.update(error=f"{names.get(agent, agent)}'s budget is not an amount", at=agent)
                return
        try:
            for agent, text in typed.items():
                report.set_budget(self.state, agent, text)
        except (OSError, ValueError) as err:
            self.form["error"] = str(err) if isinstance(err, OSError) else f"{names.get(agent, agent)}'s is not an " \
                "amount"
            return
        self.form = None
        self.ask()

    # --- the loop's

    def tick(self):
        """The report read again when due; the spinner's next frame, the close button's tip come due."""
        now = self.clock()
        if now >= self.read_at + POLL and not self.form:
            self.ask()
        due = self.over is not None and not self.tip and now >= self.over + TIP_DELAY
        self.tip = self.tip or due
        return self.report is None or self.reading or self.unread() or due

    def unread(self):
        """Whether an unfolded chat's files are still being read: its spinner turns."""
        return any(chat not in self.files for chat in self.unfolded)

    def deadlines(self):
        tip = [self.over + TIP_DELAY] if self.over is not None and not self.tip else []
        spin = [self.clock() + SPIN] if self.report is None and not self.failed or self.reading or self.unread() \
            else []
        return tip + spin + [self.read_at + POLL]

    # --- drawing

    def draw(self):
        cells, rows = self.term.size()
        canvas = Canvas(cells, rows)
        head = self.chips(canvas) + 1                 # the chats' filter under the chips, as Chats' field
        self.field.draw(canvas, head - 1, INSET, cells - 2 * INSET, 1, Style(fg="text", bg="input"), self.finding)
        canvas.region(head - 1, INSET, cells - INSET, "find")
        lines = self.lines(cells)
        self.count, self.height = len(lines), max(1, rows - head - 1)
        self.stops = [(n, line.key) for n, line in enumerate(lines) if line.key]
        at = next((n for n, line in enumerate(lines) if line.field), None)
        if self.form and at is not None and not self.form["shown"]:     # the form just opened: all of it in view
            last = at + len(self.form["fields"]) + 1
            self.top = at - 1 if at - 1 < self.top else max(self.top, last + 1 - self.height)
            self.form["shown"] = True
        self.scroll(0)
        for n, line in enumerate(lines[self.top:self.top + self.height]):
            line.draw(canvas, head + 1 + n)
        if self.tip:                                  # under the button at its right edge, as the sidebar's tips
            words = f" {CLOSE_TIP} "
            canvas.put(1, cells - len(words), words, CHOSEN_ROW)
        self.canvas = canvas
        self.term.write(self.renderer.frame(canvas))
        self.term.flush()

    def chip(self, canvas, y, x, words, target, lit):
        """A chip at X: the chosen one bold on the hover's fill, the one under the mouse in the text's color. Its
        end."""
        if lit:
            canvas.chip(y, x, width(words) + 2, "hover")
        canvas.put(y, x + 1, words, CHOSEN_CHIP if lit else Style(
            fg="text" if self.pointed == target else "subtext"))
        canvas.region(y, x, x + width(words) + 2, target)
        return x + width(words) + 2

    def chips(self, canvas):
        """The calendar's periods' chips (the month as Nov where November leaves no room), the windows', then the
        accounts' (two cells further): each group beside the last where it fits, else under it, a chip that does not
        fit on the next row; the close button at the right. The rows they take."""
        cells, corner = canvas.width, canvas.width - CLOSE_CELLS
        lit = self.pointed == "close"
        canvas.put(0, corner, f" {glyphs(self.icons)['close']} ", Style(fg="text" if lit else "subtext",
                                                                        bg="hover" if lit else None))
        canvas.region(0, corner, cells, "close")
        periods = self.periods()
        calendar = [one for one in periods if one in report.PERIODS]
        short = INSET + sum(width(period_said(one)) + 3 for one in calendar) - 1 > corner
        groups = [([(("period", one), period_said(one, short), one == self.period) for one in calendar], 1),
                  ([(("period", one), period_said(one), one == self.period) for one in periods if one not in calendar],
                   1), ([(("agent", key), name, key == self.agent) for key, name in self.accounts()], 3)]
        y, x = 0, INSET
        for chips, apart in groups:
            need = sum(width(words) + 3 for _, words, _ in chips) - 1
            if chips and x > INSET:
                y, x = (y, x + apart - 1) if x + apart - 1 + need <= (corner if y == 0 else cells - INSET) \
                    else (y + 1, INSET)
            for target, words, lit in chips:
                if x > INSET and x + width(words) + 2 > (corner if y == 0 else cells - INSET):
                    y, x = y + 1, INSET
                x = self.chip(canvas, y, x, words, target, lit) + 1
        return y + 1

    def lines(self, cells):
        """Every line under the chips, in the report's order; before a report, what stands in its place."""
        found = self.report
        if found is None or found["none"]:
            row = Row()
            if self.failed:
                row.put(INSET, truncate(f"{FAILED}: {self.failed}", cells - 2 * INSET), Style(fg="deleted"))
            elif found is None or self.reading:
                frame = SPINNER[int(self.clock() / SPIN) % len(SPINNER)]
                row.put(INSET, f"{frame} {LOADING if found is None else READING}", Style(fg="muted"))
            else:
                row.put(INSET, found["none"], Style(fg="muted"))
            return [row] + ([Row()] + self.budget_form(cells) if self.form else [])
        end, words = cells - INSET, found["words"]
        if found.get("windows") is not None:            # a window's: its accounts' blocks alone
            lines = []
            for block in found["windows"]:
                lines += [Row()] * bool(lines) + self.block(found, block, end, cells >= WINDOW_WIDE)
        else:
            lines = self.summary(found, end)
            if any(day["total"] for day in found["daily"]):
                lines += [Row()] + self.per_day(found, end)
            for month in found["months"]:
                lines += [Row()] + self.month(found, month, end)
            if self.form and not found["months"]:
                lines += [Row()] + self.budget_form(cells)
            if found["projects"]:
                lines += [Row(), self.title(end, words["projects"], words["projects_note"])] + self.projects(found,
                                                                                                         end)
            lines += [Row()] + self.chats(found, end, cells >= WIDE)
            lines += [Row()] + self.models(found, end, cells >= WIDE)
        lines.append(Row())
        for said in (words["foot"], words["method"]):
            for start, stop in wrap(said, max(1, end - INSET)):
                lines.append(Row())
                lines[-1].put(INSET, said[start:stop].rstrip(), Style(fg="muted"))
        if self.reading:
            frame = SPINNER[int(self.clock() / SPIN) % len(SPINNER)]
            lines.append(Row())
            lines[-1].put(INSET, f"{frame} {READING}", Style(fg="muted"))
        return lines

    @staticmethod
    def title(end, words, note="", role="muted"):
        """A block's head: its name bold, a few words about it dim at the right."""
        row = Row()
        at = row.put(INSET, words, Style(fg="text", bold=True))
        if note and end - at - 2 > 0:
            row.right(end, truncate(note, end - at - 2), Style(fg=role))
        return row

    def summary(self, found, end):
        """The summary as aligned rows: a cell's key left, its figure and unit from one column, its line dim under."""
        cells_, lines = found["summary"], []
        value = INSET + min(max(width(cell["key"]) for cell in cells_), max(8, end - INSET - 20)) + 2
        for cell in cells_:
            row = Row()
            row.put(INSET, truncate(cell["key"], value - INSET - 2), Style(fg="subtext"))
            at = row.put(value, cell["text"], Style(fg="text", bold=True))
            if cell.get("unit") and cell.get("value") is not None:
                row.put(at + 1, truncate(cell["unit"], max(0, end - at - 1)), Style(fg="muted"))
            lines.append(row)
            if cell.get("line"):
                lines.append(Row())
                lines[-1].put(INSET + 2, truncate(cell["line"], end - INSET - 2), Style(fg="muted"))
        return lines

    def per_day(self, found, end):
        """Per day, by model: the costliest day at the right of its head, CHART rows of stacked blocks a day, the
        days' numbers under them, the legend (each model's share) wrapped under those."""
        top = found["top"]
        lines = [self.title(end, found["words"]["daily"], f"top {money(top['total'], True)}, {top['label']}" if top
                            else "")]
        room = end - INSET - 2
        pitch = 2 if 2 * len(found["daily"]) - 1 <= room else 1
        daily = found["daily"][-room:]
        columns = chart(daily)
        for n in reversed(range(CHART)):
            row = Row()
            for at, column in enumerate(columns):
                block, color, over = column[n]
                if block != " ":
                    row.put(INSET + 2 + at * pitch, block, Style(fg=color, bg=over))
            lines.append(row)
        row = Row()
        for at, number in day_labels(daily, pitch):
            row.put(INSET + 2 + at, number, Style(fg="muted"))
        lines.append(row)
        row, x = Row(), INSET
        for one in found["legend"]:
            said = f"{one['name']} {one['share']}%"
            if x > INSET and x + 2 + width(said) > end:
                lines.append(row)
                row, x = Row(), INSET
            row.put(x, SWATCH, Style(fg=one["color"]))
            x = row.put(x + 2, said, Style(fg="subtext")) + 2
        return lines + [row]

    def month(self, found, month, end):
        """A month against its budget: its bar with the pace's mark, core's words for it (yellow once over), and
        Budget…, which opens its form under them; with no budget, the words alone."""
        head = found["words"]["month"] if month["budget"] else month["label"]
        lines, row, x = [self.title(end, head, month["key"])], Row(), INSET
        over = Style(fg="modified") if month["over"] else None
        if month["budget"]:
            room = end - x - 2 - width(month["line"])           # the bar gives way to its words, to half its cells
            cells = room if MONTH // 2 <= room < MONTH else MONTH
            spent, whole, pace = pace_bar(month, cells)
            for n in range(cells):
                block = PACE if n == pace and n >= spent else "▰" if n < spent else "▱" if n < whole else " "
                row.put(x + n, block, Style(fg="text") if block == PACE else over or Style(fg="added"))
            x += cells + 2
        if width(month["line"]) > end - x:              # a narrow pane: its words under its bar
            lines.append(row)
            row, x = Row(), INSET
        row.put(x, truncate(month["line"], end - x), over or Style(fg="subtext"))
        lines.append(row)
        if self.form:                                   # in Budget…'s place, under the first month alone
            return lines + (self.budget_form(end + INSET) if month is found["months"][0] else [])
        said, row = found["words"]["budget"], Row()
        bg = "hover" if self.pointed == "budget" else "input"
        row.put(INSET, f" {said} ", Style(fg="text" if bg == "hover" else "subtext", bg=bg))
        row.regions.append((INSET, INSET + width(said) + 2, "budget"))
        return lines + [row]

    def budget_form(self, cells):
        """The budget's form, as the Herdr app's: its title, each account's field ("Codex  $ 50  a month"), why it was
        not taken, Save lit and Cancel."""
        form, at, names = self.form, self.form["at"], {one["key"]: one["name"] for one in self.keyed()}
        lines, label = [Row()], INSET + max([width(name) for name in names.values()] or [0]) + 2
        lines[0].put(INSET, BUDGET, Style(fg="text", bold=True))
        for agent, field in form["fields"].items():
            row = Row()
            row.put(INSET, names.get(agent, agent), Style(fg="text" if at == agent else "subtext"))
            row.put(label, "$", Style(fg="muted"))
            row.field = (field, label + 2, at == agent)
            row.put(label + 2 + AMOUNT + 1, PER_MONTH, Style(fg="muted"))
            row.regions.append((label, label + 2 + AMOUNT, ("form", agent)))
            lines.append(row)
        if form["error"]:
            lines.append(Row())
            lines[-1].put(INSET, truncate(form["error"], cells - 2 * INSET), Style(fg="deleted"))
        row, x = Row(), INSET
        for key, words in (("save", SAVE), ("cancel", CANCEL)):
            lit = key == "save"
            bg = "button" if lit else "hover" if at == key or self.pointed == ("form", key) else "input"
            row.put(x, f" {words} ", Style(fg="button_text", bg=bg, bold=True) if lit else Style(
                fg="text" if bg == "hover" else "subtext", bg=bg))
            row.regions.append((x, x + width(words) + 2, ("form", key)))
            x += width(words) + 3
        return lines + [row]

    def projects(self, found, end):
        """By project, in aligned columns: a name, a bar by the costliest one's cost (MONTH cells at most), the cost;
        in a narrow pane the bars go."""
        projects = found["projects"]
        name = min(NAME, max(width(one["name"]) for one in projects))
        cost = max(width(self.cost(one)) for one in projects)
        most = max([one["cost"] or 0 for one in projects])
        room = min(MONTH, end - cost - 2 - (INSET + name + 2))
        bars, lines = (room + 2 if room >= 4 else 0), []
        for one in projects:
            row, x = Row(), INSET + name + 2
            row.put(INSET, truncate(one["name"], name))
            if bars and one["cost"] and most:
                row.put(x, "▰" * max(1, round(room * one["cost"] / most)), Style(fg="muted"))
            row.right(x + bars + cost, self.cost(one), Style(fg="text" if one["cost"] is not None else "muted"))
            lines.append(row)
        return lines

    def cost(self, one):
        """ONE's cost with what it is where the row says (a chat's, a model's: value or spent, as the app's); no price
        where none is known."""
        if one["cost"] is None:
            return self.report["words"]["no_price"]
        return f"{money(one['cost'])} {one['kind']}" if one.get("kind") else money(one["cost"])

    def table(self, end, head, rows, least, note="", name=Style(fg="text", bold=True)):
        """A table's lines: HEAD's name (NAME's look), a NOTE after it, its columns' names dim; each of ROWS (parts,
        cells, key) its parts left (LEAST cells at least, an "end" part cut at its start), its cells in columns two
        apart, figures right, names (TEXTS) left; a row with a key pressable, on its band while chosen."""
        rows = [(row + (None,))[:3] for row in rows]
        widths = [max([width(name)] + [width(row[1][n][0]) for row in rows if n < len(row[1])])
                  for n, name in enumerate(head[1])]
        while widths and end - INSET - sum(size + 2 for size in widths) < least:      # the first columns go first
            widths, head, rows = widths[1:], (head[0], head[1][1:]), [(row[0], row[1][1:], row[2]) for row in rows]
        first, x = Row(), end
        for size, column in reversed(list(zip(widths, head[1]))):
            first.put(x - size, column, Style(fg="muted")) if column in TEXTS else first.right(x, column,
                                                                                              Style(fg="muted"))
            x -= size + 2
        at = first.put(INSET, truncate(head[0], max(1, x - INSET)), name)
        if note and at + 1 + width(note) <= x:
            first.put(at + 1, note, Style(fg="muted"))
        lines = [first]
        for parts, cells_, key in rows:
            row, at, x = Row(), end, end                # AT: where its parts end, by its leftmost cell with words
            for size, column, (words, role) in reversed(list(zip(widths, head[1], cells_))):
                row.put(x - size, words, Style(fg=role)) if column in TEXTS else row.right(x, words, Style(fg=role))
                x -= size + 2
                at = x if words else at
            left = INSET
            for words, style, *end_kept in parts:
                words = (tail if end_kept else truncate)(words, max(0, at - left))
                left = row.put(left, words, style) + 1
            if key:
                row.key, row.band = key, "selection" if key == self.chosen else None
                row.regions.append((INSET, end, key))
            lines.append(row)
        return lines

    def chats(self, found, end, wide):
        """Chats, the costliest first: its title and cost; in a wide pane its space, turns, tokens and the cache's share
        too, under core's columns (a chat's models are the legend's colors); its first ones and their fold, or what the
        filter finds; one unfolded with its files under it."""
        words, rows, shown = found["words"], [], self.listed(found["chats"], found.get("cut"), "chats")
        head = [name for name in found["columns"]["chats"][1:] if name != "Models"]
        for one in shown:
            cells_ = {"Space": (truncate(one["space"], SPACE), "subtext"), "Turns": (str(one["turns"]), "subtext"),
                      "Tokens": (short(one["tokens"]), "subtext"),
                      "Cache": ("–" if one["cache"] is None else f"{one['cache']}%", "subtext"),
                      "Cost": (self.cost(one), "text" if one["cost"] is not None else "muted")} if one else {}
            rows.append((self.chat_parts(one), [cells_[name] for name in head if wide or name == "Cost"],
                         ("chat", None, one["agent"], one["session"])) if one else self.fold_row(found["cut"], "chats"))
        table = self.table(end, (words["chats"], head if wide else head[-1:]), rows, 12, " · ".join(
            [words["chats_note"]] + [self.found_words(found, shown, found["count"])] * bool(self.field.text.strip())))
        lines = table[:1]
        for row, one in zip(table[1:], shown):
            files = self.file_rows(found, one, True) if one else []
            lines += [row] + (self.table(end, ("", ["Turns", "Tokens", "Share"]), files, 12)[1:] if files else [])
        if found["more"] and ("chats" in self.more or not found.get("cut")):
            lines.append(Row())
            lines[-1].put(INSET, f"+{found['more']} more", Style(fg="muted"))
        return lines

    @staticmethod
    def found_words(found, shown, count):
        """How many of a list's COUNT chats the filter finds, in core's words: 3 of 41 chats."""
        return found["words"]["found"].format(shown=len(shown), all=count)

    def chat_parts(self, one):
        """A chat's row's first cell: its chevron (unfolded or not), its title."""
        return [(OPEN if (one["agent"], one["session"]) in self.unfolded else SHUT, Style(fg="muted")),
                (one["title"], Style(fg="text"))]

    def file_rows(self, found, one, wide):
        """The rows under the chat ONE while it is unfolded, as table() takes them: each file (its path's end kept,
        its reads, ~ its tokens, its share of the chat), pressable, then Other (WIDE: with what it holds); a chat
        that keeps no tool output says so; while read, a spinner."""
        chat, words = (one["agent"], one["session"]), found["words"]
        if chat not in self.unfolded:
            return []
        answer, pad = self.files.get(chat), ("   " if wide else " ", Style())     # the path two cells in
        if answer is None:
            frame = SPINNER[int(self.clock() / SPIN) % len(SPINNER)]
            return [([pad, (f"{frame} {FILES_READING}", Style(fg="muted"))], [])]
        if "error" in answer:
            return [([pad, (f"{FILES_FAILED}: {answer['error']}", Style(fg="deleted"))], [])]
        if not answer["kept"]:
            return [([pad, (words["no_tools"], Style(fg="muted"))], [])]
        fold = ("files", one["agent"], one["session"])
        rows = [([pad, (file["path"], Style(fg="subtext"), "end")],
                 [(f"{file['reads']}×", "subtext" if file["reads"] > 1 else "muted"),
                  (f"{ABOUT}{short(file['tokens'])}", "subtext"), (f"{file['share']}%", "subtext")],
                 ("file", one["agent"], one["session"], None, file["open"], one["folder"])) if file
                else self.fold_row(answer["cut"], fold, pad)
                for file in self.listed(answer["files"], answer.get("cut"), fold, filtered=False)]
        other = [(words["other"], Style(fg="subtext"))] + [(f" {words['other_note']}", Style(fg="muted"))] * wide
        return rows + [([pad] + other, [("", "muted"), (f"{ABOUT}{short(answer['other']['tokens'])}", "subtext"),
                                         (f"{answer['other']['share']}%", "subtext")])]

    def block(self, found, block, end, wide):
        """An account's window (core's windows()): name, plan, its meters as the Agent view's Usage row draws them; its
        start, reset, tokens and value; its chats by their share, each unfolding (no Space, Model or Turns where not
        WIDE); one that tells no window its words alone."""
        row = Row()
        at = row.put(INSET, block["name"], Style(fg="text", bold=True))
        at = row.put(at + 1, block["plan"], Style(fg="muted")) if block["plan"] else at
        if block["none"]:
            row.put(at + 2, truncate(block["none"], max(0, end - at - 2)), Style(fg="muted"))
            return [row]
        shown = {"five": block["meter"], "week": None, "models": block["models"], "tight": None}
        parts = next((one for one in (meters(shown), meters(shown, models=False), meters(
            shown, bars=False, models=False)) if sum(width(words) for words, _ in one) <= end - at - 2), [])
        x = end - sum(width(words) for words, _ in parts)
        for words, role in parts:
            x = row.put(x, words, Style(fg=role))
        lines, when = [row], " · ".join(usage.reset_said(one, self.twelve) for one in (block["since"], block["resets"]))
        lines.append(Row())
        lines[-1].put(INSET + 2, truncate(when, end - INSET - 2), Style(fg="muted"))
        if INSET + 2 + width(when) + 2 + width(block["line"]) > end:      # a narrow pane: under it
            lines.append(Row())
            lines[-1].put(INSET + 2, truncate(block["line"], end - INSET - 2), Style(fg="muted"))
        else:
            lines[-1].right(end, block["line"], Style(fg="muted"))
        if not block["chats"]:
            lines.append(Row())
            lines[-1].put(INSET + 2, found["words"]["nothing"], Style(fg="muted"))
            return lines
        head, rows, fold = found["columns"]["window"], [], ("window", block["account"])
        shown = self.listed(block["chats"], block.get("cut"), fold)
        for one in shown:
            if one is None:
                rows.append(self.fold_row(block["cut"], fold))
                continue
            cells_ = [(truncate(one["space"], SPACE), "subtext"), (one["models"][0]["name"] if one["models"] else "",
                                                                   "subtext"), (str(one["turns"]), "subtext")]
            rows.append((self.chat_parts(one), (cells_ if wide else [("", "subtext")]) + [
                (short(one["tokens"]), "subtext"), ("–" if one["share"] is None else f"{one['share']}%", "text")],
                ("chat", block["account"], one["agent"], one["session"])))
            rows += [(parts, ([("", "muted")] * 2 if wide and cells_ else []) + cells_, key)
                     for parts, cells_, key in ((row + (None,))[:3] for row in self.file_rows(found, one, wide))]
        columns = head[1:] if wide else ["", *head[-2:]]
        lines += self.table(end, (f"  {head[0]}", columns), rows, 12, self.found_words(
            found, shown, block["count"]) if self.field.text.strip() else "", Style(fg="muted"))
        if block["more"] and (fold in self.more or not block.get("cut")):
            lines.append(Row())
            lines[-1].put(INSET, f"+{block['more']} more", Style(fg="muted"))
        return lines

    def models(self, found, end, wide):
        """Models: each one's color and name, its tokens by kind, its cost, under core's columns; in a wide pane its
        agent too."""
        def count(n):
            return (short(n) if n else "–", "subtext")
        head, rows = found["columns"]["models"][1:], []
        for one in found["models"]:
            cells_ = {"Agent": (truncate(one["agent"], AGENT), "subtext"), "Input": count(one["input"]),
                      "Cache write": count(one["write"]), "Cache read": count(one["read"]),
                      "Output": count(one["output"]), "Cost": (self.cost(one), "text" if one["cost"] is not None
                                                                   else "muted")}
            rows.append(([(SWATCH, Style(fg=one["color"])), (one["name"], Style(fg="text"))],
                         [cells_[name] for name in head if wide or name != "Agent"]))
        return self.table(end, (found["words"]["models"], head if wide else head[1:]), rows, 12)


def main():
    state = theme.plugin_state()
    if os.name == "nt":
        from keys_windows import WindowsTerminal as Terminal
    else:
        from keys_unix import UnixTerminal as Terminal
    UsageView(Terminal(), preview.Herdr(), state).run()


if __name__ == "__main__":
    main()
