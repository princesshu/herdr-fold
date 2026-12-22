# Generated from core/machine_graph.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""The machines' graph in both clients' words, from core/networks.py's look: this Mac, the networks, the machines on
them and those behind another, each edge the way it goes, each node's properties the Machines view's rows (one source
for both). Only shapes what it is given. Usage (in JSON): machine_graph.py LOOK|- WORDS [--runs=JSON] [--kept=JSON]."""
import json
import re
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
from icons import NETWORKS  # noqa: E402
from machine_updates import COMMANDS, PENDING, checked, checked_ssh, post_quantum  # noqa: E402
from words import THIS_COMPUTER, WAIT, counted, waited, why_waits  # noqa: E402

MOST = 256                    # the machines, and a network's names to add, one look gives at most
ROUTES = 8                    # a machine's routes, at most
SPACES = 10 ** 4              # the spaces one machine's runs count, at most
AGENTS_MOST = 64              # the agents one machine's runs name, at most
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")                     # a machine's name, core/machines.py's
HOST = re.compile(r"(?!-)[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})*")    # a host name or an IPv4 address
IP6 = re.compile(r"[0-9A-Fa-f:.]{2,45}")
USER = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,31}")
KEY = re.compile(r"SHA256:[A-Za-z0-9+/]{1,64}")                           # a host key's fingerprint
WHY = re.compile(r"machines\.why_[a-z_]{1,40}")                           # a ladder's sentence, by its catalog key
WORD = re.compile(r"[a-z_]{1,32}")                                        # an agent's name or state, herdr's
CONTROLS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
STATES = ("on", "off", "signed_out", "expired", "approval", "no_management")      # a network client's, core's
WITH_CLIENT = ("tailscale", "netbird", "zerotier")      # the networks whose client on this Mac has a state
OSES, PATHS = ("linux", "macos", "windows"), ("direct", "relayed")
LOOKS_AROUND = ("linux", "macos")                       # ./machines.sh through reads these (Windows comes later)
AGENTS = {"claude": "Claude", "codex": "Codex", "opencode": "OpenCode", "copilot": "Copilot"}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
OFFLINE = ("machines.why_offline", "machines.why_offline_unseen")         # sentences that say when it was seen

OTHER, BETWEEN = "Other", " › "
BY_ADDRESS = "none yet: add one by its address"          # ZeroTier and WireGuard name no machine to offer
CONNECTED, NOT_CONNECTED, AWAY = "connected", "not connected", "unreachable"
IN_USE, STANDBY = "in use", "standby"
ACTIONS = {"status": "Status", "again": "Set up again", "remove": "Remove…", "through": "Look around from here…",
           "check": "Check again", "copy": "Copy command", "update": "Update…", "now": "Check now",
           "login": "Log in again…"}
NO_KEY = "machines.why_login"                           # why a machine is away: it does not take this Mac's key
# a machine's restart and updates (machine_updates.py's look): its row's word and the graph's corner mark, its
# properties' words
RESTART, REQUIRED = "restart", "Required"
MARKS = {"bad": "restart required", "warn": "security updates"}
KERNEL = re.compile(r"linux-image-(\d+\.\d+\.\d+-\d+)\S*|kernel(?:-core)?")       # apt's kernel, dnf's
SHOWN = 2                     # names a folded list of updates shows before "and 21 more"
# a machine's SSH server without a post-quantum key exchange: its row's words, the app's tip saying why it matters
CLASSICAL = "classical key exchange"
SSH_TIP = ("Its key exchange is not post-quantum: traffic recorded now could be decrypted later.\n"
           "OpenSSH 9.0 or newer on the machine offers one.")
MAC = "mac"                   # this Mac's node
COLUMNS = ["mac", "networks", "machines", "through"]
WORDS = {"columns": {"mac": THIS_COMPUTER, "networks": "Networks", "machines": "Machines", "through": "Through"},
         "legend": [["always", "direct"], ["demand", "relayed"], ["standby", "standby route"], ["failed", "away"]],
         "marks": [[tone, words] for tone, words in MARKS.items()]}
USAGE = "usage: machine_graph.py LOOK WORDS [--runs=JSON] [--kept=JSON] (LOOK -: read from its input)"
LOOK_MOST = 1 << 22           # bytes of a look read from its input: 256 machines' take some hundred KB


# --- what it is given, checked

def clean(value, most=300):
    """VALUE a network or a machine said, safe to show: its control characters dropped, cut at MOST."""
    return CONTROLS.sub("", str(value))[:most]


def name_ok(value):
    return isinstance(value, str) and bool(NAME.fullmatch(value))


def address_ok(value):
    return isinstance(value, str) and len(value) <= 253 and bool(HOST.fullmatch(value) or IP6.fullmatch(value))


def listed(value, most=MOST):
    return value[:most] if isinstance(value, list) else []


def kind_of(word):
    """A network's word (core/icons.py's NETWORKS, in the routes' order), through for one behind another; else None."""
    return word if isinstance(word, str) and (word in NETWORKS or word == "through") else None


