# Generated from core/files.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""What the files a chat read and wrote cost it, for Usage in both clients: each tool call's file, what it put in the
context, its place among the messages, the compactions; in INDEX for the chats asked for, read on where they grew. An
estimate: CHARS characters a token, on every later message in the context. Nothing of an agent's is written."""
import bisect
import os
import re
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import statefile  # noqa: E402
import tokens  # noqa: E402
import usage  # noqa: E402
from jsonl import PATCHED, obj, parse  # noqa: E402

INDEX = "files-index.json"      # what was read of the files of each chat asked for, and where it stopped
VERSION = 1                     # another version's index (its shape) is not read: the files are
KEPT = 48                       # files kept in it, the last asked for first
CHARS = 4                       # characters a token, as the estimate counts them
MOST = 200                      # a chat's files listed, the costliest first: the rest are its Other's
CLAUDE = (b'"type":"assistant"', b'"tool_result"', b'"compact_boundary"')      # the lines read, by what they hold
CODEX = (b'"type":"token_usage_record"', b'"type":"function_call', b'"type":"custom_tool_call', b'"type":"compact')
TOOLS = {"Read": "file_path", "Edit": "file_path", "MultiEdit": "file_path", "Write": "file_path",
         "NotebookEdit": "notebook_path"}       # Claude's tools on one file, by the input that names it
READERS = ("cat", "nl", "head", "tail", "sed", "bat", "less", "more", "rg", "grep", "awk", "jq", "diff", "wc")
SCRIPTED = ("sed", "rg", "grep", "awk", "jq")   # readers whose first word is a pattern or a script, not a file
COMMAND = re.compile(rf"(?:^|[\s\"'`(;&|{{=])({'|'.join(READERS)})\s+([^\"`;&|\n(){{}}<>]*)")
FILE = re.compile(r"(?:[\w.~@+-]*/)*[\w.@+-]*\w\.[A-Za-z0-9]{1,10}")           # a word that names a file
GREPPED = re.compile(r"([^\s:][^:\n]*\.[A-Za-z0-9]{1,10}):(?:\d+[:-])?")   # a Grep line's file, before its line


# --- a file's tool calls

def chars(value):
    """The characters of the text in VALUE: a string's, a list's or an object's strings', a text block's text (an
    image none)."""
    if isinstance(value, str):
        return len(value)
    if isinstance(value, list):
        return sum(chars(one) for one in value)
    if isinstance(value, dict):
        return chars(value["text"]) if isinstance(value.get("text"), str) else 0 if "image" in str(
            value.get("type")) else sum(chars(one) for one in value.values())
    return 0


def place(path, folder):
    """PATH as its call named it, whole: one from ~ or FOLDER's own."""
    path = os.path.expanduser(path)
    return os.path.normpath(path if os.path.isabs(path) else os.path.join(folder or os.sep, path))


def named(command, folder):
    """The files a shell COMMAND reads (cat, sed -n, rg…), whole from FOLDER, each once: each reader's words that name
    a file, its pattern or script and its options left out."""
    found = []
    for reader, rest in COMMAND.findall(command):
        script, skip = reader in SCRIPTED, False
        for word in (one.strip("'\"") for one in rest.split()):
            if skip or word in ("-e", "-f", "--regexp", "--file"):
                script, skip = False, not skip
            elif word.startswith("-"):
                continue
            elif script:
                script = False
            elif FILE.fullmatch(word):
                found.append(place(word, folder))
    return list(dict.fromkeys(found))


def patched(patch, folder):
    """Each file an apply_patch PATCH changes, whole from FOLDER, with its part's characters."""
    parts, found = list(PATCHED.finditer(patch)), {}
    for n, one in enumerate(parts):
        end = parts[n + 1].start() if n + 1 < len(parts) else len(patch)
        path = place(one.group(1), folder)
        found[path] = found.get(path, 0) + end - one.start()
    return found


def claude_call(name, told, folder):
    """Claude's call of NAME with the input TOLD as what its result is counted to: [the files its input put in the
    context with its characters, the files its output is shared among ("lines": a Grep's by its lines)]; None for a
    call of no file."""
    told = obj(told)
    if isinstance(told.get(TOOLS.get(name, "")), str):
        path = place(told[TOOLS[name]], folder)
        return [{path: max(0, chars(told) - len(told[TOOLS[name]]))}, [path]]
    if name == "Bash" and isinstance(told.get("command"), str):
        return [{}, named(told["command"], folder)] if named(told["command"], folder) else None
    if name == "Grep" and isinstance(told.get("path"), str) and FILE.fullmatch(os.path.basename(told["path"])):
        return [{}, [place(told["path"], folder)]]
    return [{}, "lines"] if name == "Grep" and told.get("output_mode") == "content" else None


