# Generated from core/git.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""The git layer of the sidebar, Spaces and the app mod: nothing loses work (a pull is fast-forward only; no reset,
clean or force push). Every command runs without optional locks or prompts, with a time limit, a file name never read
as a pattern. The unasked status and diff run nothing a repository's config names (fsmonitor, filters, submodules)."""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field, replace

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
from locate import NO_PROGRAMS, READ_ENV, READ_ONLY, dot_git, repo_top  # noqa: E402

TIMEOUT = 60
ACTS = ("add", "restore", "rm", "commit", "push", "pull")     # what the user asked for: hooks and fetches as ever
# a repository inside a folder that is none is looked for this many folders down, among at most LOOKS folders
DEPTH, LOOKS = 2, 1000
NO_STATUS = "No status: a filter in its git config cannot be turned off"
WHOLE = "--unified=1000000"          # a changed file is shown whole, its changes in place, never the changes alone
NO_DIFF = "No diff: a filter in its git config cannot be turned off"
NO_FOLDER = "This folder was renamed or deleted"
KINDS = "UMARD?"             # the order Changes counts a section's kinds of change in, a conflict first
MANY = 10                    # a folder's files changed alike from this many on are one row of Changes, theirs
GIT = shutil.which("git") or next(
    (p for p in ("/usr/bin/git", "/opt/homebrew/bin/git", "/usr/local/bin/git") if os.path.exists(p)), "git")


@dataclass(frozen=True)
class Change:
    path: str
    code: str                 # M, A, D, R, U (conflict), ? (untracked)


@dataclass
class Status:
    branch: str = None        # None: a detached HEAD (or not a repository)
    upstream: str = None
    ahead: int = 0
    behind: int = 0
    staged: list = field(default_factory=list)
    changes: list = field(default_factory=list)
    ignored: set = field(default_factory=set)       # paths from the root; a folder ends in "/"
    error: str = None


@dataclass(frozen=True)
class Place:
    name: str                 # the repository's: its main checkout's folder, a worktree's too
    branch: str               # None: a detached HEAD
    ahead: int
    behind: int
    repo: str                 # its .git folder, the same for each of its worktrees
    linked: bool              # a worktree beside the main checkout
    inside: bool = False      # the repository inside a folder that is none (repo_inside)


@dataclass(frozen=True)
class Commit:
    hash: str
    subject: str
    author: str
    refs: tuple
    head: bool


def run(root, *args, stdin=None, timeout=TIMEOUT, binary=False):
    """git ARGS in ROOT, only to read but for ACTS, STDIN its input (else nothing to read), with no terminal to open: a
    repository's config can name /dev/stdin or /dev/tty for git to read, which would be the sidebar's own terminal and
    its keys. BINARY: its output as bytes."""
    act = args[0] in ACTS
    env = dict(os.environ, **({"GIT_OPTIONAL_LOCKS": "0"} if act else READ_ENV), GIT_TERMINAL_PROMPT="0",
               GIT_LITERAL_PATHSPECS="1", LC_ALL="C")
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
    given = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    text = {} if binary else {"text": True, "encoding": "utf-8", "errors": "replace"}
    try:
        return subprocess.run([GIT, *(NO_PROGRAMS if act else READ_ONLY), "-C", root, *args], capture_output=True,
                              timeout=timeout, env=env, start_new_session=True, **text, **given)
    except FileNotFoundError:
        return subprocess.CompletedProcess([GIT], 1, "", "git is not installed")
    except (OSError, subprocess.TimeoutExpired) as err:
        return subprocess.CompletedProcess([GIT], 1, "", str(err))


