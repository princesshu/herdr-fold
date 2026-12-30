"""What herdr-fold's windows in herdr's popup share (Settings, Waiting for you, a paste's question): the close button at
the top right with its tip, the keys at the foot, and the ways out: the button, Esc, a click outside."""
from icons import glyphs
from loop import Loop
from screen import CHOSEN_ROW, Canvas, Style, icons_on
from vt import Focus, Key, Mouse

CLOSE_CELLS, CLOSE_TIP, TIP_DELAY = 3, "Close (Esc)", 0.5     # air, the glyph, air; its tip, after the sidebar's wait
FOREVER = 3600                # seconds: a window with nothing due


class Window(Loop):
    """A view gives press(TARGET), key(KEY) and draw(), whose canvas is blank()'s and goes to the screen by put_up()."""

    def __init__(self, terminal, herdr, state_dir, clock):
        super().__init__(terminal, herdr, state_dir, clock)
        self.icons = icons_on(state_dir)
        self.pointed = None
        self.over, self.tip = None, False      # since when the mouse rests on the close button; its tip drawn

    def handle(self, event):
        if isinstance(event, Focus):
            self.quit = self.quit or not event.gained    # a click outside: the pane clicked has the keys now
        elif isinstance(event, Key):
            if event.name == "esc" or (event.name == "char" and event.ctrl and event.char == "c"):
                self.quit = True
            else:
                self.key(event)
        elif isinstance(event, Mouse):
            target = self.canvas.hit(event.x, event.y) if self.canvas else None
            if event.kind == "move":
                if (target == "close") != (self.pointed == "close"):
                    self.over, self.tip = (self.clock() if target == "close" else None), False
                self.pointed = target
            elif event.rows:
                self.wheel(event.rows)
            elif event.kind == "press" and event.button == 0 and target:
                if target in ("close", ("key", "Esc")):
                    self.quit = True
                else:
                    self.press(target)

    def wheel(self, rows):
        """The wheel moved ROWS: nothing turns, unless the view has a list."""

    def tick(self):
        """The close button's tip come due."""
        due = self.over is not None and not self.tip and self.clock() >= self.over + TIP_DELAY
        self.tip = self.tip or due
        return due

    def deadlines(self):
        return [self.over + TIP_DELAY if self.over is not None and not self.tip else self.clock() + FOREVER]

    def blank(self):
        """A canvas with the close button alone: lit as the row's icons are, the hover's color, the glyph the text's."""
        canvas = Canvas(*self.term.size())
        corner, lit = canvas.width - CLOSE_CELLS, self.pointed == "close"
        canvas.put(0, corner, f" {glyphs(self.icons)['close']} ", Style(fg="text" if lit else "subtext",
                                                                        bg="hover" if lit else None))
        canvas.region(0, corner, canvas.width, "close")
        return canvas

    def foot(self, canvas, y, x, keys):
        """KEYS (its name, its words, whether it does anything now) on row Y from X, the name bold, a click doing it:
        ("key", its name) to press()."""
        for name, words, on in keys:
            start, lit = x, on and self.pointed == ("key", name)
            x = canvas.put(y, x, name, Style(fg="text" if on else "muted", bold=on))
            if words:
                x = canvas.put(y, x + 1, words, Style(fg="text" if lit else "subtext" if on else "muted"))
            if on:
                canvas.region(y, start, x, ("key", name))
            x += 3

    def put_up(self, canvas):
        """CANVAS on the screen, over it the close button's tip, under the button at its right edge as the sidebar's."""
        if self.tip:
            words = f" {CLOSE_TIP} "
            canvas.put(1, canvas.width - len(words), words, CHOSEN_ROW)
        self.canvas = canvas
        self.term.write(self.renderer.frame(canvas))
        self.term.flush()

