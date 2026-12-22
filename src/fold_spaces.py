"""Spaces and Sessions folded to a narrow bar of states and first letters, or opened again (Cmd+B): herdr takes the
bar's width and rows from its config.toml, so folding is a change there, each changed line kept over it as a comment.
Usage: fold_spaces.py [fold|open CONFIG]   no argument: the key's; else the installer's, exit 1: nothing to change"""
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from herdr_toml import HEADER, KEY, depth, parse  # noqa: E402
from herdrlib import herdr  # noqa: E402
from i18n import t  # noqa: E402

CONFIG = os.path.join("~", ".config", "herdr", "config.toml")
VIEWS = os.path.join("~", ".local", "state", "herdr", "client-shell", "local-*.json")   # herdr's own fold is kept there
WIDTH = 10                    # cells: herdr's own words in the bar whole (" new menu"), "● L" under a machine's name
WAS, NOW = "# bar open: ", "  # bar folded"             # a line as it is with the bar open; a line of the folded one
NAME_COLOR = re.compile(r'token\s*=\s*"pane"[^}]*?fg\s*=\s*("[^"]*")')        # the theme's, from the Sessions rows


def folded(text):
    return any(raw.endswith(NOW) for raw in text.split("\n"))


def opened(text):
    """TEXT (a config.toml) with the bar open, as it was before fold()."""
    if not folded(text):
        return text
    return "\n".join(raw[len(WAS):] if raw.startswith(WAS) else raw for raw in text.split("\n")
                     if not raw.endswith(NOW))


def fold(text):
    """TEXT (a config.toml) with the bar folded, or None: a file not read for sure, or its bar's tables inline."""
    parsed = parse(text)
    if parsed is None or parsed[3] & {"ui", "ui.sidebar", "ui.sidebar.spaces", "ui.sidebar.agents"}:
        return None
    if folded(text):
        return text
    color = NAME_COLOR.search(text)
    style = f"{f'fg = {color.group(1)}, ' if color else ''}bold = true"
    wanted = {"ui": {"sidebar_min_width": WIDTH, "sidebar_max_width": WIDTH},
              "ui.sidebar.spaces": {"rows": f'[["state_icon", {{ token = "$initial", {style} }}]]'},
              "ui.sidebar.agents": {"rows": f'[["state_icon", {{ token = "pane", {style} }}]]'}}
    out, table, heads, still_open = [], "", {}, 0
    for raw in text.split("\n"):
        if still_open > 0:                                    # a value over several lines goes with its first
            still_open += depth(raw)
            out.append(WAS + raw)
            continue
        header, key = HEADER.match(raw), KEY.match(raw) if not raw.lstrip().startswith("#") else None
        if header:
            table = header.group(2) if header.group(1) == "[" else None
        if key and key.group(1) in wanted.get(table, {}):
            still_open = depth(key.group(2))
            out.append(WAS + raw)
            continue
        out.append(raw)
        if header and table in wanted:
            heads[table] = len(out)
    for name, at in sorted(heads.items(), key=lambda head: -head[1]):         # from the last: the places stay right
        out[at:at] = [f"{key} = {value}{NOW}" for key, value in wanted[name].items()]
    end = len(out) - (out[-1] == "")
    out[end:end] = [raw for name, keys in wanted.items() if name not in heads
                    for raw in [f"[{name}]{NOW}", *(f"{key} = {value}{NOW}" for key, value in keys.items())]]
    return "\n".join(out)


def changed(path, how):
    """CONFIG at PATH rewritten by HOW (fold, opened): whether it said anything new; None: left alone."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new = how(text)
    if new is None or new == text:
        return None if new is None else False
    with open(path, "w", encoding="utf-8") as f:              # in place: a link to a dotfiles folder stays one
        f.write(new)
    return True


def folded_by_herdr():
    """Whether herdr's own fold is on: no width or row of the config shows then, and only herdr's » opens it."""
    try:
        with open(max(glob.glob(os.path.expanduser(VIEWS)), key=os.path.getmtime), encoding="utf-8") as f:
            return json.load(f).get("sidebar_collapsed") is True
    except (ValueError, OSError, AttributeError):             # none kept yet, or not as herdr writes it
        return False


def toggle():
    """The key's: the bar folded, or opened again; where that cannot show, why, as herdr's own notification."""
    path = os.path.expanduser(CONFIG)
    why = t("fold.by_herdr") if folded_by_herdr() else None
    if not why:
        with open(path, encoding="utf-8") as f:
            how = opened if folded(f.read()) else fold
        why = t("fold.unsure") if changed(path, how) is None else None
    if why:
        herdr("notification", "show", t("fold.title"), "--body", why, "--sound", "none", check=False)
    else:
        herdr("server", "reload-config", check=False)


def main(args):
    if args[:1] in (["fold"], ["open"]) and len(args) == 2:
        return 0 if changed(args[1], fold if args[0] == "fold" else opened) else 1
    if args:
        sys.exit(__doc__)
    toggle()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
