# Generated from core/usage.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""Usage's limits, an account each (Claude's ~/.claude or a CLAUDE_CONFIG_DIR, known once its status line ran; Codex's
CODEX_HOME alone): herdr-fold's readings, Claude's cached ones, Codex's newest chat's, one just reset told as such; the
agents' files only read. Usage (JSON): usage.py limits | section AGENT [AGENTS]."""
import calendar
import glob
import hashlib
import json
import math
import os
import re
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import statefile  # noqa: E402
from jsonl import chat_files, codex_home, newest_first, obj, open_regular  # noqa: E402

AGENTS = ("claude", "codex")
WINDOWS = {"five_hour": 5 * 3600, "week": 7 * 86400}    # each window's length: one with no reset time lasts as long
CODEX_WINDOWS = {300: "five_hour", 10080: "week"}       # Codex's windows by their minutes (its primary may be either)
LIMITS = (".local", "state", "herdr-fold", "limits")    # herdr-fold's readings in the home, <agent>.json each
SETTINGS = "usage.json"         # in herdr-fold's state folder, both clients': report.py's budgets and notices dismissed
LARGEST = 32 << 20              # bytes of ~/.claude.json read: more is not a file Claude keeps
TAIL = 4 << 20                  # bytes from a Codex chat's end looked through for its last reading
NEWEST = 5                      # Codex chats looked through, the newest first, for one with a reading (a new one: none)
CHATS = 32                      # the chats whose last reading is kept: a use that changed since is a new answer's
NAMES = {"claude": "Claude", "codex": "Codex"}         # an agent's name where the agents' list does not tell it
KEY = re.compile(r"claude(:[0-9a-f]{12})?|codex")       # an account's key: its agent's, or claude:<its folder's hash>
NAMED = 32                      # characters of an account's name at most
SAID = {"five_hour": ("five", "5h", "5h"), "week": ("week", "wk", "Week")}   # a window's key, label and name
LIMIT_NAMES = {window: f"{name} limit" for window, (_, _, name) in SAID.items()}   # each as Usage's period
PLAN = re.compile(r"[A-Za-z][A-Za-z ]{0,23}")           # a plan's word: letters alone, so never an e-mail or an id
MODEL = re.compile(r"[A-Za-z][A-Za-z0-9 .-]{0,23}")     # a model's name, as Claude's cache names its own week's
# a model's name in its reset's words: no space in it, as the clients take the words' first word for their label
NBSP = "\u00a0"
API_KEY = "API key"             # agent_state.py's word for a plan on an API key: it has no window to tell
UNTOLD = "limits not told"      # the current agent's row with no reading: said in its place, why in its properties
WHY = {"claude": "Claude tells its limits to herdr-fold's status line and to its own cache: neither holds a reading "
                 "yet.",
       "codex": "Codex tells its limits in a chat's token counts: none of its newest chats holds one yet.",
       "opencode": "OpenCode tells no plan's limits on this machine: its stats count tokens and cost alone.",
       "copilot": "Copilot asks GitHub for its plan's use when its /usage shows it: nothing on this machine keeps it."}
SOON = 12 * 3600                # a reset nearer than this names its time alone, a later one its day too
SAME = 3600                     # resets this close are one window's: the next resets a window's length later at least
STAMP = re.compile(r"(\d{4})-(\d\d)-(\d\d)[T ](\d\d):(\d\d):(\d\d)(?:\.\d*)?(Z|[+-]\d\d:?\d\d)?$")


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def epoch(value):
    """VALUE, a time in seconds since 1970 or an ISO 8601 text (UTC unless it names its offset), in whole seconds; None
    for anything else."""
    if number(value):
        return int(value)
    found = STAMP.match(value) if isinstance(value, str) else None
    if not found:
        return None
    *parts, zone = found.groups()
    try:
        seconds = calendar.timegm(tuple(int(part) for part in parts))
    except (ValueError, OverflowError):
        return None             # no such day (a 13th month)
    if zone and zone != "Z":
        digits = zone[1:].replace(":", "")
        seconds -= (1 if zone[0] == "+" else -1) * (int(digits[:2]) * 3600 + int(digits[2:]) * 60)
    return seconds


