"""herdr's socket, and what its list of panes says of the plugin's own panes and of each workspace's folder. Alone, as
Cmd+V's command (paste.py) runs on each paste and loads nothing more."""
import json
import os
import socket

SIDEBAR = "sidebar"         # the right column's top pane, by its name
LEFT = "spaces"             # the left bar's (leftbar.py)


def socket_path():
    return os.environ.get("HERDR_SOCKET_PATH") or os.path.join(os.path.expanduser("~"), ".config", "herdr",
                                                               "herdr.sock")


def call(method, params):
    """herdr's answer to METHOD; any failure (no herdr, an error answer) raises OSError."""
    request = (json.dumps({"id": method, "method": method, "params": params}) + "\n").encode()
    if os.name == "nt":                     # herdr listens on a named pipe called after its socket path
        with open("\\\\.\\pipe\\" + socket_path(), "r+b", buffering=0) as pipe:
            pipe.write(request)
            reply = read_line(pipe.read)
    else:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(5)
            conn.connect(socket_path())
            conn.sendall(request)
            reply = read_line(conn.recv)
    try:
        answer = json.loads(reply)
    except ValueError as err:
        raise OSError("herdr gave no answer") from err
    if not isinstance(answer, dict) or not isinstance(answer.get("result"), dict):
        raise OSError(refusal(answer) or "herdr refused")
    return answer["result"]


def refusal(answer):
    """herdr's error answer as the foot says it: its own message as a sentence ("A popup pane is already open"), never
    its JSON. ANSWER: the answer, or a line of it as text; None where it holds no message."""
    if isinstance(answer, str):
        try:
            answer = json.loads(answer) if answer.lstrip().startswith("{") else None
        except ValueError:
            return None
    error = answer.get("error") if isinstance(answer, dict) else None
    message = error.get("message") if isinstance(error, dict) else error
    message = " ".join(message.split()) if isinstance(message, str) else ""
    return message[:1].upper() + message[1:] if message else None


def read_line(read):
    reply = b""
    while not reply.endswith(b"\n"):
        chunk = read(65536)
        if not chunk:
            break
        reply += chunk
    return reply


def project_folders(found):
    """Each workspace's own folder in herdr's panes FOUND: its first sidebar's, as the right column starts in it and
    stays there whatever pane moves in (an agent's moved from home keeps home), else its first pane's (herdr's)."""
    folders = {}
    for pane in found:
        if pane.get("label") == SIDEBAR and pane.get("cwd"):
            folders.setdefault(pane.get("workspace_id"), pane["cwd"])
    for pane in found:
        folders.setdefault(pane.get("workspace_id"), pane.get("cwd"))
    return folders


def same_folder(one, other):
    return bool(one and other) and os.path.realpath(one) == os.path.realpath(other)