def checked_why(said, depth=0):
    """A ladder's sentence (core/networks.py's why()), checked: its catalog key, its arguments cleaned, what to do and
    what caused it (three deep at most); None for anything else."""
    if not isinstance(said, dict) or depth > 3 or not (isinstance(said.get("key"), str) and WHY.fullmatch(said["key"])):
        return None
    args = lambda values: [clean(one) for one in listed(values, 8)]          # noqa: E731
    action = said.get("action")
    todo = {"key": action["key"], "args": args(action.get("args")),
            "command": clean(action["command"]) if isinstance(action.get("command"), str) else None} \
        if isinstance(action, dict) and isinstance(action.get("key"), str) and WHY.fullmatch(action["key"]) else None
    return {"key": said["key"], "args": args(said.get("args")), "action": todo,
            "then": checked_why(said.get("then"), depth + 1)}


def checked_routes(routes):
    found = []
    for one in (one for one in listed(routes, ROUTES) if isinstance(one, dict) and address_ok(one.get("address"))):
        network = kind_of(one.get("network"))
        found.append({"network": network, "address": one["address"],
                      "user": one["user"] if isinstance(one.get("user"), str) and USER.fullmatch(one["user"]) else None,
                      "through": one["through"] if network == "through" and name_ok(one.get("through")) else None})
    return found


def number(value, most):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= most else None


def seen(said):
    """What core/networks.py's here answered (SAID), checked as everything a network or a machine says is: a name, an
    address, a user, a key, a network and a state of their shapes, a sentence by its catalog key with its arguments
    cleaned, a notice its machine, words and tone (a mark's), each list capped; anything else dropped."""
    said = said if isinstance(said, dict) else {}
    machines, names = [], set()
    for one in (one for one in listed(said.get("machines")) if isinstance(one, dict)):
        if not name_ok(one.get("name")) or one["name"] in names:
            continue
        names.add(one["name"])
        network, figures = kind_of(one.get("network")), one.get("figures") if isinstance(one.get("figures"), dict) \
            else {}
        machines.append({"name": one["name"], "os": one["os"] if one.get("os") in OSES else "", "network": network,
                         "through": one["through"] if network == "through" and name_ok(one.get("through")) else None,
                         "key": one["key"] if isinstance(one.get("key"), str) and KEY.fullmatch(one["key"]) else None,
                         "why": checked_why(one.get("why")), "routes": checked_routes(one.get("routes")),
                         "figures": {"path": figures.get("path") if figures.get("path") in PATHS else None,
                                     "login_ms": number(figures.get("login_ms"), 10 ** 6),
                                     "seen": number(figures.get("seen"), 10 ** 11)},
                         "ssh": checked_ssh(one.get("ssh")), "updates": checked(one.get("updates"))})
    told = said.get("networks") if isinstance(said.get("networks"), dict) else {}
    networks = {}
    for kind in (kind for kind in NETWORKS if isinstance(told.get(kind), dict)):
        one = told[kind]
        networks[kind] = {"installed": one.get("installed") is True if "installed" in one else None,
                          "state": one.get("state") if one.get("state") in STATES else None,
                          "why": checked_why(one.get("why")),
                          "offered": list(dict.fromkeys(name for name in listed(one.get("offered")) if name_ok(name)))}
    notices = [{"machine": one["machine"], "title": clean(one["title"], 120), "tone": one["tone"]}
               for one in listed(said.get("notices")) if isinstance(one, dict) and name_ok(one.get("machine"))
               and isinstance(one.get("title"), str) and one.get("tone") in MARKS]
    return {"checked": number(said.get("checked"), 10 ** 11), "machines": machines, "networks": networks,
            "notices": notices}