def window(value):
    """A window as kept and answered, {"used": a whole percent, "resets": seconds since 1970 or None}, from VALUE in
    that shape; None for one that does not tell its use."""
    value = obj(value)
    if not number(value.get("used")):
        return None
    return {"used": round(value["used"]), "resets": epoch(value.get("resets"))}


def model_windows(values):
    """The models' own weekly windows in VALUES (a list of {"name", "used", "resets"}), as kept and answered, each a
    window() with its model's name; one a name, the first kept; [] for none."""
    found = {}
    for value in values if isinstance(values, list) else ():
        one, name = window(value), obj(value).get("name")
        if one and isinstance(name, str) and MODEL.fullmatch(name) and name not in found:
            found[name] = {"name": name, **one}
    return list(found.values())


def read_json(path):
    """The JSON object in PATH; {} for none, or what cannot be read as one."""
    try:
        with open_regular(path, "rb") as f:
            found = json.loads(f.read(LARGEST))
    except (OSError, ValueError, RecursionError):
        return {}
    return obj(found)


# --- the accounts

def claude_folder(home):
    """The folder of the Claude account this process runs for: its CLAUDE_CONFIG_DIR, as Claude takes it; None for
    HOME's own .claude, the default one."""
    folder = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return folder if folder and os.path.realpath(folder) != os.path.realpath(os.path.join(home, ".claude")) else None


def claude_dir(home):
    """The folder of the Claude account this process runs for, as a path: HOME's .claude for the default one."""
    folder = claude_folder(home)
    return os.path.abspath(folder) if folder else os.path.join(home, ".claude")


def account_key(agent, folder, home):
    """The key of AGENT's account in FOLDER: the agent's own for Claude's default folder (HOME's .claude) and for
    Codex, which has one; claude:<12 of its real path's SHA-256> for another Claude folder, as its readings' file."""
    if agent != "claude" or os.path.realpath(folder) == os.path.realpath(os.path.join(home, ".claude")):
        return agent
    return f"claude:{hashlib.sha256(os.path.realpath(folder).encode()).hexdigest()[:12]}"


def account_name(agent, folder, home):
    """The name of AGENT's account in FOLDER, from the folder alone (never an e-mail, never set by hand): the agent's
    own for its default one, else the folder's words after it, its dot and the agent's name left out (~/.claude-work:
    Claude work), its parent's where none are left."""
    name, key = NAMES.get(agent, agent), account_key(agent, folder, home)
    if key == agent:
        return name
    for part in (os.path.basename(folder.rstrip(os.sep)), os.path.basename(os.path.dirname(folder.rstrip(os.sep)))):
        words = re.findall(r"[^\W_]+", re.sub(re.escape(agent), " ", part, flags=re.I))
        if words:
            return f"{name} {' '.join(words)}"[:NAMED].strip()
    return f"{name} {key[-4:]}"


def kept_path(home, agent, folder=None):
    """AGENT's readings kept in HOME, a file an account named as its key: a Claude account's in FOLDER, else the one
    this process runs for (claude_dir())."""
    key = account_key(agent, folder or claude_dir(home), home)
    return os.path.join(home, *LIMITS, f"{key.replace(':', '-')}.json")


def accounts(home):
    """The accounts, [{"agent", "key", "name", "folder", "own", "said"}]: Claude's own (this process's), each other one
    whose status line kept its folder in HOME (a folder still) by name, a number after a name twice; Codex's own;
    "said" the folder from ~ where its agent has more than one."""
    own, found = claude_dir(home), []
    for path in glob.glob(os.path.join(glob.escape(os.path.join(home, *LIMITS)), "claude*.json")):
        folder = os.path.join(home, ".claude") if os.path.basename(path) == "claude.json" \
            else read_json(path).get("folder")
        if isinstance(folder, str) and os.path.isdir(folder) and kept_path(home, "claude", folder) == path \
                and account_key("claude", folder, home) != account_key("claude", own, home):
            found.append(folder)
    named, made = {}, []
    listed = [("claude", own, True)] + [("claude", one, False) for one in sorted(
        found, key=lambda one: account_name("claude", one, home))] + [("codex", codex_home(home), True)]
    for agent, folder, mine in listed:
        name = account_name(agent, folder, home)
        named[name] = named.get(name, 0) + 1
        made.append({"agent": agent, "key": account_key(agent, folder, home), "folder": folder, "own": mine,
                     "name": f"{name} {named[name]}" if named[name] > 1 else name,
                     "said": folder_said(folder, home) if sum(one[0] == agent for one in listed) > 1 else None})
    return made


