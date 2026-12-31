"""The sidebar's preview: one tab per workspace, a picture, a page, a diff, a commit or an issue in the pager; a text
file in the user's editor in a tab of its own. The spec goes to a file the pager reads; a line typed into a tab's
shell stays in its history, so it names no path (a home folder names its account): paths go in Launch's env."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field

import column
import filekinds
import media
import panels
import panes as tab_panes
import statefile
from git import NO_DIFF, WHOLE, no_filters
from herdr_cli import Herdr, quote_powershell  # noqa: F401  Herdr: the views' too, as every program's caller
from locate import READ_ENV, READ_ONLY
from screen import Style
from theme import PALETTE_BG, PALETTE_FG, Theme, plugin_state

HERE = os.path.dirname(os.path.abspath(__file__))
PAGER, PANES = (os.path.join(HERE, name) for name in ("pager.py", "panes.py"))
LABEL = "preview: "
PANE = "preview"              # the preview tab's pane the pager runs in
EDIT = "edit"                 # an editor tab's pane, the user's editor in it
EDITORS = ("micro", "nano", "vim")    # looked for in this order where $VISUAL and $EDITOR name none
AT_LINE = ("micro", "nano", "vim", "vi", "nvim")    # the editors that open at a line given as +N
# on a Mac, where the tab's Cmd keys reach the editor (cmd_keys.py), what it adds to the editor's words: micro's status
# line the file, its line and column and those keys; nano's help lines, which name other keys, hidden (pico's too)
OPTIONS = {"micro": ["-basename", "true", "-statusformatl", " $(filename) $(modified)Ln $(line), Col $(col)",
                     "-statusformatr", "  Cmd+S Save  Cmd+F Find  Cmd+Z Undo  Cmd+W Close "], "nano": ["-x"]}
# micro's settings that break a long line, at a space: it has no way sideways but its cursor's
WRAP = ("softwrap", "wordwrap")
# Esc in micro, as a preview's: a selection off, else the tab closed (micro asks first where a change is unsaved)
MICRO_ESC = "Deselect|Quit"
# micro in the theme's colors, not its own (a grey page on the pane's): a scheme named SCHEME, each of micro's
# groups in a role, its background a second one where it has one, else the pane's; TINTS are backgrounds alone
SCHEME = "herdr-fold"
GROUPS = {"default": "text", "comment": "muted", "identifier": "account", "constant": "conflict",
          "constant.string": "added", "statement": "accent", "symbol": "subtext", "symbol.tag": "account",
          "type": "modified", "preproc": "done", "special": "done", "underlined": "account", "todo": "accent",
          "error": "deleted", "error-message": "deleted", "message": "text", "trailingws": "deleted",
          "tab-error": "deleted", "diff-added": "added", "diff-modified": "modified", "diff-deleted": "deleted",
          "gutter-error": "deleted", "gutter-warning": "modified", "line-number": "ignored",
          "current-line-number": "text", "indent-char": "guide", "divider": "guide", "scrollbar": "muted",
          "statusline": "badge_text,badge", "tabbar": "badge_text,badge", "selection": "text,selection",
          "match-brace": "text,selection", "hlsearch": "button_text,button"}
TINTS = {"cursor-line": "hover", "color-column": "hover"}
READY = 1.5                   # seconds a new tab's panes may take to start before the tab is shown all the same
QUICK = 2                     # seconds within which an editor that ends opened its own window
STARTING = 1.5                # seconds a shell alone in a tab's pane may still be starting its program
OPENING = threading.Lock()    # asked for twice in a row (a double click): the second finds the first one's tab
OPENED = set()                # the preview tabs opened from here: their pager may still be starting


def editor(line=None, env=os.environ, which=shutil.which, mac=sys.platform == "darwin"):
    """The user's editor's argv, at LINE where it takes +N: $VISUAL, else $EDITOR (its words split as a shell would:
    code -w), else the first of micro, nano and vim found (micro with micro_config()'s folder and micro_words()), on a
    MAC with its OPTIONS before +N; None without one."""
    named = env.get("VISUAL") or env.get("EDITOR")
    try:
        argv = shlex.split(named, posix=os.name != "nt") if named else []
    except ValueError:
        argv = []
    found = next((which(name) for name in EDITORS if which(name)), None)
    argv = argv or ([found] if found else [])
    program = os.path.basename(argv[0] if argv else "").lower()
    at = [f"+{line}"] if line and program in AT_LINE else []
    folder = micro_config(env) if program == "micro" else None
    words = micro_words(env, bool(folder)) if program == "micro" else []
    return argv + (["-config-dir", folder] if folder else []) + words + (OPTIONS.get(program, []) if mac else []) + at \
        if argv else None


def micro_own(env):
    """The user's own config folder of micro; None where ENV has no HOME."""
    home = env.get("HOME")
    return home and (env.get("MICRO_CONFIG_HOME")
                     or os.path.join(env.get("XDG_CONFIG_HOME") or os.path.join(home, ".config"), "micro"))


def micro_words(env, themed):
    """micro's words for WRAP and, THEMED (micro_config()'s folder, SCHEME in it), its colors, on its command line
    alone, but for what the user's own settings say; none where those cannot be read or ENV has no HOME."""
    own = micro_own(env)
    if not own:
        return []
    try:
        with open(os.path.join(own, "settings.json"), encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    except (OSError, ValueError):
        return []
    if not isinstance(settings, dict):
        return []
    wanted = {**dict.fromkeys(WRAP, "true"), **({"colorscheme": SCHEME} if themed else {})}
    return [word for name, value in wanted.items() if name not in settings for word in (f"-{name}", value)]


def micro_scheme(colors):
    """GROUPS and TINTS in COLORS (a Theme) as micro's schemes are written: a role's own #rrggbb, else the terminal's
    color by its number; a tint only in a color of its own (the terminal's grey would hide the comments on it)."""
    def color(role, ground):
        code = int(PALETTE_FG[role]) if ground == "fg" else int(PALETTE_BG[role]) - 10
        return colors.colors.get(role) or ("default" if code == 39 else str(code - (30 if code < 90 else 82)))

    lines = [(group, ",".join(color(role, ground) for role, ground in zip(roles.split(","), ("fg", "bg"))))
             for group, roles in GROUPS.items()]
    lines += [(group, colors.colors.get(role, "default")) for group, role in TINTS.items()]
    return "".join(f'color-link {group} "{value}"\n' for group, value in lines)


def micro_config(env=os.environ):
    """A config folder for micro that is the user's own, each of its entries linked in, but for its bindings, theirs
    with Esc as MICRO_ESC, and its color schemes, theirs and SCHEME; None (micro as it is) where they bound Esc, their
    bindings cannot be read or ENV has no HOME."""
    own = micro_own(env)
    if not own:
        return None
    try:
        with open(os.path.join(own, "bindings.json"), encoding="utf-8") as f:
            bindings = json.load(f)
    except FileNotFoundError:
        bindings = {}
    except (OSError, ValueError):
        return None
    if not isinstance(bindings, dict) or "Esc" in bindings:
        return None
    folder = os.path.join(env.get("XDG_STATE_HOME") or os.path.join(env["HOME"], ".local", "state"), "herdr-fold",
                          "micro")
    schemes = os.path.join(folder, "colorschemes")
    try:
        for name in ("buffers", "backups"):            # its history and backups in their own folder, not this one
            os.makedirs(os.path.join(own, name), exist_ok=True)
        os.makedirs(folder, exist_ok=True)
        for name in os.listdir(folder):                 # the last editor's links, made again as their folder is now
            if os.path.islink(os.path.join(folder, name)) or name == "bindings.json":
                os.remove(os.path.join(folder, name))
        shutil.rmtree(schemes, ignore_errors=True)
        os.mkdir(schemes)
        for name in os.listdir(own):
            if name not in ("bindings.json", "colorschemes"):
                os.symlink(os.path.join(own, name), os.path.join(folder, name))
        theirs = os.path.join(own, "colorschemes")
        for name in os.listdir(theirs) if os.path.isdir(theirs) else []:
            if name != f"{SCHEME}.micro":
                os.symlink(os.path.join(theirs, name), os.path.join(schemes, name))
        with open(os.path.join(schemes, f"{SCHEME}.micro"), "w", encoding="utf-8") as f:
            f.write(micro_scheme(Theme.load(plugin_state())))
        statefile.write(os.path.join(folder, "bindings.json"), {**bindings, "Esc": MICRO_ESC})
    except OSError:
        return None
    return folder


def writable(path, root):
    """Whether PATH under ROOT may be written in an editor, as the app's editor decides it (media.text()): text, and
    not a link that leads out of ROOT (a repository's notes.txt that is your ~/.zshrc stays in the preview)."""
    return media.text(root, path)["why"] is None


def editable(path, root):
    """Whether PATH opens in the user's editor: writable() under ROOT, nothing drawn here (a page or an SVG drawn stays
    in the preview, where e edits it)."""
    kind = filekinds.kind_of(path)
    if kind in ("image", "pdf", "audio", "video") or kind in ("svg", "html") and media.drawable(path):
        return False
    return writable(path, root)


CODE = "ansi"           # bat's and delta's colors for code: the terminal's own, so a preview follows the theme


def file_spec(root, path, line, which=shutil.which):
    """An image, a PDF, audio or a video as a picture; else bat (one row per line, so the pager's line N is the file's:
    LINE, which it marks), or the file itself: a pipe or a device too, which bat would wait on and the pager does not
    read."""
    if filekinds.kind_of(path) in ("image", "pdf", "audio", "video"):
        return {"title": os.path.relpath(path, root), "line": None, "file": None, "pipeline": [], "picture": path}
    bat = which("bat") if not (os.path.exists(path) and not os.path.isfile(path)) else None
    pipeline = [[bat, "--color=always", "--paging=never", "--wrap=never", "--style=numbers,changes",
                 f"--theme={CODE}", path]]
    pipeline = pipeline if bat else []
    spec = {"title": os.path.relpath(path, root), "line": line, "file": None if bat else path, "pipeline": pipeline}
    if filekinds.kind_of(path) in ("svg", "html") and media.drawable(path):     # code and a picture beside it; e edits
        spec.update(picture=path, **({"edit": path} if writable(path, root) else {}))
    return {**spec, "open": path} if filekinds.kind_of(path) in ("html", "svg") and media.browsable() else spec


def git_argv(git, root, command):
    """git COMMAND without a program the repository's own config names (READ_ONLY), a filter, an external diff or a
    text conversion too; a path is read as a name, not a pattern. None where a filter cannot be turned off."""
    off = no_filters(root)
    return None if off is None else [
        git, "--literal-pathspecs", *off, *READ_ONLY, "-C", root, command, "--no-ext-diff", "--no-textconv",
        "--ignore-submodules=dirty"]


# delta as the preview shows it: the lines numbered, a hunk headed by its function alone (delta's own header is a box
# open on the left, its line number flush against the edge)
DELTA = ["--paging=never", "--line-numbers", "--hunk-header-decoration-style=none", f"--syntax-theme={CODE}"]


def git_spec(title, root, command, options, names, heads, which):
    """What git COMMAND says of NAMES with OPTIONS, in delta's look with a hunk's header in its style HEADS, else in
    git's own colors."""
    spec, delta = {"title": title, "line": None, "file": None, "env": READ_ENV}, which("delta")
    argv = git_argv(which("git") or "git", root, command)
    if argv is None:
        return {**spec, "failure": NO_DIFF}
    return {**spec, "pipeline": [argv + options + names, [delta, *DELTA, f"--hunk-header-style={heads}"]] if delta
            else [argv + options + ["--color=always"] + names]}


def diff_spec(root, path, staged, which=shutil.which):
    """PATH (pages/[id].tsx is that one file) whole with its changes marked, opened at the first (the pager's CHANGES);
    a picture's before and after (pager.PictureChange)."""
    if filekinds.kind_of(path) == "image":
        return {"title": path, "change": {"root": root, "path": path, "staged": staged}}
    options = [WHOLE] + (["--cached"] if staged else [])
    return {**git_spec(path, root, "diff", options, ["--", path], "omit", which), "changes": True}


def commit_spec(root, commit, which=shutil.which):
    return git_spec(commit, root, "show", [], [commit], "syntax", which)


# a tree row's role as the sidebar's look (theme.py's roles; pager.py lets colors alone through); a network's brand
# letter its own #rrggbb (core/icons.py's), as the Machines view draws it
ROLES = {"bold": Style(bold=True), "dim": Style(fg="muted"), "ok": Style(fg="added"), "bad": Style(fg="deleted"),
         "warn": Style(fg="modified"), "accent": Style(fg="accent", bold=True),
         "bold_dim": Style(fg="muted", bold=True)}
GRAPH_VIEWS = (("w", "wiring", False), ("c", "run", True))    # a graph's views: its key, core's name, tree()'s RUN
MACHINES = "machines"         # the machines' tree's title, the preview tab's name after "preview: "


def painted(rows, colors=None):
    """A tree's ROWS (layers.py's tree_rows()) as the pager's lines, each part in its role's COLORS (a Theme, the
    sidebar's by default): ROLES', else a brand's #rrggbb as it is."""
    colors = colors or Theme.load()
    return ["".join(f"{colors.sgr(ROLES.get(role) or Style(fg=role))}{words}\x1b[0m" if role else words
                    for words, role in row).rstrip() for row in rows]


def graph_spec(graph, rows, view="w"):
    """Core's GRAPH as a tree in the preview tab, titled graph: Claude in lumen-api: its views (Wiring, and This chat
    where one was read) each its key, core's word and its lines, ROWS(run) giving a view's rows; the pager's w and c
    switch them. A pager from before the views reads the file it names, which is none."""
    views = [{"key": key, "name": graph["words"]["views"][name], "lines": painted(rows(run))}
             for key, name, run in GRAPH_VIEWS if not run or graph["run"]]
    return {"title": f"graph: {graph['name']} in {os.path.basename(graph['folder'].rstrip(os.sep))}", "line": None,
            "file": os.devnull, "pipeline": [], "views": views, "view": view if view in [v["key"] for v in views]
            else "w"}


def machines_spec(rows):
    """How the machines connect as a tree in the preview tab (ROWS: layers.py's tree_rows() of core's machines' graph),
    titled machines: one view, so no control to switch; the pager's own keys."""
    return {"title": MACHINES, "line": None, "file": os.devnull, "pipeline": [],
            "views": [{"key": None, "name": "Machines", "lines": painted(rows)}], "view": None}


def spec_file(state_dir, workspace):
    """Where WORKSPACE's preview tab takes what to show from, in the plugin's state folder."""
    return os.path.join(state_dir, "preview-" + re.sub(r"[^A-Za-z0-9]", "-", workspace) + ".json")


@dataclass(frozen=True)
class Launch:
    """What a tab runs: a shell's LINE, and the ENV herdr starts that shell with."""
    line: str
    env: dict = field(default_factory=dict)


def interactive(argv, file=None, windows=os.name == "nt"):
    """What runs ARGV with the keyboard (FILE after its words), the paths in the environment: when it ends well, its tab
    closes (panes.leave()), else the shell alone; after an error it stays open."""
    env = {"HERDR_FOLD_PROGRAM": argv[0], **({"HERDR_FOLD_FILE": file} if file else {}),
           "HERDR_FOLD_PYTHON": sys.executable, "HERDR_FOLD_PANES": PANES}
    if windows:
        words = [quote_powershell(arg) for arg in argv[1:]] + (["$env:HERDR_FOLD_FILE"] if file else [])
        return Launch(" ".join(["& $env:HERDR_FOLD_PROGRAM", *words])
                      + "; if ($?) { & $env:HERDR_FOLD_PYTHON -B $env:HERDR_FOLD_PANES --leave; exit }", env)
    words = ([shlex.join(argv[1:])] if argv[1:] else []) + (['"$HERDR_FOLD_FILE"'] if file else [])
    return Launch(" ".join(['"$HERDR_FOLD_PROGRAM"', *words])
                  + ' && "$HERDR_FOLD_PYTHON" -B "$HERDR_FOLD_PANES" --leave && exit', env)


def command(path, windows=os.name == "nt"):
    """What pages the spec written to PATH, and each one written there after it: this Python (-B: no caches next to the
    plugin) and the pager, both paths and PATH in the environment. When the pager ends (closing its tab), so does the
    shell; after an error it stays open."""
    env = {"HERDR_FOLD_PYTHON": sys.executable, "HERDR_FOLD_PAGER": PAGER, "HERDR_FOLD_SPEC_FILE": path}
    if windows:
        return Launch("& $env:HERDR_FOLD_PYTHON -B $env:HERDR_FOLD_PAGER; if ($?) { exit }", env)
    return Launch('"$HERDR_FOLD_PYTHON" -B "$HERDR_FOLD_PAGER" && exit', env)


def seed_file(state_dir, tab):
    """Where a new TAB's sidebar finds what it starts with (in a preview tab, where the one that opened it was), taken
    just before it first draws: a preview tab is shown once it is (seeded())."""
    name = "".join(ch if ch.isalnum() else "-" for ch in tab)
    return os.path.join(state_dir, f"seed-{name}.json")


def seeded(state_dir, tab):
    """Whether TAB's sidebar has taken its seed."""
    return not os.path.exists(seed_file(state_dir, tab))


def this_tab(herdr):
    """The tab of the pane this runs in (None outside herdr): a call to herdr."""
    pane = os.environ.get("HERDR_PANE_ID")
    try:
        return herdr.call("pane", "get", pane)["pane"]["tab_id"] if pane else None
    except (RuntimeError, KeyError, TypeError):
        return None


def open_preview(herdr, workspace, root, spec, state_dir, lay_out=None, here=None):
    """SPEC in WORKSPACE's preview tab, else in a new tab in ROOT laid out by LAY_OUT(tab) before the pager starts.
    A preview tab whose pager no longer runs, or whose spec file is gone, is closed after, HERE (the asking pane's tab)
    last: closing it ends the sidebar that asks."""
    path, name, stale, made = spec_file(state_dir, workspace), label(LABEL + spec["title"]), [], []

    def laid(tab):
        made.append(tab)
        OPENED.add(tab)
        if lay_out:
            lay_out(tab)

    with OPENING:
        watched = os.path.exists(path)
        statefile.write(path, spec)
        panes = [p for p in herdr.call("pane", "list", "--workspace", workspace).get("panes") or []
                 if isinstance(p, dict)]
        for tab in herdr.call("tab", "list", "--workspace", workspace).get("tabs") or []:
            if not (isinstance(tab, dict) and tab.get("tab_id") and str(tab.get("label", "")).startswith(LABEL)):
                continue
            pane = next((p.get("pane_id") for p in panes if p.get("tab_id") == tab["tab_id"]
                         and p.get("label") == PANE), None)
            if pane and watched and paging(herdr, pane, STARTING if tab["tab_id"] in OPENED else 0):
                herdr.call("tab", "rename", tab["tab_id"], name)
                herdr.call("tab", "focus", tab["tab_id"])
                return
            stale.append(tab["tab_id"])
        try:
            open_tab(herdr, workspace, root, name, command(path), PANE, laid, state_dir)
        finally:
            for tab in sorted(stale, key=lambda tab: tab == here) if made else ():   # only once a new one is there
                herdr.call("tab", "close", tab)


def as_tab(herdr, tab, root, path, state_dir, bring):
    """LAY_OUT for PATH's new tab asked from a pane of its own in TAB (open_file's popup, the Usage view, the pager): it
    gets TAB's panes of the plugin's by BRING (panes.bring()), its sidebar's Files view on PATH, its folders from ROOT
    open; a dock on its rail stays folded (a view named there opens it)."""
    opened, up = [], os.path.dirname(path)
    while up != root and up.startswith(root):
        opened.insert(0, up)
        up = os.path.dirname(up)
    seed = {**({} if column.railed(state_dir) else {"show": "files"}), "selected": path, "expanded": opened}

    def lay_out(made):
        kinds = panels.present(herdr.call("pane", "list").get("panes") or []).get(tab) or set(panels.here())
        statefile.write(seed_file(state_dir, made), seed)
        bring(herdr.call, made, kinds, state_dir)

    return lay_out


def show_file(herdr, workspace, tab, root, path, line, state_dir, bring):
    """PATH at LINE in WORKSPACE's preview tab (file_spec()'s), a new one laid out as_tab()."""
    open_preview(herdr, workspace, root, file_spec(root, path, line), state_dir,
                 as_tab(herdr, tab, root, path, state_dir, bring), tab)


def close_preview(herdr, workspace):
    """WORKSPACE's preview tab closed (Files' Close Preview): its pager, hung up, forgets what it showed."""
    for tab in herdr.call("tab", "list", "--workspace", workspace).get("tabs") or []:
        if isinstance(tab, dict) and tab.get("tab_id") and str(tab.get("label", "")).startswith(LABEL):
            herdr.call("tab", "close", tab["tab_id"])


def paging(herdr, pane, wait=0):
    """Whether the pager runs in PANE, or does within WAIT seconds (once herdr starts again, a shell is left there)."""
    end = time.monotonic() + wait
    while True:
        try:
            running = herdr.call("pane", "process-info", "--pane", pane)["process_info"]["foreground_processes"]
            names = [str(p.get("name", "")) for p in running if isinstance(p, dict)]
        except (RuntimeError, KeyError, TypeError, AttributeError):
            return False
        if any(name.replace("\\", "/").split("/")[-1].lower().startswith("python") for name in names):
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(0.1)


def open_editor(herdr, workspace, root, path, argv, state_dir, lay_out, name=None):
    """PATH in the user's editor (ARGV, editor()'s) in a tab of its own, laid out by LAY_OUT(tab), named NAME (else its
    path from ROOT, or from home), or the tab already editing it shown: no second editor on one file (vim's swap file);
    one whose editor is gone() closes after, as with it. Its (pane, tab)."""
    home = os.path.expanduser("~")
    inside = path.startswith(root.rstrip(os.sep) + os.sep)
    name = label(name or (os.path.relpath(path, root) if inside else path.replace(home, "~", 1)))
    stale = []
    with OPENING:
        panes = [p for p in herdr.call("pane", "list", "--workspace", workspace).get("panes") or []
                 if isinstance(p, dict)]
        for tab in herdr.call("tab", "list", "--workspace", workspace).get("tabs") or []:
            pane = next((p for p in panes if isinstance(tab, dict) and tab.get("label") == name
                         and p.get("tab_id") == tab.get("tab_id") and p.get("label") == EDIT), None)
            if pane and not gone(herdr, pane, state_dir):
                herdr.call("tab", "focus", tab["tab_id"])
                return pane["pane_id"], tab["tab_id"]
            stale += [pane["pane_id"]] if pane else []
        made = open_tab(herdr, workspace, root, name, interactive(argv, path), EDIT, lay_out, state_dir)
    for pane in stale:
        tab_panes.leave(herdr.call, pane)
    return made


def gone(herdr, pane, state_dir):
    """Whether PANE's editor is gone, its shell alone left there (herdr started again, or the editor failed), its tab
    not one still laid out; not known on Windows, where herdr names only the shell for a program that is no agent."""
    end = time.monotonic() + STARTING
    while os.name != "nt" and tab_panes.state_of(herdr.call, pane) == "shell" and seeded(state_dir, pane["tab_id"]):
        if time.monotonic() >= end:
            return True
        time.sleep(0.1)
    return False


def gone_at_once(herdr, pane, wait=QUICK):
    """Whether PANE's editor ended within WAIT seconds: a desktop editor told no -w opens its own window and returns."""
    end = time.monotonic() + wait
    while time.monotonic() < end:
        time.sleep(0.25)
        try:
            if pane not in {p.get("pane_id") for p in herdr.call("pane", "list").get("panes") or []
                            if isinstance(p, dict)}:
                return True
        except RuntimeError:
            return False
    return False


def label(text):
    """TEXT as a herdr tab or pane name: printable characters only (a file name or a chat's title may hold
    escape codes), and no leading dash, which herdr's command line would take for an option."""
    return "".join(ch for ch in text if ch.isprintable()).lstrip("- ")


def open_tab(herdr, workspace, root, name, launch, pane_name="issue", lay_out=None, state_dir=None):
    """A new tab in ROOT labeled NAME, LAUNCH running in it once LAY_OUT(tab) has laid it out, shown once both
    it and the sidebar start; other tabs stay. herdr starts LAUNCH where it can: a line typed into a shell shows. The
    pane is named first: the dock (panes.py --new-tab) leaves a tab alone whose pane has a name. Its (pane, tab)."""
    with tempfile.TemporaryDirectory(prefix="hold-") as hold:
        laying = os.path.join(hold, "laying-out")
        os.mkdir(laying)
        made = panels.open_tab(workspace, root, label(name), launch.line, tab_panes.own_shell(), hold, launch.env)
        if made:
            pane, tab = made
        else:
            env = [arg for key, value in launch.env.items() for arg in ("--env", f"{key}={value}")]
            created = herdr.call("tab", "create", "--workspace", workspace, "--cwd", root, "--label", label(name),
                                 *env, "--no-focus")
            pane, tab = created["root_pane"]["pane_id"], created["tab"]["tab_id"]
        herdr.call("pane", "rename", pane, pane_name)
        try:
            if lay_out:
                lay_out(tab)
        finally:
            os.rmdir(laying)
            if not made:
                herdr.call("pane", "run", pane, launch.line)
            end = time.monotonic() + READY             # no half-drawn tab, no pane starting empty, on screen
            while lay_out and time.monotonic() < end and (not seeded(state_dir, tab) or made and os.path.isdir(hold)):
                time.sleep(0.05)
            herdr.call("tab", "focus", tab)
            panels.show_left(herdr.call, pane, root, plugin_state())    # with it, not once herdr's word of it came
    return pane, tab