def checked_runs(value):
    """What runs on each machine as a client tells it ({name: {"spaces", "agents": [[agent, state, since]]}}), checked:
    a name of its shape, a count within herdr's, each agent and its state a plain word, since when it waits on you a
    time (None: not told); anything else dropped."""
    found = {}
    for name, one in list(value.items())[:MOST] if isinstance(value, dict) else ():
        spaces = number(one.get("spaces"), SPACES) if isinstance(one, dict) else None
        if name_ok(name) and spaces is not None:
            agents = listed(one.get("agents"), AGENTS_MOST)
            found[name] = {"spaces": spaces, "agents": [one for one in agents if isinstance(one, list) and len(one) == 3
                                                        and all(isinstance(word, str) and WORD.fullmatch(word)
                                                                for word in one[:2])
                                                        and (one[2] is None or number(one[2], 10 ** 11) is not None)]}
    return found


def checked_kept(value):
    """The machines herdr keeps ({label: enabled}), checked; None where it is not of that shape (herdr told nothing)."""
    if not isinstance(value, dict):
        return None
    return {name: one for name, one in list(value.items())[:MOST] if name_ok(name) and isinstance(one, bool)}


# --- how it is said (the Machines view's words, the graph's too)

def grouped(found):
    """FOUND's machines (seen()'s) as the app groups them: the networks in the routes' order, a machine under the route
    it is reached by, one behind another under its jump host (by name; jump hosts that go round nest none), those no
    network tells last; an empty network where it offers machines to add or names none (added by address)."""
    machines = {one["name"]: one for one in found["machines"]}

    def parent(one):
        up = one["through"]
        return up if one["network"] == "through" and up in machines and up != one["name"] else None

    def nests(one):
        passed, up = {one["name"]}, parent(one)
        while up:
            if up in passed:
                return False
            passed.add(up)
            up = parent(machines[up])
        return parent(one) is not None

    top, behind = [], {}
    for one in sorted(machines.values(), key=lambda one: one["name"].casefold()):
        (behind.setdefault(one["through"], []) if nests(one) else top).append(one)

    def under(one):
        """The network a machine on top stands under: its own, else the one of the jump host it goes through."""
        if one["network"] in NETWORKS:
            return one["network"]
        jump = machines.get(one["through"]) if one["network"] == "through" else None
        return jump["network"] if jump and jump["network"] in NETWORKS else None

    def flat(one, depth=0):
        return [(one, depth)] + [found for below in behind.get(one["name"], []) for found in flat(below, depth + 1)]

    groups = []
    for kind in NETWORKS:
        net, mine = found["networks"].get(kind) or {}, [one for one in top if under(one) == kind]
        offered = net.get("offered", []) if net.get("state") == "on" and not mine else []
        bare = not mine and net.get("installed") and (kind == "wireguard" or net.get("state") == "on") \
            and kind in ("zerotier", "wireguard")
        if mine or offered or bare:
            groups.append({"network": kind, "net": net, "offered": offered,
                           "machines": [found for one in mine for found in flat(one)]})
    rest = [one for one in top if under(one) is None]
    if rest:
        groups.append({"network": None, "net": {}, "offered": [], "machines": [found for one in rest
                                                                             for found in flat(one)]})
    return groups


def state_words(network, net, t):
    """How a network says NET's state while it is not on, (words, tone): off or not installed muted, one to act on
    warn (the app's words and tones); None while on, and for a network with no client of its own."""
    if network not in WITH_CLIENT:
        return None
    if net.get("installed") is False:
        return t("machines.state_missing"), "muted"
    return {"off": (t("machines.state_off"), "muted"),
            "signed_out": (t("machines.state_signed_out"), "warn"),
            "expired": (t("machines.state_expired"), "warn"),
            "approval": (t("machines.state_approval"), "warn"),
            "no_management": (t("machines.state_no_management"), "warn")}.get(net.get("state"))


