"""herdr-fold in the Herdr app: the mod, its layout, themes and keys into the app's home and off again; herdr-core's
Windows build for a machine. Usage: herdr_app.py cli | core | home | install PACKAGE [THEME [CHANGED]] | keys PACKAGE
[CHANGED] | uninstall PACKAGE [CHANGED] | end-terminals | close | open | windows-core RELEASES VERSION (its path)"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.dont_write_bytecode = True  # no __pycache__ beside the package's scripts
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from parts import app_home  # noqa: E402
from themes import apply  # noqa: E402
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))   # after src/
from media import cache  # noqa: E402  herdr-fold's cache folder, the preview's helpers' too

MOD, LAYOUT, KEYS = os.path.join("mods", "herdr-fold"), os.path.join("layouts", "herdr-fold.json"), "keys.json"
LAYOUT_STATE = os.path.join("layouts", ".state", "herdr-fold.json")   # the app's state of the layout (its panels)
PICTURES = "herdr-fold-pictures"             # the preview tab's pictures (core/media.py makes them there)
DATA = os.path.join("data", "herdr-fold")    # the app's data of the mod (its views' state, store.json)
# in HOME: the app's localStorage of each mod copy, made when it loads one (herdr-fold's stays empty), named
# NAME-HASH by the copy's folder and the FNV-1a hash of its real path
STORAGE = os.path.join("Library", "Application Support", "gpui-shell", "apps")
THEMES = "themes"              # herdr-fold.json (the layout's own) and the TUI's themes, herdr-fold-ID.json
TITLE = "herdr-fold"            # the mod.json title that marks a mods/herdr-fold folder as herdr-fold's copy
TERMINALS = "fold-terminals"    # the layout's stack of the tabs' terminals the mod started (app/mods/herdr-fold)
SHARED = "shared.json"          # the app's shared values, the mod's named herdr-fold.*; a running app holds them all
PREFIX = "herdr-fold."
SHOWN = {"layout": os.path.basename(LAYOUT)[:-len(".json")]}     # the app's shared value of the layout it shows
# the app's record of its first-run welcome, seen: its page Choose your panels offers the app's own layout's Files and
# Changes, whose switches do nothing in herdr-fold's; skipped, every panel stays on
WELCOMED = {"frame.welcomed": "skipped"}
RECORD = "app-keys.json"        # in the installer's state folder: what the last install put in keys.json
THEMES_RECORD = "app-themes.json"    # and the themes it put in the app's themes/
ASIDE = "app-keys-aside.json"   # and a keys.json set aside for the app to write its own keys, until they are merged
APP_SECTIONS = ("global", "terminal")    # keys.json's sections the app's own keys stand in
# the app's own key that gives way: its terminal section wins over a layout's in every layout, so while herdr-fold is
# in, that paste stands in the global one (app/keys.json) and herdr-fold's layout has its own
YIELDED = {"terminal": {"cmd-v": "terminal.paste"}}
CLOSING = 10                    # seconds a running app may take to close
FIRST_START = 30                # seconds an app opened the first time may take to write its own keys.json
# herdr-core's Windows build as its release's manifest names it, and where the Mac keeps each version's once checked
WINDOWS = "windows-x86_64"
CORE_CACHE = os.path.join(cache(), "herdr-core")
ANSWER = 30                     # seconds the app's command line may take to answer


def cli():
    """The app's command line (herdr-app on PATH, else where the app puts it), or None without the app."""
    local = os.path.expanduser("~/.local/bin/herdr-app")
    return shutil.which("herdr-app") or (local if os.access(local, os.X_OK) else None)


def core():
    """The app's core, hc (herdr-core): on PATH, else beside the app's command line, or None."""
    app = cli()
    beside = os.path.join(os.path.dirname(app), "herdr-core") if app else ""
    return shutil.which("herdr-core") or shutil.which("hc") or (beside if os.access(beside, os.X_OK) else None)


