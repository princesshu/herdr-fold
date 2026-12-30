"""Tests for Waiting for you in the TUI (src/plugins/sidebar/waiting_view.py, herdr's popup that Cmd+Shift+A and the
sidebar's More open): every agent waiting on you on this computer and the machines herdr keeps, as navigation.html's
TUI frames draw them; the keys and the clicks; a herdr stand-in answers, nothing reaches a machine."""
import os
import shutil
import sys
import tempfile
import unittest

from support import SRC, FakeTerminal, end_jobs, set_env, text

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import sidebar  # noqa: E402
import waiting_view  # noqa: E402
from vt import Focus, Key, Mouse  # noqa: E402

WIDE, HIGH = 64, 13                       # the popup's inside: herdr-plugin.toml's 67 × 15 less herdr's frame
NOW = 1_795_000_000                       # UTC
CLOSE = "\uea76"                          # Codicons' close


def pane(id, workspace, agent, status, since=None, label="", title=""):
    """A pane as herdr's pane list tells it: its agent, its state, AI Sessions' token and name."""
    return {"pane_id": id, "workspace_id": workspace, "agent": agent, "agent_status": status, "label": label,
            "terminal_title_stripped": title, "tokens": {} if since is None else {"waiting_since": str(since)}}


# navigation.html's story: tidepool's Claude asks (1h), lumen-api's Claude done (4m), a shell and an idle Codex wait
# on no one; on build-01 its Codex asks (4m, a little longer than lumen-api's)
HERE = {"panes": [pane("w2:p1", "w2", "claude", "blocked", NOW - 3600, label="claude"),
                  pane("w1:p1", "w1", "claude", "done", NOW - 4 * 60, label="Empty page past the last one"),
                  {"pane_id": "w1:p2", "workspace_id": "w1", "agent": None, "label": "sidebar"},
                  pane("w3:p1", "w3", "codex", "idle", label="codex")],
        "workspaces": [{"workspace_id": "w1", "label": "lumen-api"}, {"workspace_id": "w2", "label": "tidepool"},
                       {"workspace_id": "w3", "label": "harbor-web"}]}
BUILD = {"panes": [pane("w1:p1", "w1", "codex", "blocked", NOW - 4 * 60 - 10)],
         "workspaces": [{"workspace_id": "w1", "label": "home"}]}


class Herdr:
    """herdr's command line as the popup asks it: this computer's lists, each machine's (--machine), its machines."""

    def __init__(self, here=HERE, machines=None, held='[{"label": "build-01"}, {"label": "lab", "enabled": false}]'):
        self.here, self.machines, self.held, self.calls = here, machines or {"build-01": BUILD}, held, []

    def call(self, *args):
        self.calls.append(args)
        machine, args = (args[1], args[2:]) if args[:1] == ("--machine",) else (None, args)
        told = self.here if machine is None else self.machines.get(machine)
        if told is None:
            raise RuntimeError("machine unreachable")
        if args[:2] == ("pane", "list"):
            return {"panes": told["panes"]}
        if args[:2] == ("workspace", "list"):
            return {"workspaces": told["workspaces"]}
        return {}

    def text(self, *args):
        self.calls.append(args)
        return self.held


class Rows(unittest.TestCase):
    def test_a_rows_title_is_its_chats_name_else_none_for_its_agents(self):
        for one, title in ((pane("p", "w", "claude", "done", label="Login fix"), "Login fix"),
                           (pane("p", "w", "claude", "done", label="claude", title="Fix the tests"), "Fix the tests"),
                           (pane("p", "w", "claude", "done", label="claude", title="Claude Code"), None),
                           (pane("p", "w", "codex", "done", label="", title="codex"), None),
                           (pane("p", "w", "claude", "done", label="Fix\x1b]0;x\x07 it"), "Fix]0;x it")):
            with self.subTest(one["label"]):
                self.assertEqual(waiting_view.title_of(one), title)

    def test_a_machines_agents_waiting_by_the_one_rule_others_left_out(self):
        found = waiting_view.machine_waits(Herdr().call)
        self.assertEqual([(one["pane"], one["why"], one["since"], one["title"], one["space"]) for one in found],
                         [("w2:p1", "blocked", NOW - 3600, None, "tidepool"),
                          ("w1:p1", "done", NOW - 240, "Empty page past the last one", "lumen-api")])
        self.assertEqual(waiting_view.machine_waits(Herdr().call, "build-01")[0]["machine"], "build-01")
        self.assertIsNone(waiting_view.machine_waits(Herdr().call, "away"))      # herdr cannot tell: none

    def test_one_list_the_blocked_first_each_the_oldest_wait_first(self):
        call = Herdr().call
        found = {None: waiting_view.machine_waits(call), "build-01": waiting_view.machine_waits(call, "build-01")}
        self.assertEqual([(one["machine"], one["pane"]) for one in waiting_view.ordered(found)],
                         [(None, "w2:p1"), ("build-01", "w1:p1"), (None, "w1:p1")])


