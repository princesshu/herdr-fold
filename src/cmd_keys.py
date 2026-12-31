"""The Cmd keys an editor takes: herdr runs this with the key (KEYS) in the focused pane. An editor in front there gets
its own key for it, or nothing (EDITORS); elsewhere it does its own work: Claude's search, an agent's selected text cut,
the sidebar field's whole text, the tab closed, a key passed on. herdr's bare PATH: herdrlib has HERDR_BIN_PATH."""
import os
import re
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from close_tab import close  # noqa: E402
from herdrlib import agents, herdr, pane_text  # noqa: E402
from i18n import t  # noqa: E402
from screen import width  # noqa: E402  the sidebar's, on the path herdrlib gives

KEYS = ("a", "c", "x", "z", "shift+z", "s", "f", "w")   # Cmd + A, C, X, Z, Shift + Z, S, F and W
# each editor's own select all, copy, cut, undo, redo, save, find and quit, by the program in front; macOS's nano is
# pico, which has no undo; vim's keys depend on its mode, so it gets none
EDITORS = {"micro": {"a": "ctrl+a", "c": "ctrl+c", "x": "ctrl+x", "z": "ctrl+z", "shift+z": "ctrl+y", "s": "ctrl+s",
                     "f": "ctrl+f", "w": "ctrl+q"},
           "nano": {"z": "alt+u", "shift+z": "alt+e", "s": "ctrl+s", "f": "ctrl+w", "w": "ctrl+x"},
           "pico": {"s": "ctrl+o", "f": "ctrl+w", "w": "ctrl+x"},
           "vi": {}, "vim": {}, "nvim": {}}
PASSED = ("c", "x", "s")      # outside an editor these go on to the pane as they came, as herdr passed them before
# how an agent shows what is selected, as herdr writes it in any theme: Claude on a ground of its own (its cursor is
# the inverse), Codex inverse. Neither knows Cmd+X; Backspace deletes it, copied by them as the mouse let it go
GROUND = "\x1b[48;"
SELECTED = {"claude": GROUND, "codex": "\x1b[7m"}
STYLE = re.compile(r"(\x1b\[[\d;]*m)")
RULE = "───"
OVER = re.compile("(?:─| (?! )).*─$")   # the rule over Claude's field: a chat's long title takes all but its end
MARGIN = 2                              # cells before the text in Claude's field: its sign, or blank
TAKEN_BACK = 1.0                        # seconds Claude has to show a selection made again


def editor_in(pane):
    """The editor in front in PANE, by the name herdr gives its process: the program's own (macOS's nano is pico)."""
    running = herdr("pane", "process-info", "--pane", pane, check=False).get("process_info") or {}
    names = [os.path.basename(str(p.get("name", ""))).lower() for p in running.get("foreground_processes") or []
             if isinstance(p, dict)]
    return next((name for name in names if name in EDITORS), None)


def field(rows, agent):
    """AGENT's text field in ROWS, its screen: its first row and the one after its last, or None. Claude's is between
    two rules; Codex's goes from the last › to the end of its ground, or to a rule where it has none."""
    plain = [STYLE.sub("", row).rstrip() for row in rows]
    if agent == "claude":
        end = max((n for n, row in enumerate(plain) if row.startswith(RULE)), default=0)
        over = max((n for n, row in enumerate(plain[:end]) if OVER.match(row)), default=None)
        return None if over is None else (over + 1, end)
    first = max((n for n, row in enumerate(plain) if row.startswith("›")), default=None)
    if first is None:
        return None
    past = (lambda n: GROUND not in rows[n]) if GROUND in rows[first] else (lambda n: plain[n].startswith(RULE))
    return first, next((n for n in range(first, len(rows)) if past(n)), len(rows))


def lit(row):
    """The first and the last cell of ROW that Claude shows selected, counted from 1 as the mouse's reports are."""
    at, on, cells = 0, False, []
    for part in STYLE.split(row.rstrip()):
        if part.startswith("\x1b"):
            on = part.startswith(GROUND) or on and part != "\x1b[0m"
        elif part:
            cells += [at + 1, at + width(part)] if on else []
            at += width(part)
    return cells[0], cells[-1]


def selects(pane):
    """Whether Backspace deletes what is selected in PANE: it is in its agent's text field alone. Elsewhere it would
    take the last letter typed, so one let go past the text in Claude's field is first made again, within it."""
    agent = next((a for a in agents() if a["pane_id"] == pane and a.get("agent") in SELECTED), None)
    if not agent or agent.get("agent_status") == "blocked":
        return False
    mark, again, until = SELECTED[agent["agent"]], False, time.monotonic() + TAKEN_BACK
    while True:
        rows = pane_text(pane, "--source", "visible", "--ansi").split("\n")
        first, end = field(rows, agent["agent"]) or (0, 0)
        chosen = [n for n in range(first, end) if mark in rows[n]]
        if not chosen or agent["agent"] == "codex":
            return bool(chosen)
        inside = mark not in rows[first - 1] + rows[end]
        if not inside and first > 1 and mark in rows[first - 2]:
            return False                                             # down into the field from an answer
        spans = [lit(rows[n]) for n in chosen]
        left, right = spans[0][0], spans[-1][1]
        if max(span[1] for span in spans) <= MARGIN:
            return False                                             # the field's sign alone
        if inside and left > MARGIN or time.monotonic() > until:
            return inside
        if not again:
            again = True
            herdr("pane", "send-text", pane, f"\x1b[<0;{max(left, MARGIN + 1)};{chosen[0] + 1}M"
                  f"\x1b[<32;{right};{chosen[-1] + 1}M\x1b[<0;{right};{chosen[-1] + 1}m", check=False)
        time.sleep(0.03)


def main(key):
    pane = os.environ.get("HERDR_ACTIVE_PANE_ID")
    if not pane:
        return
    editor = editor_in(pane)
    if editor:
        if EDITORS[editor].get(key):
            herdr("pane", "send-keys", pane, EDITORS[editor][key], check=False)
    elif key == "f":
        if any(a["pane_id"] == pane and a.get("agent") == "claude" for a in agents()):
            herdr("pane", "send-keys", pane, "ctrl+o", check=False)
            time.sleep(0.2)                 # Claude switches to the transcript view; only then does it understand /
            herdr("pane", "send-text", pane, "/", check=False)
    elif key == "a":
        if (herdr("pane", "get", pane, check=False).get("pane") or {}).get("label") == "sidebar":
            herdr("pane", "send-keys", pane, "f8", check=False)        # the sidebar's field that has the keys
    elif key == "w":
        if os.environ.get("HERDR_ACTIVE_TAB_ID"):
            close(os.environ["HERDR_ACTIVE_TAB_ID"])
    elif key == "x" and selects(pane):
        herdr("pane", "send-keys", pane, "backspace", check=False)
    elif key in PASSED:
        herdr("pane", "send-keys", pane, "super+" + key, check=False)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in KEYS:
        sys.exit(t("cmd_keys.usage", "|".join(KEYS)))
    main(sys.argv[1])