def sum_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def windows_core(releases, version, cache=CORE_CACHE):
    """VERSION's herdr-core for Windows from RELEASES, herdr's release server, as its install script takes it: the
    archive the version's manifest names there, its SHA-256 the manifest's; kept in CACHE once checked, the only version
    there, checked again before each use. Its path; RuntimeError where it cannot be had or its sum is not the one."""
    path = os.path.join(cache, version, f"herdr-core-{WINDOWS}.zip")
    try:
        with open(path + ".sha256", encoding="utf-8") as f:
            kept = sum_of(path) == f.read().strip()
    except OSError:
        kept = False
    if not kept:
        shutil.rmtree(os.path.dirname(path), ignore_errors=True)            # a copy damaged since, or none
        fetch_core(releases, version, path)
    for other in os.listdir(cache):                         # an earlier version's goes: only the one in use is kept
        if other != version:
            shutil.rmtree(os.path.join(cache, other), ignore_errors=True)
    return path


def fetch_core(releases, version, path):
    """windows_core()'s download into PATH, its sum beside it; nothing left of it where it fails."""
    try:
        with urllib.request.urlopen(f"{releases}/core/{version}/manifest.json", timeout=20) as answer:
            target = json.loads(answer.read(1 << 20)).get("targets", {}).get(WINDOWS) or {}
    except (OSError, ValueError, AttributeError) as err:
        raise RuntimeError(f"no manifest of herdr-core {version} at {releases}: {err}") from err
    url, want = target.get("url"), target.get("sha256")
    if not isinstance(want, str) or not re.fullmatch(r"[0-9a-f]{64}", want):
        raise RuntimeError(f"herdr-core {version}'s manifest gives its Windows build no SHA-256: not taken")
    if not isinstance(url, str) or not url.startswith(releases + "/"):
        raise RuntimeError(f"herdr-core {version}'s Windows build is not on {releases}: not taken")
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    try:
        with open(path, "wb") as f, urllib.request.urlopen(url, timeout=60) as answer:
            shutil.copyfileobj(answer, f)
        if sum_of(path) != want:
            raise RuntimeError(f"herdr-core {version}'s Windows build does not match its SHA-256: not taken")
        with open(path + ".sha256", "w", encoding="utf-8") as f:
            f.write(want + "\n")
    except (OSError, RuntimeError) as err:
        shutil.rmtree(os.path.dirname(path), ignore_errors=True)
        if isinstance(err, RuntimeError):
            raise
        raise RuntimeError(f"herdr-core {version}'s Windows build could not be downloaded: {err}") from err


def nodes(node):
    yield node
    for child in node.get("children") or []:
        yield from nodes(child)


def tab_terminals(home):
    """The terminals the mod started for tabs, as the layout in HOME names them: this computer's and other machines'
    (`lab/t7`)."""
    try:
        with open(os.path.join(home, LAYOUT), encoding="utf-8") as f:
            layout = json.load(f)
    except (OSError, ValueError):
        return []
    stacks = [n for n in nodes(layout) if isinstance(n, dict) and n.get("id") == TERMINALS]
    return [address for stack in stacks for child in stack.get("children") or []
            if isinstance(address := (child.get("content") or {}).get("terminal"), str)]


def end_terminals(hc, home):
    for address in tab_terminals(home):
        subprocess.run([hc, "kill", "--", address], capture_output=True, timeout=30, stdin=subprocess.DEVNULL)


def state_dir():
    return os.path.join(os.path.expanduser("~"), ".local", "state", "herdr-fold")


def answer(app, *args):
    """The app's command line's exit code for ARGS, or None when it did not answer in time."""
    try:
        return subprocess.run([app, *args], capture_output=True, timeout=ANSWER, stdin=subprocess.DEVNULL).returncode
    except subprocess.TimeoutExpired:
        return None


def running(app):
    """Whether the app runs; one that does not answer is taken for running, as it may still write its values back."""
    return answer(app, "status") in (0, None)


def close(app):
    """A running app closed, its terminals running on in its core: whether it ran and is closed now."""
    if not running(app):
        return False
    answer(app, "do", "app.quit")
    for _ in range(CLOSING * 2):
        if not running(app):
            return True
        time.sleep(0.5)
    return False


def bundle(app):
    """The Herdr.app the command line links into (Herdr.app/Contents/MacOS/Herdr), or None."""
    path = os.path.realpath(app)
    top = os.path.dirname(os.path.dirname(os.path.dirname(path)))
    return top if top.endswith(".app") and os.path.basename(os.path.dirname(path)) == "MacOS" else None


