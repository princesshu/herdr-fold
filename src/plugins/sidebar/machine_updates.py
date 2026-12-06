# Generated from core/machine_updates.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""A remote machine's restart and system updates and its SSH server's key exchange, as herdr-fold's logins see them:
read over that ssh, never as root, nothing changed there; every value checked; kept on this Mac with its time, said once
as it turns worse. Usage (machines.sh update's): machine_updates.py command NAME (what installs NAME's updates)."""
import base64
import os
import re
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import statefile  # noqa: E402
from words import counted  # noqa: E402

KEPT = "machine-checks.json"    # in herdr-fold's state folder: {name: {"ssh": …, "updates": …, "told": …}}
HALF_DAY = 12 * 3600            # a look at the updates older than this is made again at the next login (on connect)
SECONDS = 45                    # a look's at most, from the cached lists alone
NETWORK_SECONDS = 90            # Check now's at most: apt's and dnf's lists asked again, softwareupdate's catalog
BYTES = 1 << 20                 # what a look prints at most
LINES = 20000                   # its lines read at most
PACKAGES = 400                  # the names kept of a machine's updates
BECAUSE = 16                    # the reasons kept of a restart
MOST = 10 ** 5                  # a count at most
# the command that installs a system's updates, in a terminal on the machine (sudo asks there); Windows has none
COMMANDS = {"apt": "sudo apt update && sudo apt upgrade", "dnf": "sudo dnf upgrade",
            "softwareupdate": "sudo softwareupdate --install --all"}
SYSTEMS = ("apt", "dnf", "softwareupdate", "windows")
# Windows' registry marks of a restart (WINDOWS' words), and what each says in a machine's properties
PENDING = {"update": "Windows Update", "servicing": "component servicing", "renames": "pending file renames"}
MARK = "@@ "                                     # a line of the look's own, before what a command printed
# a package's name: Debian's and RPM's; an update's title (macOS', Windows'): words, a version, a KB number
PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,99}")
TITLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.,:;+()/#-]{0,159}")
APT = re.compile(r"([a-z0-9][a-z0-9+.-]{0,99})/(\S{1,200}) \S+ \S+ \[upgradable from: \S+\]")
COUNTS = re.compile(r"(\d{1,6});(\d{1,6})")                                    # apt-check's N;M (M security)
# check-update's line: name.arch, version, repository; a long name alone on its line, the rest on the next one
DNF = re.compile(r"([A-Za-z0-9_][A-Za-z0-9_.+-]{0,99})\.(?:noarch|x86_64|aarch64|i686|armv7hl|ppc64le|s390x)"
                 r"(\s+\S+\s+\S+)?\s*")
DNF_REST = re.compile(r"\s+\S+\s+\S+\s*")
RESTARTING = re.compile(r"\s*\*\s+([A-Za-z0-9_][A-Za-z0-9_.+-]{0,99})\s*")    # needs-restarting's list
LABEL = re.compile(r"\* Label: .+")
TITLED = re.compile(r"\s+Title: ([^,]{1,160}), Version: ([^,]{1,40}),(.*)")     # softwareupdate -l's
WINDOWS_LINE = re.compile(r"([01]) (.{1,300})")
SOFTWARE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,63}")                     # an SSH server's version banner
KEX = re.compile(r"[a-z0-9][a-z0-9@.+-]{0,63}")                                 # a key exchange's name
POST_QUANTUM = ("sntrup", "mlkem")               # the hybrid key exchanges' families (OpenSSH 9.0 on: sntrup761x25519)

# the look on Linux and macOS, sh reading it on its input ($1: 1 asks the network, $2 a folder its paths are under)
UNIX = r"""# herdr-fold's look at this machine's restart and system updates (core/machine_updates.py), read-only
LC_ALL=C; export LC_ALL
PATH=$PATH:/usr/sbin:/usr/bin:/sbin:/bin; export PATH
r=${2:-}
say() { printf '@@ %s\n' "$*"; }
case $(uname -s 2>/dev/null) in
Darwin)
  say system softwareupdate
  if [ "$1" = 1 ]; then say list; softwareupdate -l 2>&1 && say listed; fi ;;
Linux)
  if command -v apt-get >/dev/null 2>&1; then
    say system apt
    if [ -e "$r/run/reboot-required" ]; then say reboot-required; cat "$r/run/reboot-required.pkgs" 2>/dev/null; fi
    if [ -x "$r/usr/lib/update-notifier/apt-check" ]; then
      say counts; "$r/usr/lib/update-notifier/apt-check" 2>&1 >/dev/null
    fi
    say list; apt list --upgradable 2>/dev/null && say listed
  elif command -v dnf >/dev/null 2>&1; then
    say system dnf
    c=-C; [ "$1" = 1 ] && c=--refresh
    say needs-restarting; dnf -q -C needs-restarting -r 2>&1
    say list; dnf -q $c check-update 2>/dev/null; a=$?
    say security; dnf -q -C check-update --security 2>/dev/null; b=$?
    case $a.$b in 0.0|0.100|100.0|100.100) say listed ;; esac
  else say system none; fi ;;