class Popup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, HOME=self.tmp)
        self.addCleanup(end_jobs)

    def open(self, herdr=None):
        self.herdr = herdr or Herdr()
        app = waiting_view.WaitingView(FakeTerminal(WIDE, HIGH), self.herdr, os.path.join(self.tmp, "state"),
                                       now=lambda: NOW)
        self.settle(app)
        self.settle(app)                          # each machine asked once herdr's list of them answered
        return app

    def settle(self, app):
        end_jobs()
        app.collect()
        app.draw()

    def rows(self, app):
        return [text(app.canvas, y).rstrip() for y in range(HIGH)]

    def test_it_draws_as_navigation_htmls_frame(self):
        app = self.open()
        self.assertEqual(self.rows(app), [
            " " * 62 + CLOSE,
            "  ● Claude                                           waiting 1h",
            "    Blocked · tidepool · This computer",
            "  ● Codex                                            waiting 4m",
            "    Blocked · home · build-01",
            "  ● Empty page past the last one             Claude  waiting 4m",
            "    Done · lumen-api · This computer", "", "", "", "", "",
            " Enter Go to agent   Esc"])
        canvas = app.canvas
        for y in (1, 2):                          # the first lit, a cell in from the popup's edge (herdr's column)
            self.assertEqual((canvas.rows[y][0][1].bg, canvas.rows[y][1][1].bg, canvas.rows[y][WIDE - 1][1].bg),
                             (None, "selection", "selection"))
        self.assertEqual(canvas.rows[3][1][1].bg, None)
        self.assertEqual([canvas.rows[y][2][1].fg for y in (1, 3, 5)], ["modified", "modified", "done"])
        self.assertEqual(canvas.rows[1][55][1].fg, "modified")                  # the wait, yellow
        self.assertEqual(canvas.rows[12][1][1].bold, True)
        self.assertEqual(sorted({call[:2] for call in self.herdr.calls}),      # the machine herdr keeps, not lab
                         [("--machine", "build-01"), ("machine", "list"), ("pane", "list"), ("workspace", "list")])

    def test_none_waiting_says_so_and_its_enter_is_muted(self):
        app = self.open(Herdr(here={"panes": [], "workspaces": []}, held="[]"))
        self.assertEqual(self.rows(app)[1:2] + self.rows(app)[12:], ["  No agents waiting for you",
                                                                     " Enter Go to agent   Esc"])
        self.assertEqual((app.canvas.rows[12][1][1].fg, app.canvas.rows[12][1][1].bold), ("muted", False))
        app.handle(Key("enter"))
        end_jobs()
        self.assertFalse(app.quit)

    def test_enter_goes_to_the_agent_on_its_machine_and_the_popup_goes(self):
        app = self.open()
        app.handle(Key("down"))
        app.handle(Key("enter"))
        self.settle(app)
        self.assertIn(("--machine", "build-01", "agent", "focus", "w1:p1"), self.herdr.calls)
        self.assertTrue(app.quit)

    def test_a_click_on_a_row_goes_there_a_local_one_on_this_computers_herdr(self):
        app = self.open()
        app.handle(Mouse("press", 10, 6))                         # lumen-api's done Claude, its second row
        self.settle(app)
        self.assertIn(("agent", "focus", "w1:p1"), self.herdr.calls)
        self.assertTrue(app.quit)

    def test_the_keys_stay_on_their_agent_and_one_gone_moves_them_to_the_next(self):
        app = self.open()
        app.handle(Key("down"))                                       # build-01's Codex
        self.herdr.here = {"panes": HERE["panes"][1:], "workspaces": HERE["workspaces"]}     # tidepool's answered
        app.look_here()
        self.settle(app)
        self.assertEqual(app.agent, ("build-01", "w1:p1"))
        self.assertEqual(app.at, 0)
        self.herdr.machines = {}                                      # build-01 away: its rows go, the next lit
        app.look_machines()
        self.settle(app)
        self.settle(app)
        self.assertEqual((app.agent, app.at), ((None, "w1:p1"), 0))

    def test_esc_the_close_button_or_a_click_outside_closes_it(self):
        for event in (Key("esc"), Mouse("press", 62, 0), Focus(False), Key("char", char="q")):
            with self.subTest(event):
                app = self.open()
                app.handle(event)
                self.assertTrue(app.quit)


class More(unittest.TestCase):
    def test_waiting_for_you_leads_herdr_folds_windows_in_more_on_every_machine(self):
        self.assertEqual(sidebar.App.windows()[0], "Waiting for you…")
        self.assertEqual(sidebar.App.windows()[-1], sidebar.SETTINGS)

    def test_the_popup_opens_as_settings_does_and_cmd_shift_a_reaches_it(self):
        calls = []
        waiting_view.open_popup(lambda *args: calls.append(args))
        self.assertEqual(calls, [("plugin", "pane", "open", "--plugin", "herdr-fold.sidebar", "--entrypoint",
                                  "waiting", "--focus")])
        here = os.path.join(SRC, "plugins", "sidebar", "herdr-plugin.toml")
        with open(here, encoding="utf-8") as f:
            manifest = f.read()
        self.assertIn('id = "waiting"\nplatforms = ["macos", "linux"]\ntitle = "Waiting for you"\nplacement = "popup"'
                      '\nwidth = 67\nheight = 15\ncommand = ["/usr/bin/python3", "waiting_view.py"]', manifest)
        self.assertIn('command = ["/usr/bin/python3", "waiting_view.py", "--open"]', manifest)
        with open(os.path.join(SRC, "..", "config", "herdr", "config.toml"), encoding="utf-8") as f:
            self.assertIn('key = "prefix+d"\ntype = "plugin_action"\ncommand = "herdr-fold.sidebar.waiting"', f.read())
        with open(os.path.join(SRC, "..", "config", "ghostty", "config"), encoding="utf-8") as f:
            self.assertIn("keybind = super+shift+a=text:\\x02d\n", f.read())


if __name__ == "__main__":
    unittest.main()