def storage(mod):
    """The app's localStorage folder of the mod copy at MOD."""
    hashed = 0xcbf29ce484222325
    for byte in os.path.realpath(mod).encode():
        hashed = (hashed ^ byte) * 0x100000001b3 % 2 ** 64
    return os.path.join(os.path.expanduser("~"), STORAGE, f"{os.path.basename(mod)}-{hashed:016x}")


def herdr_folds(folder):
    """Whether FOLDER is herdr-fold's mod (its mod.json says so), not a link or someone's own by that name."""
    try:
        with open(os.path.join(folder, "mod.json"), encoding="utf-8") as f:
            return not os.path.islink(folder) and json.load(f).get("title") == TITLE
    except (OSError, ValueError, AttributeError):
        return False


def replace(dest, src=None):
    """DEST (a folder) swapped whole for a copy of SRC, or taken off without one, through a folder of its own."""
    parent = os.path.dirname(dest)
    os.makedirs(parent, exist_ok=True)
    staged = tempfile.mkdtemp(dir=parent, prefix=".herdr-fold.")
    if src:
        shutil.copytree(src, os.path.join(staged, "new"))
    if os.path.lexists(dest):
        os.rename(dest, os.path.join(staged, "old"))
    if src:
        os.rename(os.path.join(staged, "new"), dest)
    shutil.rmtree(staged)


def read_keys(path):
    """keys.json's sections ({} when there is none), or None when it is not an object of sections."""
    try:
        with open(path, encoding="utf-8") as f:
            keys = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return None
    return keys if isinstance(keys, dict) and all(isinstance(v, dict) for v in keys.values()) else None


def write_json(path, data):
    fd, temp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".herdr-fold.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(temp, path)


def tidy(home, how):
    """HOME's shared values changed by HOW (given them, its answer written; shared.json made where there is none).
    Never with the app running: it holds them all and writes them back."""
    path = os.path.join(home, SHARED)
    try:
        with open(path, encoding="utf-8") as f:
            shared = json.load(f)
    except FileNotFoundError:
        shared = {}
    except (OSError, ValueError):
        return
    if isinstance(shared, dict) and how(shared) != shared:
        write_json(path, how(shared))


def theirs(shared, keep=()):
    """SHARED without herdr-fold's values but those in KEEP."""
    return {key: value for key, value in shared.items() if not key.startswith(PREFIX) or key in keep}


def prune_state(state, layout):
    """STATE (the app's of a layout: its clicks by node) without the nodes LAYOUT no longer has, so a node by a new id
    opens as the layout says; anything else as it was."""
    if not isinstance(state, dict) or not isinstance(state.get("nodes"), dict):
        return state
    ids = {node.get("id") for node in nodes(layout) if isinstance(node, dict)}
    kept = {key: value for key, value in state["nodes"].items() if key in ids}
    return {**state, "nodes": kept}


def prune(home):
    """The app's state of herdr-fold's layout in HOME pruned to the layout there, the panel's width kept. Never with
    the app running: it holds the state and writes it back."""
    path = os.path.join(home, LAYOUT_STATE)
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        with open(os.path.join(home, LAYOUT), encoding="utf-8") as f:
            layout = json.load(f)
    except (OSError, ValueError):
        return
    pruned = prune_state(state, layout)
    if pruned != state:
        write_json(path, pruned)


def named(package):
    """The shared values PACKAGE's mod keeps: every "herdr-fold.NAME" its files spell out."""
    found = set()
    for root, _dirs, files in os.walk(os.path.join(package, "app", MOD)):
        for name in (name for name in files if name.endswith(".js")):
            with open(os.path.join(root, name), encoding="utf-8") as f:
                found.update(re.findall(r'"(herdr-fold\.[\w.-]+)"', f.read()))
    return found


def merge_keys(mine, added):
    """MINE with ADDED's keys in their sections; every other section and key of MINE as it was."""
    merged = {section: dict(keys) for section, keys in mine.items()}
    for section, keys in added.items():
        merged.setdefault(section, {}).update(keys)
    return merged


def drop_keys(mine, added):
    """MINE without the keys ADDED put there (one rebound since stays), and without a section that held only those."""
    kept = {}
    for section, keys in mine.items():
        left = {key: action for key, action in keys.items() if added.get(section, {}).get(key) != action}
        if left or section not in added:
            kept[section] = left
    return kept


