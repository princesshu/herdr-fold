# Generated from core/jsonl.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""The agents' JSON-lines files, read safely: a regular file only, a damaged line as none, the newest first, where
Claude and Codex keep their chats in an account's folder. Kept small: the chat list's, Usage's and the agents' setup
readers share it, and each helper the Herdr app mod runs carries it whole (one argument of 128 KiB at most on Linux)."""
import errno
import glob
import json
import os
import re
import stat

ESCAPES = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[ -/]*[@-~]")    # a terminal's codes


def open_regular(path, *args, **kwargs):
    """open(PATH, *ARGS, **KWARGS) for reading, a regular file only (OSError otherwise): a pipe named like a
    chat would hold the reader for good, so it is opened without waiting, then refused."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(errno.EINVAL, "not a regular file", path)
        return os.fdopen(fd, *args, **kwargs)
    except BaseException:
        os.close(fd)
        raise


def obj(value):
    return value if isinstance(value, dict) else {}


def text(value):
    """VALUE if it is a text, else None."""
    return value if isinstance(value, str) else None


def parse(line):
    """One JSON line (text or bytes) as a dict; a damaged line (cut off, stray bytes, nested too deep, not an object)
    is empty."""
    try:
        entry = json.loads(line)
    except (ValueError, UnicodeDecodeError, RecursionError):
        return {}
    return entry if isinstance(entry, dict) else {}


def newest_first(paths):
    """PATHS that are regular files, the most recently changed first."""
    found = []
    for path in paths:
        try:
            info = os.stat(path)
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode):
            found.append((info.st_mtime, path))
    return [path for _, path in sorted(found, key=lambda pair: pair[0], reverse=True)]


PATCHED = re.compile(r"^\*\*\* (?:Add|Update) File: (.+?)\s*$", re.M)    # apply_patch's files, added or changed
SUBAGENTS = os.path.join("*", "subagents", "agent-*")   # chat_files()' SESSION for a Claude chat's subagents' files


def chat_files(agent, folder, session="*", project="*"):
    """The chat files AGENT keeps in its account's FOLDER: Claude's projects/<project>/<id>.jsonl (PROJECT's, as
    claude_project() names it, and SESSION's alone where given), Codex's sessions/<y>/<m>/<d>/rollout-…<id>.jsonl."""
    place = ("projects", project, f"{session}.jsonl") if agent == "claude" else \
        ("sessions", "*", "*", "*", f"rollout-*{session}.jsonl")
    return glob.glob(os.path.join(glob.escape(folder), *place))


def claude_project(folder):
    """The name of Claude's folder for the chats started in FOLDER, in an account's projects: every character but a
    letter, digit or - becomes -."""
    return re.sub(r"[^A-Za-z0-9-]", "-", folder)


def claude_project_dir(folder, home=None):
    """Claude's folder for the chats started in FOLDER, in the default account's (HOME's, else this user's .claude)."""
    return os.path.join(home or os.path.expanduser("~"), ".claude", "projects", claude_project(folder))


def codex_home(home):
    """Codex's own folder: CODEX_HOME, as Codex takes it, else HOME's .codex; its chats, config and rules, one
    account's (the app's own: another CODEX_HOME's are not read)."""
    return os.environ.get("CODEX_HOME") or os.path.join(home, ".codex")
