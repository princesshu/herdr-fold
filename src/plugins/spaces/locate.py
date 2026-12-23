# Generated from core/locate.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""Where things are on this machine, for the readers that run an agent or read a repository: a program on the PATH or
in the usual places and the environment it runs in, the repository a folder is in. Kept small: each helper the Herdr
app mod runs carries it whole, and Linux takes one argument of 128 KiB at most."""
import getpass
import glob
import os
import shutil

# git's options against a program a repository's own config names (a downloaded folder's .git/config is not the user's):
# no fsmonitor, no signature check, a submodule told by its commits (its diff would run by its own config's programs)
NO_PROGRAMS = ("-c", "core.fsmonitor=false", "-c", "log.showSignature=false", "-c", "format.pretty=medium",
               "-c", "diff.submodule=short")
# only to read: no hook either (git diff would note in the index what it looked at again, which has one; git 2.54 takes
# hooks from the config too, whatever the path says), and what a partial clone lacks stays away (its fetch would run its
# remote's programs; the protocol for a git older than that switch)
READ_ONLY = (*NO_PROGRAMS, "-c", "core.hooksPath=/dev/null", "-c", "diff.autoRefreshIndex=false")
READ_ENV = {"GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}


def search_path():
    home = os.path.expanduser("~")
    extra = [os.path.join(home, ".local", "bin"), "/opt/homebrew/bin", "/usr/local/bin",
             os.path.join(home, ".bun", "bin"), os.path.join(home, ".npm-global", "bin")]
    extra += sorted(glob.glob(os.path.join(home, ".nvm", "versions", "node", "*", "bin")), reverse=True)
    return os.pathsep.join([os.environ.get("PATH", ""), *extra])


def find(name):
    """NAME on the PATH or in the usual places (herdr may start this process with a minimal PATH)."""
    return shutil.which(name, path=search_path())


def tool_env(binary):
    """The environment for an AI: the node next to an nvm-installed one on the PATH, the user name Claude finds its
    login by, and no herdr pane identity (an AI started here must not become the pane's agent)."""
    env = dict(os.environ, PATH=os.pathsep.join([os.path.dirname(binary), search_path()]))
    user = os.environ.get("USER") or getpass.getuser()
    env.update(USER=user, LOGNAME=os.environ.get("LOGNAME") or user)
    for name in ("HERDR_PANE_ID", "HERDR_PANE_RUNTIME_ID"):
        env.pop(name, None)
    return env


def dot_git(root):
    """ROOT's git folder when ROOT is a repository's top (a .git folder, or a worktree's .git file naming one), told as
    herdr tells it: by the HEAD there. Read from the files: nothing a repository's config names runs."""
    found = os.path.join(root, ".git")
    if os.path.isfile(found):
        try:
            with open(found, encoding="utf-8") as f:
                named = f.readline().strip()
        except (OSError, UnicodeDecodeError):
            return None
        if not named.startswith("gitdir:"):
            return None
        found = os.path.join(root, named[len("gitdir:"):].strip())
    return found if os.path.isfile(os.path.join(found, "HEAD")) else None


def repo_top(path):
    """The top of the repository PATH is in, looked for upwards as herdr does; None outside one."""
    path = os.path.normpath(path)
    while not dot_git(path):
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent
    return path