*) say system none ;;
esac
exit 0
"""
# the look on Windows, by PowerShell (-EncodedCommand: cmd and PowerShell pass it on alike): the registry's restart
# marks, the Windows Update Agent's own search (NETWORK: online, else its cached catalog), no module
WINDOWS = r"""$ProgressPreference = 'SilentlyContinue'; [Console]::OutputEncoding = [Text.Encoding]::UTF8
'@@ system windows'
$at = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion'
if (Test-Path -LiteralPath "$at\WindowsUpdate\Auto Update\RebootRequired") { '@@ pending update' }
if (Test-Path -LiteralPath "$at\Component Based Servicing\RebootPending") { '@@ pending servicing' }
$session = 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager'
if ((Get-ItemProperty -LiteralPath $session -ErrorAction SilentlyContinue).PendingFileRenameOperations) {
  '@@ pending renames' }
'@@ list'
try {
  $searcher = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher()
  $searcher.Online = NETWORK
  foreach ($u in $searcher.Search("IsInstalled=0 and IsHidden=0 and Type='Software'").Updates) {
    $security = @($u.Categories | Where-Object { $_.CategoryID -eq '0fa1201d-4330-4fa8-8ae9-b877473b6441' }).Count
    "$([int]($security -gt 0)) $($u.Title)"
  }
  '@@ listed'
} catch {}
exit 0
"""


# --- the look, and what it says

def probe(system, network):
    """The remote command of a look at a machine whose list says SYSTEM (linux, macos, windows; another: looked at as a
    Unix one), NETWORK whether it asks the network, and the script it reads on its input (None: none)."""
    if system == "windows":
        script = WINDOWS.replace("NETWORK", "$true" if network else "$false")
        encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
        return f"powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand {encoded}", None
    return f"exec sh -s -- {1 if network else 0}", UNIX


def names(found):
    """FOUND ({name: security}) as a look keeps them: the security ones first, each part by name, PACKAGES at most."""
    return sorted(found, key=lambda one: (not found[one], one.casefold()))[:PACKAGES]


def sections(text):
    """TEXT (a look's output) as {its mark: the lines after it}, its system and whether its updates were listed."""
    found, at, system, listed = {}, None, None, False
    for line in text.splitlines()[:LINES]:
        if line.startswith(MARK):
            word, _, rest = line[len(MARK):].strip().partition(" ")
            if word == "system":
                system = rest if rest in SYSTEMS else None
            elif word == "listed":
                listed = True
            else:
                at = word
                found.setdefault(word, []).extend([rest] if rest else [])
        elif at:
            found[at].append(line.rstrip("\r"))
    return found, system, listed


def apt_look(found, listed):
    """Debian's and Ubuntu's: /run/reboot-required and the packages it names, apt-check's counts, apt's upgradable list
    (a suite of -security its security ones)."""
    because = [one for one in found.get("reboot-required", []) if PACKAGE.fullmatch(one)]
    upgradable = {}
    for line in found.get("list", []):
        hit = APT.fullmatch(line)
        if hit:
            upgradable[hit.group(1)] = upgradable.get(hit.group(1), False) or any(
                suite.endswith("-security") for suite in hit.group(2).split(","))
    counts = next(filter(None, (COUNTS.match(line) for line in found.get("counts", []))), None)
    count, security = (int(counts.group(1)), int(counts.group(2))) if counts else \
        (len(upgradable), sum(upgradable.values())) if listed else (None, None)
    return {"restart": "reboot-required" in found, "because": because, "count": count, "security": security,
            "packages": names(upgradable) if listed else []}


def dnf_look(found, listed):
    """Fedora's and RHEL's: needs-restarting -r (its packages), check-update and its --security list."""
    said = found.get("needs-restarting", [])
    restart = True if any("Reboot is required" in one for one in said) else False if any(
        "Reboot should not be necessary" in one for one in said) else None
    because = [hit.group(1) for hit in map(RESTARTING.fullmatch, said) if hit]

    def listing(lines):
        out, alone = set(), None
        for line in lines:
            if line.startswith("Obsoleting"):
                break
            hit = DNF.fullmatch(line)
            if hit and hit.group(2) or alone and DNF_REST.fullmatch(line):
                out.add(hit.group(1) if hit else alone)
            alone = hit.group(1) if hit and not hit.group(2) else None
        return out
    updates, secure = listing(found.get("list", [])), listing(found.get("security", []))
    return {"restart": restart, "because": list(dict.fromkeys(because)), "count": len(updates) if listed else None,
            "security": len(updates & secure) if listed else None,
            "packages": names({one: one in secure for one in updates}) if listed else []}


def softwareupdate_look(found, listed):
    """macOS': softwareupdate -l's updates, a title with Security in it a security one; one whose action is a restart
    makes it required (to install it)."""
    titles, restart = {}, []
    for line in found.get("list", []):
        hit = TITLED.fullmatch(line.rstrip())
        if not hit:
            continue
        title, version = hit.group(1).strip(), hit.group(2).strip()
        title = title if version in title else f"{title} {version}"
        if TITLE.fullmatch(title):
            titles[title] = "Security" in title
            restart += [title] * ("Action: restart" in hit.group(3))
    if not listed:
        return {"restart": None, "because": [], "count": None, "security": None, "packages": []}
    return {"restart": bool(restart), "because": restart[:1], "count": len(titles), "security": sum(titles.values()),
            "packages": names(titles)}


def windows_look(found, listed):
    """Windows': the registry's restart marks (Windows Update's, servicing's, a file rename's), the Windows Update
    Agent's updates by title, its security ones by category."""
    because = [one for one in PENDING if one in found.get("pending", [])]
    titles = {}
    for hit in map(WINDOWS_LINE.fullmatch, found.get("list", [])):
        if hit and TITLE.fullmatch(hit.group(2).strip()):
            titles[hit.group(2).strip()] = hit.group(1) == "1"
    return {"restart": bool(because), "because": because, "count": len(titles) if listed else None,
            "security": sum(titles.values()) if listed else None, "packages": names(titles) if listed else []}


LOOKS = {"apt": apt_look, "dnf": dnf_look, "softwareupdate": softwareupdate_look, "windows": windows_look}


def read(text):
    """What a look (TEXT, its output) says: {system, restart (None: not told), because, count and security (None: not
    listed), packages}, each value checked; None where it tells nothing (no system it knows, nothing listed)."""
    if not isinstance(text, str):
        return None
    found, system, listed = sections(text)
    told = dict(LOOKS[system](found, listed), system=system) if system else None
    return checked(told) if told and (told["restart"] is not None or told["count"] is not None) else None


# --- what is kept

def number(value, most=MOST):
    return value if type(value) is int and 0 <= value <= most else None


def checked(entry):
    """A machine's updates (read()'s, or as kept), checked: its system a known one, the restart a yes, a no or None,
    its reasons and names of their shapes (none without a system), its counts within MOST (security within the
    count), when it was looked at (checked) and last tried; None for anything else."""
    if not isinstance(entry, dict):
        return None
    system = entry.get("system") if entry.get("system") in SYSTEMS else None
    shape = PACKAGE if system in ("apt", "dnf") else TITLE
    because = [one for one in entry.get("because") or [] if isinstance(one, str) and (
        one in PENDING if system == "windows" else shape.fullmatch(one))] if system and isinstance(
        entry.get("because"), list) else []
    packages = entry.get("packages") if system and isinstance(entry.get("packages"), list) else []
    count, security = number(entry.get("count")), number(entry.get("security"))
    return {"system": system, "restart": entry.get("restart") if entry.get("restart") in (True, False) else None,
            "because": because[:BECAUSE], "count": count,
            "security": security if count is not None and security is not None and security <= count else None,
            "packages": [one for one in packages[:PACKAGES] if isinstance(one, str) and shape.fullmatch(one)],
            "checked": number(entry.get("checked"), 10 ** 11), "tried": number(entry.get("tried"), 10 ** 11)}


def login_seen(text):
    """What ssh -v (TEXT, a login's words) says of the machine's SSH server: {software: its version banner, kex: the
    key exchange agreed}, each of its shape; None where it says neither."""
    software = re.search(r"^debug1: Remote protocol version [\d.]+, remote software version (\S+)", text or "", re.M)
    kex = re.search(r"^debug1: kex: algorithm: (\S+)\s*$", text or "", re.M)
    found = checked_ssh({"software": software and software.group(1), "kex": kex and kex.group(1)})
    return found if found["software"] or found["kex"] else None


def checked_ssh(entry):
    """A machine's SSH server as kept: its version banner and key exchange each of its shape, else None."""
    entry = entry if isinstance(entry, dict) else {}
    return {key: entry[key] if isinstance(entry.get(key), str) and shape.fullmatch(entry[key]) else None
            for key, shape in (("software", SOFTWARE), ("kex", KEX))}


def post_quantum(kex):
    """Whether key exchange KEX is a post-quantum one (a hybrid of ML-KEM or Streamlined NTRU Prime)."""
    return isinstance(kex, str) and kex.startswith(POST_QUANTUM)


def kept_path():
    return os.path.join(statefile.folder(), KEPT)


def kept():
    """What this Mac keeps of each machine: {name: {"ssh": checked_ssh()'s or None, "updates": checked()'s or None}}."""
    return {name: {"ssh": checked_ssh(one.get("ssh")) if one.get("ssh") else None,
                   "updates": checked(one.get("updates"))}
            for name, one in statefile.read(kept_path()).items() if isinstance(name, str) and isinstance(one, dict)}


def keep(name, change):
    """Machine NAME's kept parts changed by CHANGE (given them, {} for none): written whole, one writer at a time; an
    error writing them only leaves them as they were."""
    try:
        statefile.update(kept_path(), lambda all: {**all, name: change(all.get(name) if isinstance(all.get(name), dict)
                                                                       else {})})
    except OSError:
        pass


def keep_ssh(name, ssh):
    """What a login of NAME's saw of its SSH server (login_seen()'s), kept."""
    keep(name, lambda one: {**one, "ssh": ssh})


def keep_look(name, found, now):
    """A look at NAME's updates made NOW: FOUND (read()'s) kept as checked then; None (it failed, or told nothing) keeps
    the last one, tried now, so the next is due half a day on."""
    keep(name, lambda one: {**one, "updates": dict(found, checked=now, tried=now) if found
                            else dict(checked(one.get("updates")) or {}, tried=now)})


def due(entry, now, system):
    """Whether a login looks at a machine's updates (ENTRY: checked()'s, None for none): half a day after the last
    look or try; never on macOS (SYSTEM), whose only list asks the network: Check now's alone."""
    if system == "macos":
        return False
    entry = entry or {}
    return now - max(entry.get("checked") or 0, entry.get("tried") or 0) >= HALF_DAY


# --- said once: a machine's state turned worse

def told_state(entry):
    """What was last said of a machine's state (kept under "told"): {restart, security} each a yes or a no; no for
    anything else, and for a machine never told."""
    entry = entry if isinstance(entry, dict) else {}
    return {key: entry.get(key) is True for key in ("restart", "security")}


def state_now(updates, before):
    """A machine's state as its last look (UPDATES: checked()'s) tells it: a restart required, security updates
    waiting; a part that look told nothing of (None) as said BEFORE."""
    return {"restart": before["restart"] if updates["restart"] is None else updates["restart"],
            "security": before["security"] if updates["security"] is None else updates["security"] > 0}


def notice(name, updates, before, now):
    """The one notice of machine NAME's state turned worse since BEFORE (NOW: state_now()'s), the stronger alone as the
    graph's mark: NAME needs a restart (bad), else NAME: 5 security updates (warn); None where it did not."""
    if now["restart"] and not before["restart"]:
        return {"machine": name, "title": f"{name} needs a restart", "tone": "bad"}
    if now["security"] and not before["security"]:
        return {"machine": name, "title": f"{name}: {counted(updates['security'], 'security update')}",
                "tone": "warn"}
    return None


def told(kept, names):
    """KEPT (the store as read) with NAMES' states as their last looks tell them, and the notices of those turned worse
    since last told; a machine first seen counts as told nothing."""
    out, said = dict(kept), []
    for name in names:
        one = kept.get(name) if isinstance(kept.get(name), dict) else {}
        updates = checked(one.get("updates"))
        if not updates:
            continue
        before = told_state(one.get("told"))
        now = state_now(updates, before)
        found = notice(name, updates, before, now)
        said += [found] * bool(found)
        if now != before:
            out[name] = {**one, "told": now}
    return out, said


def tell(names):
    """The notices of NAMES' states turned worse since last told (told()'s), for the client whose look claims them:
    kept as told under the store's lock first, so neither client says one twice; none where nothing changed (the store
    left unwritten) or it cannot be kept (else said at every look)."""
    path, said = kept_path(), []
    first = statefile.read(path)
    if told(first, names)[0] == first:
        return []

    def change(kept):
        out, found = told(kept, names)
        said[:] = found
        return out
    try:
        statefile.update(path, change)
    except OSError:
        return []
    return said


def main(argv):
    """command NAME: the command that installs machine NAME's updates (COMMANDS', by its last look's system); exit 1
    where none is known."""
    if len(argv) == 3 and argv[1] == "command":
        system = ((kept().get(argv[2]) or {}).get("updates") or {}).get("system")
        if system in COMMANDS:
            print(COMMANDS[system])
            return 0
        return 1
    print("usage: machine_updates.py command NAME", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