def codex_call(payload, folder):
    """Codex's call PAYLOAD (a function's or a custom tool's) as claude_call() answers: an apply_patch's files, each
    with its part; a command's files (its cat, sed, rg…), its output shared among them; None for neither."""
    said = payload.get("input") if payload.get("type") == "custom_tool_call" else payload.get("arguments")
    said, told = str(said or ""), parse(str(said or ""))
    folder = told["workdir"] if isinstance(told.get("workdir"), str) and os.path.isabs(told["workdir"]) else folder
    parts = patched(said, folder)
    if parts:
        return [parts, list(parts)]
    asked = told.get("cmd", told.get("command"))
    found = named(" ".join(map(str, asked)) if isinstance(asked, list) else str(asked) if asked else said, folder)
    return [{}, found] if found else None


def output_of(payload):
    """The text of Codex's output PAYLOAD: its own, or the output inside the JSON an earlier Codex wrapped it in."""
    said = payload.get("output")
    if isinstance(said, str) and said.startswith("{"):
        inner = parse(said).get("output")
        said = inner if isinstance(inner, str) else said
    return said if isinstance(said, str) else " ".join(one.get("text") for one in map(obj, said or ())
                                                       if isinstance(one.get("text"), str)) if isinstance(said, list) \
        else ""


def result(entry, id, text):
    """The result TEXT of the call ID counted in ENTRY at its place: its input's characters to its files, its output's
    shared among them (a Grep's by its lines)."""
    entry["tools"] += 1
    asked = entry["pending"].pop(id, None) if isinstance(id, str) else None
    if not asked:
        return
    inputs, outputs, first = asked
    found = dict(inputs)
    if outputs == "lines":
        for line in text.split("\n"):
            file = GREPPED.match(line)
            if file:
                path = place(file.group(1), entry["folder"])
                found[path] = found.get(path, 0) + len(line) + 1
    else:
        for path in outputs:
            found[path] = found.get(path, 0) + len(text) // len(outputs)
    entry["reads"] += [[len(entry["messages"]), path, size, first] for path, size in found.items() if size]


def said(entry, raw, ids, hours):
    """One line RAW of ENTRY's file counted in it: a message (each id once, in IDS), a call, its result, a
    compaction."""
    line = parse(raw)
    payload, message, kind = obj(line.get("payload")), obj(line.get("message")), line.get("type")
    at = tokens.seconds(line.get("timestamp"), hours)
    if kind == "system" and line.get("subtype") == "compact_boundary" or kind == "compacted" \
            or payload.get("type") == "compaction":
        entry["compactions"].append(len(entry["messages"]))
    elif kind in ("assistant", "token_usage_record"):
        id = message.get("id") if kind == "assistant" else payload.get("response_id")
        key = tokens.short(id) if isinstance(id, str) and id else None
        new = key not in ids or key == entry["ids"][-8:]       # a message's next block is its own line
        if key not in ids and key and at is not None:
            ids.add(key)
            entry["ids"] += key
            entry["messages"].append(at)
        for block in map(obj, message.get("content") if isinstance(message.get("content"), list) else ()):
            asked = claude_call(block.get("name"), block.get("input"), entry["folder"]) \
                if block.get("type") == "tool_use" and isinstance(block.get("id"), str) else None
            if asked:                       # one a compaction wrote again: in the context anew, not read again
                entry["pending"][block["id"]] = asked + [int(new)]
    elif kind == "user":
        for block in map(obj, message.get("content") if isinstance(message.get("content"), list) else ()):
            if block.get("type") == "tool_result":
                content = block.get("content")
                result(entry, block.get("tool_use_id"), content if isinstance(content, str) else " ".join(
                    one["text"] for one in map(obj, content or ()) if isinstance(one.get("text"), str)))
    elif payload.get("type") in ("function_call", "custom_tool_call") and isinstance(payload.get("call_id"), str):
        asked = codex_call(payload, entry["folder"])
        if asked:
            entry["pending"][payload["call_id"]] = asked + [1]
    elif payload.get("type") in ("function_call_output", "custom_tool_call_output"):
        result(entry, payload.get("call_id"), output_of(payload))


# --- the index

def whole(entry):
    """Whether ENTRY, a file's in the index, has the shape this version keeps."""
    return isinstance(entry, dict) and all(type(entry.get(key)) is kind for key, kind in (
        ("offset", int), ("agent", str), ("folder", str), ("ids", str), ("messages", list), ("reads", list),
        ("compactions", list), ("pending", dict), ("tools", int)))