def to_add(network, count, t):
    """NETWORK's machines to add: Add 4 machines… (questions follow, each in its terminal tab); its network is named
    above it wherever it shows (a head, a node, the inspector's title). NETWORK stays for its callers' sake."""
    return t("machines.to_add_one", count) if count == 1 else t("machines.to_add", count)


def why_lines(why, t):
    """WHY as machines.sh says it, a line each [[words, tone]]: the sentence warn, then what caused it or what to do,
    each one's own after it, a command in the text's tone after its words."""
    lines, follow = [[[t(why["key"], *why["args"]), "warn"]]], why["then"] or why["action"]
    while follow:
        if follow.get("command"):
            lines.append([[t(follow["key"], *follow["args"], "\0").split("\0")[0], "muted"],
                          [follow["command"], "text"]])
        else:
            lines.append([[t(follow["key"], *follow["args"]), "muted"]])
        follow = follow.get("then") or follow.get("action")
    return lines


def first_command(why):
    """The first command WHY's sentences give to run (Start it: netbird up); None for none."""
    follow = why and (why["then"] or why["action"])
    while follow:
        if follow.get("command"):
            return follow["command"]
        follow = follow.get("then") or follow.get("action")
    return None


def waiting(runs):
    """Whether an agent of RUNS waits on you, by Waiting for you's one rule (why_waits)."""
    return any(why_waits(status, since) for _, status, since in (runs or {}).get("agents", ()))


def wait_words(since, now):
    """How long an agent waits on you, as a Space row says it: its word alone where no one told since when."""
    return WAIT["word"] if since is None else waited(now - since)


def way_words(figures):
    """The way to a machine as its network tells it (direct, relayed) and the time a login or the network measured."""
    return " ".join(filter(None, [figures["path"], None if figures["login_ms"] is None
                                  else f"{figures['login_ms']} ms"]))


def right_words(one, runs, now):
    """What a machine's row says at its right, (words, tone): unreachable while away, how long the agent there that
    waits longest has waited on you, as its machine's head in Spaces says it, else the way to it."""
    if one["why"]:
        return AWAY, "muted"
    if waiting(runs):
        told = [since for _, status, since in runs["agents"] if why_waits(status, since) and since is not None]
        return wait_words(min(told, default=None), now), "warn"
    return way_words(one["figures"]), "muted"


def update_sign(one):
    """What a machine's row says of its updates before its right words, (words, tone): restart while one is required,
    else how many updates wait (muted: no color for them); None for none."""
    updates = one["updates"] or {}
    if updates.get("restart"):
        return RESTART, "bad"
    return (counted(updates["count"], "update"), "muted") if updates.get("count") else None


def update_mark(one):
    """The graph node's corner mark of a machine: bad while a restart is required, warn while security updates wait;
    None for none (plain updates color nothing)."""
    updates = one["updates"] or {}
    return "bad" if updates.get("restart") else "warn" if updates.get("security") else None


def runs_parts(runs, now):
    """What runs on a machine [[words, tone]]: its spaces, then each agent working or waiting on you (blocked, done
    and not seen yet, marked unread: all say waiting), for how long."""
    parts = [[counted(runs["spaces"], "space"), "text"]]
    for agent, status, since in runs["agents"]:
        waits = why_waits(status, since)
        if agent in AGENTS and (waits or status == "working"):
            parts += [[", ", "text"], [f"{AGENTS[agent]} {wait_words(since, now) if waits else 'working'}",
                                       "warn" if waits else "text"]]
    return parts


def path_words(one, machines, t):
    """The way to a machine behind another: This computer › Tailscale › lumen-api › build-01."""
    chain, up = [one["name"]], one
    while up["network"] == "through" and up["through"] in machines and up["through"] not in chain:
        up = machines[up["through"]]
        chain.insert(0, up["name"])
    network = [t(f"machines.network_{up['network']}")] if up["network"] in NETWORKS else []
    return BETWEEN.join([THIS_COMPUTER] + network + chain)


