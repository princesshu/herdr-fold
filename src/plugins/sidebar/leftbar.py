"""The left bar's place in a tab: Spaces and Sessions in a pane of herdr-fold's own (spaces_view.py) left of the agent,
where herdr's own bar is put away (src/fold_spaces.py; it stays where a machine is saved: only herdr shows a machine's
spaces). Its cells, open or folded to a rail of the spaces' marks, are the same in every tab: column.json's KEY."""
# A tab splits as [left bar | agent] | right column: the bar's split is inside the agent's side, so the right column's
# width never hangs on it, and a tenth of it, the least herdr gives a pane, is as few cells as can be
import os
import sys
import time
from dataclasses import dataclass

import column
from herdr_cli import typed
from herdr_toml import STRING, parse

KEY = "left"                # column.json's: {"open": its cells open, its frame too, as last dragged, "rail": folded}
IDEAL, LEAST = 30, 20       # its cells inside the frame open: at first, as herdr's own bar; the fewest
RAIL = 9                    # and folded, at least: a mark's square and two cells of air at each side
MOST = 0.5                  # the share of the agent's side it takes at most, open
PUT_AWAY = "  # bar put away"   # the mark at the end of each of fold_spaces.py's lines in herdr's config
# Spaces' name for the "new" button's workspace while its folder is chosen, its picker's popup's title as a step under
# way (no folder gives a space this name): the picker builds the chosen folder's workspace and closes this one
PLACEHOLDER = "New space…"
HERDRS = {"settings": "prefix+s", "help": "prefix+?", "detach": "prefix+q"}      # herdr's own keys, unset in its config
KEYCAPS = {"alt": "Option", "super": "Cmd", "cmd": "Cmd"}
VIEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spaces_view.py")
CONFIG = os.path.join("~", ".config", "herdr", "config.toml")


@dataclass
class Bar:
    """A tab's left bar: its split's path, that split's cells, and the bar's own."""
    tab: str
    path: list
    total: int
    cells: int


def on():
    """Whether herdr's own bar is put away on this computer, the left bar in its place."""
    try:
        with open(os.path.expanduser(CONFIG), encoding="utf-8") as f:
            return PUT_AWAY in f.read()
    except (OSError, ValueError):
        return False


def chord(name):
    """herdr's key for NAME (HERDRS), as theirs in its config or its own, in words: "Ctrl+B, S"."""
    try:
        with open(os.path.expanduser(CONFIG), encoding="utf-8") as f:
            keys = (parse(f.read()) or [{}])[0].get("keys", {})
    except (OSError, ValueError):
        keys = {}

    def said(key, own):
        found = next((a or b for a, b in STRING.findall(keys.get(key, ""))), own)
        return "+".join(KEYCAPS.get(part, part.capitalize()) for part in found.lower().split("+"))
    return said(name, HERDRS[name]).replace("Prefix+", said("prefix", "ctrl+b") + ", ")


def command():
    """Its program, with this Python, as typed into its pane's shell (never Windows': there herdr's own bar stays)."""
    return f"{typed(sys.executable, False)} -B {typed(VIEW, False)}"


def kept(state_dir, found=None):
    """What column.json (or FOUND, what it holds) keeps of the bar; its width None until one is dragged."""
    held = (column.kept(state_dir) if found is None else found).get(KEY)
    held = held if isinstance(held, dict) else {}
    cells = held.get("open")
    wide = cells if isinstance(cells, int) and not isinstance(cells, bool) and cells >= LEAST + column.FRAME else None
    return {"open": wide, "rail": held.get("rail") is True}


def keep(state_dir, **changes):
    """CHANGES to kept() kept; whether they were."""
    return column.change(state_dir, lambda found: {**found, KEY: {**kept(state_dir, found), **changes}})


