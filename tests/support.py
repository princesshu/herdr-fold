"""Shared test helpers: package paths, fake programs, a package copy to run in, per-test environment variables and
running a script in a pty. Tests import only from here, never from each other; src/ is on the import path.
"""
import importlib.util
import json
import os
import pty
import queue
import re
import select
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from unittest import mock

PACKAGE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(PACKAGE, "src")


def painted_model(home, words="Opus 5.5"):
    """WORDS as the status line paints the model for the user whose home is HOME: the theme's done role from its
    colors.json (the sidebar's state), else the terminal's own color (src/theme.py, the status line's copy)."""
    spec = importlib.util.spec_from_file_location("package_theme", os.path.join(SRC, "theme.py"))
    theme = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(theme)
    state = os.path.join(home, ".local", "state", "herdr", "plugins", "herdr-fold.sidebar")
    return f"\x1b[{theme.Theme.load(state).color('done', 'fg')}m{words}\x1b[0m"
# No test reaches the live herdr: its socket (the code's, and a real herdr command's a test may start) is looked for
# where there is none, unless a test sets up a fake of its own (FakeHerdrSocket, set_env)
os.environ["HERDR_SOCKET_PATH"] = os.path.join("/tmp", f"herdr-fold-tests-{os.getpid()}-none.sock")
# no shell of the user's: the sidebar's line is typed into its pane (panels.py), unless a test names one
os.environ.pop("SHELL", None)
# git's own upkeep never runs in the background of a test's repository, as the test removes it
os.environ.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="maintenance.auto", GIT_CONFIG_VALUE_0="false",
                  GIT_CONFIG_KEY_1="gc.auto", GIT_CONFIG_VALUE_1="0")
# nor GitHub for herdr-fold's newest release (test_core_update asks its own way)
os.environ["HERDR_FOLD_NO_UPDATE_CHECK"] = "1"
sys.path.insert(0, SRC)
# PowerShell 7 for the Windows scripts: the PWSH variable or pwsh on PATH; the tests that need it are skipped without
PWSH = os.environ.get("PWSH") or shutil.which("pwsh")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def is_webp(data):
    return data[:4] == b"RIFF" and data[8:12] == b"WEBP"


