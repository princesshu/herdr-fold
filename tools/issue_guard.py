"""Issue guard (.github/workflows/issue-guard.yml): an issue or comment with private data (tools/private_data.py) is
bounced to its author: one comment naming kinds and places, never the data, a label, the issue closed or the comment
hidden; a clean edit undoes it. The log gets kinds and counts only (it is public)."""
import collections
import json
import os
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import private_data  # noqa: E402

API = "https://api.github.com"
BOT = "github-actions[bot]"
LABEL = {"name": "private-data", "color": "d4c5f9", "description": "Held private data, to be edited out"}
CLEAN = "<!-- issue-guard:clean -->"
# what the guard itself did, kept in its own comment: only that is undone, so a maintainer's close or hide stays
CLOSED, HIDDEN = "<!-- issue-guard:closed -->", "<!-- issue-guard:hidden -->"
STATE = "query($id:ID!){node(id:$id){... on IssueComment{isMinimized minimizedReason}}}"
KINDS = {"e-mail address": "an e-mail address", "IP address": "an IP address", "MAC address": "a MAC address",
         "home folder path": "a home folder path with a person's name", "secret": "a key, token or private key"}
ACTIONS = {"opened", "edited", "created"}


class ApiError(Exception):
    """A failed call: its method, path and status only (an answer's text could hold the data)."""