def themes(package):
    """The themes PACKAGE brings, each a file under themes/ of its app folder."""
    folder = os.path.join(package, "app", THEMES)
    return [os.path.join(THEMES, name) for name in sorted(os.listdir(folder)) if name.endswith(".json")]


def put_themes(state):
    """The themes the last install put in the app's home, as it recorded them in STATE ([] without a record)."""
    try:
        with open(os.path.join(state, THEMES_RECORD), encoding="utf-8") as f:
            found = json.load(f)
    except (OSError, ValueError):
        return []
    return [rel for rel in found if isinstance(rel, str) and os.path.dirname(rel) == THEMES] \
        if isinstance(found, list) else []


def recorded(state):
    """The keys the last install put, as it recorded them in STATE ({} without a record)."""
    return read_keys(os.path.join(state, RECORD)) or {}


def package_keys(package):
    with open(os.path.join(package, "app", KEYS), encoding="utf-8") as f:
        return json.load(f)


def persons(keys, package, state):
    """KEYS (keys.json's sections) without herdr-fold's, this version's and the last install's: the app's and yours."""
    return drop_keys(drop_keys(keys, package_keys(package)), recorded(state))


def settle(package, home, state, changed, say):
    """The keys.json set aside (ASIDE), done with: gone, or with keys of the person's own in it kept in CHANGED (the
    installer's changed-<date>, at its place under the home folder) and SAY'd; without CHANGED it waits where it is."""
    aside = os.path.join(state, ASIDE)
    if not changed or not os.path.isfile(aside):
        return
    if not any(persons(read_keys(aside) or {}, package, state).values()):
        os.remove(aside)
        return
    rel = os.path.relpath(os.path.join(home, KEYS), os.path.expanduser("~"))
    kept = os.path.join(changed, KEYS if rel.startswith("..") else rel)
    os.makedirs(os.path.dirname(kept), exist_ok=True)
    shutil.move(aside, kept)
    say(kept)


def put_keys(package, home, state, changed=None, say=lambda kept: None):
    """PACKAGE's keys into the app's keys.json in HOME, an earlier version's it no longer has taken off, the person's
    own of a file set aside back (settle()): 0; 3 when it cannot be read (left as it is); 5 when there is none."""
    path, aside = os.path.join(home, KEYS), os.path.join(state, ASIDE)
    if not os.path.isfile(path):
        return 5
    mine = read_keys(path)
    if mine is None:
        return 3
    # none of the app's own keys (an earlier installer made it before the app's first start, which then added none):
    # set aside for the app to write its own; never a file that has them
    if not any(persons(mine, package, state).get(section) for section in APP_SECTIONS):
        shutil.move(path, aside)
        return 5
    if changed and os.path.isfile(aside):
        mine = merge_keys(mine, persons(read_keys(aside) or {}, package, state))
    added = package_keys(package)
    write_json(path, drop_keys(merge_keys(drop_keys(mine, recorded(state)), added), YIELDED))
    settle(package, home, state, changed, say)             # before the record changes: persons() reads it
    write_json(os.path.join(state, RECORD), added)
    return 0


def first_keys(package, home, state, changed=None, say=lambda kept: None, seconds=FIRST_START):
    """put_keys() once the app, opened for the first time, has written its own keys.json whole: within SECONDS."""
    deadline = time.time() + seconds
    while (done := put_keys(package, home, state, changed, say)) in (3, 5) and time.time() < deadline:
        time.sleep(0.5)
    return done