def short_key(key):
    """A fingerprint cut to what tells it apart at a glance: SHA256:Qm9vZ0x1…a7Fk."""
    body = key[len("SHA256:"):]
    return f"SHA256:{body[:8]}…{body[-4:]}" if len(body) > 13 else key


def seen_words(when, now, local=time.localtime):
    """When a machine was seen last: today 8:02, else Nov 26 8:02 (this Mac's time)."""
    then, today = local(when), local(now)
    clock = f"{then.tm_hour}:{then.tm_min:02d}"
    if (then.tm_year, then.tm_yday) == (today.tm_year, today.tm_yday):
        return f"today {clock}"
    return f"{MONTHS[then.tm_mon - 1]} {then.tm_mday} {clock}"


def actions(made, menu=False):
    """MADE ([(id, label)]) as a node's actions, graph.py's shape, the first one primary; MENU: under ⋯ instead."""
    return [{"id": kind, "label": label, "path": None, "server": None, "primary": not n and not menu, "menu": menu}
            for n, (kind, label) in enumerate(made)]


def machine_actions(one):
    """What a machine's properties offer: away, looking again and its sentence's command, first Log in again… where it
    does not take this Mac's key; else Update… while updates wait that a command installs, Status, Check now, and under
    ⋯ Set up again, Remove, Look around from here (on a machine that can look around)."""
    if one["why"]:
        return actions([("login", ACTIONS["login"])] * (one["why"]["key"] == NO_KEY) + [("check", ACTIONS["check"])]
                       + [("copy", ACTIONS["copy"])] * bool(first_command(one["why"])))
    updates = one["updates"] or {}
    first = [("update", ACTIONS["update"])] * bool(updates.get("count") and updates.get("system") in COMMANDS)
    return (actions(first + [(kind, ACTIONS[kind]) for kind in ("status", "now")])
            + actions([(kind, ACTIONS[kind]) for kind in ("again", "remove")]
                      + [("through", ACTIONS["through"])] * (one["os"] in LOOKS_AROUND), menu=True))


def properties(title, state=None, lines=(), why=(), command=None, made=(), packages=None, tips=None):
    """A node's properties: its title and state ({text, tone}), why it is away and the first command to run, its
    lines [label, [[words, tone]], what it says at its right, a route's network mark or None], its actions; a line
    that folds a machine's updates away ({at: its index, names: all of them}), a tip by a line's label."""
    return {"title": title, "state": state, "why": list(why), "command": command, "lines": list(lines), "text": None,
            "error": None, "tip": None, "actions": list(made), "packages": packages, "tips": tips or {}}


def names_words(names, count):
    """The first SHOWN of NAMES, then how many more of COUNT wait, [[words, tone]]: openssl, libssl3t64 and 21 more."""
    shown, more = names[:SHOWN], max(count, len(names)) - min(SHOWN, len(names))
    parts = []
    for n, name in enumerate(shown):
        parts += [[", " if n and (more or n < len(shown) - 1) else " and " if n else "", "muted"], [name, "text"]]
    return [part for part in parts if part[0]] + [[f" and {more} more", "muted"]] * bool(more)


def restart_why(updates):
    """Why a machine's restart is required, as its system tells (machine_updates.py's reasons): a new kernel, an update
    to install (macOS), Windows' marks, else the packages updated; None where it tells none."""
    because, system = updates["because"], updates["system"]
    if system == "windows":
        return ", ".join(PENDING[one] for one in because) or None
    if system == "softwareupdate":
        return f"to install {because[0]}" if because else None
    kernel = next(filter(None, map(KERNEL.fullmatch, because)), None)
    if kernel:
        return f"new kernel {kernel.group(1)}" if kernel.group(1) else "new kernel"
    return "updated " + "".join(words for words, _ in names_words(because, len(because))) if because else None


