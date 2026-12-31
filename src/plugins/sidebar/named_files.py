# Generated from core/named_files.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""The files a terminal's output names that are there, each with its line, those its agent's answers link to first
(Cmd+Shift+L), and the one a link clicked names: the TUI's open_file.py and open_link.py ask here, the Herdr app mod
runs this on the terminal's machine (JSON), so both find them by the same rules."""
import collections
import json
import os
import re
import socket
import sys
import textwrap
import urllib.parse

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import chats  # noqa: E402

HOME = os.path.expanduser("~")
LINES = 400                # the terminal's recent rows read
WORDS = 40                 # characters at most of what an answer calls a file
# a path's run of characters, then where in the file if it says: :12 (and :5 or -20 after it), #L12, (12,5)
RUN = re.compile(r"([\w.@+~/-]+)(?::(\d+)(?:[:-]\d+)?|#L(\d+)|\((\d+),\d+\))?")
TRACEBACK = re.compile(r'File "([^"\n]+)", line (\d+)')
# a link's address: a scheme before it (never a file's name and line, main.py:12), its line or its section after it
SCHEME = re.compile(r"([a-z][a-z0-9+.-]+):(?!\d)", re.I)
PLACE = re.compile(r"(?::(\d+)(?:[:-]\d+)*|#L(\d+)[^/]*|#[^/]*)$")
# a link or a picture in Markdown: its words, its address between < and >, or as it is, with a pair of brackets in it at
# most and its TITLE after it; each text read one way only, so none takes long
LINK = re.compile(r"\[([^\[\]]*)\]\((?:<([^<>\n]+)>[^()\n]*|((?:[^()\n]|\([^()\n]*\))+))\)")
TITLE = re.compile(r"(?<!\s)\s+(?:\"[^\"]*\"|'[^']*')$")
# another computer's file on Windows (\\host\share, \??\UNC\host\share): only looking for it would sign in there
ELSEWHERE = re.compile(r"[\\/](?:[\\/]|\?\?)")
# a file that is there, the line named, and what the agent's answer calls it (a link's words; "" from the output)
Found = collections.namedtuple("Found", "path line words", defaults=("",))


def folders(cwd):
    """Where a relative path is looked for: CWD, then its repository's top folder (agents name paths from there)."""
    up = cwd
    while not os.path.exists(os.path.join(up, ".git")) and os.path.dirname(up) != up:
        up = os.path.dirname(up)
    return [cwd] + ([up] if up != cwd and os.path.exists(os.path.join(up, ".git")) else [])


def where(name, places):
    """NAME as a file that is there: as it is, without a sentence's closing dot, or without a diff side's a/ or b/;
    a relative one in the first of PLACES that has it. One ELSEWHERE is never looked for."""
    for one in (name, name.rstrip("."), name[2:] if name[:2] in ("a/", "b/") else ""):
        one = one and os.path.normpath(one)              # as it is looked for: /x/../?? is /??
        if not one or ELSEWHERE.match(one):
            continue
        one = os.path.expanduser(one)
        for folder in [""] if os.path.isabs(one) else places:
            path = os.path.normpath(os.path.join(folder, one))
            if os.path.isfile(path):
                return path
    return None


def named(text, places):
    """The files TEXT names that are there (a relative one in PLACES), each with the line it gives, the last named
    first, each once; one named without a line too is listed only with it."""
    mentions = [(m.start(), m.group(1), int(m.group(2))) for m in TRACEBACK.finditer(text)]
    for m in RUN.finditer(text):
        name = m.group(1)
        if "/" in name or "." in name.strip("."):
            mentions.append((m.start(), name, next((int(n) for n in m.groups()[1:] if n), None)))
    paths, found = {}, []
    for _, name, at in sorted(mentions, reverse=True):
        path = paths[name] if name in paths else paths.setdefault(name, where(name, places))
        if path and Found(path, at) not in found:
            found.append(Found(path, at))
    lined = {one.path for one in found if one.line}
    return [one for one in found if one.line or one.path not in lined]


def linked(address, places):
    """The file a link's ADDRESS names that is there, with its line: a file: one of this computer's, or a path as
    Markdown writes it (a relative one in PLACES); None for a page's, another computer's file or one not there."""
    scheme = SCHEME.match(address)
    if scheme:
        parts, here = urllib.parse.urlsplit(address), ("", "localhost", socket.gethostname().lower())
        if scheme.group(1).lower() != "file" or parts.netloc.lower() not in here:
            return None
        address = parts.path + (f"#{parts.fragment}" if parts.fragment else "")
    place = PLACE.search(address)
    for name, at in [(address, None)] + ([(address[:place.start()], place[1] or place[2])] if place else []):
        for one in (name, urllib.parse.unquote(name)):
            path = one and "\0" not in one and where(one, places)
            if path:
                return Found(path, int(at) if at else None)
    return None


def answered(agent, session, folder, places):
    """The files AGENT's last answers link to (Codex shows a link's words alone, and draws a picture no click opens):
    in its chat, SESSION's, else the newest one started in FOLDER; the last linked first, each once."""
    paths = chats.session_files(agent, session) if session else chats.folder_files(agent, folder)
    path, found = next(iter(paths), None), {}
    try:
        said = [text for role, text in chats.messages(agent, path, chats.TAIL) if role == "assistant"] if path else []
    except OSError:                                         # gone, or not to be read: the output's files alone
        said = []
    for text in reversed(said):
        for words, held, plain in reversed(LINK.findall(text)):
            one = linked(held or TITLE.sub("", plain.strip()), places)
            if one:
                found.setdefault(one[:2], one._replace(words=textwrap.shorten(words, WORDS, placeholder="…")))
    return list(found.values())


def listed(text, cwd, agent=None, session=None, folder=None):
    """What Cmd+Shift+L lists for a terminal in CWD whose output is TEXT: the files the answers of the AGENT in it link
    to (answered()'s, its chat SESSION's or started in FOLDER, else CWD), then the others TEXT names (named()'s)."""
    places = folders(cwd)
    first = answered(agent, session, folder or cwd, places) if agent else []
    there = {one.path for one in first}
    return first + [one for one in named(text, places) if one.path not in there]


def shown(found, root):
    """FOUND as its row says it: from ROOT when in it, else from the home folder as ~; then :line."""
    inside = found.path.startswith(root.rstrip(os.sep) + os.sep)
    name = os.path.relpath(found.path, root) if inside else found.path.replace(HOME, "~", 1)
    return name + (f":{found.line}" if found.line else "")


def main(argv):
    """The Herdr app mod runs this on the terminal's machine: named_files.py CWD TEXT [AGENT] (its output's recent rows,
    the agent in it), JSON back: the files (listed()'s), each its path, line, the name its row shows and the answer's
    words for it; or --link CWD ADDRESS: the link's file, or null."""
    if len(argv) == 4 and argv[1] == "--link":
        found = linked(argv[3], folders(argv[2]))
        print(json.dumps({"file": found and {"path": found.path, "line": found.line}}))
        return 0
    if len(argv) not in (3, 4):
        print("usage: named_files.py CWD TEXT [AGENT] | --link CWD ADDRESS", file=sys.stderr)
        return 2
    print(json.dumps({"files": [{"path": one.path, "line": one.line, "name": shown(one, argv[1]), "words": one.words}
                                for one in listed(argv[2], argv[1], *argv[3:])]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