class Api:
    def __init__(self, token, repo):
        self.token, self.repo = token, repo

    def call(self, method, path, body=None):
        url = path if path.startswith("https://") else f"{API}/repos/{self.repo}{path}"
        request = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
                                         headers={"Authorization": "Bearer " + self.token, "User-Agent": "issue-guard",
                                                  "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(request, timeout=20) as answer:
                text = answer.read()
        except urllib.error.HTTPError as error:
            raise ApiError(f"{method} {path.split('?')[0]}: {error.code}") from None
        except OSError:
            raise ApiError(f"{method} {path.split('?')[0]}: no answer") from None
        return json.loads(text) if text else None

    def graphql(self, query, **variables):
        answer = self.call("POST", API + "/graphql", {"query": query, "variables": variables})
        if answer.get("errors"):
            raise ApiError("POST /graphql: refused")
        return answer.get("data") or {}


def section(text, offset):
    """The form heading (### …) above OFFSET in TEXT, else None: its words only (the author wrote it), so it can put
    no marker, mention, link or markup into the guard's comment."""
    headings = re.findall(r"^### +(.+?) *$", text[:offset], re.M)
    words = " ".join(re.sub(r"[^A-Za-z0-9 ,.'()/-]", " ", headings[-1]).split())[:60] if headings else ""
    return words or None


def header(body):
    """A comment's first line: the only place the guard's own markers are read from."""
    return (body or "").split("\n", 1)[0]


def scan(parts):
    """({place: [kind]}, Counter of kinds) for PARTS, [(place, text, form)]: a place is the title, a form section or
    the text itself."""
    where, counts = collections.OrderedDict(), collections.Counter()
    for place, text, form in parts:
        for kind, offset in private_data.find(text):
            heading = section(text, offset) if form else None
            kinds = where.setdefault(f'the "{heading}" section' if heading else place, [])
            if kind not in kinds:
                kinds.append(kind)
            counts[kind] += 1
    return where, counts


def describe(where):
    """The comment's list: one line per place, its kinds named."""
    return "\n".join("- " + " and ".join(KINDS[k] for k in kinds) + f" in {place}" for place, kinds in where.items())


def minimized(api, comment):
    """The comment's (hidden, the reason in lowercase); (None, None) where it cannot be read."""
    try:
        node = api.graphql(STATE, id=comment["node_id"]).get("node") or {}
    except ApiError:
        return None, None
    return bool(node.get("isMinimized")), (node.get("minimizedReason") or "").lower()


def hit_text(login, subject, where, closed, hidden):
    lines = [f"@{login}, {subject} looks like it holds private data:", "", describe(where), "",
             "Please edit it out" + (" (or open a new issue without it)." if subject == "this issue" else ".")]
    if "secret" in sum(where.values(), []):
        lines.append("A key or token was public for a moment: revoke or rotate it, even once it is gone from here.")
    lines.append("The issue is closed and opens again by itself after a clean edit." if closed else
                 "It is hidden and shows again after a clean edit." if hidden else "A clean edit clears this note.")
    return "\n".join(lines)


def run(event, api):
    """Handle EVENT (the workflow's event file) through API; returns what it did, for the log."""
    action, sender = event.get("action"), (event.get("sender") or {}).get("login", "")
    issue, comment = event["issue"], event.get("comment")
    item = comment or issue
    login = item["user"]["login"]
    if action not in ACTIONS or any(who.endswith("[bot]") for who in (login, sender)):
        return "ignored"
    number = issue["number"]
    if comment:
        key, subject = f"comment:{comment['id']}", "your comment"
        parts = [("your comment", comment["body"] or "", False)]
    else:
        key, subject = "issue", "this issue"
        parts = [("the title", issue["title"], False), ("the description", issue["body"] or "", True)]
    mark, (where, counts) = f"<!-- issue-guard:{key} -->", scan(parts)
    mine = []
    if where or action == "edited":
        mine = [c for c in api.call("GET", f"/issues/{number}/comments?per_page=100")
                if c["user"]["login"] == BOT and header(c["body"]).startswith("<!-- issue-guard:")]
    earlier = next((c for c in mine if header(c["body"]).startswith(mark)), None)
    others = [c for c in mine if c is not earlier and CLEAN not in header(c["body"])]
    labeled = LABEL["name"] in [label["name"] for label in issue.get("labels", [])]
    did = header(earlier["body"]) if earlier else ""
    if where:
        hidden = False
        if comment:
            shut, _ = minimized(api, comment)
            if shut:                                    # hidden already: by the guard before, else left as it is
                hidden = HIDDEN in did
            elif shut is False:
                try:
                    api.graphql("mutation($id:ID!){minimizeComment(input:{subjectId:$id,classifier:OUTDATED})"
                                "{clientMutationId}}", id=comment["node_id"])
                    hidden = True
                except ApiError:
                    pass
        closing = not comment and issue["state"] == "open"
        closed = closing or (CLOSED in did and issue["state"] == "closed")
        body = mark + CLOSED * closed + HIDDEN * hidden + "\n" + hit_text(login, subject, where, closed, hidden)
        if earlier:
            api.call("PATCH", f"/issues/comments/{earlier['id']}", {"body": body})
        else:
            api.call("POST", f"/issues/{number}/comments", {"body": body})
        if not labeled:
            try:
                api.call("POST", "/labels", LABEL)
            except ApiError:
                pass                                                # it exists
            api.call("POST", f"/issues/{number}/labels", {"labels": [LABEL["name"]]})
        if closing:
            api.call("PATCH", f"/issues/{number}", {"state": "closed", "state_reason": "not_planned"})
        return "found " + ", ".join(f"{kind} x{n}" for kind, n in sorted(counts.items()))
    if earlier and CLEAN not in did:
        undone = None
        if comment and HIDDEN in did and minimized(api, comment) == (True, "outdated"):
            try:
                api.graphql("mutation($id:ID!){unminimizeComment(input:{subjectId:$id}){clientMutationId}}",
                            id=comment["node_id"])
                undone = "your comment is visible again"
            except ApiError:
                pass
        if not comment and CLOSED in did and issue["state"] == "closed" and labeled \
                and ((api.call("GET", f"/issues/{number}") or {}).get("closed_by") or {}).get("login") == BOT:
            api.call("PATCH", f"/issues/{number}", {"state": "open", "state_reason": "reopened"})
            undone = "the issue is open again"
        thanks = (f"@{login}, thanks{': ' + undone if undone else ''}. "
                  "The earlier text stays in the edit history until the maintainer removes it.")
        api.call("PATCH", f"/issues/comments/{earlier['id']}", {"body": f"{mark}{CLEAN}\n{thanks}"})
        if labeled and not others:
            try:
                api.call("DELETE", f"/issues/{number}/labels/{LABEL['name']}")
            except ApiError:
                pass
        return "clean again"
    return "clean"


def main(environ=os.environ, api=None, log=print):
    with open(environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        event = json.load(f)
    api = api or Api(environ["GITHUB_TOKEN"], environ["GITHUB_REPOSITORY"])
    log("issue-guard: " + run(event, api))
    return 0


if __name__ == "__main__":
    sys.exit(main())
