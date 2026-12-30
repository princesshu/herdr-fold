"""Ghostty's Cmd+V sent to herdr as the key of the paste that asks (the sidebar's paste.py), and its own paste on
Cmd+Shift+V, in a file of their own the Ghostty config includes: there while Settings has it ask, herdr has that key and
no machine is saved, as a pane in front on a machine would have it run there. fold_spaces.py settles it with the bar."""
import ctypes
import os
import pwd
import re
import signal
import struct
import subprocess
import sys

import herdrlib  # noqa: F401  the sidebar's modules on the path
import locks
import paste
from leftbar import CONFIG
from vt import PASTE_KEY

COMMAND = "plugins/sidebar/paste.py"                   # what herdr's key runs, as config/herdr/config.toml has it
CHORD = '"prefix+alt+v"'                               # and its key: PASTE_KEY after herdr's prefix
KEYS = f"""# herdr-fold's, there while a paste into another space asks first (Settings, General)
keybind = super+v=text:{repr(PASTE_KEY)[2:-1]}
keybind = super+shift+v=paste_from_clipboard
"""
KERN_PROC_PID = (1, 14, 1)                             # sysctl's CTL_KERN, KERN_PROC, KERN_PROC_PID
SIGNALS = 232                                          # p_sigignore and p_sigcatch in the kinfo_proc it answers


def text_of(path):
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            return f.read()
    except (OSError, ValueError):
        return ""


def wanted(machines):
    """Whether Cmd+V is herdr's key: asked for, no machine saved, and both configs, the package's or theirs, have it."""
    folder, name = os.path.split(paste.KEYS)
    included = re.search(rf"^config-file = \?{name}$", text_of(os.path.join(folder, "config")), re.M)
    keys = [re.split(r"^\[", part, maxsplit=1, flags=re.M)[0]
            for part in re.split(r"^\[\[keys\.command\]\]", text_of(CONFIG), flags=re.M)[1:]]
    bound = any(re.search(rf"^key = {re.escape(CHORD)}", key, re.M) and
                re.search(rf"^command = .*{re.escape(COMMAND)}", key, re.M) for key in keys)
    return bool(sys.platform == "darwin" and included and bound and not machines and locks.kept()["ask"])


def settle(on):
    """The keys' file there (ON), or gone, and a running Ghostty reading its config again where that changed: whether
    one runs that cannot be told to, so has it once Cmd+Shift+, is pressed or it is opened again."""
    if text_of(paste.KEYS) == (KEYS if on else ""):
        return False
    path = os.path.expanduser(paste.KEYS)
    if on:
        with open(path, "w", encoding="utf-8") as f:
            f.write(KEYS)
    else:
        os.remove(path)
    return not reload()


def reload():
    """Every Ghostty of this account's told to read its config again, as SIGUSR2 has it do; whether all could be. One
    too old for that would end on it, so it goes only to one that handles it; none reads another HOME's config."""
    if os.path.realpath(os.path.expanduser("~")) != os.path.realpath(pwd.getpwuid(os.getuid()).pw_dir):
        return True
    listed = subprocess.run(["ps", "-xo", "pid=,comm="], capture_output=True, text=True).stdout.splitlines()
    running = [int(line.split(None, 1)[0]) for line in listed if line.lower().endswith("/ghostty")]
    told = [pid for pid in running if handles(pid, signal.SIGUSR2)]
    for pid in told:
        os.kill(pid, signal.SIGUSR2)
    return told == running


def handles(pid, number):
    """Whether process PID does something else with signal NUMBER than end on it, as macOS keeps it of each."""
    asked, found = (ctypes.c_int * 4)(*KERN_PROC_PID, pid), ctypes.create_string_buffer(1024)
    size = ctypes.c_size_t(len(found))
    if ctypes.CDLL(None).sysctl(asked, 4, found, ctypes.byref(size), None, 0) or size.value < SIGNALS + 8:
        return False
    ignored, caught = struct.unpack_from("<II", found, SIGNALS)
    return bool((ignored | caught) >> (number - 1) & 1)
