"""The left rail's place in a tab: herdr's own bar folded (Cmd+B), its spaces' marks in a pane of herdr-fold's own
(spaces_view.py) left of the agent, while herdr's is put away (src/fold_spaces.py). Open, the bar is herdr's; with a
machine saved it stays herdr's folded too: only herdr shows a machine's spaces."""
# A tab splits as [rail | agent] | right column: the rail's split is inside the agent's side, so the right column's
# width never hangs on it, and a tenth of it, the least herdr gives a pane, is as few cells as can be
import os
import sys
import time
from dataclasses import dataclass

import column
from herdr_cli import typed

RAIL = 9                    # its cells inside the frame, at least: a mark's square and two cells of air at each side
PUT_AWAY = "  # bar put away"   # the mark at the end of each of fold_spaces.py's lines in herdr's config
# Spaces' name for the "new" button's workspace while its folder is chosen, its picker's popup's title as a step under
# way (no folder gives a space this name): the picker builds the chosen folder's workspace and closes this one
PLACEHOLDER = "New space…"
VIEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spaces_view.py")
CONFIG = os.path.join("~", ".config", "herdr", "config.toml")


@dataclass
class Bar:
    """A tab's rail: its split's path, that split's cells, and the rail's own."""
    tab: str
    path: list
    total: int
    cells: int


def on():
    """Whether herdr's own bar is put away on this computer, the rail in its place."""
    try:
        with open(os.path.expanduser(CONFIG), encoding="utf-8") as f:
            return PUT_AWAY in f.read()
    except (OSError, ValueError):
        return False


def command():
    """Its program, with this Python, as typed into its pane's shell (never Windows': there herdr's own bar stays)."""
    return f"{typed(sys.executable, False)} -B {typed(VIEW, False)}"


def wanted(total):
    """The rail's cells, frame and all, in a split of TOTAL: RAIL or the least herdr gives, an odd number inside the
    frame, so each mark stands on its very middle."""
    cells = max(RAIL + column.FRAME, int(total * column.SPLIT[0] + 0.5))
    return cells + (cells - column.FRAME + 1) % 2


def share(pane):
    """The share of PANE (the agent) a new rail split off it takes; the least where herdr does not say its width."""
    try:
        rects = column.call("pane.layout", {"pane_id": pane}).get("layout", {})["panes"]
        total = next(r["rect"]["width"] for r in rects if r["pane_id"] == pane)
        return column.share(wanted(total) / total)
    except (OSError, KeyError, TypeError, StopIteration, ZeroDivisionError):
        return column.SPLIT[0]


def read(pane):
    """The rail of PANE's tab, or None: no herdr, the agent zoomed, no rail, or no agent beside it."""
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


def settle(pane):
    """PANE's rail set to its cells once it stays put, after its pane's size changed: dragged, or its window or the
    right column changed."""
    before, bar = None, read(pane)
    for _ in range(column.LOOKS):
        if bar == before:
            break
        time.sleep(column.SETTLE)
        before, bar = bar, read(pane)
    if bar and bar.total and bar.cells != wanted(bar.total):
        try:
            column.call("layout.set_split_ratio", {"tab_id": bar.tab, "path": bar.path,
                                                   "ratio": round(column.share(wanted(bar.total) / bar.total), 4)})
        except OSError:
            pass                                          # herdr stopping, or the tab gone meanwhile
