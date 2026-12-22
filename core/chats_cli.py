"""The commands the Herdr app mod runs for Chats (chats.py's), a module of its own: Runs' helper carries chats.py, and
keeps room to grow. Usage (in JSON): chats_cli.py list AGENTS RESUMED [SPACES] | place FOLDER SPACES | rename SESSION
NAME | archive|unarchive KEY… | markdown AGENT ID | delete AGENT ID AGENTS RESUMED."""
import json
import sys
from dataclasses import asdict

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import chat_index  # noqa: E402
import chats  # noqa: E402
from words import since  # noqa: E402


def spaces_of(text):
    """SPACES as the app gives them, chats.places()' as JSON (this Mac's spaces in the Spaces list's order), checked."""
    spaces = json.loads(text)
    if not (isinstance(spaces, list) and all(isinstance(one, list) and len(one) == 3 for one in spaces)) or not all(
            isinstance(space, str) and isinstance(own, (str, type(None))) and isinstance(panes, list)
            and all(isinstance(folder, str) for folder in panes) for space, own, panes in spaces):
        raise ValueError("not the spaces")
    return spaces


def main(argv):
    """The Herdr app mod's, on the Mac, answering in JSON: list (herdr's agents and {pane: id}: the running ones marked,
    how long ago each changed, each one's space by SPACES, none without), place (a chat of FOLDER's space), rename,
    archive|unarchive ("<agent>:<id>"), markdown (Copy chat's) and delete (a closed one's file to the Trash, or why)."""
    command, args = (argv[1], argv[2:]) if len(argv) > 1 else ("", [])
    state = chat_index.state_folder()
    try:
        if command in ("list", "delete") and len(args) in ((2, 3) if command == "list" else (4,)):
            at = 0 if command == "list" else 2
            agents, resumed = json.loads(args[at]), json.loads(args[at + 1])
            if not isinstance(agents, list) or not isinstance(resumed, dict):
                raise ValueError("not a list")
        if command == "list" and len(args) in (2, 3):
            where = chats.places(spaces_of(args[2]) if len(args) == 3 else [])
            answer = {"chats": [{**asdict(item), "ago": since(item.time), "space": where.get(item.folder)}
                                for item in chats.local(state, agents, resumed)],
                      "archived": sorted(chats.archived(state))}
        elif command == "place" and len(args) == 2:
            answer = {"space": chats.places(spaces_of(args[1])).get(args[0])}
        elif command == "rename" and len(args) == 2:
            try:
                chats.name_session(args[0], args[1])
                answer = {"ok": True, "advice": None}
            except OSError as err:
                answer = {"ok": False, "advice": f"The name could not be kept: {err.strerror or err}"}
        elif command in ("archive", "unarchive") and args:
            chats.archive(state, set(args), command == "archive")
            answer = {"ok": True}
        elif command == "delete" and len(args) == 4:
            try:
                chats.delete(state, args[0], args[1], agents, resumed)
                answer = {"ok": True}
            except OSError as err:                      # Refused too: the line to show
                answer = {"ok": False, "advice": chats.said(err)}
        elif command == "markdown" and len(args) == 2:
            item = next((c for c in chats.local(state) if (c.agent, c.id) == tuple(args)), None)
            answer = {"markdown": chats.markdown(item) if item else None}
        else:
            raise ValueError("unknown command")
    except (ValueError, TypeError, AttributeError):
        print("usage: chats_cli.py list AGENTS RESUMED [SPACES] | place FOLDER SPACES | rename SESSION NAME | "
              "archive|unarchive KEY… | markdown AGENT ID | delete AGENT ID AGENTS RESUMED", file=sys.stderr)
        return 2
    print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