def last_line(out):
    lines = [line.strip() for line in (out.stderr or out.stdout or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""


def top(path):
    out = run(path, "rev-parse", "--show-toplevel")
    return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else None


def git_dir(path):
    """The repository's own folder (.git, or where a worktree's .git file points), or None outside a repository."""
    out = run(path, "rev-parse", "--absolute-git-dir")
    return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else None


def no_filters(root):
    """The -c arguments that turn off every filter driver git knows at ROOT (each command empty, none required): a
    repository's own could run anything (git-lfs may then show a file as changed until git looks again). None when the
    config cannot be read or a driver's name cannot round-trip through -c (an =, a non-UTF-8 byte, a control char)."""
    out = run(root, "config", "-z", "--name-only", "--get-regexp", r"^filter\.")
    if out.returncode not in (0, 1):                     # 1: no filter at all
        return None
    names = {key.rsplit(".", 1)[0] for key in out.stdout.split("\0") if key}
    if any("=" in name or "\ufffd" in name or not name.isprintable() for name in names):
        return None
    return [arg for name in sorted(names)
            for arg in ("-c", f"{name}.clean=", "-c", f"{name}.smudge=", "-c", f"{name}.process=",
                        "-c", f"{name}.required=false")]


def tracking(path, timeout=TIMEOUT):
    """PATH's branch (None: a detached HEAD) and how far it is from its upstream: (branch, ahead, behind)."""
    branch = run(path, "symbolic-ref", "--short", "-q", "HEAD", timeout=timeout).stdout.strip() or None
    counts = run(path, "rev-list", "--left-right", "--count", "HEAD...@{upstream}",
                 timeout=timeout).stdout.split() if branch else []
    ahead, behind = (int(n) for n in counts) if len(counts) == 2 else (0, 0)
    return branch, ahead, behind


def within(path, folder):
    return path.startswith(folder.rstrip(os.sep) + os.sep)


def repos_under(folder, home):
    """The repositories down to DEPTH folders below FOLDER, hidden folders and a repository's own left out; none for
    the home folder or one above it (all the user's repositories, and macOS asks before its private folders are
    looked into), nor when more than LOOKS folders are there."""
    home = os.path.normpath(home)
    if folder == home or within(home, folder):
        return []
    found, level, looked = [], [folder], 0
    for _ in range(DEPTH):
        below = []
        for parent in level:
            try:
                with os.scandir(parent) as entries:
                    folders = [entry.path for entry in entries
                               if not entry.name.startswith(".") and entry.is_dir(follow_symlinks=False)]
            except OSError:
                continue
            looked += len(folders)
            if looked > LOOKS:
                return []
            for path in folders:
                (found if dot_git(path) else below).append(path)
        level = below
    return sorted(found)


def repo_inside(folder, active=None, last=None, home=None):
    """The top of the repository a FOLDER in none holds, as both clients' Spaces rows show it: the one ACTIVE (its
    active pane's folder) is in, else LAST (the one a pane was last in) while it is there, else the only one
    repos_under finds (HOME: the user's, by default); None for a FOLDER in a repository (its own shows) or no choice."""
    folder = os.path.normpath(folder)
    if repo_top(folder):
        return None
    here = active and repo_top(active)
    if here and within(here, folder):
        return here
    if last and within(last, folder) and dot_git(last):
        return last
    found = repos_under(folder, os.path.expanduser("~") if home is None else home)
    return found[0] if len(found) == 1 else None


REFS_FOLDERS = 1000           # refs' folders refs_stamp walks at most


def refs_stamp(root):
    """When ROOT's HEAD, config and refs last changed: a commit, a checkout, a fetch or a push writes one of them (a
    ref by renaming its new file into its folder, which changes the folder's time too); None past REFS_FOLDERS. A
    repository's own files are untrusted: only a git folder they name is followed, and no link."""
    own = dot_git(root) or os.path.join(root, ".git")
    common = own
    try:
        with open(os.path.join(own, "commondir"), encoding="utf-8") as f:     # a linked worktree's refs are shared
            named = os.path.realpath(os.path.join(own, f.read().strip()))
        if os.path.isdir(os.path.join(named, "objects")):
            common = named
    except (OSError, UnicodeDecodeError):
        pass
    paths = [os.path.join(own, "HEAD")] + [os.path.join(common, name) for name in ("config", "packed-refs", "reftable")]
    refs, folders = os.path.join(common, "refs"), []
    if os.path.isdir(refs) and not os.path.islink(refs):
        for folder, _, _ in os.walk(refs):                  # os.walk follows no link further down either
            folders.append(folder)
            if len(folders) > REFS_FOLDERS:
                return None
    paths += sorted(folders)
    stamp = []
    for path in paths:
        try:
            stamp.append(os.stat(path).st_mtime_ns)
        except OSError:
            stamp.append(None)
    return stamp


def place(path, active=None, timeout=TIMEOUT):
    """Where PATH is, as both clients' Spaces rows name it; for a PATH in no repository, the one inside it marked
    inside (repo_inside, ACTIVE its active pane's folder); else None. Only .git's own files are read, so nothing a
    repository's config names runs. git that cannot answer (a folder gone) raises RuntimeError."""
    where = run(path, "rev-parse", "--show-toplevel", "--git-common-dir", timeout=timeout)
    if where.returncode != 0:
        if "not a git repository" in where.stderr:
            found = repo_inside(path, active)
            found = found and place(found, timeout=timeout)
            return found and replace(found, inside=True)
        raise RuntimeError(last_line(where) or "git did not answer")
    top, common = where.stdout.splitlines()[:2]
    common = os.path.realpath(os.path.join(path, common))      # relative to PATH before git 2.31's --path-format
    linked = common != os.path.realpath(os.path.join(top, ".git"))
    name = os.path.basename(os.path.dirname(common) if os.path.basename(common) == ".git" else common)
    return Place(name[:-4] if name.endswith(".git") else name, *tracking(path, timeout), common, linked)


def status(root):
    off = no_filters(root)
    if off is None:
        return Status(error=NO_STATUS if os.path.isdir(root) else NO_FOLDER)
    out = run(root, *off, "status", "--porcelain=v2", "-z", "--branch", "--ignored=matching",
              "--untracked-files=all", "--ignore-submodules=dirty")
    if out.returncode != 0:
        return Status(error=last_line(out) or "not a git repository")
    st = Status()
    fields, i = out.stdout.split("\0"), 0

    def add(xy, path):
        x, y = xy[0], xy[1]
        if x != ".":
            st.staged.append(Change(path, x if x in "ADR" else "M"))
        if y != ".":
            st.changes.append(Change(path, "D" if y == "D" else "M"))

    while i < len(fields):
        entry = fields[i]
        i += 1
        if entry.startswith("# branch.head "):
            head = entry[len("# branch.head "):]
            st.branch = None if head == "(detached)" else head
        elif entry.startswith("# branch.upstream "):
            st.upstream = entry[len("# branch.upstream "):]
        elif entry.startswith("# branch.ab "):
            ahead, behind = entry[len("# branch.ab "):].split()
            st.ahead, st.behind = int(ahead[1:]), int(behind[1:])
        elif entry.startswith("1 "):
            parts = entry.split(" ", 8)
            add(parts[1], parts[8])
        elif entry.startswith("2 "):
            parts = entry.split(" ", 9)
            add(parts[1], parts[9])
            i += 1                                          # the rename's earlier path
        elif entry.startswith("u "):
            st.changes.append(Change(entry.split(" ", 10)[10], "U"))
        elif entry.startswith("? "):
            st.changes.append(Change(entry[2:], "?"))
        elif entry.startswith("! "):
            st.ignored.add(entry[2:])
    # a file .gitignore names is no change, even one committed before it named it
    tracked_ignored = set(run(root, "ls-files", "-ci", "--exclude-standard", "-z").stdout.split("\0")) - {""}
    st.changes = [c for c in st.changes if c.path not in tracked_ignored]
    return st


def diff(root, path):
    """PATH's diff against the last commit, the whole file (WHOLE), an untracked one's as all added: (its text, else why
    there is none)."""
    off = no_filters(root)
    if off is None:
        return "", NO_DIFF
    tracked = run(root, "ls-files", "-z", "--", path).stdout
    against = ["HEAD", "--", path] if tracked else ["--no-index", "--", os.devnull, path]
    out = run(root, *off, "diff", WHOLE, "--no-ext-diff", "--no-textconv", "--no-color",
              "--ignore-submodules=dirty", *against)
    return out.stdout, (last_line(out) or "No diff") if out.returncode > 1 else None    # --no-index: 1, they differ


def committed(root, path, out, at="HEAD"):
    """PATH as the last commit has it (AT "": as the index has it), written to OUT (a changed picture's before): git's
    own bytes, as cat-file gives them with no filter run; whether it was there."""
    done = run(root, "cat-file", "blob", f"{at}:{path}", binary=True)     # one argument: never an option
    if done.returncode != 0:
        return False
    with open(out, "wb") as f:
        f.write(done.stdout)
    return True


def show(root, rev):
    """Commit REV's message and diff, REV a hash only (never a name or an option git would take): (its text, else why
    there is none)."""
    if not re.fullmatch(r"[0-9a-f]{4,40}", rev):
        return "", "Not a commit"
    off = no_filters(root)
    if off is None:
        return "", NO_DIFF
    out = run(root, *off, "show", "--no-ext-diff", "--no-textconv", "--no-color", "--ignore-submodules=dirty",
              "--format=%h  %an  %ar%n%n%B", rev, "--")                # the author by name, not by address
    return out.stdout, (last_line(out) or "Not a commit") if out.returncode else None


def stage(root, paths):
    out = run(root, "add", "--", *paths)
    return None if out.returncode == 0 else last_line(out)


def unstage(root, paths):
    out = run(root, "restore", "--staged", "--", *paths)
    if out.returncode != 0:                              # no commit yet: nothing to restore from
        out = run(root, "rm", "--cached", "-q", "--", *paths)
    return None if out.returncode == 0 else last_line(out)


def discard(root, paths):
    """Undo tracked files' unstaged changes, all or none; None on success, else the error."""
    out = run(root, "restore", "--worktree", "--", *paths)
    return None if out.returncode == 0 else last_line(out)


def kinds(changes):
    """How many of CHANGES each kind has, in KINDS' order: [(code, count)]."""
    counts = collections.Counter(change.code for change in changes)
    return [(code, counts[code]) for code in KINDS if counts[code]]


def together(changes):
    """The CHANGES both clients show as one row, a folder's MANY or more of one kind: {(folder, code): its changes}. No
    conflict (each is settled in its file), nor a file of the repository's top, which has no folder to go by."""
    found = {}
    for change in changes:
        found.setdefault((change.path.rstrip("/").rpartition("/")[0], change.code), []).append(change)
    return {(folder, code): files for (folder, code), files in found.items()
            if len(files) >= MANY and folder and code != "U"}


def taken(changes):
    """The paths a commit of CHANGES takes: never a repository of its own inside ("inner/")."""
    return [c.path for c in changes if not c.path.endswith("/")]


def stage_all(root, rest=False):
    """Every change status lists staged (never an ignored file, nor a repository of its own inside, "inner/"), as
    GitHub Desktop commits: with nothing staged yet, or REST: beside what is. (whether it worked, else the error)"""
    st = status(root)
    if st.error:
        return False, st.error
    paths = taken(st.changes) if rest or not st.staged else []
    out = run(root, "add", "-A", "--", *paths) if paths else None
    return (True, "") if out is None or out.returncode == 0 else (False, last_line(out))


def commit(root, message, paths=None):
    """The staged changes committed, PATHS staged first (the changes a question about secrets saw: one come since
    waits), or without PATHS every change when none is staged (stage_all)."""
    if paths is None:
        ok, line = stage_all(root)
        if not ok:
            return False, line
    elif paths:
        out = run(root, "add", "-A", "--", *paths)
        if out.returncode != 0:
            return False, last_line(out)
    out = run(root, "commit", "-F", "-", stdin=message)
    return out.returncode == 0, last_line(out)


def push(root):
    """Push; a branch without an upstream goes to the first remote with -u. One whose upstream was deleted on the
    remote (merged, say) is not pushed back."""
    if run(root, "rev-parse", "--abbrev-ref", "@{u}").returncode == 0:
        out = run(root, "push")
        return out.returncode == 0, last_line(out)
    branch = run(root, "branch", "--show-current").stdout.strip()
    if branch and run(root, "config", "--get", f"branch.{branch}.merge").returncode == 0:
        return False, "its upstream branch is gone from the remote"
    remotes = run(root, "remote").stdout.split()
    if not remotes:
        return False, "no remote"
    if not branch:
        return False, "detached HEAD"
    out = run(root, "push", "-u", remotes[0], branch)
    return out.returncode == 0, last_line(out)


def pull(root):
    """Pull, fast-forward only: when the branches have diverged, nothing is merged and the reason comes back."""
    out = run(root, "pull", "--ff-only")
    return out.returncode == 0, last_line(out)


def sync(root):
    """Pull (fast-forward only), then push; a branch without an upstream is only pushed, with -u."""
    if run(root, "rev-parse", "--abbrev-ref", "@{u}").returncode == 0:
        ok, line = pull(root)
        if not ok:
            return ok, line
    return push(root)


# a failed pull or push, and the one line that says what to do
ADVICE = ((("Not possible to fast-forward", "diverged"), "The branches have diverged: merge or rebase in a terminal"),
          (("no remote", "No configured push destination", "does not appear to be a git repository"),
           "No remote to sync with: add one with git remote add"),
          (("Authentication failed", "Permission denied", "could not read Username"),
           "The remote refused the sign-in: sign in to it, then sync again"),
          (("upstream branch is gone",),
           "The branch was deleted on the remote: push it from a terminal to bring it back"))


def advice(line):
    return next((text for needles, text in ADVICE if any(needle in line for needle in needles)), line)


# github.com in a remote's address: https://[user@]github.com/OWNER/NAME[.git][/], git@github.com:OWNER/NAME[.git],
# ssh://git@github.com/OWNER/NAME[.git]
ADDRESS = re.compile(r"^(?:https?://(?:[^@/]+@)?|ssh://(?:[^@/]+@)?|[^@/:]+@)github\.com[:/]([\w.-]+)/([\w.-]+?)"
                     r"(?:\.git)?/?$")


def github_name(root):
    """OWNER/NAME of the repository at ROOT on GitHub: origin's when it is there, else the first other remote's;
    None without one (no repository, no remote, or none on github.com)."""
    out = run(root, "config", "--local", "--get-regexp", r"^remote\..*\.url$")
    if out.returncode != 0:
        return None
    found = {}
    for line in out.stdout.splitlines():
        key, _, url = line.partition(" ")
        match = ADDRESS.match(url.strip())
        if match:
            found.setdefault(key[len("remote."):-len(".url")], "/".join(match.groups()))
    return found.get("origin") or next(iter(found.values()), None)


def bases(root):
    """The branches a pull request of ROOT's branch can go into: its remote's (origin's without one), by name."""
    branch = run(root, "branch", "--show-current").stdout.strip()
    remote = run(root, "config", "--get", f"branch.{branch}.remote").stdout.strip() or "origin"
    out = run(root, "for-each-ref", "--format=%(refname:lstrip=3)", f"refs/remotes/{remote}")
    return sorted(name for name in out.stdout.split() if name not in ("HEAD", branch))


def graph(root, n=20):
    out = run(root, "log", f"-n{n}", "--format=%h%x00%s%x00%an%x00%D%x1e")
    commits = []
    for record in out.stdout.split("\x1e") if out.returncode == 0 else []:
        if not record.strip():
            continue
        hash_, subject, author, decoration = record.strip("\n").split("\0")
        refs = [ref.strip() for ref in decoration.split(",") if ref.strip()]
        head = any(ref == "HEAD" or ref.startswith("HEAD -> ") for ref in refs)
        refs = tuple(ref[len("HEAD -> "):] if ref.startswith("HEAD -> ") else ref for ref in refs if ref != "HEAD")
        commits.append(Commit(hash_, subject, author, refs, head))
    return commits


# what the Herdr app mod asks for: the arguments each command takes after ROOT, at least and at most (None: any number)
COMMANDS = {"status": (0, 0), "top": (0, 0), "place": (0, 1), "diff": (1, 1), "show": (1, 1), "graph": (0, 0),
            "github": (0, 0), "bases": (0, 0), "stage": (0, None), "unstage": (1, None), "discard": (1, None),
            "commit": (1, 1), "sync": (0, 0), "push": (0, 0), "pull": (0, 0)}


def main(argv):
    """The Herdr app mod runs this on the repository's machine, answering in JSON: status (of each section its kinds()
    and together()'s folders too), top (ROOT's repository, else the one inside), place (FOLDER: its active pane's),
    graph, github, bases; diff, show (the text, else why none); the rest: whether it worked, else what to do."""
    command, args = (argv[1], argv[2:]) if len(argv) > 1 else ("", [])
    least, most = COMMANDS.get(command, (0, -1))                # an unknown command: no count fits
    given = len(args) - 1                                        # after ROOT
    if not args or given < least or (most is not None and given > most):
        print("usage: git.py status|top|graph|github|bases|sync|push|pull ROOT, git.py place ROOT [FOLDER], "
              "git.py diff ROOT PATH, git.py show ROOT HASH, git.py stage ROOT [PATH…], "
              "git.py unstage|discard ROOT PATH…, git.py commit ROOT MESSAGE", file=sys.stderr)
        return 2
    root, rest = args[0], args[1:]
    if command == "status":
        st = status(root)
        sections = {name: {"kinds": kinds(files), "folders": list(together(files))}
                    for name, files in (("staged", st.staged), ("changes", st.changes))}
        answer = dict(asdict(st), ignored=sorted(st.ignored), sections=sections)
    elif command == "top":
        answer = {"root": top(root) or repo_inside(root)}
    elif command == "place":
        try:
            found = place(root, *rest)
        except RuntimeError as err:                             # not a no: the mod asks again later
            print(err, file=sys.stderr)
            return 1
        answer = found and asdict(found)
    elif command in ("diff", "show"):
        text, error = (diff if command == "diff" else show)(root, *rest)
        answer = {"text": text, "error": error}
    elif command == "graph":
        answer = {"commits": [dict(asdict(c), refs=list(c.refs)) for c in graph(root)]}
    elif command == "github":
        answer = {"name": github_name(root)}
    elif command == "bases":
        answer = {"bases": bases(root)}
    else:
        if command in ("unstage", "discard") or (command == "stage" and rest):     # named files: None, or the error
            error = {"stage": stage, "unstage": unstage, "discard": discard}[command](root, rest)
            ok, line = error is None, error or ""
        else:
            act = {"stage": stage_all, "commit": commit, "sync": sync, "push": push, "pull": pull}[command]
            ok, line = act(root, *rest)
        answer = {"ok": ok, "advice": None if ok else advice(line)}
    print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