def plan_told(account, agents):
    """ACCOUNT's (accounts()') plan's word as AGENTS (the agents' list) tells it, from the agent's own command: the
    app's own as its agent's plan, another by its key in its agent's "accounts"; None for none, or for what is no
    plan's word."""
    told = next((one for one in (agents if isinstance(agents, list) else []) if isinstance(one, dict)
                 and one.get("key") == account["agent"]), {})
    plan = told.get("plan") if account["own"] else obj(told.get("accounts")).get(account["key"])
    return plan if isinstance(plan, str) and PLAN.fullmatch(plan) else None


def folder_said(folder, home):
    """FOLDER as Usage's properties say it: under HOME from ~."""
    inside = os.path.relpath(folder, home) if os.path.isabs(folder) else folder
    return folder if inside.startswith(os.pardir) else os.path.join("~", inside)


def told(data):
    """The windows Claude's status-line JSON DATA tells ({"five_hour", "week", "models"}): its rate_limits as last
    answered; no model's own week, which it never tells."""
    limits = obj(obj(data).get("rate_limits"))
    return {**{name: window({"used": obj(limits.get(key)).get("used_percentage"),
                             "resets": obj(limits.get(key)).get("resets_at")})
               for name, key in (("five_hour", "five_hour"), ("week", "seven_day"))}, "models": []}


def fresher(mine, kept, now, own=None, at=(0, 0, 0)):
    """MINE (a chat's reading), KEPT and OWN (Claude's /usage) of a window at NOW, AT their times (a chat's: its use's
    last change; None: the higher alone): (the window, its time), the newest in one window, the higher at once; while
    OWN is open, its window's alone; else KEPT where MINE's is past its reset and KEPT's not, else MINE, never mixed."""
    readings = [(one, when or 0) for one, when in zip((mine, kept, own), at) if one]
    newest = (lambda pair: pair[0]["used"]) if at[0] is None else (lambda pair: (pair[1], pair[0]["used"]))
    if own and own["resets"] is not None and own["resets"] > now:
        return max(((one, when) for one, when in readings if one["resets"] is not None
                    and abs(one["resets"] - own["resets"]) < SAME), key=newest)
    if not mine or not kept or mine["resets"] is None or kept["resets"] is None:
        return mine, at[0] or 0
    if abs(mine["resets"] - kept["resets"]) < SAME:
        return max(readings[:2], key=newest)
    return (kept, at[1]) if mine["resets"] <= now < kept["resets"] else (mine, at[0] or 0)


def keep(agent, windows, at, chat=None):
    """WINDOWS read at AT by CHAT (a mark of its id) kept in the file of this process's account, a CLAUDE_CONFIG_DIR's
    with its folder: each the fresher() of it, the one kept and Claude's own; the models' weeks Claude's (none past a
    reset). The windows kept; None for neither week nor 5 hours (an API key's): a new account's folder alone kept."""
    if agent not in AGENTS:
        raise ValueError(f"not an agent: {agent!r}")
    found = {name: window(obj(windows).get(name)) for name in WINDOWS}
    home = os.path.expanduser("~")
    path, folder = kept_path(home, agent), claude_dir(home) if agent == "claude" and claude_folder(home) else None
    if not any(found.values()):
        if folder and not os.path.exists(path):
            statefile.update(path, lambda raw: {**raw, "folder": folder})
        return None
    own = (claude_cached(claude_file(home, claude_dir(home))) if agent == "claude" else None) or {}
    mark = hashlib.sha256(chat.encode()).hexdigest()[:12] if isinstance(chat, str) and chat else None   # never its id

    def change(raw):
        before, taken, chats = kept_of(raw) or {}, obj(raw.get("taken")), obj(raw.get("chats"))
        last = obj(chats.get(mark)) if mark else {}
        changed = {name: None if not mark else int(at) if last and last.get(name) != (
            found[name] or {}).get("used") else obj(last.get("changed")).get(name, 0) for name in WINDOWS}
        picked = {name: fresher(found[name], before.get(name), int(at), own.get(name),
                                (changed[name], taken.get(name, 0), own.get("at", 0))) for name in WINDOWS}
        kept_now = {name: picked[name][0] for name in WINDOWS}
        week, theirs = kept_now["week"], own.get("week")
        reset = bool(week and theirs and week["resets"] is not None and theirs["resets"] is not None
                     and picked["week"][1] > own["at"] and abs(week["resets"] - theirs["resets"]) < SAME
                     and week["used"] < theirs["used"])
        kept_now["models"] = [] if reset else own["models"] if own else before.get("models", [])
        if mark:
            chats[mark] = {**{name: (found[name] or {}).get("used") for name in WINDOWS}, "changed": changed,
                           "seen": int(at)}
            chats = dict(sorted(chats.items(), key=lambda item: obj(item[1]).get("seen", 0))[-CHATS:])
        return {**kept_now, "at": int(at), "taken": {name: picked[name][1] for name in WINDOWS}, "chats": chats,
                **({"folder": folder} if folder else {})}

    found = statefile.update(path, change)
    return {name: found[name] for name in (*WINDOWS, "models")}


