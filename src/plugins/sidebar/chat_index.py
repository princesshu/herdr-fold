# Generated from core/chat_index.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""What each chat file of this machine tells the chat list, read once, then only where it grew (INDEX): its folder, its
first prompt, its own title. Chats lists from it (chats.py), Usage takes its titles from it (report.py); nothing of
the agents' is written."""
import glob
import json
import os
import stat
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import statefile  # noqa: E402
import usage  # noqa: E402
from jsonl import chat_files, codex_home, obj, open_regular, parse, text  # noqa: E402

INDEX = "chat-index.json"             # what was read of each file, and where it stopped
INDEX_VERSION = 5                     # another version's index (its shape, its types): not read, the files are again
# how Claude names a chat a program ran through the Agent SDK (its "entrypoint"): a hook's review of every change, a
# script's question, never the user's own chat. claude -p's (sdk-cli), the editors' and the desktop app's are listed
PROGRAMS = ("sdk-py", "sdk-ts")
PROMPT = 200                          # characters of a first prompt the index keeps: more than a row can ever show
# a text that is not the user's own prompt: the agent's system text or a command (<…>), the project's notes, a note
# that a reply was cut off
NOT_A_PROMPT = ("<", "# AGENTS.md", "[Request interrupted")
# a menu's answer typed as a prompt (1, y, ok: one word of this many characters at most) names no chat: the next
# prompt does, else its agent's own title, else words.py's UNTITLED
ANSWER = 3


def state_folder():
    return os.environ.get("HERDR_PLUGIN_STATE_DIR") or os.path.join(os.path.expanduser("~"), ".local", "state",
                                                                    "herdr", "plugins", "herdr-fold.sidebar")


def once(paths):
    """PATHS without the files a linked folder lists again (a project's folder linked to another's, to share its
    chats, holds each of them twice): each file by its real folder's path, as found before a link's."""
    real = {}
    for folder in {os.path.dirname(path) for path in paths}:
        real[folder] = (os.path.islink(folder), os.path.realpath(folder))
    kept = {}
    for path in sorted(paths, key=lambda path: real[os.path.dirname(path)][0]):
        kept.setdefault((real[os.path.dirname(path)][1], os.path.basename(path)), path)
    return list(kept.values())


def claude_accounts():
    """Each Claude account's folder and name, {folder: name} (usage.accounts()'): HOME's .claude, the default one,
    first and named "", then each other one its status line made known."""
    home = os.path.expanduser("~")
    return {os.path.join(home, ".claude"): "", **{one["folder"]: one["name"] for one in usage.accounts(home)
                                                  if one["key"] != one["agent"]}}


def claude_files(session="*", project="*"):
    """Every Claude account's chat files (claude_accounts()'), SESSION's and PROJECT's alone where given."""
    return once([path for folder in claude_accounts() for path in chat_files("claude", folder, session, project)])


def codex_session_files(session="*"):
    """Every Codex chat file in its CODEX_HOME, SESSION's alone where given."""
    return chat_files("codex", codex_home(os.path.expanduser("~")), session)


def copilot_home():
    """Copilot's own folder: COPILOT_HOME, as Copilot takes it, else ~/.copilot."""
    return os.environ.get("COPILOT_HOME") or os.path.join(os.path.expanduser("~"), ".copilot")


def copilot_files():
    """Every Copilot chat's event log (session-state/<id>/events.jsonl)."""
    return glob.glob(os.path.join(glob.escape(copilot_home()), "session-state", "*", "events.jsonl"))


def first_prompt(texts, answers=False):
    """The first line of the first text that is the user's own; a menu's answer (ANSWER) only with ANSWERS."""
    return next((text.strip().splitlines()[0] for text in texts
                 if text.strip() and not text.lstrip().startswith(NOT_A_PROMPT)
                 and (answers or len(text.split()) > 1 or len(text.strip()) > ANSWER)), "")


def prompted(entry, texts):
    """ENTRY given TEXTS' first prompt (first_prompt's), else marked SAID where they hold a menu's answer (a chat,
    its prompt still to come): whether it has its prompt now."""
    prompt = first_prompt(texts)[:PROMPT]
    if prompt:
        entry["prompt"] = prompt
    elif first_prompt(texts, True):
        entry["said"] = True
    return bool(prompt)


def texts_of(content):
    """The texts of a message's content: a text itself, or a list of parts with texts."""
    if isinstance(content, str):
        return [content]
    return [block["text"] for block in content if isinstance(block, dict) and isinstance(block.get("text"), str)] \
        if isinstance(content, list) else []


def parts(content, kind):
    """The texts of CONTENT's parts of KIND (text, output_text, input_text)."""
    return [block["text"] for block in content if isinstance(block, dict) and block.get("type") == kind
            and isinstance(block.get("text"), str)] if isinstance(content, list) else []