def load(state):
    """The files in the index in STATE, {path: what was read of it}; none of another version's or a damaged one's."""
    kept = statefile.read(os.path.join(state, INDEX))
    found = obj(kept.get("files")) if kept.get("version") == VERSION else {}
    return {path: entry for path, entry in found.items() if whole(entry)}


def advance(entry, path):
    """ENTRY read on from where it stopped to PATH's end, CHUNK bytes at a time. OSError when it cannot be read."""
    marks, hours = CLAUDE if entry["agent"] == "claude" else CODEX, {}
    ids = {entry["ids"][n:n + 8] for n in range(0, len(entry["ids"]), 8)}
    while True:
        lines, after = tokens.marked(path, entry["offset"], tokens.CHUNK, marks)
        for raw in lines:
            said(entry, raw, ids, hours)
        moved, entry["offset"] = after - entry["offset"], after
        if moved < tokens.CHUNK:
            return


def brought(state, paths):
    """PATHS ({path: (agent, folder)}) in the index in STATE brought up to date, one writer at a time: a file that
    grew read on, one that got shorter read again; KEPT files kept, the last asked for. Their entries."""
    index = os.path.join(state, INDEX)
    with statefile.locked(index):
        files, found = load(state), {}
        for path, (agent, folder) in paths.items():
            try:
                info = os.stat(path)
            except OSError:
                continue
            entry = files.get(path)
            if not entry or entry["offset"] > info.st_size or entry["agent"] != agent:
                entry = {"offset": 0, "agent": agent, "folder": folder, "ids": "", "messages": [], "reads": [],
                         "compactions": [], "pending": {}, "tools": 0}
            if (entry.get("size"), entry.get("mtime")) != (info.st_size, info.st_mtime):
                try:
                    advance(entry, path)
                except OSError:
                    continue
                entry.update(size=info.st_size, mtime=info.st_mtime)
            files[path] = found[path] = {**entry, "asked": int(time.time())}
        statefile.write(index, {"version": VERSION, "files": dict(sorted(
            files.items(), key=lambda item: item[1].get("asked", 0))[-KEPT:])}, separators=(",", ":"))
    return found


def counted(entry, since, until):
    """ENTRY's (a file's) reads from SINCE until UNTIL, {path: [tokens, reads]}: each read's characters over CHARS
    once for every later message of its file inside that span before the next compaction; a read none counts is not
    one."""
    times, stops, found = entry["messages"], entry["compactions"], {}
    inside = [0]
    for at in times:
        inside.append(inside[-1] + (since <= at < until))
    for where, path, size, first in entry["reads"]:
        stop = bisect.bisect_left(stops, where)
        later = inside[stops[stop] if stop < len(stops) else len(times)] - inside[min(where, len(times))]
        if later > 0:
            one = found.setdefault(path, [0, 0])
            one[0] += size * later / CHARS
            one[1] += first
    return found


def of(state, index, agent, session, since, until, chat):
    """What AGENT's chat SESSION (its files in INDEX, tokens.py's) read and wrote cost it from SINCE until UNTIL, CHAT
    its tokens then: {"files": [{"path", "open", "reads", "tokens", "share"}] MOST at most, the most first, "other":
    {"tokens", "share"}, "kept": any tool output}; the files never more than CHAT."""
    mine = {path: entry for path, entry in index["files"].items()
            if entry.get("agent") == agent and entry.get("session") == session}
    folder = next((entry["folder"] for entry in sorted(mine.values(), key=lambda one: bool(one.get("sub")))
                   if entry.get("folder")), "")
    entries, found = brought(state, {path: (agent, entry.get("folder") or folder) for path, entry in mine.items()}), {}
    for entry in entries.values():
        for path, (size, reads) in counted(entry, since, until).items():
            one = found.setdefault(path, [0, 0])
            one[0], one[1] = one[0] + size, one[1] + reads
    total = sum(size for size, _ in found.values())
    scale = min(1, chat / total) if total else 1
    listed = sorted(((path, round(size * scale), reads) for path, (size, reads) in found.items()),
                    key=lambda one: (-one[1], one[0]))
    listed = [one for one in listed if one[1] > 0][:MOST]
    rest = max(0, chat - sum(size for _, size, _ in listed))
    home = os.path.expanduser("~")
    return {"files": [{"path": os.path.relpath(path, folder) if folder and path.startswith(folder.rstrip(os.sep)
                                                                                            + os.sep)
                       else usage.folder_said(path, home), "open": path, "reads": reads, "tokens": size,
                       "share": round(100 * size / chat) if chat else 0} for path, size, reads in listed],
            "other": {"tokens": rest, "share": round(100 * rest / chat) if chat else 0},
            "kept": any(entry["tools"] for entry in entries.values())}
