# Generated from core/theme.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""herdr-fold's one palette, every TUI surface's (sidebar, popups, preview, Claude's status line): the terminal's 16
colors, following its theme, unless colors.json (the theme setter's, in STATE) gives a role its own (muted_row: faint
on a lit row; panel: the menus'; bar: the left rail's; account: the start-up rule's blue); #rrggbb is that color."""
import json
import os
import re

# the terminal palette's color for each role (SGR codes); a badge (the view tabs, a count, the status bar) on the
# terminal's own background, which reads on a dark and on a light one alike
PALETTE_FG = {"text": "39", "subtext": "39", "muted": "90", "muted_row": "90", "guide": "90", "archived": "90",
              "accent": "35", "added": "32", "modified": "33", "deleted": "31", "done": "36", "conflict": "91",
              "ignored": "90", "account": "34", "badge_text": "39", "button_text": "30"}
PALETTE_BG = {"selection": "100", "hover": "100", "badge": "49", "button": "45", "input": "100", "panel": "49",
              "bar": "49"}
# herdr's agent states as every view marks them, the TUI's column and the app's theme (tools/build.py): working in the
# accent, waiting on you (blocked) yellow, never an error's red; done, idle, unknown faint
STATE_ROLE = {"blocked": "modified", "done": "done", "working": "accent", "idle": "added", "unknown": "ignored"}
STATE_MARK = {"blocked": "●", "done": "●", "working": "●", "idle": "○", "unknown": "·"}
PALER = 0.4             # the share a color of its own gives up where it is not under the mouse (a space's mark)
HEX = re.compile(r"#([0-9a-fA-F]{6})")
# the sidebar plugin's state folder, whoever asks (a popup of another plugin too): colors.json, the right column's
# width as last dragged, what each tab has had
STATE = os.path.join(os.path.expanduser("~"), ".local", "state", "herdr", "plugins", "herdr-fold.sidebar")


def mark(state):
    """STATE's mark and its color, as herdr draws them; no state: a faint dot."""
    return (STATE_MARK[state], STATE_ROLE[state]) if state in STATE_MARK else ("·", "guide")


def channels(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def mix(color, toward, share):
    """COLOR moved SHARE of the way (0 to 1) toward TOWARD."""
    return "#" + "".join(f"{round(a + (b - a) * share):02x}" for a, b in zip(channels(color), channels(toward)))


def plugin_state():
    """The state folder herdr gives the sidebar's own processes (HERDR_PLUGIN_STATE_DIR), else STATE."""
    return os.environ.get("HERDR_PLUGIN_STATE_DIR") or STATE


class Theme:
    def __init__(self, colors=None):
        self.colors = {role: value for role, value in (colors or {}).items()
                       if isinstance(value, str) and HEX.fullmatch(value)}

    @classmethod
    def load(cls, state_dir=None):
        """STATE_DIR's colors.json (STATE's by default, read when asked); none or a damaged one: the terminal's own."""
        try:
            with open(os.path.join(state_dir or STATE, "colors.json"), encoding="utf-8") as f:
                colors = json.load(f)
        except (OSError, ValueError):
            colors = None
        return cls(colors if isinstance(colors, dict) else None)

    def color(self, role, ground):
        """The SGR code of ROLE as foreground ("fg") or background ("bg")."""
        value = self.colors.get(role) or (role if HEX.fullmatch(role) else None)     # a brand's own color, as it is
        if value:
            r, g, b = channels(value)
            return f"{38 if ground == 'fg' else 48};2;{r};{g};{b}"
        if ground == "fg" and role not in PALETTE_FG and role in PALETTE_BG:    # a background as a half block's color:
            return str(int(PALETTE_BG[role]) - 10)                              # its foreground code (45 → 35)
        return (PALETTE_FG if ground == "fg" else PALETTE_BG).get(role, "39" if ground == "fg" else "49")

    def paler(self, color):
        """COLOR (#rrggbb) moved PALER toward the menus' background; as it is on the terminal's own colors."""
        return mix(color, self.colors["panel"], PALER) if "panel" in self.colors else color

    def sgr(self, style):
        codes = [code for flag, code in ((style.bold, "1"), (style.underline, "4"), (style.strike, "9")) if flag]
        if style.fg:
            codes.append(self.color(style.fg, "fg"))
        if style.bg:
            codes.append(self.color(style.bg, "bg"))
        return f"\x1b[{';'.join(codes)}m" if codes else ""