def update_lines(one, now):
    """Machine ONE's Restart line while one is required (why, muted), its Updates line while some wait (how many, the
    security ones warn, when they were looked at) and the line of their names, folded; the names' line's index in
    them, else None."""
    updates, lines = one["updates"] or {}, []
    if updates.get("restart"):
        why = restart_why(updates)
        lines.append(["Restart", [[REQUIRED, "bad"]] + [[" · ", "muted"], [why, "muted"]] * bool(why), [], None])
    if updates.get("count"):
        security = [[" · ", "muted"], [f"{updates['security']} security", "warn"]] * bool(updates.get("security"))
        checked_at = [[" · ", "muted"], [f"checked {seen_words(updates['checked'], now)}", "muted"]] * bool(
            updates.get("checked"))
        lines.append(["Updates", [[str(updates["count"]), "text"]] + security + checked_at, [], None])
        if updates["packages"]:
            lines.append(["", names_words(updates["packages"], updates["count"]), [], None])
            return lines, len(lines) - 1
    return lines, None


def version_words(software):
    """An SSH server's version banner as a person reads it: OpenSSH 8.4 (Windows' too), Dropbear 2022.83."""
    found = re.match(r"OpenSSH(?:_for_Windows)?_(\d+\.\d+)", software or "")
    return f"OpenSSH {found.group(1)}" if found else (software or "").replace("_", " ") or None


def ssh_line(one):
    """Machine ONE's SSH line, only where its server agreed no post-quantum key exchange at the last login: its
    version, classical key exchange (warn); None where it did, or no login told."""
    ssh = one["ssh"] or {}
    if not ssh.get("kex") or post_quantum(ssh["kex"]):
        return None
    version = version_words(ssh.get("software"))
    return ["SSH", [[version, "text"], [" · ", "muted"]] * bool(version) + [[CLASSICAL, "warn"]], [], None]


def route_line(one, route, n, t):
    """One of a machine's routes: its address (through which machine), the one in use first, the others standby."""
    parts = [[route["address"], "text"]]
    if route["through"]:
        parts += [["  ", "text"], [t("machines.network_through", route["through"]), "muted"]]
    ms = one["figures"]["login_ms"]
    right = [[STANDBY, "muted"]] if n else [[IN_USE, "text"]] + [["  ", "text"], [f"{ms} ms", "muted"]] * (
        ms is not None)
    return ["" if n else "Routes", parts, right, route["network"] or ""]


def machine_properties(one, found, t, runs=None, kept=None, now=None):
    """Machine ONE's properties as the Machines view lists them and the graph's inspector shows them (FOUND: seen()'s;
    RUNS, KEPT: what runs, herdr's machines): why it is away, its address or routes, user, network, the way behind
    another, key, a classical key exchange, when seen, a restart required, its updates, what runs; its actions."""
    machines, name, why = {other["name"]: other for other in found["machines"]}, one["name"], one["why"]
    now = time.time() if now is None else now
    state = {"text": AWAY, "tone": "muted"} if why else {"text": CONNECTED, "tone": "ok"} if (kept or {}).get(name) \
        else {"text": NOT_CONNECTED, "tone": "muted"} if kept is not None else None
    lines, routes = [], one["routes"]
    first = (routes or [{}])[0]

    def line(label, words):
        lines.append([label, [[words, "text"]], [], None])

    if len(routes) > 1:
        lines += [route_line(one, route, n, t) for n, route in enumerate(routes)]
    elif first.get("address"):
        line("Address", first["address"])
    if first.get("user"):
        line("User", first["user"])
    if one["network"] == "through" and one["through"]:     # Path names the machine in front: no Network saying it
        line("Path", path_words(one, machines, t))
    elif len(routes) <= 1 and one["network"] in NETWORKS:
        line("Network", t(f"machines.network_{one['network']}"))
    if one["key"]:
        line("Key", short_key(one["key"]))
    ssh = None if why else ssh_line(one)
    lines += [ssh] * bool(ssh)
    if one["figures"]["seen"] and (why or {}).get("key") not in OFFLINE:
        line("Last seen", seen_words(one["figures"]["seen"], now))
    updated, folded = update_lines(one, now) if not why else ([], None)
    folded = None if folded is None else len(lines) + folded
    lines += updated
    there = (runs or {}).get(name)
    if there and not why:
        lines.append(["Runs", runs_parts(there, now), [], None])
    packages = {"at": folded, "names": one["updates"]["packages"]} if folded is not None else None
    return properties(name, state, lines, why_lines(why, t) if why else [], first_command(why), machine_actions(one),
                      packages, {"SSH": SSH_TIP} if ssh else {})


