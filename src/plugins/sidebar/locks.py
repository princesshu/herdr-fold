# Generated from core/locks.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""Where a paste goes in at once, asks first or is refused, and what both clients keep for it in herdr-fold's state
folder: the spaces and machines locked by hand, and whether a paste into another space asks. For the app, in JSON:
locks.py read [FOLDER…] | lock MACHINE FOLDER on|off | ask on|off ("": this computer, or the whole machine)."""
import json
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import statefile  # noqa: E402

SWITCH = {"on": True, "off": False}


def place():
    return os.path.join(statefile.folder(), "locks.json")


def one(machine, folder):
    """The lock of FOLDER on MACHINE (None: this computer), one however the folder is reached here; FOLDER None: the
    whole machine's."""
    return {"machine": machine, "folder": os.path.realpath(folder) if folder and not machine else folder}


def as_kept(found):
    """What FOUND (the file's JSON) says, whatever is wrong in it left out: it asks, unless it was switched off."""
    def sound(lock):
        return isinstance(lock, dict) and any(lock.get(key) for key in ("machine", "folder")) \
            and all(isinstance(lock.get(key), (str, type(None))) for key in ("machine", "folder"))
    held = found.get("locked")
    return {"ask": found.get("ask") is not False,
            "locked": [{"machine": lock.get("machine"), "folder": lock.get("folder")}
                       for lock in (held if isinstance(held, list) else []) if sound(lock)]}


def kept():
    """{"ask": whether a paste into another space asks, "locked": [{"machine", "folder"}]}."""
    return as_kept(statefile.read(place()))


def lock(machine, folder, on):
    """FOLDER on MACHINE locked or, not ON, unlocked (one()'s): what is kept then."""
    mine = one(machine, folder)
    return statefile.update(place(), lambda found: {**as_kept(found), "locked": [
        *(held for held in as_kept(found)["locked"] if held != mine), *([mine] if on else [])]})


def ask(on):
    """A paste into another space asks from now on, or not: what is kept then."""
    return statefile.update(place(), lambda found: {**as_kept(found), "ask": on})


def is_locked(held, machine, folder):
    """Whether FOLDER on MACHINE is locked by HELD (kept()'s): its own lock, or its machine's."""
    return one(machine, folder) in held or bool(machine) and one(machine, None) in held


def verdict(here, last, locked, ask):
    """What a paste into space HERE does: "paste", at once, where the LAST one written in is that one or none; "ask"
    first in another; "locked", refused. With the setting off (ASK) every paste goes in."""
    if ask and locked:
        return "locked"
    return "ask" if ask and last is not None and here != last else "paste"


def main(argv):
    command, args = (argv[1], argv[2:]) if len(argv) > 1 else ("", [])
    if command == "read":                       # with the file, and each FOLDER's real path, as a lock has it
        answer = {**kept(), "file": place(), "real": {folder: one(None, folder)["folder"] for folder in args}}
    elif command == "lock" and len(args) == 3 and args[2] in SWITCH and any(args[:2]):
        answer = lock(args[0] or None, args[1] or None, SWITCH[args[2]])
    elif command == "ask" and len(args) == 1 and args[0] in SWITCH:
        answer = ask(SWITCH[args[0]])
    else:
        print("usage: locks.py read [FOLDER…] | lock MACHINE FOLDER on|off | ask on|off", file=sys.stderr)
        return 2
    print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