def read_claude(entry, raw):
    """What a line of a Claude chat adds: the latest rename and AI title, the first prompt, the folder, and whether
    a program ran it (PROGRAMS: the line of its first prompt says how it was started)."""
    if b'"type":"custom-title"' in raw:
        entry["custom"] = text(parse(raw).get("customTitle")) or entry.get("custom")
    elif b'"type":"ai-title"' in raw:
        entry["ai"] = text(parse(raw).get("aiTitle")) or entry.get("ai")
    elif "prompt" not in entry and b'"type":"user"' in raw and b'"isSidechain":false' in raw:
        message = parse(raw)
        if message.get("isMeta") or message.get("isCompactSummary"):        # Claude's own text: messages()'s rule
            return
        entry["folder"] = entry.get("folder") or text(message.get("cwd"))
        if prompted(entry, texts_of(obj(message.get("message")).get("content"))) \
                and message.get("entrypoint") in PROGRAMS:
            entry["helper"] = True


def read_codex(entry, raw):
    """What a line of a Codex chat adds: its id, folder, whether it is a helper or a run of `codex exec` (Runs', the
    first line), then the first prompt, after which nothing more is needed (its name lives in session_index.jsonl)."""
    if "id" not in entry:
        meta = obj(parse(raw).get("payload"))
        entry.update(id=text(meta.get("id")) or "", folder=text(meta.get("cwd")) or "",
                     helper=isinstance(meta.get("source"), dict))
        if meta.get("source") == "exec":
            entry["run"] = True
    elif b'"role":"user"' in raw:
        payload = obj(parse(raw).get("payload"))
        if payload.get("type") == "message" and payload.get("role") == "user" \
                and prompted(entry, parts(payload.get("content"), "input_text")):
            entry["done"] = True


def read_copilot(entry, raw):
    """What a line of a Copilot chat's event log adds: its folder (session.start's), then the first prompt of the user's
    (a subagent's lines, with their agentId, left out), after which nothing more is needed (its name: workspace())."""
    if "folder" not in entry and b'"type":"session.start"' in raw:
        entry["folder"] = text(obj(obj(parse(raw).get("data")).get("context")).get("cwd")) or ""
    elif b'"type":"user.message"' in raw:
        event = parse(raw)
        if event.get("type") == "user.message" and "agentId" not in event \
                and prompted(entry, [text(obj(event.get("data")).get("content")) or ""]):
            entry["done"] = True


def update(path, kind, entry):
    """ENTRY, what INDEX has of PATH, brought up to date: read from where it stopped, whole lines only (one still being
    written waits for the next time); from the start again when the file got shorter. None if PATH is gone or cannot be
    read."""
    try:
        info = os.stat(path)
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode):
        return None
    if entry.get("size") == info.st_size and entry.get("mtime") == info.st_mtime:
        return entry
    entry = dict(entry) if entry.get("offset", 0) <= info.st_size else {}
    offset = entry.get("offset", 0)
    if not entry.get("done"):
        read = {"claude": read_claude, "codex": read_codex, "copilot": read_copilot}[kind]
        try:
            with open_regular(path, "rb") as f:
                f.seek(offset)
                for raw in f:
                    if not raw.endswith(b"\n"):
                        break
                    offset += len(raw)
                    read(entry, raw)
                    if entry.get("done"):
                        break
        except OSError:
            return None
    entry.update(offset=offset, size=info.st_size, mtime=info.st_mtime)
    return entry


def load_index(state_dir):
    """What was read of each file, {path: entry}; nothing of another version's index."""
    try:
        with open(os.path.join(state_dir, INDEX), encoding="utf-8") as f:
            index = obj(json.load(f))
    except (OSError, ValueError, RecursionError):
        return {}
    if index.get("version") != INDEX_VERSION:
        return {}
    return {path: entry for path, entry in obj(index.get("files")).items() if isinstance(entry, dict)}


def save_index(state_dir, index):
    """Written whole, its owner's only (statefile.py): another pane reading it meanwhile sees the old one or the new."""
    try:
        statefile.write(os.path.join(state_dir, INDEX), {"version": INDEX_VERSION, "files": index})
    except OSError:
        pass                                    # read again next time


def indexed(state_dir):
    """Every chat file's entry, {path: (kind, entry)}, the index brought up to date and kept."""
    index, fresh, found = load_index(state_dir), {}, {}
    for kind, paths in (("claude", claude_files()), ("codex", codex_session_files()), ("copilot", copilot_files())):
        for path in paths:
            entry = update(path, kind, index.get(path, {}))
            if entry is not None:
                fresh[path], found[path] = entry, (kind, entry)
    if fresh != index:
        save_index(state_dir, fresh)
    return found