def network_properties(kind, title, said, net, names, offered, t, checked, now):
    """Network KIND's properties: its state, why it is not on and what to do, its machines, when that was checked;
    looking again and the command, else its machines to add (a count, as its row in the list)."""
    why = net.get("why")
    lines = [["Machines", [[", ".join(names), "text"]], [], None]] * bool(names)
    lines += [["Checked", [[seen_words(checked, now), "text"]], [], None]] * bool(why and checked)
    made = [("check", ACTIONS["check"])] + [("copy", ACTIONS["copy"])] * bool(first_command(why)) if why else \
        [("add", to_add(kind, len(offered), t))] if offered else []
    return properties(title, {"text": said[0], "tone": said[1]} if said else None, lines,
                      why_lines(why, t) if why else [], first_command(why), actions(made))


# --- the graph

def node(key, column, kind, title, parts=(), icon=None, tag=None, state=None, dim=False, parent=None, network=None,
         props=None, corner=None):
    """A node in core/graph.py's shape: SUB its PARTS' words ([[words, tone]], kept for their tones), NETWORK the mark
    of a network's node, PROPS its properties (properties()'s), CORNER a machine's mark there (update_mark()'s)."""
    parts = [list(one) for one in parts]
    return {"id": key, "column": column, "kind": kind, "title": title, "icon": icon, "brand": None, "tag": tag,
            "sub": "".join(words for words, _ in parts) or None, "parts": parts, "state": state, "dim": dim,
            "chips": [], "parent": parent, "network": network, "properties": props or properties(title), "run": None,
            "corner": corner}


def edge(start, end, style, label=None):
    """An edge in core/graph.py's shape, LABEL what it says on its way (direct 22 ms) or None."""
    return {"from": start, "to": end, "style": style, "gates": [], "run": None, "label": label}


def network_id(kind):
    return f"network:{kind or 'other'}"


def machine_id(name):
    return f"machine:{name}"


