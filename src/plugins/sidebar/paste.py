"""Cmd+V in the TUI, which Ghostty sends as a herdr key (src/paste_key.py): into the space last written in, or one of
herdr-fold's own fields, at once; into another space it asks, into a locked one it does not go (paste_view.py, herdr's
popup). The text goes from the clipboard to the pane alone. Usage: paste.py, by herdr's key in the pane in front."""
import contextlib
import os
import sys
from collections import namedtuple

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clipboard  # noqa: E402
import locks  # noqa: E402
import statefile  # noqa: E402
import theme  # noqa: E402
import wire  # noqa: E402

FIELDS = (wire.LEFT, wire.SIDEBAR, "Usage", "Runs", "Machines")     # herdr-fold's own panes, by their titles in herdr
WRITTEN = "written.json"      # in the sidebar's state folder: the space last written in, and its pane
KEYS = os.path.join("~", ".config", "ghostty", "herdr-fold-paste")      # there while Cmd+V comes here (paste_key.py)


# what a paste into PANE does (locks.verdict()), in SPACE on FOLDER; LAST: the space last written in, still open (None:
# none), LAST_PANE where a paste would go there (None: nowhere, or it is locked)
Look = namedtuple("Look", "verdict pane space folder last last_pane")


def guards():
    """Whether Cmd+V comes here: where it does not, a lock would refuse nothing."""
    return os.path.exists(os.path.expanduser(KEYS))


def wrote(state_dir, space, pane):
    """SPACE is the one last written in, in its PANE; kept where it can be."""
    path, now = os.path.join(state_dir, WRITTEN), {"space": space, "pane": pane}
    if statefile.read(path) != now:
        with contextlib.suppress(OSError):
            statefile.write(path, now)


def look(state_dir, found, pane):
    """The Look of a paste into PANE, by herdr's panes FOUND; None where it goes in as ever: one of herdr-fold's own
    fields, or a pane herdr does not list."""
    here = next((one for one in found if one.get("pane_id") == pane), None)
    if not here or here.get("label") in FIELDS:
        return None
    held, folders, space = locks.kept(), wire.project_folders(found), here.get("workspace_id")
    shut = {one: locks.is_locked(held["locked"], None, folder) for one, folder in folders.items()}
    written = statefile.read(os.path.join(state_dir, WRITTEN))
    last = written.get("space") if written.get("space") in folders else None
    theirs = [one for one in found if one.get("workspace_id") == last and one.get("label") not in FIELDS]
    theirs.sort(key=lambda one: (one["pane_id"] != written.get("pane"), not one.get("agent")))
    return Look(locks.verdict(space, last, shut[space], held["ask"]), pane, space, folders[space], last,
                theirs[0]["pane_id"] if theirs and last != space and not shut[last] else None)


def send(pane, text):
    """TEXT pasted into PANE as herdr pastes what the terminal gives it: never sent, its brackets as the pane has
    them."""
    wire.call("pane.send_input", {"pane_id": pane, "text": text})


def main():
    pane, state_dir = os.environ.get("HERDR_ACTIVE_PANE_ID"), theme.plugin_state()
    text = clipboard.read() if pane else ""
    if not text:
        return
    found = wire.call("pane.list", {}).get("panes") or []
    seen = look(state_dir, found, pane)
    if seen and seen.verdict != "paste":
        import paste_view                             # here alone: a paste that goes in waits for none of it
        paste_view.open_popup(state_dir, seen, found, text)
        return
    send(pane, text)
    if seen:
        wrote(state_dir, seen.space, pane)


if __name__ == "__main__":
    main()
