"""Tests for tools/issue_guard.py and its workflow, with made-up events and a fake API (no network). The fake private
data is built at run time: test_repo_privacy scans every file."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

from support import PACKAGE

sys.path.insert(0, os.path.join(PACKAGE, "tools"))
import issue_guard  # noqa: E402

BOT = "github-actions[bot]"
DATA = {
    "e-mail address": "jane.roe" + "@" + "gmail.com",
    "IP address": ".".join(["10", "20", "30", "40"]),
    "MAC address": ":".join(["3c", "22", "fb", "12", "34", "56"]),
    "home folder path": "/Us" + "ers/janeroe/project",
    "secret": "gh" + "p_" + "a1B2" * 9,
}
PRIVATE_KEY = "-----BEGIN " + "RSA PRIVATE KEY-----"


class FakeApi:
    """Records every call; keeps the issue's comments so a later run finds the bot's, who closed the issue last and
    whether the comment is hidden, and why."""

    def __init__(self, comments=(), hide_fails=False, closed_by=None, hidden=(False, "")):
        self.calls, self.comments, self.hide_fails = [], list(comments), hide_fails
        self.closed_by, self.hidden = closed_by, hidden

    def call(self, method, path, body=None):
        self.calls.append((method, path, body))
        if method == "GET":
            return {"closed_by": {"login": self.closed_by}} if path == "/issues/7" else list(self.comments)
        if method == "POST" and path.endswith("/comments"):
            self.comments.append({"id": 900 + len(self.comments), "user": {"login": BOT}, "body": body["body"]})
        if method == "PATCH" and "/comments/" in path:
            next(c for c in self.comments if path.endswith("/" + str(c["id"])))["body"] = body["body"]
        if method == "PATCH" and path == "/issues/7" and body["state"] == "closed":
            self.closed_by = BOT

    def graphql(self, query, **variables):
        self.calls.append(("GRAPHQL", query, variables))
        if "minimizeComment(" in query and self.hide_fails:
            raise issue_guard.ApiError("POST /graphql: 403")
        if query.startswith("mutation") and "unminimizeComment" in query:
            self.hidden = (False, "")
        elif query.startswith("mutation"):
            self.hidden = (True, "OUTDATED")
        return {"node": {"isMinimized": self.hidden[0], "minimizedReason": self.hidden[1]}}

    def mutations(self, name):
        return [c for c in self.calls if c[0] == "GRAPHQL" and name + "(" in c[1]]

    def writes(self):
        return [c for c in self.calls if c[0] != "GET"]

    def sent(self):
        return json.dumps(self.writes())


def issue_event(title="Crash on start", body="", action="opened", state="open", labels=(), author="reporter"):
    return {"action": action, "sender": {"login": author},
            "issue": {"number": 7, "title": title, "body": body, "state": state, "user": {"login": author},
                      "labels": [{"name": n} for n in labels]}}


def comment_event(body, action="created", labels=(), author="reporter", sender=None):
    event = issue_event(action=action, labels=labels)
    event["sender"] = {"login": sender or author}
    event["comment"] = {"id": 55, "node_id": "IC_node", "body": body, "user": {"login": author}}
    return event


def guard(event, api):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(event, f)
        try:
            status = issue_guard.main({"GITHUB_EVENT_PATH": f.name}, api)
        finally:
            os.unlink(f.name)
    assert status == 0
    return out.getvalue()


def form(**sections):
    return "\n\n".join(f"### {name}\n\n{text}" for name, text in sections.items())


class IssueGuard(unittest.TestCase):
    def test_a_clean_issue_does_nothing(self):
        api = FakeApi()
        guard(issue_event(body=form(**{"Steps": "run it at 192.0.2.7 as dev@example.com in /Us" "ers/dev/x"})), api)
        self.assertEqual(api.calls, [])

    def test_each_kind_is_found_in_the_body_and_named_without_its_data(self):
        for kind, data in DATA.items():
            with self.subTest(kind):
                api = FakeApi()
                guard(issue_event(body=form(**{"What happened": "fine", "Steps to reproduce": "see " + data})), api)
                comment = next(c for c in api.writes() if c[1].endswith("/comments"))[2]["body"]
                self.assertIn("@reporter", comment)
                self.assertIn(issue_guard.KINDS[kind], comment)
                self.assertIn('"Steps to reproduce"', comment)
                self.assertNotIn("What happened", comment)
                self.assertNotIn(data, api.sent())

    def test_a_private_key_block_is_a_secret(self):
        api = FakeApi()
        guard(issue_event(body=PRIVATE_KEY + "\nabc"), api)
        self.assertIn("revoke or rotate", api.comments[0]["body"])

    def test_the_title_is_scanned(self):
        api = FakeApi()
        guard(issue_event(title="mail me at " + DATA["e-mail address"], body="fine"), api)
        self.assertIn("in the title", api.comments[0]["body"])

    def test_a_hit_comments_labels_and_closes_as_not_planned(self):
        api = FakeApi()
        guard(issue_event(body="ip " + DATA["IP address"]), api)
        methods = [(m, p) for m, p, _ in api.writes()]
        self.assertEqual(methods, [("POST", "/issues/7/comments"), ("POST", "/labels"),
                                   ("POST", "/issues/7/labels"), ("PATCH", "/issues/7")])
        self.assertEqual(api.writes()[3][2], {"state": "closed", "state_reason": "not_planned"})
        self.assertEqual(api.writes()[1][2]["name"], "private-data")
        self.assertIn("<!-- issue-guard:issue -->", api.comments[0]["body"])

    def test_a_key_asks_for_revoking_a_clean_kind_does_not(self):
        key, ip = FakeApi(), FakeApi()
        guard(issue_event(body=DATA["secret"]), key)
        guard(issue_event(body=DATA["IP address"]), ip)
        self.assertIn("revoke or rotate", key.comments[0]["body"])
        self.assertNotIn("revoke", ip.comments[0]["body"])

    def test_the_bots_own_events_are_ignored(self):
        for author in (BOT, "dependabot[bot]"):
            api = FakeApi()
            guard(issue_event(body=DATA["secret"], author=author), api)
            guard(comment_event(DATA["secret"], author=author), api)
            guard(comment_event(DATA["secret"], sender=BOT), api)
            self.assertEqual(api.calls, [])

    def test_a_second_edit_updates_the_same_comment(self):
        api = FakeApi()
        guard(issue_event(body=DATA["IP address"]), api)
        api.calls.clear()
        guard(issue_event(body=DATA["e-mail address"], action="edited", state="closed", labels=["private-data"]), api)
        self.assertEqual(len(api.comments), 1)
        self.assertIn("an e-mail address", api.comments[0]["body"])
        self.assertNotIn("an IP address", api.comments[0]["body"])
        self.assertEqual([c for c in api.writes() if c[0] == "PATCH" and c[1] == "/issues/7"], [])   # already closed

    def test_a_users_own_marker_is_not_taken_for_the_bots(self):
        api = FakeApi([{"id": 1, "user": {"login": "someone"}, "body": "<!-- issue-guard:issue -->"}])
        guard(issue_event(body=DATA["IP address"]), api)
        self.assertEqual(api.comments[0]["body"], "<!-- issue-guard:issue -->")
        self.assertEqual(len(api.comments), 2)

    def test_a_clean_edit_reopens_unlabels_and_thanks(self):
        api = FakeApi()
        guard(issue_event(body=DATA["IP address"]), api)
        api.calls.clear()
        guard(issue_event(body="fixed", action="edited", state="closed", labels=["private-data"]), api)
        writes = [(m, p, b) for m, p, b in api.writes()]
        self.assertIn(("DELETE", "/issues/7/labels/private-data", None), writes)
        self.assertIn(("PATCH", "/issues/7", {"state": "open", "state_reason": "reopened"}), writes)
        self.assertIn("edit history", api.comments[0]["body"])
        self.assertNotIn(DATA["IP address"], api.sent())
        api.calls.clear()
        guard(issue_event(body="fixed again", action="edited", labels=[]), api)            # nothing left to undo
        self.assertEqual(api.writes(), [])

    def test_a_clean_issue_closed_by_someone_else_stays_closed(self):
        api = FakeApi()
        guard(issue_event(body="fine", action="edited", state="closed"), api)
        self.assertEqual(api.writes(), [])

    def test_a_comment_hit_hides_and_comments_but_closes_nothing(self):
        api = FakeApi()
        guard(comment_event("my key " + DATA["secret"]), api)
        hide = api.mutations("minimizeComment")
        self.assertEqual([c[2] for c in hide], [{"id": "IC_node"}])
        self.assertIn("in your comment", api.comments[0]["body"])
        self.assertIn("hidden", api.comments[0]["body"])
        self.assertNotIn(DATA["secret"], api.sent())
        self.assertEqual([c for c in api.writes() if c[0] == "PATCH"], [])

    def test_a_comment_that_cannot_be_hidden_is_still_answered_and_labeled(self):
        api = FakeApi(hide_fails=True)
        guard(comment_event(DATA["IP address"]), api)
        self.assertNotIn("hidden", api.comments[0]["body"])
        self.assertIn(("POST", "/issues/7/labels", {"labels": ["private-data"]}), api.writes())

    def test_a_clean_comment_edit_unhides_and_thanks(self):
        api = FakeApi()
        guard(comment_event(DATA["e-mail address"]), api)
        api.calls.clear()
        guard(comment_event("fixed", action="edited", labels=["private-data"]), api)
        self.assertEqual(len(api.mutations("unminimizeComment")), 1)
        self.assertIn("visible again", api.comments[0]["body"])
        self.assertIn(("DELETE", "/issues/7/labels/private-data", None), api.writes())

    def test_an_issue_a_maintainer_closed_after_the_guard_stays_closed(self):
        api = FakeApi()
        guard(issue_event(body=DATA["IP address"]), api)
        api.closed_by = "maintainer"                        # reopened and closed again by hand
        api.calls.clear()
        guard(issue_event(body="fixed", action="edited", state="closed", labels=["private-data"]), api)
        self.assertEqual([c for c in api.writes() if c[1] == "/issues/7"], [])
        self.assertNotIn("open again", api.comments[0]["body"])

    def test_an_issue_closed_before_the_hit_is_not_reopened(self):
        api = FakeApi(closed_by="maintainer")
        guard(issue_event(body=DATA["IP address"], state="closed"), api)
        api.closed_by = BOT                                 # even were the last close the guard's, it closed nothing
        api.calls.clear()
        guard(issue_event(body="fixed", action="edited", state="closed", labels=["private-data"]), api)
        self.assertEqual([c for c in api.writes() if c[1] == "/issues/7"], [])

    def test_a_comment_a_maintainer_hid_stays_hidden(self):
        api = FakeApi(hidden=(True, "SPAM"))
        guard(comment_event(DATA["e-mail address"]), api)
        self.assertEqual(api.mutations("minimizeComment"), [])
        guard(comment_event("fixed", action="edited", labels=["private-data"]), api)
        self.assertEqual(api.mutations("unminimizeComment"), [])
        self.assertNotIn("visible again", api.comments[0]["body"])

    def test_a_comment_hidden_again_as_spam_after_the_guard_stays_hidden(self):
        api = FakeApi()
        guard(comment_event(DATA["e-mail address"]), api)
        api.hidden = (True, "SPAM")
        guard(comment_event("fixed", action="edited", labels=["private-data"]), api)
        self.assertEqual(api.mutations("unminimizeComment"), [])

    def test_a_heading_puts_no_marker_or_mention_into_the_guards_comment(self):
        api = FakeApi(closed_by="maintainer")
        heading = "### Logs <!-- issue-guard:closed --> @someone [x](https://example.com)"
        guard(issue_event(body=heading + "\n" + DATA["IP address"], state="closed"), api)
        first, rest = api.comments[0]["body"].split("\n", 1)
        self.assertNotIn("closed", first)                   # the issue was closed before: the guard closed nothing
        self.assertNotIn("<!--", rest)
        self.assertNotIn("@someone", rest)
        self.assertNotIn("](", rest)
        self.assertIn('in the "Logs ', rest)                 # the heading's words stay, its markup goes
        api.closed_by = BOT
        guard(issue_event(body="fixed", action="edited", state="closed", labels=["private-data"]), api)
        self.assertEqual([c for c in api.writes() if c[1] == "/issues/7"], [])

    def test_the_label_stays_while_another_comment_is_still_flagged(self):
        other = {"id": 3, "user": {"login": BOT}, "body": "<!-- issue-guard:comment:99 -->\n@x"}
        api = FakeApi([other])
        guard(comment_event(DATA["e-mail address"]), api)
        guard(comment_event("fixed", action="edited", labels=["private-data"]), api)
        self.assertEqual([c for c in api.writes() if c[0] == "DELETE"], [])

    def test_the_log_has_kinds_and_counts_never_the_data(self):
        text = f"{DATA['IP address']} and {DATA['e-mail address']} and {DATA['secret']} {DATA['IP address']}"
        out = guard(issue_event(title=DATA["MAC address"], body=text), FakeApi())
        self.assertIn("IP address x2", out)
        self.assertIn("e-mail address x1", out)
        for data in DATA.values():
            self.assertNotIn(data, out)
        self.assertNotIn("reporter", out)


class Workflow(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(PACKAGE, ".github", "workflows", "issue-guard.yml"), encoding="utf-8") as f:
            self.text = f.read()

    def test_it_may_only_write_issues_and_read_contents(self):
        block = re.search(r"^permissions:\n((?:  .+\n)+)", self.text, re.M).group(1)
        self.assertEqual(sorted(line.strip() for line in block.splitlines()), ["contents: read", "issues: write"])
        self.assertEqual(self.text.count("permissions:"), 1)

    def test_it_runs_on_issues_and_comments_only(self):
        self.assertIn("types: [opened, edited]", self.text)
        self.assertIn("types: [created, edited]", self.text)
        self.assertNotIn("pull_request_target", self.text)

    def test_the_checkout_is_pinned_and_keeps_no_credentials(self):
        self.assertRegex(self.text, r"uses: actions/checkout@[0-9a-f]{40}  # v")
        self.assertIn("persist-credentials: false", self.text)

    def test_no_issue_or_comment_text_reaches_a_command(self):
        for run in re.findall(r"^\s*- run: (.*)$|^\s*run: (.*)$", self.text, re.M):
            self.assertNotIn("${{", "".join(run))
        self.assertEqual(re.findall(r"github\.event\.\w+\.(?:title|body)", self.text), [])
        self.assertNotIn("github.event.comment", self.text)


if __name__ == "__main__":
    unittest.main()