def wanted(held, total):
    """The bar's cells, frame and all, in a split of TOTAL as HELD (kept()) has it: folded RAIL or the least herdr
    gives, an odd number inside the frame, so each mark stands on its very middle; open as last dragged."""
    if held["rail"]:
        cells = max(RAIL + column.FRAME, int(total * column.SPLIT[0] + 0.5))
        return cells + (cells - column.FRAME + 1) % 2
    return max(LEAST + column.FRAME, min(held["open"] or IDEAL + column.FRAME, int(total * MOST)))


def share(state_dir, pane):
    """The share of PANE (the agent) a new left bar split off it takes; a fifth where herdr does not say its width."""
    try:
        rects = column.call("pane.layout", {"pane_id": pane}).get("layout", {})["panes"]
        total = next(r["rect"]["width"] for r in rects if r["pane_id"] == pane)
        return column.share(wanted(kept(state_dir), total) / total)
    except (OSError, KeyError, TypeError, StopIteration, ZeroDivisionError):
        return 0.2


def read(pane):
    """The left bar of PANE's tab, or None: no herdr, the agent zoomed, no left bar, or no agent beside it."""
    found = column.layout(pane) or {}
    root = found.get("root") or {}
    path = column.find(root, column.LEFT)
    if not path or path[-1]:
        return None
    split = column.at(root, path[:-1])
    beside = column.at(split, [True])
    if split.get("direction") != "right" or column.columns(found) and beside == column.at(
            root, column.columns(found).outer + [True]):        # the agent closed: that split is the right column's
        return None
    try:
        rects = {p["pane_id"]: p["rect"] for p in column.call("pane.layout", {"pane_id": pane})["layout"]["panes"]}
        inside = [rects[name] for name in column.panes(split)]
        total = max(r["x"] + r["width"] for r in inside) - min(r["x"] for r in inside)
        return Bar(found.get("tab_id"), path[:-1], total, rects[column.at(root, path)["pane_id"]]["width"])
    except (OSError, KeyError, TypeError, ValueError):
        return None


def fit(state_dir, bar):
    """BAR set to the cells it is to have; whether it was not so already."""
    cells = wanted(kept(state_dir), bar.total)
    if cells == bar.cells:
        return False
    try:
        column.call("layout.set_split_ratio", {"tab_id": bar.tab, "path": bar.path,
                                               "ratio": round(column.share(cells / bar.total), 4)})
    except OSError:
        return False
    return True


def bars():
    """Every left bar's pane; none without herdr."""
    try:
        return [p["pane_id"] for p in column.call("pane.list", {}).get("panes") or [] if p.get("label") == column.LEFT]
    except OSError:
        return []


def spread(state_dir, first=None):
    """Every tab's left bar as kept, FIRST's (a pane) before the others'."""
    for pane in sorted(bars(), key=lambda pane: pane != first):
        bar = read(pane)
        if bar and bar.total:
            fit(state_dir, bar)


def fold(state_dir, rail, first=None):
    """The bar folded to its rail (RAIL), or opened, in every tab, FIRST's (a pane) before the others'."""
    keep(state_dir, rail=rail)
    spread(state_dir, first)


def settle(state_dir, pane, seen):
    """PANE's bar once it stays put, after its pane's size changed; SEEN: it as last settled. Dragged (its split as wide
    as then, the tab in front): kept for every tab, opened from the rail or folded to it by a drag past LEAST. Else set
    back as kept: its window, or the right column, changed. The bar now, or None: not to be read."""
    before, bar = None, read(pane)
    for _ in range(column.LOOKS):
        if bar == before:
            break
        time.sleep(column.SETTLE)
        before, bar = bar, read(pane)
    if bar is None or not bar.total:
        return None
    held = kept(state_dir)
    if bar.cells == wanted(held, bar.total):
        return bar
    if seen and (seen.tab, seen.total) == (bar.tab, bar.total) and seen.cells != bar.cells and column.front(bar.tab):
        wide = bar.cells >= LEAST + column.FRAME
        if wide:
            keep(state_dir, rail=False, open=bar.cells)
        elif not held["rail"]:
            keep(state_dir, rail=True)
        spread(state_dir, pane)
    else:
        fit(state_dir, bar)
    return read(pane)