def kept_of(found):
    """A reading as kept in FOUND (its file's JSON), or None."""
    return {**{name: window(found.get(name)) for name in WINDOWS}, "models": model_windows(found.get("models")),
            "at": int(found["at"]), "source": "status"} if number(found.get("at")) else None


def kept(home, agent, folder=None):
    """AGENT's reading as herdr-fold's status lines kept it (a Claude account's in FOLDER, kept_path()'s), or None."""
    return kept_of(read_json(kept_path(home, agent, folder)))


def claude_file(home, folder):
    """The .claude.json of the Claude account in FOLDER: HOME's own for the default one, else in its folder."""
    return read_json(os.path.join(home if account_key("claude", folder, home) == "claude" else folder, ".claude.json"))


def claude_cached(found):
    """Claude's own reading, kept in its account's .claude.json FOUND at its own pace (cachedUsageUtilization, when it
    was fetched), or None; one fetched for another account than the one signed in is not its. Ids compared, never
    told. A model's own week is a usage row of its (limits[], kind weekly_scoped), as Claude's /usage lists them all."""
    cached, signed = obj(found.get("cachedUsageUtilization")), obj(found.get("oauthAccount")).get("accountUuid")
    if not number(cached.get("fetchedAtMs")) or cached.get("accountUuid") not in (None, signed):
        return None
    used = obj(cached.get("utilization"))
    found = {name: obj(used.get(key)) for name, key in (("five_hour", "five_hour"), ("week", "seven_day"))}
    meters = used.get("limits") if isinstance(used.get("limits"), list) else []
    scoped = [obj(one) for one in meters if obj(one).get("kind") == "weekly_scoped"]
    return {**{name: window({"used": one.get("utilization"), "resets": one.get("resets_at")})
               for name, one in found.items()},
            "models": model_windows([{"name": obj(obj(one.get("scope")).get("model")).get("display_name"),
                                      "used": one.get("percent"), "resets": one.get("resets_at")} for one in scoped]),
            "at": int(cached["fetchedAtMs"] // 1000), "source": "claude"}


def codex_windows(limits, at):
    """The windows in a Codex reading's rate_limits LIMITS, told at AT, by their length."""
    found = dict.fromkeys(WINDOWS)
    for key in ("primary", "secondary"):
        one = obj(obj(limits).get(key))
        name = CODEX_WINDOWS.get(one.get("window_minutes")) if number(one.get("window_minutes")) else None
        if name:
            resets = one.get("resets_at")
            if resets is None and number(one.get("resets_in_seconds")):    # an earlier Codex's way
                resets = at + one["resets_in_seconds"]
            found[name] = window({"used": one.get("used_percent"), "resets": resets})
    return found


def codex_readings(path):
    """Each token_count event's limits in the last TAIL bytes of the Codex chat in PATH, in order, as windows read at
    the event's time (the file's for one without)."""
    with open_regular(path, "rb") as f:
        size, changed = os.fstat(f.fileno()).st_size, int(os.fstat(f.fileno()).st_mtime)
        f.seek(max(0, size - TAIL))
        lines = f.read().split(b"\n")[1 if size > TAIL else 0:]      # the first one cut by the start
    for raw in lines:
        if b'"token_count"' not in raw:
            continue
        try:
            entry = obj(json.loads(raw.decode("utf-8", "replace")))
        except (ValueError, RecursionError):
            continue
        payload = obj(entry.get("payload"))
        if entry.get("type") == "event_msg" and payload.get("type") == "token_count":
            at = epoch(entry.get("timestamp")) or changed
            yield {**codex_windows(payload.get("rate_limits"), at), "models": [], "at": at, "source": "codex"}


def codex_newest(home):
    """Codex's reading in its newest chat that has any: the last with a window (a premium model's own limit has none);
    None where that chat's readings have no window (an API key's)."""
    for path in newest_first(chat_files("codex", codex_home(home)))[:NEWEST]:
        try:
            readings = list(codex_readings(path))
        except OSError:
            continue
        if readings:
            return next((one for one in reversed(readings) if any(one[name] for name in WINDOWS)), None)
    return None


def held(one, ends, now, used):
    """ONE, a window, at NOW: as it is while it holds; past its reset (one with no reset time, past ENDS) used 0 where
    nothing ran since it (USED: when the agent last wrote a chat), else not known (None), with no reset."""
    ends = one and (one["resets"] if one["resets"] is not None else ends)
    return one if not one or now < ends else {**one, "used": 0 if used < ends else None, "resets": None}


def current(reading, now, used):
    """READING's windows at NOW, each held(): one with no reset time ends its length after the reading, a model's
    own a week after."""
    return {**{name: held(reading[name], reading["at"] + WINDOWS[name], now, used) for name in WINDOWS},
            "models": [held(one, reading["at"] + WINDOWS["week"], now, used) for one in reading["models"]]}


def last_used(agent, home, folder=None):
    """When AGENT last wrote one of its chats, in seconds since 1970; 0 for never: a Claude account's in its FOLDER
    (else the one this process runs for), Codex's in its CODEX_HOME."""
    found = 0
    for path in chat_files(agent, (folder or claude_dir(home)) if agent == "claude" else codex_home(home)):
        try:
            found = max(found, os.stat(path).st_mtime)
        except OSError:
            continue
    return found


def limits(home, now):
    """Each account's limits at NOW for the user whose home is HOME, in accounts()' order (the app's own first):
    [{"agent", "key", "name", "folder", "own", "said", "five_hour", "week", "models", "at", "source": status,
    claude or codex}] from its newest reading (current()'s windows); one with neither week nor 5 hours left out."""
    found = []
    for account in accounts(home):
        agent, folder = account["agent"], account["folder"]
        theirs = claude_cached(claude_file(home, folder)) if agent == "claude" else codex_newest(home)
        readings = [one for one in (kept(home, agent, folder), theirs) if one and any(one[name] for name in WINDOWS)]
        if readings:
            newest = max(readings, key=lambda one: one["at"])
            found.append({**account, **current(newest, now, last_used(agent, home, folder)), "at": newest["at"],
                          "source": newest["source"]})
    return found


def level(used):
    """A percent's level, as the status line colors it: under 50 ok (green), from 50 warn (yellow), from 80 bad."""
    return "bad" if used >= 80 else "warn" if used >= 50 else "ok"


def ago(seconds):
    """How long ago, for a reading's age: just now, 3 min ago, 3 h ago, 3 d ago."""
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60} min ago"
    return f"{seconds // 3600} h ago" if seconds < 2 * 86400 else f"{seconds // 86400} d ago"


def said_at(at, now):
    """How a time AT is said from NOW ({time}, {day}: the client's): its time alone within SOON, its day too past it."""
    return "{day} {time}" if abs(at - now) >= SOON else "{time}"


def meter(one, label, said, now):
    """ONE, a window at NOW, as a Usage row draws it: LABEL, its percent ("0%" just reset, "–" not known), level and
    reset in SAID's words ({time}, {day}: the client's); None for none."""
    when = said_at(one["resets"], now) if one and one["resets"] is not None else "{time}"
    return one and {"label": label, "used": one["used"], "text": "–" if one["used"] is None else f"{one['used']}%",
                    "level": None if one["used"] is None else level(one["used"]),
                    "resets": one["resets"] and {"at": one["resets"], "words": f"{said} resets {when}"}}


def meters(reading, now):
    """READING's windows at NOW as meter()s, by SAID's keys ("five", "week"), and "models": each model's own week
    labelled with its name."""
    return {**{part: meter(reading[window], label, said, now) for window, (part, label, said) in SAID.items()},
            "models": [meter(one, one["name"], one["name"].replace(" ", NBSP), now) for one in reading["models"]]}


def section(limits, agents, current, now):
    """The Agent panel's Usage from LIMITS at NOW: a row an account (CURRENT's own first, its others, then the other
    agents'; with no reading "untold", but on an API key), its name, folder ("said"), plan (AGENTS'), each window's
    meter() (a model's own labelled with its name), the tightest, "reset" (while yellow or red), the age."""
    told = {one["key"]: one for one in (agents if isinstance(agents, list) else []) if isinstance(obj(one).get("key"),
                                                                                                 str)}
    rows = []
    for reading in sorted(limits, key=lambda one: (one["agent"] != current, not one["own"])):    # stable: as listed
        agent = reading["agent"]
        row = {"key": reading["key"], "agent": agent, "name": reading["name"], "plan": plan_told(reading, agents),
               "own": reading["own"], "current": agent == current and reading["own"], "folder": reading["said"],
               "age": f"Read {ago(now - reading['at'])}", "untold": None}
        row.update(meters(reading, now))
        for window, (part, _, _) in SAID.items():        # a window's figure opens the Usage view on it
            if row[part]:
                row[part].update(window=window, opens=f"Open Usage at {reading['name']}'s "
                                                      f"{LIMIT_NAMES[window][0].lower()}{LIMIT_NAMES[window][1:]}")
        known = [one for one in (row["five"], row["week"], *row["models"]) if one and one["used"] is not None]
        row["tight"] = max(known, key=lambda one: one["used"]) if known else None
        row["reset"] = row["tight"]["resets"] if row["tight"] and row["tight"]["level"] in ("warn", "bad") else None
        rows.append(row)
    mine = told.get(current)
    if mine and not any(row["current"] for row in rows) and mine.get("plan") != API_KEY:
        name = mine["name"] if isinstance(mine.get("name"), str) and mine["name"] else NAMES.get(current, current)
        why = WHY.get(current, f"{name} does not tell herdr-fold its limits.")
        rows.insert(0, {"key": current, "agent": current, "name": name, "own": True, "current": True, "folder": None,
                        "age": None, "plan": plan_told({"agent": current, "own": True}, agents), "five": None,
                        "week": None, "models": [], "tight": None, "reset": None, "untold": {"text": UNTOLD,
                                                                                              "why": why}})
    return {"id": "usage", "title": "Usage", "none": "Not known yet", "rows": rows}


def twelve_hours(home):
    """Whether hours are written as 12 with AM and PM, as the status line found it for this machine (its time.json, in
    herdr-fold's state under HOME); 24 where it has not said."""
    return read_json(os.path.join(home, *LIMITS[:-1], "time.json")).get("twelve") is True


def reset_said(resets, twelve):
    """RESETS' words (a window's in section()) with this machine's local time in them, hours as TWELVE says ("2:46 PM",
    "14:46"), and its day ("Mon") where they ask for it; "" for none. The TUI's: the app writes its own, as macOS has
    them."""
    if not resets:
        return ""
    at = time.localtime(resets["at"])
    clock = f"{at.tm_hour % 12 or 12}:{at.tm_min:02d} {'AM' if at.tm_hour < 12 else 'PM'}" if twelve \
        else f"{at.tm_hour:02d}:{at.tm_min:02d}"
    return resets["words"].replace("{time}", clock).replace("{day}", time.strftime("%a", at))


def main(argv):
    """herdr-fold's Herdr app mod runs this, answering in JSON: limits; section AGENT [AGENTS] (the panel's Usage for
    the agent shown; AGENTS the agents' list as JSON, its names and plans)."""
    home, now = os.path.expanduser("~"), int(time.time())
    if argv[1:] == ["limits"]:
        print(json.dumps(limits(home, now)))
        return 0
    if argv[1:2] == ["section"] and len(argv) in (3, 4):
        try:
            agents = json.loads(argv[3]) if len(argv) == 4 else []
        except (ValueError, RecursionError):
            agents = []
        print(json.dumps(section(limits(home, now), agents, argv[2], now)))
        return 0
    print("usage: usage.py limits | section AGENT [AGENTS]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
