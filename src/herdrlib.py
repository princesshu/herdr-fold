"""Shared herdr helpers: the herdr CLI and its socket API, the agents and machines it reports, the right-hand column
(pane names in lowercase). herdr runs commands with a minimal PATH: herdr comes from HERDR_BIN_PATH."""
import json
import os
import re
import shutil
import socket
import subprocess
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plugins", "sidebar"))   # the column's place
import panes  # noqa: E402
# the dock's own: the agents herdr-fold starts, the "new" button's workspace's name, a folder's system, each
# workspace's own folder, one folder seen two ways
from panes import AGENTS, PLACEHOLDER, on_windows, project_folders, same_folder  # noqa: E402

HERDR = os.environ.get("HERDR_BIN_PATH") or shutil.which("herdr") or next(
    (p for p in ("/opt/homebrew/bin/herdr", "/usr/local/bin/herdr") if os.path.exists(p)), "herdr")
from theme import STATE as PLUGIN_STATE  # noqa: E402  the sidebar plugin's state folder
SIDEBAR_COMMAND = "bash ~/.config/herdr-fold/sidebar.sh"
# On Windows the pane's shell is PowerShell: it expands $HOME; the ExecutionPolicy is bypassed for this call only
WINDOWS_SIDEBAR_COMMAND = ('powershell -NoProfile -ExecutionPolicy Bypass '
                           '-File "$HOME\\.config\\herdr-fold\\sidebar.ps1"')


def herdr(*args, check=True):
    """The result part of herdr's JSON reply; with check=False, an empty dict on error."""
    out = subprocess.run([HERDR, *args], capture_output=True, text=True)
    if out.returncode != 0:
        if check:
            raise RuntimeError((out.stderr or out.stdout).strip())
        return {}
    if not out.stdout.strip():
        return {}
    data = json.loads(out.stdout)
    return data.get("result", {}) if isinstance(data, dict) else data       # `machine list --json` is a plain list


def pane_text(pane, *how):
    """What PANE shows, as `herdr pane read` with HOW gives it; "" when herdr does not."""
    try:
        out = subprocess.run([HERDR, "pane", "read", pane, *how], capture_output=True, text=True)
    except OSError:
        return ""
    return out.stdout if out.returncode == 0 else ""


def request(method, params, wait=2):
    """herdr's socket API, for what its command line has not (a workspace's move): the result part of the answer; an
    empty dict when herdr is not there, takes over WAIT seconds or refuses (an older one does not know METHOD)."""
    path = os.environ.get("HERDR_SOCKET_PATH") or os.path.join(os.path.expanduser("~"), ".config", "herdr",
                                                               "herdr.sock")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(wait)
            conn.connect(path)
            conn.sendall((json.dumps({"id": method, "method": method, "params": params}) + "\n").encode())
            answer = json.loads(conn.makefile(encoding="utf-8").readline())
    except (OSError, ValueError, AttributeError):       # AttributeError: no Unix socket on Windows
        return {}
    result = answer.get("result") if isinstance(answer, dict) else None
    return result if isinstance(result, dict) else {}


def agent_pane_ids(panes):
    """The agent panes: those where herdr sees Claude or Codex running, or that are still named "claude" / "codex"
    (e.g. after a restart, while still empty). A pane renamed after its session thus stays an agent pane."""
    running = {a["pane_id"] for a in agents() if a.get("agent") in AGENTS}
    return {p["pane_id"] for p in panes if p["pane_id"] in running or p.get("label") in AGENTS}


def sidebar_command(cwd=None):
    """The sidebar launch command for the pane's shell: the PowerShell launcher on Windows, elsewhere the bash one."""
    return WINDOWS_SIDEBAR_COMMAND if on_windows(cwd) else SIDEBAR_COMMAND


def add_column(pane_id, cwd, h=herdr, machine=None):
    """Adds the right column (sidebar over terminal) right of the pane, as wide as last dragged; noted as the tab's,
    under MACHINE's name on a connected one. `h`: the herdr caller (`herdr --machine <machine>` there, see
    restore_panes.py); `cwd` None: herdr inherits the pane's folder."""
    panes.build(h, pane_id, cwd, PLUGIN_STATE, sidebar_command(cwd), machine or "")


# A workspace's name for its folder, and its main tab's (the workspace's first tab is named as the workspace)
HOME_SPACE, ROOT_SPACE = "home", "root"
# a root (/, C:\): its drive's letter and colon, if any
ROOT = re.compile(r"([A-Za-z]:)?[\\/]")


def space_name(path, home=None, sep="/"):
    """The name of a workspace on folder PATH: its last part; HOME_SPACE for the home folder HOME (never ~ or the user's
    name); ROOT_SPACE for /, a drive's letter for its root (C: for C:\\)."""
    if home and path.rstrip(sep) == home.rstrip(sep):
        return HOME_SPACE
    root = ROOT.fullmatch(path)
    if root:
        return root.group(1) or ROOT_SPACE
    return path.rstrip(sep).split(sep)[-1] or path


def space_labels(path, home=None):
    """The names a workspace on folder PATH may get, in order: its own, then with its parent folder's, then numbered."""
    base, parent = space_name(path, home), os.path.basename(os.path.dirname(path))
    return [base] + ([f"{parent}-{base}"] if parent else []) + [f"{base}-{n}" for n in range(2, 100)]


def own_name(label):
    """herdr-fold's name for a workspace herdr named after the home folder or a root (~, or the path: /, C:\\): home,
    root, the drive's letter; None for any other LABEL."""
    if label == "~":
        return HOME_SPACE
    return space_name(label) if ROOT.fullmatch(label or "") else None


def free_label(path, taken, home=None):
    return next(label for label in space_labels(path, home) if label not in taken)


def agent_name(label, role):
    """A name herdr accepts for the agent of a pane labeled LABEL: lowercase letters, digits, - and _, at most 32,
    starting with a letter (else ROLE- goes in front)."""
    name = re.sub(r"[^a-z0-9_-]", "-", label.lower()).strip("-")[:32]
    return name if name[:1].isalpha() else f"{role}-{name}"[:32]


def agents(h=herdr):
    """The agents herdr reports (none if herdr does not answer)."""
    return h("agent", "list", check=False).get("agents", [])


def has_chat(agent):
    """True if the agent holds a chat (the sessions-view plugin's has_session marker)."""
    return "has_session" in (agent.get("tokens") or {})


def machines(h=herdr):
    """The remote machines connected in herdr: [{"label", "id", "target", "enabled", …}]."""
    found = h("machine", "list", "--json", check=False)
    return found if isinstance(found, list) else []
