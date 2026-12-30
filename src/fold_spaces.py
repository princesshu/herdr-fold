"""herdr's own bar in its config.toml, each changed line kept as a comment: put away for herdr-fold's left bar, or, with
a machine saved (only herdr shows its spaces), in place, open or folded to first letters. Usage: fold_spaces.py (Cmd+B)
| list (Ctrl+B, w) | settle | off (the uninstaller's) | open|fold|away CONFIG | settle CONFIG [WAS]"""
# open prints what the bar was (fold, away; exit 1: open already), so an installer or the theme setter, which compare
# or change the package's own lines, puts it back: with that word, or with settle by the machines saved now
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from herdr_toml import HEADER, KEY, STRING, depth, parse  # noqa: E402
from herdrlib import PLUGIN_STATE, herdr, machines, panes  # noqa: E402
from i18n import t  # noqa: E402
from leftbar import CONFIG, PUT_AWAY  # noqa: E402  the sidebar plugin's
import leftbar  # noqa: E402
import paste_key  # noqa: E402

VIEWS = os.path.join("~", ".local", "state", "herdr", "client-shell", "local-*.json")   # herdr's own fold is kept there
WIDTH = 10                    # cells: herdr's own words in the bar whole (" new menu"), "● L" under a machine's name
PICKER = '"prefix+w"'         # herdr's own key for its Spaces list
LIST = "/usr/bin/python3 ~/.config/herdr-fold/fold_spaces.py list"
WAS = "# bar open: "          # a line as it is with the bar open
NOW = {"fold": "  # bar folded", "away": PUT_AWAY}      # the end of a line in its place, by what the bar is
NAME_COLOR = re.compile(r'token\s*=\s*"pane"[^}]*?fg\s*=\s*("[^"]*")')        # the theme's, from the Sessions rows


def state(text):
    """What the bar is in TEXT (a config.toml): fold, away, or None: open."""
    lines = text.split("\n")
    return next((how for how, end in NOW.items() if any(raw.endswith(end) for raw in lines)), None)


def opened(text):
    """TEXT with the bar open, as it was before put()."""
    how = state(text)
    if not how:
        return text
    return "\n".join(raw[len(WAS):] if raw.startswith(WAS) else raw for raw in text.split("\n")
                     if not raw.endswith(NOW[how]))


def picker(parsed):
    """The chord that opens herdr's Spaces list in PARSED (parse()): theirs, else herdr's own; None: unset, or a
    command of theirs has it."""
    tables, chords = parsed[:2]
    chord = next((a or b for a, b in STRING.findall(tables.get("keys", {}).get("workspace_picker", PICKER))), "")
    return chord if chord and chords.get(chord.lower().replace(" ", "")) != "keys.command" else None


def lines_for(text, how, chord):
    """{table: {key: value}} of a bar that is HOW, in the theme's color as TEXT's Sessions rows have it: put away it
    takes no cell (herdr 0.9.5: both widths 0) and its list's CHORD goes to the left bar, folded a mark and a letter
    each. A table of its own at the end is [[…]]."""
    cells = 0 if how == "away" else WIDTH
    wanted = {"ui": {"sidebar_min_width": cells, "sidebar_max_width": cells}}
    if how == "away" and chord:
        wanted["keys"] = {"workspace_picker": '""'}
        wanted["[keys.command]"] = {"key": json.dumps(chord), "type": '"shell"', "command": json.dumps(LIST),
                                    "description": '"Spaces: ↑ ↓ and Enter (W / S, 1–9)"'}
    if how == "fold":
        color = NAME_COLOR.search(text)
        style = f"{f'fg = {color.group(1)}, ' if color else ''}bold = true"
        wanted["ui.sidebar.spaces"] = {"rows": f'[["state_icon", {{ token = "$initial", {style} }}]]'}
        wanted["ui.sidebar.agents"] = {"rows": f'[["state_icon", {{ token = "pane", {style} }}]]'}
    return wanted