def graph(found, t, runs=None, kept=None, now=None):
    """FOUND (seen()'s) as the machines' graph: this Mac, each network with machines, some to add or a standby route
    (Other: none tells), each machine (behind another in Through), an edge by each route, the look's notices. T: the
    catalog's words; RUNS what runs on each machine; KEPT the machines herdr keeps (None: not told)."""
    now, runs = time.time() if now is None else now, runs or {}
    machines, groups = {one["name"]: one for one in found["machines"]}, grouped(found)
    by_kind = {group["network"]: group for group in groups}
    standby = {route["network"] for one in found["machines"] for route in one["routes"][1:]}
    kinds = [kind for kind in NETWORKS if kind in by_kind or kind in standby] + [None] * (None in by_kind)
    said = f"{counted(len([kind for kind in kinds if kind]), 'network')}, {counted(len(machines), 'machine')}" \
        if machines else t("machines.empty")             # none listed: said so, never a count of 0
    nodes, edges, failing = [node(MAC, "mac", "mac", THIS_COMPUTER, [[said, "text"]], icon="monitor")], [], set()
    for kind in kinds:
        group = by_kind.get(kind) or {"net": found["networks"].get(kind) or {}, "offered": [], "machines": []}
        state, names = state_words(kind, group["net"], t), [one["name"] for one, _ in group["machines"]]
        sub = counted(len(names), "machine") if names else to_add(kind, len(group["offered"]), t) if group["offered"] \
            else BY_ADDRESS if kind in by_kind else None
        title = t(f"machines.network_{kind}") if kind else OTHER
        nodes.append(node(network_id(kind), "networks", "network", title, [[sub, "muted"]] * bool(sub),
                          tag=state and state[0], state="warn" if state and state[1] == "warn" else None,
                          dim=bool(state) and state[1] == "muted", parent=MAC, network=kind,
                          props=network_properties(kind, title, state, group["net"], names, group["offered"], t,
                                                   found.get("checked"), now)))
        edges.append(edge(MAC, network_id(kind), "failed" if state else "always"))
        failing.update([network_id(kind)] * bool(state))
    # this Mac to a network failed while it is not on; a network (a jump host) to a machine by its route in use, direct
    # always, relayed demand, away failed, its label the way and the time measured; its other routes standby, no label
    for group in groups:
        for one, depth in group["machines"]:
            name, why, there = one["name"], one["why"], runs.get(one["name"])
            jump = one["through"] if one["network"] == "through" and one["through"] in machines \
                and one["through"] != name else None
            parts = [[AWAY, "bad"]] if why else runs_parts(there, now) if there else [[NOT_CONNECTED, "muted"]] * (
                kept is not None and not kept.get(name))
            nodes.append(node(machine_id(name), "through" if depth else "machines", "machine", name, parts,
                              icon="server", tag=one["os"] or None,
                              state="bad" if why else "warn" if waiting(there) else None,
                              dim=network_id(group["network"]) in failing,
                              parent=machine_id(jump) if depth else network_id(group["network"]),
                              props=machine_properties(one, found, t, runs, kept, now),
                              corner=None if why else update_mark(one)))
            style = "failed" if why else "demand" if one["figures"]["path"] == "relayed" else "always"
            edges.append(edge(machine_id(jump) if jump else network_id(group["network"]), machine_id(name), style,
                              None if why else way_words(one["figures"]) or None))
    drawn = {(one["from"], one["to"]) for one in edges}
    for group in groups:
        for one, _ in group["machines"]:
            for route in one["routes"][1:]:
                start = network_id(route["network"]) if route["network"] in NETWORKS else machine_id(route["through"]) \
                    if route["through"] in machines and route["through"] != one["name"] else None
                if start and (start, machine_id(one["name"])) not in drawn:
                    drawn.add((start, machine_id(one["name"])))
                    edges.append(edge(start, machine_id(one["name"]), "standby"))
    return {"columns": COLUMNS, "words": WORDS, "checked": found.get("checked"), "nodes": nodes, "edges": edges,
            "notices": found.get("notices") or []}


# --- the app's command

def catalog(words):
    """A t() over WORDS (the catalog's texts by key, the app's MACHINE_WORDS): %s takes the next argument, %% is a
    percent sign, \\n a new line, as src/i18n.py fills them; a key it was not given says nothing."""
    texts = {key: text for key, text in words.items() if isinstance(key, str) and isinstance(text, str)}

    def t(key, *args):
        values = iter(args)
        return re.sub(r"%s|%%|\\n", lambda found: str(next(values, "")) if found.group() == "%s"
                      else "%" if found.group() == "%%" else "\n", texts.get(key, ""))
    return t


def main(argv):
    """The Herdr app mod runs this on this Mac, answering in JSON: graph()'s of LOOK (core/networks.py's here, its JSON;
    -: piped in, LOOK_MOST at most) in WORDS (the catalog's machines.* texts), --runs and --kept as checked_runs() and
    checked_kept() take them."""
    options = dict(arg[2:].split("=", 1) for arg in argv[1:] if arg.startswith("--") and "=" in arg)
    args = [arg for arg in argv[1:] if not arg.startswith("--")]
    if args[:1] == ["-"]:
        given = sys.stdin.read(LOOK_MOST + 1)
        args[0] = given if len(given) <= LOOK_MOST else ""
    try:
        look, words = [json.loads(one) for one in args] if len(args) == 2 else (None, None)
        runs, kept = [json.loads(options[key]) if key in options else None for key in ("runs", "kept")]
    except (ValueError, RecursionError):
        look = words = None
    if not isinstance(look, dict) or not isinstance(words, dict):
        print(USAGE, file=sys.stderr)
        return 2
    print(json.dumps(graph(seen(look), catalog(words), checked_runs(runs), checked_kept(kept))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
