"""herdr's command line as every program of the plugin's calls it (column.py speaks to its socket), a path as such a
program types it into a pane's shell, and an agent's pane's name."""
import json
import os
import shlex
import shutil
import subprocess

from wire import refusal
from words import GENERIC_TITLES


class Herdr:
    """herdr's command line: the result part of its JSON answer; an error raises RuntimeError with its message."""

    def __init__(self, binary=None):
        self.binary = binary or os.environ.get("HERDR_BIN_PATH") or shutil.which("herdr") or "herdr"

    def call(self, *args):
        try:
            out = subprocess.run([self.binary, *args], capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired) as err:
            raise RuntimeError(str(err)) from err
        if out.returncode != 0:
            line = ((out.stderr or out.stdout).strip().splitlines() or ["herdr failed"])[-1]
            raise RuntimeError(refusal(line) or line)        # its error's own message, never its JSON
        try:
            data = json.loads(out.stdout) if out.stdout.strip() else {}
        except ValueError:
            return {}
        return data.get("result", {}) if isinstance(data, dict) else {}

    def text(self, *args):
        """What a command prints as text (a pane's rows): "" where it fails."""
        try:
            out = subprocess.run([self.binary, *args], capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        return out.stdout if out.returncode == 0 else ""


def quote_powershell(text):
    """TEXT as one PowerShell string: it ends a quoted string at a curly quote too, so those are doubled as well."""
    for mark in "'\u2018\u2019\u201a\u201b":
        text = text.replace(mark, mark * 2)
    return "'" + text + "'"


def typed(path, windows=os.name == "nt", home=os.path.expanduser("~")):
    """PATH as typed into a pane's shell, quoted: from the home folder as ~ ($HOME in PowerShell), so the line, kept in
    the shell's history, names no account."""
    sep = "\\" if windows else "/"
    inside = path.startswith(home.rstrip(sep) + sep)
    rest = path[len(home.rstrip(sep)) + 1:]
    if windows:
        if inside:                                  # in double quotes PowerShell fills in $HOME: ` " $ escaped
            return '"$HOME\\' + rest.replace("`", "``").replace('"', '`"').replace("$", "`$") + '"'
        return quote_powershell(path)
    return "~/" + shlex.quote(rest) if inside else shlex.quote(path)


def title_of(pane):
    """An agent's chat's name as its PANE (herdr's) tells it: its label (AI Sessions names it after the chat), else its
    terminal's title; None for a fresh agent's (the agent's key, GENERIC_TITLES), its agent's name standing there
    instead."""
    for told in (pane.get("label"), pane.get("terminal_title_stripped")):
        said = "".join(ch for ch in told if ch.isprintable()).strip() if isinstance(told, str) else ""
        if said and said.lower() not in GENERIC_TITLES and said != pane.get("agent"):
            return said
    return None