def is_font(data):
    """A TrueType or OpenType font: an sfnt's version tag, then its table directory."""
    return (data[:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true") and len(data) >= 12
            and len(data) >= 12 + 16 * struct.unpack(">H", data[4:6])[0])


def font_tables(data):
    """An sfnt font's tables by tag."""
    count = struct.unpack(">H", data[4:6])[0]
    tables = {}
    for n in range(count):
        tag, _, at, size = struct.unpack(">4sIII", data[12 + 16 * n:28 + 16 * n])
        tables[tag.decode("latin-1")] = data[at:at + size]
    return tables


def font_names(data):
    """Every name record of an sfnt font (its names, copyright, description, links) as {(platform, name id): text}."""
    table = font_tables(data)["name"]
    _, count, strings = struct.unpack(">HHH", table[:6])
    names = {}
    for n in range(count):
        platform, _, _, name_id, length, at = struct.unpack(">HHHHHH", table[6 + 12 * n:18 + 12 * n])
        raw = table[strings + at:strings + at + length]
        names[(platform, name_id)] = raw.decode("utf-16-be" if platform in (0, 3) else "mac-roman")
    return names


ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
# [Y/n] in any language's letters, a prompt, "press Enter to start…", "press any key."
QUESTION_END = re.compile(r"(\[\w+/\w+\]|:|cancel\.|exit\.)$")

# ssh to a machine that is the temporary folder itself: its commands run right here, in $HOME; a PowerShell command
# (-File, or powershell -EncodedCommand) runs in PWSH, with Windows' backslashes turned into slashes
FAKE_SSH = r"""#!/bin/bash
while [ $# -gt 0 ]; do case "$1" in -o) shift 2 ;; -O) exit 0 ;; -*) shift ;; *) break ;; esac; done
shift
cd "$HOME" || exit 1
case "$*" in
  *" -File "*) set -- ${*//\\//}; while [ "$1" != -File ]; do shift; done; shift
    exec "$PWSH" -NoProfile -Command "function Get-ExecutionPolicy { 'Restricted' }; & ./$*" ;;
  powershell\ *) set -- $*; shift; a=(); for x in "$@"; do a+=("${x//\\//}"); done; exec "$PWSH" "${a[@]}" ;;
  *) exec bash -c "$*" ;;
esac
"""
# a fake ssh's line after #!: ssh -G (-v too) as OpenSSH answers it from the test's own ~/.ssh/config alone (-F); none
# where that has a relative or ~ Include, which OpenSSH reads from the account's real home (never $HOME)
SSH_G = ('case " $* " in *" -G "*) grep -qiE \'^[[:space:]]*include[[:space:]=]+"?[^/"]\' "$HOME/.ssh/config" '
         '|| exec /usr/bin/ssh -F "$HOME/.ssh/config" "$@"; exit 0 ;; esac\n')
# scp as a Windows SSH server with PowerShell as its shell answers it: the package never needs it
FAILING_SCP = "#!/bin/sh\necho 'scp: Connection closed' >&2\nexit 1\n"
# Windows' python, called with a backslashed script path
FAKE_PYTHON = r"""#!/bin/bash
f=${1//\\//}; shift
exec /usr/bin/python3 "$f" "$@"
"""
# A fake herdr's `plugin uninstall` / `unlink` ID, as herdr does it: the plugin list file ($1) no longer has ID ($2)
FORGET_PLUGIN = """/usr/bin/python3 -c 'import json, sys
listed = json.load(open(sys.argv[1]))
listed["result"]["plugins"] = [p for p in listed["result"]["plugins"] if p.get("plugin_id") != sys.argv[2]]
json.dump(listed, open(sys.argv[1], "w"))'"""
# herdr as install.sh and uninstall.sh meet it: its calls logged in $STUB_HERDR_LOG, its answers the STUB_* files
HERDR_STUB = """#!/bin/sh
echo "herdr $*" >> "$STUB_HERDR_LOG"
case "$*" in
  "plugin uninstall "*" "*) echo "usage: herdr plugin uninstall <plugin_id|owner/repo[/subdir...]>" >&2; exit 2 ;;
  "plugin list --json") cat "$STUB_PLUGINS" ;;
  "agent list"*) cat "$STUB_AGENTS" 2>/dev/null ;;
  status) cat "$STUB_STATUS" 2>/dev/null ;;
  --version) echo "herdr ${STUB_HERDR_VERSION:-0.9.6}" ;;
  "workspace list"*) cat "$STUB_WORKSPACES" 2>/dev/null ;;
  "pane list"*) cat "$STUB_PANES" 2>/dev/null ;;
  "machine list --json") echo "${STUB_SAVED:-[]}" ;;
  "pane process-info --pane "*) for pane in "$@"; do :; done
    printf '{"result":{"process_info":{"foreground_processes":[{"name":"%s"}]}}}\n' \
      "$(sed -n "s/^$pane //p" "$STUB_PROGRAMS" 2>/dev/null)" ;;
esac
exit 0
"""
# Ghostty's bundle id where STUB_GHOSTTY points; nothing else is set or found
DEFAULTS_STUB = """#!/bin/sh
[ -n "$STUB_GHOSTTY" ] && [ "$*" = "read $STUB_GHOSTTY/Contents/Info CFBundleIdentifier" ] || exit 1
echo com.mitchellh.ghostty
"""
GH_STUB = """#!/bin/sh
echo "gh $*" >> "$GH_STUB_LOG"
case "$*" in
  "auth status"*) [ "$GH_STUB_STATE" = in ] && exit 0 || exit 1 ;;
  "api user --jq .id") echo 1234567 ;;
  "api user"*) echo testuser ;;
esac
exit 0
"""
# Tailscale's status: two machines of the tailnet and a tagged server with its host keys, online; then none of yours: a
# Mullvad exit node, a node of someone a machine is shared with, an expired node and a phone. Mullvad's name is written
# in parts: the privacy check takes any other *.ts.net name for a real tailnet's
TAILNET_HOST_KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEZha2VUYWlsbmV0SG9zdEtleU9mVnBzRWRnZTAwMDAh"
TAILNET_HOST_KEY_FINGERPRINT = "SHA256:2VCKZFW6wd21XCt8E3K2ps1Qxw4OwhPevlMKOPkLik8"           # ssh-keygen -lf's
MULLVAD_NODE = ".".join(["zz-tst-wg-001", "mullvad", "ts", "net"])
FAKE_TAILSCALE = """#!/bin/sh
cat <<'JSON'
{"BackendState": "Running", "Self": {"DNSName": "this-mac.tail0000.ts.net.", "TailscaleIPs": ["100.115.92.1"]},
 "CurrentTailnet": {"Name": "dev.example.com", "MagicDNSSuffix": "tail0000.ts.net", "MagicDNSEnabled": true},
 "Peer": {
  "a": {"DNSName": "mac-mini.tail0000.ts.net.", "OS": "macOS", "Online": true, "TailscaleIPs": ["100.115.92.5"]},
  "b": {"DNSName": "server.tail0000.ts.net.", "OS": "linux", "Online": true, "TailscaleIPs": ["100.115.92.6"]},
  "c": {"DNSName": "vps-edge.tail0000.ts.net.", "OS": "linux", "Online": true, "TailscaleIPs": ["100.115.92.7"],
        "Tags": ["tag:server"], "sshHostKeys": ["%s", "ssh-rsa AAAAB3NzaC1yc2EFakeRsaKeyForTests"]},
  "d": {"DNSName": "%s.", "OS": "linux", "Online": true, "TailscaleIPs": ["100.115.92.8"], "ExitNodeOption": true,
        "Location": {"Country": "Nowhere", "CountryCode": "ZZ", "City": "Test", "CityCode": "TST"}},
  "e": {"DNSName": "guest-laptop.tail0000.ts.net.", "OS": "macOS", "Online": true, "TailscaleIPs": ["100.115.92.9"],
        "ShareeNode": true},
  "f": {"DNSName": "kelp-ci.tail0000.ts.net.", "OS": "linux", "Online": false, "TailscaleIPs": ["100.115.92.10"],
        "Expired": true, "KeyExpiry": "2026-10-01T00:00:00Z"},
  "g": {"DNSName": "dev-phone.tail0000.ts.net.", "OS": "iOS", "Online": true, "TailscaleIPs": ["100.115.92.11"]}
}}
JSON
""" % (TAILNET_HOST_KEY, MULLVAD_NODE)


def tailscale_json(peers, state="Running", expired=False, health=(), suffix="tail0000.ts.net"):
    """`tailscale status --json` as 1.104 writes it (the fields read, a few more), this Mac on 100.115.92.1: STATE its
    BackendState, this Mac's key EXPIRED or not, PEERS {name: (address, fields over a peer's own)}, names in SUFFIX."""
    def peer(name, address, own):
        return {"DNSName": f"{name}.{suffix}.", "HostName": name, "OS": "linux", "TailscaleIPs": [address],
                "Online": True, "LastSeen": "0001-01-01T00:00:00Z", "Active": False, "CurAddr": "", "Relay": "fra",
                "KeyExpiry": "2027-05-20T09:00:00Z", **own}
    me = {"DNSName": f"this-mac.{suffix}.", "TailscaleIPs": ["100.115.92.1"], "Online": True,
          "KeyExpiry": "2026-10-01T09:00:00Z" if expired else "2099-01-01T00:00:00Z"}
    if expired:
        me["Expired"] = True
    return json.dumps({"Version": "1.104.0", "BackendState": state, "Health": list(health), "Self": me,
                       "CurrentTailnet": {"Name": "dev.example.com", "MagicDNSSuffix": suffix,
                                          "MagicDNSEnabled": True} if state == "Running" else None,
                       "Peer": {f"nodekey:{n}": peer(name, *rest) for n, (name, rest) in enumerate(peers.items())}},
                      indent=2)


def fake_route(table):
    """A stand-in route as macOS's `route -n get <name or address>`: TABLE {destination: (address, interface)} what it
    answers; any other name it cannot resolve, as the real one (exit 68)."""
    cases = "".join(f"  '{where}') printf '%s\\n' '   route to: {address}' 'destination: default' "
                    f"'  interface: {device}' '      flags: <UP,DONE,STATIC>' ;;\n"
                    for where, (address, device) in table.items())
    return ("#!/bin/sh\nfor where; do :; done\ncase \"$where\" in\n" + cases
            + "  *) echo \"route: bad address: $where\" >&2; exit 68 ;;\nesac\n")


def fake_ifconfig(table):
    """A stand-in ifconfig as macOS's `ifconfig <interface>`: TABLE {interface: its IPv4 address}."""
    cases = "".join(f"  {device}) printf '%s\\n' '{device}: flags=8051<UP,POINTOPOINT,RUNNING,MULTICAST> mtu 1280' "
                    f"'\tinet {address} --> {address} netmask 0xffffffff' ;;\n" for device, address in table.items())
    return ("#!/bin/sh\ncase \"$1\" in\n" + cases
            + "  *) echo \"ifconfig: interface $1 does not exist\" >&2; exit 1 ;;\nesac\n")
# NetBird's peers: (name, address, status, connection type, latency in ns): two machines connected, directly and through
# a relay, a server and a phone idle
NETBIRD_PEERS = (("tidepool", "100.115.93.10", "Connected", "P2P", 12400000),
                 ("kelp-ci", "100.115.93.11", "Connected", "Relayed", 48100000),
                 ("harbor-web", "100.115.93.12", "Idle", "-", 0),
                 ("dev-phone", "100.115.93.13", "Idle", "-", 0))


def netbird_status(peers=NETBIRD_PEERS, daemon="Connected", management=True):
    """`netbird status --json` as v0.83 writes it (the fields read and a few more), this Mac on 100.115.93.1."""
    details = [{"fqdn": f"{name}.netbird.cloud", "netbirdIp": ip, "status": status,
                "lastStatusUpdate": "2026-11-20T09:00:00Z", "connectionType": kind, "relayAddress": "",
                "lastWireguardHandshake": "0001-01-01T00:00:00Z", "latency": latency}
               for name, ip, status, kind, latency in peers]
    return json.dumps({"peers": {"total": len(details), "connected": sum(p[2] == "Connected" for p in peers),
                                 "details": details},
                       "cliVersion": "0.83.1", "daemonVersion": "0.83.1",
                       "management": {"url": "https://api.netbird.io:443", "connected": management, "error": ""},
                       "signal": {"url": "https://signal.netbird.io:443", "connected": management, "error": ""},
                       "netbirdIp": "100.115.93.1/16", "fqdn": "this-mac.netbird.cloud", "daemonStatus": daemon},
                      indent=2)


def fake_netbird(peers=NETBIRD_PEERS):
    """A stand-in netbird, its status with PEERS; NETBIRD_STATE picks another answer: signed_out, expired, plain (before
    v0.70: a text even with --json), down (no daemon), slow (it never answers; its child's pid in NETBIRD_PIDS)."""
    def json_of(text):
        return "cat <<'JSON'\n" + text + "\nJSON\n  ;;\n"
    return ("#!/bin/sh\ncase \"${NETBIRD_STATE:-connected}\" in\n"
            "  signed_out) " + json_of(netbird_status((), "NeedsLogin", False))
            + "  expired) " + json_of(netbird_status((), "SessionExpired", False))
            + "  plain) printf 'Daemon status: NeedsLogin\\n\\nRun UP command to log in with SSO (interactive login):"
              "\\n\\n netbird up \\n\\n' ;;\n"
            "  down) echo 'Error: failed to connect to daemon error: context deadline exceeded' >&2; exit 1 ;;\n"
            "  slow) sleep 30 & echo $! > \"${NETBIRD_PIDS:-/dev/null}\"; wait ;;\n"
            "  *) " + json_of(netbird_status(peers)) + "esac\n")


FAKE_NETBIRD = fake_netbird()
# What announces SSH on the local network, as dns-sd -L answers for each instance (instance, host, port): two machines,
# a Mac named with spaces and an apostrophe, this Mac itself, one on another port, and crafted ones (a control sequence
# in its name, an option, a shell word, a host that is no .local name, an address, no port at all)
DNS_SD_FOUND = (("studio", "studio.local.", 22), ("lab-pi", "lab-pi.local.", 22),
                ("Dev's MacBook Pro", "devs-macbook-pro.local.", 22), ("this-mac", "this-mac.local.", 22),
                ("build-01", "build-01.local.", 2222), ("Evil\x1b]0;owned\x07Box", "evil-box.local.", 22),
                ("-oProxyCommand=sh", "-oProxyCommand=sh.local.", 22), ("x;id", "x;id.local.", 22),
                ("far", "far.example.com.", 22), ("bare", "192.0.2.30.", 22), ("none", "db-02.local.", 0))
FAKE_SCUTIL = "#!/bin/sh\n[ \"$*\" = '--get LocalHostName' ] && echo this-mac\nexit 0\n"     # this Mac's Bonjour name


def dns_sd_name(instance):
    """An instance's full name as dns-sd -L prints it: a dot and a backslash escaped, a space or a control character as
    \\DDD, anything else as it is."""
    return "".join("\\" + ch if ch in ".\\" else f"\\{ord(ch):03}" if ord(ch) <= 32 else ch for ch in instance)


def fake_dns_sd(found=DNS_SD_FOUND):
    """A stand-in dns-sd as macOS's answers: -B lists FOUND's instances (and kelp-ci, gone again), -L an instance's host
    and port; each waits for more and never ends, as the real one (its waiting child's pid into DNS_SD_PIDS first)."""
    def quoted(text):
        return "'" + text.replace("'", "'\\''") + "'"
    browse = ["Browsing for _ssh._tcp.local.", "DATE: ---Thu 26 Nov 2026---", " 9:00:00.000  ...STARTING...",
              "Timestamp     A/R    Flags  if Domain               Service Type         Instance Name"]
    browse += [f" 9:00:00.{n + 100:03}  Add        3  11 local.               _ssh._tcp.           {instance}"
               for n, instance in enumerate([one[0] for one in found] + ["kelp-ci"])]
    browse += [" 9:00:01.000  Rmv        0  11 local.               _ssh._tcp.           kelp-ci"]
    lookups = "".join(f"    {quoted(instance)}) printf '%s\\n' " + quoted(
        f" 9:00:00.200  {dns_sd_name(instance)}._ssh._tcp.local. can be reached at {host}:{port} (interface 11)")
        + " ;;\n" for instance, host, port in found)
    return ("#!/bin/sh\nsleep 30 & echo $! >> \"${DNS_SD_PIDS:-/dev/null}\"\n"
            "case \"$1\" in\n  -B) printf '%s\\n' " + " ".join(quoted(line) for line in browse) + " ;;\n"
            "  -L) case \"$2\" in\n" + lookups + "    esac ;;\nesac\nwait\n")


FAKE_DNS_SD = fake_dns_sd()


def host_key(seed):
    """An invented ED25519 host key ("ssh-ed25519 AAAA…", SEED its 32 bytes) and its fingerprint as ssh-keygen -l
    prints it: a machine's identity in a test, distinct for each SEED."""
    import base64
    import hashlib
    blob = b"\0\0\0\x0bssh-ed25519\0\0\0\x20" + seed.encode().ljust(32, b"0")[:32]
    return ("ssh-ed25519 " + base64.b64encode(blob).decode(),
            "SHA256:" + base64.b64encode(hashlib.sha256(blob).digest()).decode().rstrip("="))


def catalog_text(key, *args):
    """A text of the catalog (src/lang/en.txt), as the scripts show it — a key it does not have fails the test, so an
    assertion never quietly matches an empty text."""
    import i18n
    text = i18n.t(key, *args)
    if not text:
        raise KeyError(f"{key} is not in the catalog")
    return text


def publishable_files():
    """What would be published: git's tracked and untracked-but-not-ignored files (without git: a walk that skips
    .git, __pycache__ and .DS_Store)."""
    try:
        done = subprocess.run(["git", "-C", PACKAGE, "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                              capture_output=True)
    except OSError:                                                 # no git on this machine
        done = None
    if done and done.returncode == 0:
        # a file deleted from the working tree is not published by the next commit (history: the pre-publish check)
        return sorted({p for p in done.stdout.decode("utf-8").split("\0")
                       if p and os.path.isfile(os.path.join(PACKAGE, p))})
    found = []
    for root, dirs, files in os.walk(PACKAGE):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        found += [os.path.relpath(os.path.join(root, f), PACKAGE) for f in files if f != ".DS_Store"]
    return sorted(found)


def copy_package(dest):
    """A copy of the package to run (and change) in a test, without git, the tests and Python's caches."""
    shutil.copytree(PACKAGE, dest, ignore=shutil.ignore_patterns(".git", "tests", "__pycache__"))
    return dest


def png_alpha(path):
    """An 8-bit RGBA PNG's alpha channel: one bytes object per row, from the top."""
    return [bytes(row[3::4]) for row in png_rgba(path)]


def png_rgba(path):
    """An 8-bit RGBA PNG's pixels: one bytes object per row, from the top, four bytes (R, G, B, A) a pixel."""
    with open(path, "rb") as f:
        data = f.read()
    at, packed = len(PNG_SIGNATURE), b""
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + length]
        if kind == b"IHDR":
            width, height, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert (depth, color, interlace) == (8, 6, 0), "not an 8-bit RGBA PNG without interlacing"
        elif kind == b"IDAT":
            packed += body
        at += 12 + length
    raw, stride, rows, above = zlib.decompress(packed), width * 4, [], bytearray(width * 4)
    for y in range(height):
        start = y * (stride + 1)
        kind, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):                     # the PNG filters: none, sub, up, average, Paeth
            left, up = (line[i - 4] if i >= 4 else 0), above[i]
            corner = above[i - 4] if i >= 4 else 0
            if kind == 1:
                line[i] = (line[i] + left) & 255
            elif kind == 2:
                line[i] = (line[i] + up) & 255
            elif kind == 3:
                line[i] = (line[i] + (left + up) // 2) & 255
            elif kind == 4:
                guess = left + up - corner
                near = min((abs(guess - left), 0, left), (abs(guess - up), 1, up), (abs(guess - corner), 2, corner))
                line[i] = (line[i] + near[2]) & 255
        rows.append(bytes(line))
        above = line
    return rows


def stubs(folder, programs):
    """Executable fakes in FOLDER: {name: script, or None for one that only fails}; returns FOLDER."""
    os.makedirs(folder, exist_ok=True)
    for name, body in programs.items():
        path = os.path.join(folder, name)
        with open(path, "w") as f:
            f.write(body or "#!/bin/sh\nexit 1\n")
        os.chmod(path, 0o755)
    return folder


def from_homebrew(folder):
    """FOLDER's fake herdr moved where Homebrew keeps a program (FOLDER/../Cellar/herdr/0.9.6/bin) and linked back onto
    PATH from there, as Homebrew links it: the installer takes it for Homebrew's."""
    kept = os.path.join(os.path.dirname(folder), "Cellar", "herdr", "0.9.6", "bin")
    os.makedirs(kept, exist_ok=True)
    os.replace(os.path.join(folder, "herdr"), os.path.join(kept, "herdr"))
    os.symlink(os.path.join(kept, "herdr"), os.path.join(folder, "herdr"))


def trap(repo, key, folder):
    """Sets KEY in REPO's own git config to a program in FOLDER that leaves a mark, as a downloaded folder's .git/config
    could; returns the mark's path, which exists only if git ran the program."""
    mark = os.path.join(folder, key + ".ran")
    stubs(folder, {key: f"#!/bin/sh\ntouch '{mark}'\n"})
    subprocess.run(["git", "-C", repo, "config", key, os.path.join(folder, key)], check=True)
    return mark


def trapped_submodule(repo, folder):
    """A repository in REPO's sub, committed there and one commit on since, its own config naming programs in FOLDER and
    REPO's asking for the diff inside it (diff.submodule); returns the programs' marks, as trap()."""
    inner = os.path.join(repo, "sub")

    def git(where, *args):
        subprocess.run(["git", "-C", where, "-c", "user.name=dev", "-c", "user.email=dev@example.com", *args],
                       capture_output=True, check=True)

    os.makedirs(inner)
    git(inner, "init", "-q", "-b", "main")
    for text in ("one\n", "two\n"):
        for name, content in (("b.txt", text), (".gitattributes", "* diff=conv\n")):
            with open(os.path.join(inner, name), "w") as f:
                f.write(content)
        git(inner, "add", "-A")
        git(inner, "commit", "-q", "-m", text)
        if text == "one\n":
            git(repo, "add", "sub")
            git(repo, "commit", "-q", "-m", "sub")
    git(repo, "config", "diff.submodule", "diff")
    return [trap(inner, key, folder) for key in ("diff.external", "diff.conv.textconv")]


def lacking(repo, path, folder):
    """Makes REPO a partial clone without its last commit's PATH, its remote reached by a program in FOLDER: git would
    fetch what it lacks by it, only to read; returns the program's mark, as trap()."""
    def git(*args):
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()
    blob = git("rev-parse", f"HEAD:{path}")
    os.remove(os.path.join(repo, ".git", "objects", blob[:2], blob[2:]))
    for key, value in (("core.repositoryformatversion", "1"), ("extensions.partialClone", "origin"),
                       ("remote.origin.promisor", "true"), ("remote.origin.url", repo)):
        git("config", key, value)
    return trap(repo, "remote.origin.uploadpack", folder)


def hooked(repo, name, folder):
    """Gives REPO a hook NAME that leaves a mark in FOLDER, as a downloaded folder can hold one, in its hooks and in its
    config (git 2.54); returns the mark."""
    mark = os.path.join(folder, name + ".ran")
    stubs(os.path.join(repo, ".git", "hooks"), {name: f"#!/bin/sh\ntouch '{mark}'\n"})
    for key, value in (("event", name), ("command", os.path.join(repo, ".git", "hooks", name))):
        subprocess.run(["git", "-C", repo, "config", f"hook.{name}.{key}", value], check=True)
    return mark


def index_of(repo):
    """REPO's index as it is on the disk: git runs a hook as it writes one, so only reading leaves it alone."""
    with open(os.path.join(repo, ".git", "index"), "rb") as f:
        return f.read()


def sign_head(repo):
    """Makes REPO's HEAD a commit with a (made-up) signature, as a downloaded repository can hold one: git log and git
    show then hand it to the signature program (gpg.program) when log.showSignature is on."""
    def git(*args, stdin=None):
        return subprocess.run(["git", "-C", repo, *args], input=stdin, capture_output=True, text=True,
                              check=True).stdout.strip()
    tree, parent = git("rev-parse", "HEAD^{tree}"), git("rev-parse", "HEAD")
    body = (f"tree {tree}\nparent {parent}\nauthor dev <dev@example.com> 1700000000 +0000\n"
            "committer dev <dev@example.com> 1700000000 +0000\n"
            "gpgsig -----BEGIN PGP SIGNATURE-----\n \n iQ\n -----END PGP SIGNATURE-----\n\nsigned\n")
    git("update-ref", "HEAD", git("hash-object", "-t", "commit", "-w", "--stdin", stdin=body))


class FakeTerminal:
    """The app's terminal here: what the test types, a fixed size, and wake()."""

    def __init__(self, cols=45, rows=30):
        self.cols, self.rows, self.queue = cols, rows, queue.Queue()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def size(self):
        return self.cols, self.rows

    def write(self, data):
        pass

    def flush(self):
        pass

    def wake(self):
        self.queue.put(None)

    def type(self, *events):
        for event in events:
            self.queue.put(event)

    def read(self, timeout):
        items = []
        try:
            items.append(self.queue.get(timeout=max(0.0, timeout)))
            while True:
                items.append(self.queue.get_nowait())
        except queue.Empty:
            pass
        return [item for item in items if item is not None]


def set_env(test, **values):
    """Environment variables for this test only (None: unset); the earlier values come back after it."""
    for name, value in values.items():
        test.addCleanup(lambda name=name, old=os.environ.get(name):
                        os.environ.pop(name, None) if old is None else os.environ.__setitem__(name, old))
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


def set_attrs(test, obj, **values):
    """Attributes of OBJ (e.g. a module's herdr call or a config path) for this test only; the earlier
    ones come back."""
    for name, value in values.items():
        test.addCleanup(setattr, obj, name, getattr(obj, name))
        setattr(obj, name, value)


def finished(test, fn, seconds=5):
    """FN's result, an error of FN's raised here; the test fails when FN still runs after SECONDS (a pipe opened to
    read waits for a writer for good)."""
    result = {}

    def work():
        try:
            result["value"] = fn()
        except BaseException as err:
            result["error"] = err
    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(seconds)
    test.assertFalse(worker.is_alive(), f"still running after {seconds} s")
    if "error" in result:
        raise result["error"]
    return result.get("value")


def text(canvas, y):
    """Row Y of a canvas the sidebar drew, as text."""
    return "".join(ch for ch, _ in canvas.rows[y])


def inset_band(test, canvas, y, lit="selection", edge=False):
    """Row Y of a view's CANVAS as a chosen or hovered row (LIT): its highlight a cell in from each side (a chip on it
    between its ends), its content's first and last character a cell inside it; EDGE: a leading mark meant for the
    highlight's edge (an issue's priority bar) may stand in its first column."""
    row, cells, line = canvas.rows[y], canvas.width, text(canvas, y)
    test.assertEqual((row[0][1].bg, row[cells - 1][1].bg), (None, None), line)
    test.assertEqual((row[1][1].bg, row[cells - 2][1].bg), (lit, lit), line)
    test.assertTrue(all(row[x][1].bg for x in range(1, cells - 1)), line)
    drawn = [x for x, (ch, _) in enumerate(row) if ch.strip()]
    test.assertTrue(drawn, line)
    test.assertGreaterEqual(drawn[0], 1 if edge else 2, line)
    test.assertLessEqual(drawn[-1], cells - 3, line)


def logged(path):
    """The lines a fake program wrote to PATH, none before it wrote one."""
    try:
        with open(path) as f:
            return f.read().splitlines()
    except OSError:
        return []


def package_text(rel):
    with open(os.path.join(PACKAGE, rel), encoding="utf-8") as f:
        return f.read()


def jsonl(entry):
    return json.dumps(entry, separators=(",", ":")) + "\n"          # the way Claude and Codex write their lines


def waits_for_an_answer(shown):
    """Whether a script waits for an answer, by what it showed last: a question left on its line with the cursor after
    it ([Y/n] or [y/N] in the language's letters, a prompt's ": ", the opening "press Enter to start, any other key to
    cancel.", the closing "press any key."), or a checkbox list (its key line ends with "Enter done")."""
    if shown.endswith("\n"):
        return shown.rstrip("\n").rsplit("\n", 1)[-1].rstrip().endswith("Enter done")
    line = shown.rsplit("\n", 1)[-1]
    return line.endswith(" ") and bool(QUESTION_END.search(line.rstrip()))


def run_in_terminal(argv, env, answer, timeout=120, idle=0.5, keep_colors=False):
    """Run ARGV in a pty; when it waits for an answer (waits_for_an_answer, then IDLE quiet seconds), type
    answer(last line) and Enter; None leaves it waiting. Returns (output, without colors unless KEEP_COLORS; whether
    it ended by itself); one still running after TIMEOUT is killed (only the child it started)."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(argv[0], argv, env)
    shown, last, end = "", time.time(), time.time() + timeout
    while time.time() < end:
        if select.select([fd], [], [], 0.1)[0]:
            try:
                chunk = os.read(fd, 65536)
            except OSError:
                break
            if not chunk:
                break
            text = chunk.decode("utf-8", "replace").replace("\r", "")
            shown += text if keep_colors else ANSI.sub("", text)
            last = time.time()
        elif time.time() - last > idle:
            plain = ANSI.sub("", shown)                   # a question is told by its words, whatever its colors
            line = plain.rstrip("\n").rsplit("\n", 1)[-1]
            reply = answer(line) if waits_for_an_answer(plain) else None
            if reply is not None:
                os.write(fd, reply.encode() + b"\r")
                shown += "\n"                             # the answer ends that line
            last = time.time()
    return shown, end_child(pid, fd) is not None


def end_child(pid, fd, grace=3.0, read=None):
    """A pty child's end: its exit code, or None when it still ran after GRACE seconds and was killed (only that child).
    Its output is taken meanwhile (READ(seconds), else dropped), and the pty goes first: a child killed with its output
    unread ends only once it is let go."""
    read = read or (lambda seconds: drop_output(fd, seconds))
    end = time.monotonic() + grace
    while True:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            os.close(fd)
            return os.waitstatus_to_exitcode(status)
        if time.monotonic() >= end:
            break
        read(0.1)
        time.sleep(0.02)                                 # at the pty's end a read returns at once: no busy loop
    os.kill(pid, 9)
    os.close(fd)
    os.waitpid(pid, 0)
    return None


def drop_output(fd, seconds):
    if select.select([fd], [], [], seconds)[0]:
        try:
            os.read(fd, 65536)
        except OSError:
            pass


class FakeHerdrSocket:
    """A stand-in for herdr's socket API at PATH serving TABS {tab_id: (layout tree, zoomed)}, each .width cells wide
    (200); a split's first side is round(width x ratio) cells, as herdr gives it. Every call is recorded in .calls;
    close it with .server.close(). Its cli() is herdr's command line over the same tabs: pane list, pane move."""

    def __init__(self, path, tabs):
        self.tabs, self.calls, self.width = {tab: list(value) for tab, value in tabs.items()}, [], 200
        self.moves, self.commands, self.lock = [], [], threading.Lock()
        self.back = set()                                   # the tabs not in front (tab.get's "focused")
        self.keys = None                                    # the pane with the keys (pane.list's "focused")
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(path)
        self.server.listen()
        threading.Thread(target=self.serve, daemon=True).start()

    @staticmethod
    def panes(node):
        if node.get("type") == "pane":
            return [node]
        return FakeHerdrSocket.panes(node["first"]) + FakeHerdrSocket.panes(node["second"])

    @staticmethod
    def rects(node, x, w, out):
        if node.get("type") == "pane":
            out.append({"pane_id": node["pane_id"], "rect": {"x": x, "y": 0, "width": w, "height": 40}})
        elif node["direction"] == "right":
            first = int(w * node["ratio"] + 0.5)
            FakeHerdrSocket.rects(node["first"], x, first, out)
            FakeHerdrSocket.rects(node["second"], x + first, w - first, out)
        else:
            FakeHerdrSocket.rects(node["first"], x, w, out)
            FakeHerdrSocket.rects(node["second"], x, w, out)
        return out

    def tab_of(self, pane):
        return next(tab for tab, (root, _) in self.tabs.items() if any(p["pane_id"] == pane for p in self.panes(root)))

    @staticmethod
    def path_to(node, pane, path=()):
        if node.get("type") == "pane":
            return list(path) if node["pane_id"] == pane else None
        return (FakeHerdrSocket.path_to(node["first"], pane, (*path, False))
                or FakeHerdrSocket.path_to(node["second"], pane, (*path, True)))

    def node(self, pane):
        """PANE's node in its tab's tree, and the tab."""
        tab = self.tab_of(pane)
        node = self.tabs[tab][0]
        for second in self.path_to(node, pane):
            node = node["second" if second else "first"]
        return node, tab

    def cli(self, *args):
        """herdr's command line: pane list, get, split (a new pane nN second, the pane keeping --ratio), swap, rename,
        run, and move (into a new tab of its own, which goes by itself once the pane leaves it, or beside --target-pane
        in --tab, split --split, the target keeping --ratio), its pane id kept; calls in .commands, a move in .moves."""
        self.commands.append(args)
        if args[:2] == ("pane", "list"):
            return self.answer("pane.list", {})
        if args[:2] in (("pane", "get"), ("pane", "rename"), ("pane", "split")):
            with self.lock:
                node, tab = self.node(args[2] if args[1] != "split" else args[args.index("--pane") + 1])
                if args[1] == "rename":
                    node["label"] = args[3]
                if args[1] == "split":
                    options = dict(zip(args[2::2], args[3::2]))
                    made = {"type": "pane", "pane_id": f"{tab.split(':')[0]}:n{len(self.commands)}", "label": None}
                    beside = dict(node)
                    node.clear()
                    node.update({"type": "split", "direction": options["--direction"],
                                 "ratio": float(options["--ratio"]), "first": beside, "second": made})
                    return {"pane": {"pane_id": made["pane_id"], "tab_id": tab}}
                return {"pane": {"pane_id": args[2], "tab_id": tab}}
        if args[:2] == ("pane", "swap"):
            with self.lock:
                one, other = (self.node(pane)[0] for pane in (args[3], args[5]))
                was = dict(one), dict(other)
                for node, now in ((one, was[1]), (other, was[0])):
                    node.clear()
                    node.update(now)
        if args[:2] != ("pane", "move"):
            return {}
        self.moves.append(args)
        pane, options = args[2], dict(zip(args[3::2], args[4::2]))
        with self.lock:
            tab = self.tab_of(pane)
            root = self.tabs[tab][0]
            path = self.path_to(root, pane)
            if not path:                                    # alone in its tab: the tab goes with it
                node = self.tabs.pop(tab)[0]
            else:
                parent = root
                for second in path[:-1]:
                    parent = parent["second" if second else "first"]
                node, other = parent["second" if path[-1] else "first"], parent["first" if path[-1] else "second"]
                parent.clear()
                parent.update(other)                        # its split's other side in the split's place
            if "--new-tab" in args:
                self.tabs[f"passing:{pane}"] = [node, False]
            else:
                target = self.tabs[options["--tab"]][0]
                for second in self.path_to(target, options["--target-pane"]):
                    target = target["second" if second else "first"]
                beside = dict(target)
                target.clear()
                target.update({"type": "split", "direction": options["--split"],
                               "ratio": float(options["--ratio"]), "first": beside, "second": node})
        return {"move_result": {"pane": {"pane_id": pane}, "previous_pane_id": pane}}

    def answer(self, method, params):
        with self.lock:
            return self.answered(method, params)

    def answered(self, method, params):
        if method == "pane.list":
            return {"panes": [{"pane_id": p["pane_id"], "label": p.get("label"), "tab_id": tab,
                               "focused": p["pane_id"] == self.keys}
                              for tab, (root, _) in self.tabs.items() for p in self.panes(root)]}
        if method == "pane.focus":
            self.keys = params["pane_id"]
            return {}
        if method == "plugin.pane.open":                        # beside its target, half and half, named by its title
            node, tab = self.node(params["target_pane_id"])
            made = {"type": "pane", "pane_id": f"{tab.split(':')[0]}:o{len(self.calls)}", "label": params["entrypoint"]}
            beside = dict(node)
            node.clear()
            node.update({"type": "split", "direction": params["direction"], "ratio": 0.5, "first": beside,
                         "second": made})
            return {"plugin_pane": {"pane": {"pane_id": made["pane_id"], "tab_id": tab}}}
        tab = params.get("tab_id") or self.tab_of(params["pane_id"])
        if method == "tab.get":
            return {"tab": {"tab_id": tab, "focused": tab not in self.back}}
        root, zoomed = self.tabs[tab]
        if method == "layout.export":
            return {"layout": {"tab_id": tab, "zoomed": zoomed, "root": root}}
        if method == "pane.layout":
            return {"layout": {"panes": self.rects(root, 0, self.width, [])}}
        node = root
        for second in params["path"]:
            node = node["second" if second else "first"]
        node["ratio"] = params["ratio"]
        return {"type": "layout_split_ratio_set"}

    def serve(self):
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            with conn:
                data = b""
                while not data.endswith(b"\n"):
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                request = json.loads(data)
                self.calls.append((request["method"], request["params"]))
                reply = {"id": request["id"], "result": self.answer(request["method"], request["params"])}
                conn.sendall((json.dumps(reply) + "\n").encode())


class PackageHome:
    """For a test with a temporary home (self.home) and a copy of the package (self.pkg) it runs with self.env."""

    def path(self, rel):
        return os.path.join(self.home, rel)

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "w") as f:
            f.write(text)

    def read(self, rel):
        with open(self.path(rel)) as f:
            return f.read()

    def run_script(self, name):
        done = subprocess.run(["bash", os.path.join(self.pkg, name)], env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stdout[-2000:] + done.stderr[-2000:])
        return done.stdout


# the app's command line: logs each call; running (status answers) only with STUB_APP_RUNNING, on STUB_APP_LAYOUT,
# until app.quit closes it (with STUB_APP_STAYS, never)
APP_STUB = """#!/bin/sh
echo "herdr-app $*" >> "$STUB_APP_LOG"
case "$1" in
  status) [ -n "$STUB_APP_RUNNING" ] && [ ! -e "$STUB_APP_LOG.quit" ] || exit 1
          printf '{"layout": "%s"}\\n' "${STUB_APP_LAYOUT:-main}" ;;
  do) [ "$2" = app.quit ] && [ -z "$STUB_APP_STAYS" ] && touch "$STUB_APP_LOG.quit" ;;
  check) for name in gpui-kit.d.ts herdr.d.ts jsconfig.json; do : > "$2/$name"; done ;;   # as the app's own does
esac
exit 0
"""


class AppInstall(PackageHome):
    """install.sh and uninstall.sh in a temporary HOME with the package copied: herdr, gh and the Herdr app's
    command line (with_app) are stubs, every answer the default (HERDR_FOLD_YES)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.pkg = copy_package(os.path.join(self.tmp, "pkg"))
        self.fakes = stubs(os.path.join(self.tmp, "stubs"), {"herdr": HERDR_STUB, "gh": GH_STUB,
                                                             "defaults": DEFAULTS_STUB, "brew": None, "open": None,
                                                             "claude": None, "codex": None, "pgrep": None})
        from_homebrew(self.fakes)
        plugins = os.path.join(self.tmp, "plugins.json")
        with open(plugins, "w") as f:
            json.dump({"result": {"plugins": []}}, f)
        self.app_log = os.path.join(self.tmp, "app-calls")
        self.app_home = os.path.join(self.home, ".config", "herdr-app")
        self.env = {"HOME": self.home, "PATH": f"{self.fakes}:/usr/bin:/bin:/usr/sbin:/sbin", "HERDR_FOLD_YES": "1",
                    "HERDR_FOLD_NO_BREW": "1", "HERDR_FOLD_NO_MACHINES": "1", "TERM": "dumb", "GH_STUB_STATE": "out",
                    "GH_STUB_LOG": os.path.join(self.tmp, "gh-calls"), "STUB_PLUGINS": plugins,
                    "STUB_HERDR_LOG": os.path.join(self.tmp, "herdr-calls"), "STUB_APP_LOG": self.app_log}

    def with_app(self, running=False, layout="main"):
        stubs(self.fakes, {"herdr-app": APP_STUB})
        if running:
            self.env.update(STUB_APP_RUNNING="1", STUB_APP_LAYOUT=layout)

    def app_calls(self):
        if not os.path.exists(self.app_log):
            return []
        with open(self.app_log) as f:
            return f.read().splitlines()

    def recorded(self):
        with open(os.path.join(self.home, ".local", "state", "herdr-fold", "plugins.txt")) as f:
            return f.read().splitlines()

    def in_app(self, rel):
        return os.path.exists(os.path.join(self.app_home, rel))


class PartsInstall(AppInstall):
    """install.sh or uninstall.sh (SCRIPT) run as a person runs it (asked), or with HERDR_FOLD_PARTS (with_parts); the
    parts on the installer's record."""

    def asked(self, replies=None, script="install.sh"):
        """SCRIPT in a terminal: what REPLIES gives for a question its text is in typed there, Enter elsewhere; its
        output."""
        env = {k: v for k, v in self.env.items() if k != "HERDR_FOLD_YES"}
        replies = {catalog_text(key): reply for key, reply in (replies or {}).items()}
        shown, ended = run_in_terminal(["/bin/bash", os.path.join(self.pkg, script)], env,
                                       lambda line: next((r for text, r in replies.items() if text in line), ""),
                                       timeout=240)
        self.assertTrue(ended, shown[-2000:])
        return shown

    def parts(self):
        state = os.path.join(self.home, ".local", "state", "herdr-fold")
        out = subprocess.run([sys.executable, "-B", os.path.join(self.pkg, "src", "parts.py"), state],
                             capture_output=True, text=True, check=True)
        return out.stdout.split()

    def with_parts(self, parts, script="install.sh"):
        self.env["HERDR_FOLD_PARTS"] = parts
        out = self.run_script(script)
        del self.env["HERDR_FOLD_PARTS"]
        return out


def end_jobs():
    """The sidebar apps' jobs ended, a test's own tick's too. A test registers it last in setUp: it runs first, while
    the test's HOME and herdr stand (else a job reads the real ones), and before its folders go (else a job makes
    them)."""
    for thread in threading.enumerate():
        if thread.name.startswith("sidebar-") and thread is not threading.current_thread():
            thread.join(5)


def at_once(statefile, job, then):
    """JOB on a thread of its own and THEN on this one, each writing a state file through the module STATEFILE, as a
    job and the main thread can: the job's write held until THEN has run (or 0.3 s, while THEN waits for it)."""
    write, inside, go = statefile.write, threading.Event(), threading.Event()

    def held(path, value, **dump):
        if threading.current_thread() is not threading.main_thread() and not go.is_set():
            inside.set()
            go.wait(5)
        write(path, value, **dump)

    statefile.write = held
    try:
        thread = threading.Thread(target=job)
        thread.start()
        inside.wait(5)
        threading.Timer(0.3, go.set).start()
        then()
        go.set()
        thread.join(5)
    finally:
        statefile.write = write


class AppScreen:
    """For a test running a sidebar app (self.app) on a FakeTerminal."""

    def run_app(self, app, term):
        """APP's loop on a thread of its own, on TERM, ended with the test: Ctrl+C, then its jobs, as one still asking
        (gh, git, the chats) writes in the test's state folder and has to end before that goes."""
        self.app, self.term = app, term
        self.thread = threading.Thread(target=app.run, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop)

    def stop(self):
        from vt import Key
        if self.thread.is_alive():
            self.term.type(Key("char", "c", ctrl=True))
            self.thread.join(5)
        end_jobs()

    def screen(self):
        canvas = self.app.canvas
        return "\n".join("".join(ch for ch, _ in row) for row in canvas.rows) if canvas else ""

    def until(self, condition, timeout=5.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if condition(self.screen()):
                return
            time.sleep(0.05)
        self.fail(f"not shown within {timeout} s:\n{self.screen()}")


def psd_in_preview(path, *_):
    """media.opener() as a Mac's for a PSD, the browser for the rest, on any machine the tests run on."""
    return "Preview" if path.endswith(".psd") else "Browser"


class AgentHome:
    """A temporary home, folder and managed folder for the tests of what an agent starts with (core/agent_setup.py and
    its readers): the files a test puts there, a session's lines, stand-in agents; nothing of the machine's own."""

    def setUp(self):
        import agent_setup                      # core/'s, on the path of the tests that use this
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top)
        self.home = os.path.join(top, "home")
        self.folder = os.path.join(top, "work", "lumen-api")
        self.managed = os.path.join(top, "managed")     # the organization's folder, never this machine's own
        os.makedirs(self.folder)
        self.bin = os.path.join(self.home, "bin")       # the stand-in programs: the only ones a test finds
        for patch in (mock.patch.object(agent_setup, "MANAGED_DIR", self.managed),
                      mock.patch.object(agent_setup, "find", lambda name: shutil.which(name, path=self.bin))):
            patch.start()
            self.addCleanup(patch.stop)
        set_env(self, CODEX_HOME=None, ANTHROPIC_MODEL=None, CLAUDE_CODE_EFFORT_LEVEL=None)

    def put(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def settings(self, scope, **values):
        """A settings file of SCOPE (managed, user, project, local) holding VALUES; its path."""
        path = {"managed": os.path.join(self.managed, "managed-settings.json"),
                "user": os.path.join(self.home, ".claude", "settings.json"),
                "project": os.path.join(self.folder, ".claude", "settings.json"),
                "local": os.path.join(self.folder, ".claude", "settings.local.json")}[scope]
        return self.put(path, json.dumps(values))

    def files(self):
        """Every file under the home, the folder and the managed folder, with its text: what a test checks nothing
        wrote."""
        found = {}
        for base in (self.home, self.folder, self.managed):
            for here, _, names in os.walk(base):
                for name in names:
                    with open(os.path.join(here, name), encoding="utf-8") as f:
                        found[os.path.join(here, name)] = f.read()
        return found

    def agent_file(self, base, file, **meta):
        """An agent's file in BASE: META as its front matter (a list as `- item` lines), then its prompt."""
        lines = ["---"]
        for key, value in meta.items():
            lines += [f"{key}:"] + [f"  - {one}" for one in value] if isinstance(value, list) else [f"{key}: {value}"]
        return self.put(os.path.join(base, file), "\n".join(lines + ["---", "You review lumen-api's changes."]))

    def install(self, *names):
        """The plugins NAMES installed for the user from the market, enabled; each installed copy's folder."""
        roots = {name: os.path.join(self.home, ".claude", "plugins", "cache", "market", name, "1.0") for name in names}
        self.put(os.path.join(self.home, ".claude", "plugins", "installed_plugins.json"), json.dumps(
            {"version": 2, "plugins": {f"{name}@market": [{"scope": "user", "installPath": root}]
                                       for name, root in roots.items()}}))
        return roots

    def listing(self, added=(), built_in=(), removed=(), initial=False):
        """A session's agent_listing_delta line, as Claude writes one: each added type with its line."""
        lines = [f"- {name}: {words}" for name, words in added]
        return json.dumps({"type": "attachment", "attachment": {
            "type": "agent_listing_delta", "addedTypes": [name for name, _ in added], "addedLines": lines,
            "builtInTypes": list(built_in), "builtInPluginTypes": [], "removedTypes": list(removed),
            "isInitial": initial, "showConcurrencyNote": False}})

    def claude_json(self, **values):
        """Claude's own ~/.claude.json in the stand-in home, holding VALUES; its path."""
        return self.put(os.path.join(self.home, ".claude.json"), json.dumps(values))

    def project_file(self, **found):
        """The folder's .mcp.json, its servers FOUND; its path."""
        return self.put(os.path.join(self.folder, ".mcp.json"), json.dumps({"mcpServers": found}))

    def line(self, **fields):
        """A session line as Claude writes one: FIELDS with the keys every line carries."""
        return json.dumps({"parentUuid": None, "isSidechain": False, "userType": "external", "cwd": self.folder,
                           "sessionId": "5e551011", "version": "2.1.325", "gitBranch": "main",
                           "timestamp": "2026-11-12T09:00:00.000Z", "uuid": "0b1d", **fields})

    def delta(self, added=(), removed=(), failed=None, sign_in=None, pending=None):
        """A deferred_tools_delta line, as measured: one line per tool added (its name), the servers' lists only where
        given (a compacted conversation's first one names none)."""
        attachment = {"type": "deferred_tools_delta", "addedNames": list(added), "addedLines": list(added),
                      "removedNames": list(removed), "readdedNames": [], "surfacedNames": [], "wireHiddenNames": []}
        if failed is not None:
            attachment["failedMcpServers"] = [{"name": name, "error": error} for name, error in failed]
        if sign_in is not None:
            attachment["needsAuthMcpServers"] = list(sign_in)
        if pending is not None:
            attachment["pendingMcpServers"] = list(pending)
        return self.line(type="attachment", attachment=attachment)

    def instructions(self, added=None, removed=()):
        """An mcp_instructions_delta line: each server's block of instructions ADDED ({name: block})."""
        added = added or {}
        return self.line(type="attachment", attachment={"type": "mcp_instructions_delta", "addedNames": list(added),
                                                        "addedBlocks": list(added.values()),
                                                        "removedNames": list(removed)})

    def session(self, name, *lines, folder=None, age=0):
        """A session file of the chats started in FOLDER (else the folder), LINES its lines, changed AGE seconds ago;
        its path."""
        projects = os.path.join(self.home, ".claude", "projects")
        path = self.put(os.path.join(projects, re.sub(r"[^A-Za-z0-9-]", "-", folder or self.folder), f"{name}.jsonl"),
                        "\n".join(lines) + "\n")
        os.utime(path, (time.time() - age, time.time() - age))
        return path

    def call(self, name, key, when="2026-11-12T09:00:00.000Z", **given):
        """An assistant line holding one tool call: the tool NAME, its id's end KEY, made WHEN, its input GIVEN."""
        return self.line(type="assistant", timestamp=when, requestId=f"req_{key}", message={
            "id": f"msg_{key}", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [{"type": "tool_use", "id": f"toolu_{key}", "name": name, "input": given}],
            "stop_reason": "tool_use", "usage": {"input_tokens": 3, "output_tokens": 40}})

    def programs(self, answers):
        """Stand-in agents in the test's bin, one for each of ANSWERS ({program: {its arguments: [out, error, exit code]
        or [out, error, exit code, seconds it waits first]}}), read at each call; each call's program, folder and
        arguments go to the log, whose path it returns."""
        log, self.answers = os.path.join(self.home, "agent-calls"), os.path.join(self.home, "agent-answers.json")
        self.answer(answers)
        script = "\n".join([
            "#!/usr/bin/python3 -B", "import json, os, sys, time",
            "name = os.path.basename(sys.argv[0])",
            "with open(os.environ['AGENT_STAND_IN_LOG'], 'a') as f:",
            "    f.write(json.dumps({'program': name, 'cwd': os.getcwd(), 'argv': sys.argv[1:]}) + '\\n')",
            "with open(os.environ['AGENT_STAND_IN_ANSWERS']) as f:",
            "    out, error, code, *wait = json.load(f).get(name, {}).get(' '.join(sys.argv[1:]), ['', 'unknown', 2])",
            "time.sleep(wait[0] if wait else 0)",
            "sys.stdout.write(out)", "sys.stderr.write(error)", "sys.exit(code)", ""])
        stubs(self.bin, dict.fromkeys(answers, script))
        set_env(self, HOME=self.home, AGENT_STAND_IN_LOG=log, AGENT_STAND_IN_ANSWERS=self.answers)
        return log

    def answer(self, answers):
        """What the stand-in agents answer from now on (programs()'s ANSWERS)."""
        self.put(self.answers, json.dumps(answers))

    def codex_home(self, *parts):
        return os.path.join(self.home, ".codex", *parts)