def install(package, home, state, app_running=False, theme=None, changed=None, say=lambda kept: None):
    """PACKAGE's mod, layout (in THEME, a number or name of themes.js's; none: the one it had) and keys into the app's
    HOME, an earlier version's left over taken off: 0; 3 keys.json unreadable; 4 a mods/herdr-fold not herdr-fold's; 5
    no keys.json yet. A running app keeps its shared values and layout state; else a first install's layout shows."""
    if os.path.lexists(os.path.join(home, MOD)) and not herdr_folds(os.path.join(home, MOD)):
        return 4
    first = not os.path.lexists(os.path.join(home, MOD))
    had = apply.layout_theme(os.path.join(home, LAYOUT))
    replace(os.path.join(home, MOD), os.path.join(package, "app", MOD))
    brought = themes(package)
    for rel in set(put_themes(state)) - set(brought):            # an earlier version's, this one no longer brings
        if os.path.isfile(os.path.join(home, rel)):
            os.remove(os.path.join(home, rel))
    for rel in (LAYOUT, *brought):
        os.makedirs(os.path.join(home, os.path.dirname(rel)), exist_ok=True)
        shutil.copyfile(os.path.join(package, "app", rel), os.path.join(home, rel))
    os.makedirs(state, mode=0o700, exist_ok=True)              # the installer's records: their owner's only
    write_json(os.path.join(state, THEMES_RECORD), brought)
    chosen = apply.find(apply.load_themes(), theme) if theme else None
    name = apply.APP_THEME + chosen["id"] if chosen else had
    if name:
        apply.set_layout_theme(os.path.join(home, LAYOUT), name)
    if not app_running:
        keep, shown = named(package), SHOWN if first else {}
        tidy(home, lambda shared: {**WELCOMED, **theirs(shared, keep), **shown})
        prune(home)
    return put_keys(package, home, state, changed, say)


def uninstall(package, home, state, app_running=False, changed=None, say=lambda kept: None):
    if herdr_folds(os.path.join(home, MOD)):
        replace(os.path.join(home, MOD))
        shutil.rmtree(storage(os.path.join(home, MOD)), ignore_errors=True)
        shutil.rmtree(os.path.join(home, DATA), ignore_errors=True)
    for rel in (LAYOUT, LAYOUT_STATE, *sorted(set(themes(package)) | set(put_themes(state)))):
        if os.path.isfile(os.path.join(home, rel)):
            os.remove(os.path.join(home, rel))
    shutil.rmtree(os.path.join(home, PICTURES), ignore_errors=True)
    mine = read_keys(os.path.join(home, KEYS))
    if mine:
        kept = persons(mine, package, state)
        back = {section: {**own, **kept.get(section, {})} for section, own in YIELDED.items()}      # yours over them
        write_json(os.path.join(home, KEYS), merge_keys(kept, back if recorded(state) else {}))
    settle(package, home, state, changed, say)
    for record in (RECORD, THEMES_RECORD, ASIDE):
        if os.path.isfile(os.path.join(state, record)):
            os.remove(os.path.join(state, record))
    if not app_running:                         # and the layout it showed: the app's own at its next start
        tidy(home, lambda shared: {key: value for key, value in theirs(shared).items() if {key: value} != SHOWN})


def main(argv):
    command, args = (argv[1], argv[2:]) if len(argv) > 1 else ("", [])
    if command == "cli" and not args:
        found = cli()
        if found:
            print(found)
        return 0 if found else 1
    if command == "core" and not args:
        found = core()
        if found:
            print(found)
        return 0 if found else 1
    if command == "end-terminals" and not args:
        found = core()
        if found:
            end_terminals(found, app_home())
        return 0
    if command == "home" and not args:
        print(app_home())
        return 0
    if command == "install" and len(args) in (1, 2, 3):
        app = cli()
        return install(args[0], app_home(), state_dir(), bool(app) and running(app), *args[1:], say=print)
    if command == "windows-core" and len(args) == 2:
        try:
            print(windows_core(*args))
        except RuntimeError as err:
            print(err, file=sys.stderr)
            return 1
        return 0
    if command == "keys" and len(args) in (1, 2):
        return first_keys(args[0], app_home(), state_dir(), *args[1:], say=print)
    if command == "uninstall" and len(args) in (1, 2):
        app = cli()
        return uninstall(args[0], app_home(), state_dir(), bool(app) and running(app), *args[1:], say=print) or 0
    if command == "close" and not args:
        app = cli()
        return 0 if app and close(app) else 1
    if command == "open" and not args:
        found = bundle(cli() or "")
        return subprocess.run(["open", "-g", found], capture_output=True).returncode if found else 1
    print("usage: herdr_app.py cli | core | home | install PACKAGE | keys PACKAGE | uninstall PACKAGE | end-terminals"
          " | close | open | windows-core RELEASES VERSION", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
