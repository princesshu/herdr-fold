"""A link clicked in a pane (Ctrl + click; the manifest's link_handlers): a page in the browser (media.browser()), a
file of this computer's in the user's editor or the preview tab, as Cmd+Shift+L's list opens one (src/open_file.py).
Usage: open_link.py, by herdr, the address and the pane in its environment."""
import json
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import media  # noqa: E402
import named_files  # noqa: E402
import panes  # noqa: E402
import preview  # noqa: E402
import theme  # noqa: E402


def open_found(herdr, found, root, pane, state_dir):
    """FOUND (named_files.Found) at its line: text in the user's editor (HERDR: preview.Herdr), else in PANE's
    workspace's preview tab (preview.show_file()); a new tab laid out as PANE's."""
    info = herdr.call("pane", "get", pane)["pane"]
    place = root if found.path.startswith(root.rstrip(os.sep) + os.sep) else os.path.dirname(found.path)
    argv = preview.editable(found.path, place) and preview.editor(found.line)
    if argv:
        return preview.open_editor(herdr, info["workspace_id"], place, found.path, argv, state_dir, preview.as_tab(
            herdr, info["tab_id"], place, found.path, state_dir, panes.bring))
    return preview.show_file(herdr, info["workspace_id"], info["tab_id"], place, found.path, found.line, state_dir,
                             panes.bring)


def open_link(herdr, address, root, pane, state_dir):
    """ADDRESS, clicked in PANE on folder ROOT, opened: None, or what to say where it is not."""
    if address.startswith(("https://", "http://")):
        return None if media.open_in_browser(address) else "No browser to open it in"
    found = named_files.linked(address, named_files.folders(root))
    if not found:
        return "The file the link names is not on this computer"
    open_found(herdr, found, root, pane, state_dir)
    return None


def main():
    address, pane = os.environ.get("HERDR_PLUGIN_CLICKED_URL"), os.environ.get("HERDR_PANE_ID")
    if not address or not pane:
        return
    herdr = preview.Herdr()
    root = json.loads(os.environ.get("HERDR_PLUGIN_CONTEXT_JSON") or "{}").get("focused_pane_cwd")
    said = open_link(herdr, address, root or os.path.expanduser("~"), pane, theme.plugin_state())
    if said:
        herdr.call("notification", "show", "The link was not opened", "--body", said, "--sound", "none")


if __name__ == "__main__":
    main()