def put(text, how):
    """TEXT with the bar HOW (fold, away), or None: a file not read for sure, or its bar's tables inline."""
    if state(text) == how:
        return text
    text = opened(text)
    parsed, now = parse(text), NOW[how]
    if parsed is None or parsed[3] & {"ui", "ui.sidebar", "ui.sidebar.spaces", "ui.sidebar.agents", "keys"}:
        return None
    wanted = lines_for(text, how, picker(parsed))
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
        out[at:at] = [f"{key} = {value}{now}" for key, value in wanted[name].items()]
    end = len(out) - (out[-1] == "")
    out[end:end] = [raw for name, keys in wanted.items() if name not in heads
                    for raw in [f"[{name}]{now}", *(f"{key} = {value}{now}" for key, value in keys.items())]]
    return "\n".join(out)


def changed(path, how):
    """CONFIG at PATH with the bar HOW (None: open): whether that said anything new; None: left alone."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new = put(text, how) if how else opened(text)
    if new is None or new == text:
        return None if new is None else False
    with open(path, "w", encoding="utf-8") as f:              # in place: a link to a dotfiles folder stays one
        f.write(new)
    return True


def state_of(path):
    with open(path, encoding="utf-8") as f:
        return state(f.read())


def folded_by_herdr():
    """Whether herdr's own fold is on: no width or row of the config shows then, and only herdr's » opens it."""
    try:
        with open(max(glob.glob(os.path.expanduser(VIEWS)), key=os.path.getmtime), encoding="utf-8") as f:
            return json.load(f).get("sidebar_collapsed") is True
    except (ValueError, OSError, AttributeError):             # none kept yet, or not as herdr writes it
        return False


def left_bar():
    """The left bar's pane in the tab in front, or None; and that tab."""
    tab = os.environ.get("HERDR_ACTIVE_TAB_ID") or os.environ.get("HERDR_TAB_ID")
    found = herdr("pane", "list", check=False).get("panes") or []
    return next((p["pane_id"] for p in found if p.get("tab_id") == tab and p.get("label") == leftbar.column.LEFT),
                None), tab


def pick():
    """The keys to the left bar of the tab in front, back first where it was closed by hand."""
    pane, tab = left_bar()
    if not pane and tab:
        panes.bring(herdr, tab, {leftbar.column.LEFT}, PLUGIN_STATE)
        pane, _ = left_bar()
    if pane:
        leftbar.column.call("pane.focus", {"pane_id": pane})


def toggle(path):
    """The key's: the left bar folded or opened in every tab, the one in front first; herdr's own where that is the bar,
    and where it cannot show, why, as herdr's own notification."""
    now = state_of(path)
    if now == "away":
        leftbar.fold(PLUGIN_STATE, not leftbar.kept(PLUGIN_STATE)["rail"], left_bar()[0])
        return
    why = t("fold.by_herdr") if folded_by_herdr() else None
    if not why:
        why = t("fold.unsure") if changed(path, None if now else "fold") is None else None
    if why:
        herdr("notification", "show", t("fold.title"), "--body", why, "--sound", "none", check=False)
    else:
        herdr("server", "reload-config", check=False)


def settle(path, was=None):
    """herdr's own bar at PATH put away while no machine is saved; with one, in place (fold: as it WAS, where it was
    folded). Whether that changed anything."""
    return bool(changed(path, ("fold" if was == "fold" else None) if machines() else "away"))


def main(args):
    path = os.path.expanduser(CONFIG)
    if not args:
        toggle(path)
    elif args == ["list"]:
        pick()
    elif args in (["settle"], ["off"]):         # a machine added or removed, herdr-fold off: herdr and the tabs follow
        if paste_key.settle(args == ["settle"] and paste_key.wanted(machines())) and args == ["settle"]:
            print("late")                       # Settings': a Ghostty has yet to be told to read its config again
        if settle(path, state_of(path)) if args == ["settle"] else changed(path, None):
            herdr("server", "reload-config", check=False)
            panes.left_bars(herdr, PLUGIN_STATE)
    elif args[0] == "settle" and len(args) in (2, 3):
        settle(args[1], *args[2:])
    elif args[0] in ("open", *NOW) and len(args) == 2:
        was = state_of(args[1])
        if not changed(args[1], None if args[0] == "open" else args[0]):
            return 1
        print(was or "open")
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
