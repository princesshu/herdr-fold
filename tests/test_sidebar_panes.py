"""Tests for panes.py: the right column (the sidebar above a terminal) built in a new tab as wide as in the others,
the panes a tab lacks brought back, Restore panels, the tip on a pane closed by hand, the commands typed into a
pane, a new tab laid out, the dock back when herdr starts. herdr is a recorder."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from support import SRC, FakeHerdrSocket, set_attrs, set_env, stubs

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import chats          # noqa: E402
import column  # noqa: E402
import panels  # noqa: E402
import panes  # noqa: E402


class Herdr:
    """Two tabs, each an agent and the right column (sidebar above terminal). Panes: t1 agent p1, sidebar p2,
    terminal p3; t2 p4, p5, p7. New panes are new1, new2…, listed once named."""

    def __init__(self, current="w1:t2", terminal=True):
        self.calls, self.split, self.current = [], 0, current
        self.new_in = {}                                                    # a new pane → its tab
        self.panes = []
        for tab, agent, side, term in (("w1:t1", "p1", "p2", "p3"), ("w1:t2", "p4", "p5", "p7")):
            folder = f"/repo/{tab[-1]}"
            self.panes += [{"pane_id": f"w1:{agent}", "tab_id": tab, "label": "claude", "cwd": folder},
                           {"pane_id": f"w1:{side}", "tab_id": tab, "label": "sidebar", "cwd": folder}]
            if terminal:
                self.panes.append({"pane_id": f"w1:{term}", "tab_id": tab, "label": "terminal", "cwd": folder})

    def only(self, tab, *labels):
        """TAB left with the panes of LABELS only."""
        self.panes = [p for p in self.panes if p["tab_id"] != tab or p["label"] in labels]

    def tab_of(self, pane):
        return next((p["tab_id"] for p in self.panes if p["pane_id"] == pane), None) or self.new_in.get(pane)

    def __call__(self, *args):
        self.calls.append(" ".join(args))
        if args[:2] == ("pane", "list"):
            return {"panes": self.panes}
        if args[:2] == ("pane", "current"):
            return {"pane": {"tab_id": self.current}}
        if args[:2] == ("pane", "get"):
            return {"pane": {"pane_id": args[2], "tab_id": self.tab_of(args[2])}}
        if args[:2] == ("pane", "rename") and args[2] in self.new_in:
            self.panes.append({"pane_id": args[2], "tab_id": self.new_in[args[2]], "label": args[3]})
        if args[:2] == ("pane", "split"):
            self.split += 1
            self.new_in[f"new{self.split}"] = self.tab_of(args[3])
            return {"pane": {"pane_id": f"new{self.split}", "tab_id": self.new_in[f"new{self.split}"]}}
        return {}

    def changes(self):
        return [call for call in self.calls if not call.startswith(("pane list", "pane current", "pane get"))]


class Panes(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)

    def write(self, data, name=chats.SETTINGS):
        with open(os.path.join(self.state, name), "w") as f:
            json.dump(data, f)

    def test_the_panes_reopening_a_chat_are_kept_with_the_rest(self):
        self.write({"show_archived": True, "resumed": ["of another shape"]})
        self.assertEqual(panes.resumed(self.state), {})
        panes.resume(self.state, "w1:p9", "s2")
        panes.resume(self.state, "w2:p3", "c1")
        self.assertEqual(panes.resumed(self.state), {"w1:p9": "s2", "w2:p3": "c1"})
        self.assertTrue(chats.setting(self.state)["show_archived"])

    def test_a_tab_built_here_gets_the_right_column_as_wide_as_the_others(self):
        herdr = Herdr()
        self.assertEqual(panes.build(herdr, "w1:p1", "/repo/app", self.state), "new1")
        self.assertEqual(herdr.changes(), [
            "pane split --pane w1:p1 --direction right --ratio 0.75 --cwd /repo/app --no-focus",
            "pane rename new1 sidebar",
            "pane split --pane new1 --direction down --ratio 0.5 --cwd /repo/app --no-focus",
            "pane rename new2 terminal", f"pane run new1 {panes.sidebar_command()}"])
        self.write({"ratio": 0.8}, "column.json")                     # an older version's share: read no more
        herdr = Herdr()
        panes.build(herdr, "w1:p1", None, self.state, sidebar_run="launcher")
        self.assertEqual(herdr.changes()[0], "pane split --pane w1:p1 --direction right --ratio 0.75 --no-focus")
        self.assertEqual(herdr.changes()[-1], "pane run new1 launcher")

    def test_a_tab_built_here_is_noted_as_having_every_pane(self):
        panes.build(Herdr(), "w1:p1", "/repo/app", self.state)
        self.assertEqual(panels.had(self.state, "w1:t1"), set(panels.KINDS))
        panes.build(Herdr(), "w1:p1", "/repo/app", self.state, scope="mini")       # a machine's tabs apart
        self.assertEqual(panels.had(self.state, "w1:t1", "mini"), set(panels.KINDS))

    def test_a_terminal_back_under_the_sidebar(self):
        herdr = Herdr(terminal=False)                                        # t1: an agent and the sidebar only
        self.assertEqual(panes.bring(herdr, "w1:t1", {"terminal"}, self.state), {"terminal"})
        self.assertEqual(herdr.changes(), [
            "pane split --pane w1:p2 --direction down --ratio 0.5 --cwd /repo/1 --no-focus",
            "pane rename new1 terminal"])
        self.assertEqual(panels.had(self.state, "w1:t1"), {"terminal"})

    def test_the_sidebar_back_above_its_terminal(self):
        herdr = Herdr()
        herdr.only("w1:t1", "claude", "terminal")
        self.assertEqual(panes.bring(herdr, "w1:t1", {"sidebar"}, self.state), {"sidebar"})
        self.assertEqual(herdr.changes(), [
            "pane split --pane w1:p3 --direction down --ratio 0.5 --cwd /repo/1 --no-focus",
            "pane rename new1 sidebar",
            "pane swap --source-pane new1 --target-pane w1:p3",              # the terminal keeps what runs in it
            f"pane run new1 {panes.sidebar_command()}"])

    def test_a_tab_with_neither_gets_the_whole_column(self):
        herdr = Herdr()
        herdr.only("w1:t1", "claude")
        self.assertEqual(panes.bring(herdr, "w1:t1", set(panels.KINDS), self.state), set(panels.KINDS))
        self.assertEqual(herdr.changes()[0],
                         "pane split --pane w1:p1 --direction right --ratio 0.75 --cwd /repo/1 --no-focus")

    def test_one_already_there_is_not_brought_again(self):
        herdr = Herdr()
        self.assertEqual(panes.bring(herdr, "w1:t1", set(panels.KINDS), self.state), set())
        self.assertEqual(herdr.changes(), [])

    def test_restore_panels_brings_back_every_pane_closed_in_the_tab_and_shows_the_column(self):
        herdr = Herdr(current="w1:t1", terminal=False)                       # t1: the terminal closed
        snapshot = {"snapshot": {"layouts": [{"tab_id": "w1:t1", "zoomed": True, "focused_pane_id": "w1:p1"}]}}
        call = lambda *args: snapshot if args[:2] == ("api", "snapshot") else herdr(*args)   # noqa: E731
        self.assertEqual(panes.restore(call, self.state), {"terminal"})
        self.assertEqual(herdr.calls[1], "pane zoom w1:p1 --toggle")          # the column hidden: shown first
        self.assertIn("pane rename new1 terminal", herdr.calls)

    def closed_tip(self):
        """The tip herdr shows when t1's terminal is closed by hand."""
        panels.note(self.state, {"w1:t1": {"sidebar", "terminal"}})
        herdr = Herdr()
        for listed in herdr.panes:
            listed["workspace_id"] = "w1"
        herdr.only("w1:t1", "claude", "sidebar")
        panes.tell(herdr, self.state, "w1", lambda _: None)
        return [call for call in herdr.calls if call.startswith("notification show")]

    def test_the_tip_names_the_key_only_where_herdr_has_it(self):
        # herdr-fold binds Restore panels to Cmd+Shift+O in herdr's config; the sidebar installed alone has the menus
        home = os.path.join(self.state, "home")
        set_env(self, HOME=home)
        self.assertEqual(self.closed_tip(), ["notification show Closed panels stay closed in their tab --body "
                                             "Restore panels in the ⋯ or right-click menu brings them back "
                                             "--sound none"])
        os.makedirs(os.path.join(home, ".config", "herdr"))
        with open(os.path.join(home, ".config", "herdr", "config.toml"), "w") as f:
            f.write('type = "plugin_action"\ncommand = "herdr-fold.sidebar.restore-panels"\n')
        os.remove(os.path.join(self.state, chats.SETTINGS))                    # told once: shown again here
        self.assertEqual(self.closed_tip(), ["notification show Closed panels stay closed in their tab --body "
                                             "Cmd+Shift+O brings them back --sound none"])

    def test_the_first_pane_closed_by_hand_brings_a_tip_once(self):
        set_env(self, HOME=os.path.join(self.state, "home"))
        panels.note(self.state, {"w1:t1": {"sidebar", "terminal"}, "w1:t2": {"sidebar", "terminal"}})
        herdr, waited = Herdr(), []
        for listed in herdr.panes:
            listed["workspace_id"] = "w1"
        self.assertFalse(panes.tell(herdr, self.state, "w1", waited.append))        # every pane still there
        herdr.only("w1:t1", "claude", "sidebar")                                     # t1's terminal closed
        self.assertTrue(panes.tell(herdr, self.state, "w1", waited.append))
        self.assertEqual(waited, [panes.SETTLE, panes.SETTLE])      # looked at once the plugin's own moves are done
        tip = [call for call in herdr.calls if call.startswith("notification show")]
        self.assertEqual(len(tip), 1)
        self.assertFalse(panes.tell(herdr, self.state, "w1", waited.append))         # never again
        self.assertEqual(len(waited), 2)

    def command_line(self, flag, answers, **env):
        """panes.py FLAG run as herdr runs it, with ENV; herdr a stub giving ANSWERS ({"pane list": its result, …}, by
        its first two words). herdr's calls."""
        bin_dir, log = os.path.join(self.state, "bin"), os.path.join(self.state, "herdr.log")
        cases = "".join(f"  '{asked}') echo '{json.dumps({'result': result})}' ;;\n"
                        for asked, result in answers.items())
        stubs(bin_dir, {"herdr": "#!/bin/sh\n"
                                 f"printf '%s\\n' \"$*\" >> '{log}'\n"
                                 'case "$1 $2" in\n' + cases +
                                 "  *) echo '{\"result\": {}}' ;;\n"
                                 "esac\n"})
        done = subprocess.run([sys.executable, panes.__file__, flag], timeout=30, capture_output=True,
                              env={"PATH": "/usr/bin:/bin", "HERDR_BIN_PATH": os.path.join(bin_dir, "herdr"),
                                   "HERDR_PLUGIN_STATE_DIR": self.state, "HOME": self.state, **env})
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(log) as f:
            return f.read().splitlines()

    def test_restore_from_the_command_line_builds_the_column(self):
        # herdr's Restore panels action: the tab the key is pressed in, its right column back
        calls = self.command_line("--restore", {
            "pane list": {"panes": [{"pane_id": "w1:p1", "tab_id": "w1:t1", "label": "claude", "cwd": "/repo"}]},
            "pane current": {"pane": {"pane_id": "w1:p1", "tab_id": "w1:t1"}},
            "pane split": {"pane": {"pane_id": "w1:p9", "tab_id": "w1:t1"}}})
        self.assertIn("pane split --pane w1:p1 --direction right --ratio 0.75 --cwd /repo --no-focus", calls)
        self.assertIn("pane rename w1:p9 sidebar", calls)
        self.assertEqual(panels.had(self.state, "w1:t1"), set(panels.KINDS))
        wrong = subprocess.run([sys.executable, panes.__file__, "--bring"], capture_output=True, text=True)
        self.assertEqual(wrong.returncode, 2)
        self.assertIn("Usage:", wrong.stderr)

    def test_a_new_tab_from_the_command_line_gets_the_column(self):
        # herdr's tab.created runs panes.py --new-tab, the event in HERDR_PLUGIN_EVENT_JSON
        calls = self.command_line("--new-tab", {
            "workspace list": {"workspaces": [{"workspace_id": "w1", "label": "repo", "tab_count": 2,
                                               "pane_count": 4}]},
            "pane list": {"panes": [{"pane_id": "w1:p5", "tab_id": "w1:t2", "label": None, "cwd": "/repo"}]},
            "pane process-info": {"process_info": {"foreground_processes": [{"name": "-zsh"}]}},
            "pane split": {"pane": {"pane_id": "w1:p9", "tab_id": "w1:t2"}}},
            HERDR_PLUGIN_EVENT_JSON=json.dumps({"event": "tab.created", "data": {"tab": {"tab_id": "w1:t2"}}}))
        self.assertIn("pane split --pane w1:p5 --direction right --ratio 0.75 --cwd /repo --no-focus", calls)

    def test_herdrs_start_from_the_command_line_brings_the_dock_back(self):
        # herdr's [[startup]] runs panes.py --startup: a column whose sidebar was never there gets one
        calls = self.command_line("--startup", {
            "workspace list": {"workspaces": [{"workspace_id": "w1", "label": "repo"}]},
            "pane list": {"panes": [{"pane_id": "w1:p1", "tab_id": "w1:t1", "label": "claude", "cwd": "/repo"},
                                    {"pane_id": "w1:p2", "tab_id": "w1:t1", "label": "terminal", "cwd": "/repo"}]},
            "pane split": {"pane": {"pane_id": "w1:p9", "tab_id": "w1:t1"}}})
        self.assertIn("pane split --pane w1:p2 --direction down --ratio 0.5 --cwd /repo --no-focus", calls)
        self.assertIn("pane rename w1:p9 sidebar", calls)

    def test_its_command_runs_the_sidebar_with_this_python(self):
        self.assertTrue(panes.sidebar_command(windows=False).endswith("/sidebar.py"))
        self.assertTrue(panes.sidebar_command(windows=True).startswith("& '"))
        self.assertTrue(panes.sidebar_command(windows=True).endswith("sidebar.py'"))

    def test_herdr_starts_it_through_a_shell_it_is_known_to_start_in_never_on_a_machine_or_windows(self):
        for shell, own in (("/bin/zsh", True), ("/opt/homebrew/bin/bash", True), ("/usr/local/bin/fish", False)):
            set_env(self, SHELL=shell)
            self.assertEqual((panes.own_shell(), panes.own_shell("box")), (shell if own else None, None))
        set_env(self, SHELL="/bin/zsh")
        set_attrs(self, os, name="nt")
        self.assertIsNone(panes.own_shell())

    def test_its_command_names_no_account(self):
        # typed into a pane's shell, the line stays in its history: a path from the home folder goes as ~ ($HOME)
        self.assertNotIn(os.path.expanduser("~") + os.sep, panes.sidebar_command(windows=False))
        mac, windows = "/Us" + "ers/dev", "C:\\Us" + "ers\\dev"
        self.assertEqual(panes.typed(mac + "/.config/x y/sidebar.py", windows=False, home=mac),
                         "~/'.config/x y/sidebar.py'")
        self.assertEqual(panes.typed("/usr/bin/python3", windows=False, home=mac), "/usr/bin/python3")
        self.assertEqual(panes.typed(windows + "\\a$b`c\\s.py", windows=True, home=windows), '"$HOME\\a`$b``c\\s.py"')
        self.assertEqual(panes.typed("D:\\py\\python.exe", windows=True, home=windows), "'D:\\py\\python.exe'")
        here = os.path.expanduser("~/.a b/c")
        out = subprocess.run(["/bin/sh", "-c", "printf %s " + panes.typed(here, windows=False)], capture_output=True,
                             text=True).stdout
        self.assertEqual(out, here)                                                 # the shell finds it again

    def test_a_folders_name_is_never_typed_into_a_pane(self):
        # herdr types a pane's command into its shell: control characters in a folder's name (a downloaded
        # repository's) would edit that line and run what follows, quotes or not; the folder goes as --cwd only
        herdr = Herdr()
        folder = "/repo/a\x15touch owned\r"
        herdr.only("w1:t1", "claude", "terminal")
        for p in herdr.panes:
            p["cwd"] = folder
        panes.bring(herdr, "w1:t1", {"sidebar"}, self.state)
        typed = [call for call in herdr.calls if call.startswith("pane run")]
        self.assertTrue(typed)
        self.assertEqual([call for call in typed if "repo" in call or "owned" in call], [])
        self.assertIn(f"--cwd {folder}", " ".join(c for c in herdr.calls if c.startswith("pane split")))


def labels(node):
    """A layout tree by its panes' names: (direction, ratio, first, second), a pane its label."""
    if node["type"] == "pane":
        return node["label"]
    return node["direction"], node["ratio"], labels(node["first"]), labels(node["second"])


class OnTheRail(unittest.TestCase):
    """Restore panels while the dock is folded to its rail, from the key or the sidebar's ⋯ (both bring()): the
    terminal under the agent, the sidebar in the rail's column beside both, through herdr's socket and command line."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir="/tmp")                 # a socket's name has room for 104 bytes
        self.addCleanup(shutil.rmtree, self.tmp)
        self.state = os.path.join(self.tmp, "state")
        set_env(self, HERDR_SOCKET_PATH=os.path.join(self.tmp, "h.sock"))
        os.makedirs(self.state)
        with open(os.path.join(self.state, "column.json"), "w") as f:
            json.dump({"rail": True}, f)

    def herdr(self, root):
        self.fake = FakeHerdrSocket(os.path.join(self.tmp, "h.sock"), {"w1:t1": (root, False)})
        self.addCleanup(self.fake.server.close)
        return self.fake

    @staticmethod
    def pane(pane_id, label):
        return {"type": "pane", "pane_id": pane_id, "label": label}

    @staticmethod
    def split(direction, ratio, first, second):
        return {"type": "split", "direction": direction, "ratio": ratio, "first": first, "second": second}

    def test_the_terminal_comes_back_under_the_agent(self):
        # as every other tab's on the rail: at its least rows, or as tall as it was raised (column.json)
        fake = self.herdr(self.split("right", 0.9, self.pane("w1:p1", "claude"), self.pane("w1:p2", "sidebar")))
        self.assertEqual(panes.bring(fake.cli, "w1:t1", {"terminal"}, self.state), {"terminal"})
        self.assertEqual(labels(fake.tabs["w1:t1"][0]), ("right", 0.9, ("down", 0.9, "claude", "terminal"), "sidebar"))
        panes.keep_terminal(self.state, raised=True, share=0.4)
        fake.tabs["w1:t1"][0]["first"] = self.pane("w1:p1", "claude")
        panes.bring(fake.cli, "w1:t1", {"terminal"}, self.state)
        self.assertEqual(labels(fake.tabs["w1:t1"][0])[2], ("down", 0.6, "claude", "terminal"))

    def test_a_new_tab_on_the_rail_gets_its_terminal_as_every_other_tabs(self):
        fake = self.herdr(self.pane("w1:p1", "claude"))
        panes.build(fake.cli, "w1:p1", None, self.state)
        self.assertEqual(labels(fake.tabs["w1:t1"][0]), ("right", 0.9, ("down", 0.9, "claude", "terminal"), "sidebar"))

    def test_the_sidebar_comes_back_in_the_rails_column_beside_the_agent_and_its_terminal(self):
        fake = self.herdr(self.split("down", 0.6, self.pane("w1:p1", "claude"), self.pane("w1:p3", "terminal")))
        self.assertEqual(panes.bring(fake.cli, "w1:t1", {"sidebar"}, self.state), {"sidebar"})
        self.assertEqual(labels(fake.tabs["w1:t1"][0]), ("right", 0.9, ("down", 0.6, "claude", "terminal"), "sidebar"))
        self.assertEqual(fake.tabs["w1:t1"][0]["first"]["second"]["pane_id"], "w1:p3")     # its program runs on
        ran = [n for n, args in enumerate(fake.commands) if args[:2] == ("pane", "run")]
        moved = [n for n, args in enumerate(fake.commands) if args[:2] == ("pane", "move")]
        self.assertTrue(ran and moved and max(moved) < ran[0])     # it starts with everything in place: never moves

    def test_beside_the_left_bar_too_the_sidebar_comes_back_in_the_rails_column(self):
        under = self.split("down", 0.9, self.pane("w1:p1", "claude"), self.pane("w1:p3", "terminal"))
        fake = self.herdr(self.split("right", 0.17, self.pane("w1:p0", "spaces"), under))
        for shell in ("", "/bin/zsh"):                          # its line typed, or opened with its program in it
            set_env(self, SHELL=shell)
            panes.bring(fake.cli, "w1:t1", {"sidebar"}, self.state)
            self.assertEqual(labels(fake.tabs["w1:t1"][0]), ("right", 0.17, "spaces", (
                "right", 0.9, ("down", 0.9, "claude", "terminal"), "sidebar")))
            fake.tabs["w1:t1"][0] = self.split("right", 0.17, self.pane("w1:p0", "spaces"), self.split(
                "down", 0.9, self.pane("w1:p1", "claude"), self.pane("w1:p3", "terminal")))
        self.assertEqual(sum(args[:2] == ("pane", "run") for args in fake.commands), 1)

    def test_a_tab_with_neither_gets_the_rails_column_at_once(self):
        fake = self.herdr(self.pane("w1:p1", "claude"))
        self.assertEqual(panes.bring(fake.cli, "w1:t1", set(panels.KINDS), self.state), set(panels.KINDS))
        self.assertEqual(labels(fake.tabs["w1:t1"][0]), ("right", 0.9, ("down", 0.9, "claude", "terminal"), "sidebar"))
        self.assertEqual(fake.moves, [])


class TerminalOnTheRail(unittest.TestCase):
    """The tab's terminal under the agent while the dock is a rail: collapsed to herdr's least share, or raised as tall
    as it was in the right column; through herdr's socket (terminal(), size_terminal()) and command line."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir="/tmp")                 # a socket's name has room for 104 bytes
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, HERDR_SOCKET_PATH=os.path.join(self.tmp, "h.sock"))

    def herdr(self, root):
        self.fake = FakeHerdrSocket(os.path.join(self.tmp, "h.sock"), {"w1:t1": (root, False)})
        self.addCleanup(self.fake.server.close)
        return self.fake

    def test_folded_it_lies_collapsed_under_the_agent_raised_as_tall_as_it_was_and_back(self):
        column = OnTheRail.split("down", 0.7, OnTheRail.pane("w1:p2", "sidebar"), OnTheRail.pane("w1:p3", "terminal"))
        fake = self.herdr(OnTheRail.split("right", 0.75, OnTheRail.pane("w1:p1", "claude"), column))
        self.assertEqual((panes.terminal("w1:p2"), panes.COLLAPSED), ((0.3, False), 0.1))   # a tenth: herdr's least
        self.assertTrue(panes.place_terminal(fake.cli, "w1:p2", True, panes.COLLAPSED))
        root = fake.tabs["w1:t1"][0]
        self.assertEqual((labels(root), panes.terminal("w1:p2")),
                         (("right", 0.75, ("down", 0.9, "claude", "terminal"), "sidebar"), (0.1, True)))
        self.assertTrue(panes.size_terminal("w1:p2", 0.3))
        self.assertEqual(labels(root), ("right", 0.75, ("down", 0.7, "claude", "terminal"), "sidebar"))
        self.assertTrue(panes.size_terminal("w1:p2", panes.COLLAPSED))
        self.assertTrue(panes.place_terminal(fake.cli, "w1:p2", False, 0.3))       # as tall as it was
        self.assertEqual(labels(root), ("right", 0.75, "claude", ("down", 0.7, "sidebar", "terminal")))

    def test_a_bare_shell_gets_one_ctrl_l_even_while_its_prompt_runs_git_a_program_none(self):
        # the shell redraws its prompt for the new size, its helpers (git) in the foreground a moment: looked at once
        # more after that; a program running then too (vim) is left alone
        fake = self.herdr(OnTheRail.split("right", 0.75, OnTheRail.pane("w1:p1", "claude"), OnTheRail.split(
            "down", 0.7, OnTheRail.pane("w1:p2", "sidebar"), OnTheRail.pane("w1:p3", "terminal"))))
        set_attrs(self, panes, REDRAW=0)
        for names, sent in ((["zsh"], 1), (["zsh", "git"], 1), (["vim"], 0)):
            with self.subTest(names=names):
                states, keys = iter([names, ["zsh"] if names != ["vim"] else names]), []

                def call(*args):
                    if args[:2] == ("pane", "process-info"):
                        return {"process_info": {"foreground_processes": [{"name": n} for n in next(states)]}}
                    keys.append(args)
                    return {}

                self.assertEqual((panes.clear_shell(call, "w1:p2"), keys),
                                 (bool(sent), [("pane", "send-keys", "w1:p3", "ctrl+l")] * sent))
        self.assertEqual(fake.calls[-1][0], "layout.export")

    def test_a_tab_without_a_terminal_has_none_to_size(self):
        fake = self.herdr(OnTheRail.split("right", 0.9, OnTheRail.pane("w1:p1", "claude"),
                                          OnTheRail.pane("w1:p2", "sidebar")))
        self.assertEqual((panes.terminal("w1:p2"), panes.size_terminal("w1:p2", 0.3)), (None, False))
        self.assertEqual([method for method, _ in fake.calls if method == "layout.set_split_ratio"], [])


class Moved(unittest.TestCase):
    """herdr's pane.moved: an agent's pane moved into a new tab takes the right column of the tab it left along (the
    sidebar and the terminal, its program running on) into a new space or one of the same folder; into another
    project's space, or out of a tab still holding another agent, the new tab gets a column of its own there."""

    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)
        self.calls, self.built = [], []
        # w1 "app": t1 an agent and its column; t2 the column the agent (now w9:p1, alone in w9:t1) left
        self.panes = [self.pane("w1:p1", "claude", "/work/app"), self.pane("w1:p2", "sidebar", "/work/app"),
                      self.pane("w1:p3", "terminal", "/work/app"), self.pane("w1:p5", "sidebar", "/work/app"),
                      self.pane("w1:p7", "terminal", "/work/app"), self.pane("w9:p1", "codex", "/home/dev")]
        self.panes[3]["tab_id"] = self.panes[4]["tab_id"] = "w1:t2"
        self.panes[5]["tab_id"] = "w9:t1"
        set_attrs(self, panes, build=lambda call, pane, cwd, state_dir: self.built.append((pane, cwd)))

    @staticmethod
    def pane(pane_id, label, cwd):
        return {"pane_id": pane_id, "workspace_id": pane_id.split(":")[0], "tab_id": pane_id.split(":")[0] + ":t1",
                "label": label, "cwd": cwd}

    def herdr(self, *args):
        self.calls.append(" ".join(args))
        if args[:2] == ("pane", "list"):
            return {"panes": self.panes}
        if args[:2] == ("pane", "move") and args[args.index("--tab") + 1].split(":")[0] != args[2].split(":")[0]:
            return {"move_result": {"pane": {"pane_id": args[2].replace("w1:", "w9:n")}}}    # a new id there
        return {}

    def moved(self, pane="w9:p1", tab="w9:t1", source="w1:t2", label="codex", new_space=True, new_tab=True,
              closed=None):
        event = {"event": "pane.moved", "data": {
            "type": "pane_moved", "pane": {"pane_id": pane, "tab_id": tab, "label": label, "cwd": "/home/dev"},
            "previous_pane_id": "w1:p4", "previous_workspace_id": source.split(":")[0], "previous_tab_id": source,
            "created_workspace": {"workspace_id": tab.split(":")[0]} if new_space else None,
            "created_tab": {"tab_id": tab} if new_tab else None, "closed_workspace_id": None, "closed_tab_id": closed}}
        return panes.moved(self.herdr, event, self.state)

    def moves(self):
        return [call for call in self.calls if call.startswith("pane move")]

    def test_its_column_follows_it_into_a_new_space(self):
        self.assertEqual(self.moved(), "followed")
        self.assertEqual(self.moves(), [
            "pane move w1:p5 --tab w9:t1 --target-pane w9:p1 --split right --ratio 0.75 --no-focus",
            "pane move w1:p7 --tab w9:t1 --target-pane w9:np5 --split down --ratio 0.5 --no-focus"])
        self.assertEqual((panels.had(self.state, "w9:t1"), self.built), (set(panels.KINDS), []))

    def test_its_column_follows_it_into_a_new_tab_of_a_space_of_the_same_folder(self):
        # its own space (Move to new tab), or another space opened on the same folder
        self.panes[5].update(pane_id="w1:p9", tab_id="w1:t3", workspace_id="w1")
        self.assertEqual(self.moved("w1:p9", "w1:t3", new_space=False), "followed")
        self.assertEqual(self.moves()[0],
                         "pane move w1:p5 --tab w1:t3 --target-pane w1:p9 --split right --ratio 0.75 --no-focus")
        self.calls.clear()
        self.panes[5].update(pane_id="w3:p4", tab_id="w3:t2", workspace_id="w3")
        self.panes.append(self.pane("w3:p1", "sidebar", "/work/app"))
        self.assertEqual(self.moved("w3:p4", "w3:t2", new_space=False), "followed")
        self.assertEqual(len(self.moves()), 2)

    def test_another_projects_space_gives_it_a_column_in_its_own_folder(self):
        # an agent started at home moved into tidepool's space: tidepool's folder, home's column stays home
        for listed in self.panes[1:5]:
            listed["cwd"] = "/home/dev"
        self.panes[5].update(pane_id="w3:p4", tab_id="w3:t2", workspace_id="w3")
        self.panes += [self.pane("w3:p1", "claude", "/home/dev"), self.pane("w3:p2", "sidebar", "/work/tidepool")]
        self.assertEqual(self.moved("w3:p4", "w3:t2", new_space=False), "built")
        self.assertEqual((self.moves(), self.built), ([], [("w3:p4", "/work/tidepool")]))

    def test_a_tab_still_holding_another_agent_keeps_its_column_and_the_new_one_gets_its_own(self):
        self.panes.append({**self.pane("w1:p8", "opencode", "/work/app"), "tab_id": "w1:t2"})
        self.assertEqual(self.moved(), "built")
        self.assertEqual((self.moves(), self.built), ([], [("w9:p1", "/work/app")]))    # its space's folder

    def test_on_the_rail_its_terminal_lies_under_it_as_in_every_tab(self):
        with open(os.path.join(self.state, "column.json"), "w") as f:
            json.dump({"rail": True}, f)
        self.moved()
        self.assertEqual(self.moves(), [
            "pane move w1:p5 --tab w9:t1 --target-pane w9:p1 --split right --ratio 0.9 --no-focus",
            "pane move w1:p7 --tab w9:t1 --target-pane w9:p1 --split down --ratio 0.9 --no-focus"])

    def test_a_terminal_left_alone_follows_as_the_column(self):
        # its sidebar closed by hand: the terminal alone right of the agent, the sidebar stays closed
        del self.panes[3]
        self.moved()
        self.assertEqual(self.moves(),
                         ["pane move w1:p7 --tab w9:t1 --target-pane w9:p1 --split right --ratio 0.75 --no-focus"])
        self.assertEqual(panels.had(self.state, "w9:t1"), {"terminal"})

    def test_its_own_moves_a_move_into_a_tab_already_there_and_a_tab_the_move_closed_are_left_alone(self):
        cases = {"the terminal through a new tab (place_terminal)": dict(label="terminal"),
                 "within its tab": dict(tab="w1:t2"),
                 "into a tab that was there": dict(new_space=False, new_tab=False),
                 "the last pane of its tab": dict(closed="w1:t2")}
        for name, how in cases.items():
            with self.subTest(name):
                self.calls.clear()
                self.assertIsNone(self.moved(**how))
                self.assertEqual((self.moves(), self.built), ([], []))
        self.panes.append(self.pane("w9:p2", "sidebar", "/work/app"))              # a column there already
        self.assertIsNone(self.moved())
        self.assertEqual((self.moves(), self.built), ([], []))

    def test_through_herdrs_socket_the_column_stands_beside_it_with_its_terminals_rows(self):
        tmp = tempfile.mkdtemp(dir="/tmp")                      # a socket's name has room for 104 bytes
        self.addCleanup(shutil.rmtree, tmp)
        set_env(self, HERDR_SOCKET_PATH=os.path.join(tmp, "h.sock"))
        left = OnTheRail.split("down", 0.7, OnTheRail.pane("w1:p5", "sidebar"), OnTheRail.pane("w1:p7", "terminal"))
        fake = FakeHerdrSocket(os.path.join(tmp, "h.sock"),
                               {"w1:t2": (left, False), "w9:t1": (OnTheRail.pane("w9:p1", "codex"), False)})
        self.addCleanup(fake.server.close)
        event = {"data": {"pane": {"pane_id": "w9:p1", "tab_id": "w9:t1", "label": "codex"},
                          "previous_tab_id": "w1:t2", "created_workspace": {"workspace_id": "w9"}}}
        wide = column.split_share(self.state, "w9:p1")         # as wide as a new tab's column
        self.assertEqual(panes.moved(fake.cli, event, self.state), "followed")
        self.assertEqual(labels(fake.tabs["w9:t1"][0]), ("right", wide, "codex", ("down", 0.7, "sidebar", "terminal")))
        self.assertNotIn("w1:t2", fake.tabs)                    # emptied, the tab goes
        self.assertNotIn("w1:t2", panels.load(self.state))      # and its panes on their way are no closed agent's

    def test_from_the_command_line_herdrs_event_moves_the_column(self):
        # herdr's pane.moved runs panes.py --moved, the event in HERDR_PLUGIN_EVENT_JSON
        bin_dir, log = os.path.join(self.state, "bin"), os.path.join(self.state, "herdr.log")
        listed = json.dumps({"result": {"panes": self.panes}})
        stubs(bin_dir, {"herdr": "#!/bin/sh\n"
                                 f"printf '%s\\n' \"$*\" >> '{log}'\n"
                                 f"case \"$1 $2\" in\n  'pane list') echo '{listed}' ;;\n"
                                 "  *) echo '{\"result\": {}}' ;;\nesac\n"})
        event = {"event": "pane.moved", "data": {"pane": {"pane_id": "w9:p1", "tab_id": "w9:t1", "label": "codex"},
                                                 "previous_tab_id": "w1:t2", "created_tab": {"tab_id": "w9:t1"}}}
        done = subprocess.run([sys.executable, panes.__file__, "--moved"], timeout=30, capture_output=True,
                              env={"PATH": "/usr/bin:/bin", "HERDR_BIN_PATH": os.path.join(bin_dir, "herdr"),
                                   "HERDR_PLUGIN_STATE_DIR": self.state, "HOME": self.state,
                                   "HERDR_PLUGIN_EVENT_JSON": json.dumps(event)})
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(log) as f:
            calls = f.read().splitlines()
        self.assertIn("pane move w1:p5 --tab w9:t1 --target-pane w9:p1 --split right --ratio 0.75 --no-focus", calls)


class Shells(unittest.TestCase):
    def test_a_shell_alone_is_only_a_shell(self):
        for names in (["-zsh"], ["C:\\Program Files\\PowerShell\\7\\pwsh.exe"], ["powershell.exe"], ["bash", "sh"]):
            self.assertTrue(panes.only_shells([{"name": n} for n in names]), names)

    def test_a_program_in_the_foreground_is_not(self):
        self.assertFalse(panes.only_shells([{"name": "pwsh.exe"}, {"name": "node.exe"}]))
        self.assertFalse(panes.only_shells([]))

    def test_program_names_are_plain(self):
        self.assertEqual(panes.program_names([{"name": "C:\\Tools\\Node.EXE"}, {"name": "-zsh"}]), ["node", "zsh"])

    def test_a_folder_tells_a_windows_machine(self):
        set_attrs(self, os, name="posix")
        self.assertTrue(panes.on_windows("C:\\Users\\dev\\app"))
        self.assertTrue(panes.on_windows("D:/projects"))
        self.assertFalse(panes.on_windows("/home/dev/app"))
        self.assertFalse(panes.on_windows(None))


class NewTab(unittest.TestCase):
    """herdr's tab.created: a new tab gets the right column on every platform, but for the new button's workspace
    while Spaces' folder picker is open (herdr-fold.spaces' tests cover the picker)."""

    def setUp(self):
        self.columns, self.waited, self.label = [], [], "app"
        self.cwd, self.shell, self.named = "/work/app", "zsh", None
        set_attrs(self, panes, build=lambda call, pane, cwd, state_dir: self.columns.append((pane, cwd, state_dir)))
        set_attrs(self, os, name="posix")

    def herdr(self, *args):
        if args[:2] == ("workspace", "list"):
            return {"workspaces": [{"workspace_id": "w2", "label": self.label, "tab_count": 1, "pane_count": 1}]}
        if args[:2] == ("pane", "list"):
            return {"panes": [{"pane_id": "w2:p1", "tab_id": "w2:t1", "label": self.named, "cwd": self.cwd}]}
        if args[:2] == ("pane", "process-info"):
            return {"process_info": {"foreground_processes": [{"name": self.shell}] if self.shell else []}}
        return {}

    def new_tab(self):
        panes.new_tab(self.herdr, {"data": {"tab": {"tab_id": "w2:t1"}}}, "/state", self.waited.append)

    def test_a_new_tab_gets_the_column(self):
        self.new_tab()
        self.assertEqual(self.columns, [("w2:p1", "/work/app", "/state")])
        self.assertEqual(self.waited, [panes.NEW_TAB])                  # looked at once a builder has had its turn

    def test_a_shell_slow_to_start_is_waited_for(self):
        # a busy machine: the shell not in the pane yet when herdr-fold first looks
        starts, original = iter([None, None, "zsh"]), self.herdr

        def herdr(*args):
            if args[:2] == ("pane", "process-info"):
                self.shell = next(starts)
            return original(*args)
        panes.new_tab(herdr, {"data": {"tab": {"tab_id": "w2:t1"}}}, "/state", self.waited.append)
        self.assertEqual(self.columns, [("w2:p1", "/work/app", "/state")])
        self.assertEqual(self.waited, [panes.NEW_TAB, panes.NEW_SHELL[0], panes.NEW_SHELL[0]])

    def test_a_shell_that_never_starts_is_given_up_on(self):
        self.shell = None
        self.new_tab()
        self.assertEqual(self.columns, [])
        self.assertEqual(len(self.waited), 1 + panes.NEW_SHELL[1] + 1)

    def test_a_new_tab_on_windows_gets_the_column_too(self):
        os.name, self.cwd, self.shell = "nt", "C:\\Users\\dev\\app", "pwsh.exe"
        self.new_tab()
        self.assertEqual(self.columns, [("w2:p1", "C:\\Users\\dev\\app", "/state")])

    def test_a_tab_a_builder_named_or_runs_in_is_left_alone(self):
        # the sidebar's preview or an issue's tab: its pane named first, or a program already in it
        self.named = "preview"
        self.new_tab()
        self.named, self.shell = None, "less"
        self.new_tab()
        self.assertEqual(self.columns, [])

    def test_the_new_buttons_workspace_is_left_to_the_folder_picker(self):
        # Spaces names it PLACEHOLDER, builds the chosen folder's workspace, then closes this one
        self.label = panes.PLACEHOLDER
        self.new_tab()
        self.assertEqual(self.columns, [])


class Shown(unittest.TestCase):
    """The left rail, herdr's own bar folded: in the tab in front at the fold, in the others once they are shown."""

    def setUp(self):
        self.known, self.brought, self.calls = {"w1:t1": {"sidebar"}}, [], []
        self.listed = [{"pane_id": "w1:p1", "tab_id": "w1:t1", "focused": True}]
        set_attrs(self, panes, bring=lambda call, tab, kinds, state_dir: self.brought.append((tab, kinds)))
        set_attrs(self, panes.leftbar, on=lambda: True)
        set_attrs(self, panes.panels, load=lambda state_dir: self.known,
                  open_beside=lambda entry, beside, cwd: self.calls.append(f"{entry} beside {beside}"),
                  forget=lambda state_dir, kind: self.calls.append(f"forget {kind}"))

    def herdr(self, *args):
        self.calls.append(" ".join(args))
        return {"panes": self.listed} if args[:2] == ("pane", "list") else {
            "process_info": {"foreground_processes": [{"name": "zsh"}]}}

    def test_a_tab_come_to_the_front_gets_it_once(self):
        panes.shown(self.herdr, "/state")
        self.known["w1:t1"].add("spaces")                       # there, or closed by hand since
        panes.shown(self.herdr, "/state")
        self.assertEqual(self.brought, [("w1:t1", {"spaces"})])

    def test_a_tab_not_noted_yet_is_left_to_what_lays_it_out_but_not_at_the_fold(self):
        self.known = {}
        panes.shown(self.herdr, "/state")
        self.assertEqual(self.brought, [])
        panes.left_bars(self.herdr, "/state")
        self.assertEqual(self.brought, [("w1:t1", {"spaces"})])

    def test_with_herdrs_own_bar_open_each_is_closed_and_comes_again_with_the_next_fold(self):
        panes.leftbar.on = lambda: False
        panes.shown(self.herdr, "/state")
        self.assertEqual((self.calls, self.brought), ([], []))
        self.listed += [{"pane_id": f"w{n}:p9", "tab_id": f"w{n}:t1", "label": "spaces"} for n in (1, 2)]
        panes.left_bars(self.herdr, "/state")
        self.assertEqual(self.calls, ["pane list", "forget spaces", "pane close w1:p9", "pane close w2:p9"])

    def test_at_herdrs_start_its_program_takes_the_place_of_the_empty_shell(self):
        self.known["w1:t1"].add("spaces")
        self.listed.append({"pane_id": "w1:p9", "tab_id": "w1:t1", "label": "spaces"})
        panes.left_bars(self.herdr, "/state")
        self.assertEqual([call for call in self.calls if not call.startswith(("pane list", "pane process-info"))],
                         ["spaces beside w1:p9", "pane close w1:p9"])


class Refill(unittest.TestCase):
    """The agent's pane of the tab in front closed: an empty terminal in its place, so the left bar and the right column
    stay as they are, wherever they stand."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir="/tmp")             # a short path: a socket's name has room for 104 bytes
        self.addCleanup(shutil.rmtree, self.tmp)
        self.state = os.path.join(self.tmp, "state")
        set_env(self, HERDR_SOCKET_PATH=os.path.join(self.tmp, "h.sock"), HOME=self.tmp)
        self.fake = FakeHerdrSocket(os.path.join(self.tmp, "h.sock"), {})
        self.addCleanup(self.fake.server.close)
        panels.note(self.state, {"w1:t1": set(panels.ALL)})

    def refill(self, root, keys):
        """ROOT the tab in front's, KEYS the pane its closed agent's keys went to; the tab then, the new terminal in it
        as None, and whether that has the keys."""
        self.fake.tabs, self.fake.keys = {"w1:t1": [root, False]}, keys
        made = panes.refill(self.fake.cli, self.state)
        return labels(self.fake.tabs["w1:t1"][0]), made is not None and self.fake.keys == made

    def test_it_goes_between_the_left_bar_and_the_right_column(self):
        pane, split = OnTheRail.pane, OnTheRail.split
        side = split("down", 0.7, pane("w1:p2", "sidebar"), pane("w1:p3", "terminal"))
        bar = panes.leftbar.wanted(panes.leftbar.kept(self.state), 120) / 120       # its cells of the 120 it stands in
        self.assertEqual(self.refill(split("right", 0.6, pane("w1:p0", "spaces"), side), "w1:p0"), (
            ("right", 0.6, ("right", round(bar, 4), "spaces", None), ("down", 0.7, "sidebar", "terminal")), True))

    def test_on_the_docks_rail_it_goes_above_the_terminal(self):
        column.keep(self.state, {"rail": True})
        pane, split = OnTheRail.pane, OnTheRail.split
        left = split("right", 0.2, pane("w1:p0", "spaces"), pane("w1:p3", "terminal"))
        self.assertEqual(self.refill(split("right", 0.9, left, pane("w1:p2", "sidebar")), "w1:p3"),
                         (("right", 0.9, ("right", 0.2, "spaces", ("down", 0.9, None, "terminal")), "sidebar"), True))

    def test_with_no_left_bar_it_goes_left_of_the_whole_right_column(self):
        pane, split = OnTheRail.pane, OnTheRail.split
        alone = pane("w1:p2", "sidebar")
        self.fake.tabs = {"w1:t1": [alone, False]}
        wide = float(f"{column.split_share(self.state, 'w1:p2'):.4g}")          # as wide as a new tab's column
        self.assertEqual(self.refill(dict(alone), "w1:p2"), (("right", wide, None, "sidebar"), True))
        self.assertEqual(self.refill(split("down", 0.7, alone, pane("w1:p3", "terminal")), "w1:p2"),
                         (("right", wide, None, ("down", 0.7, "sidebar", "terminal")), True))

    def test_a_tab_with_another_pane_one_behind_and_one_not_noted_are_left_alone(self):
        pane, split = OnTheRail.pane, OnTheRail.split
        whole = split("right", 0.3, pane("w1:p0", "spaces"), pane("w1:p1", "claude"))
        self.assertEqual(self.refill(whole, "w1:p0"), (labels(whole), False))
        self.assertEqual(self.refill(pane("w1:p0", "spaces"), None), ("spaces", False))         # not in front
        panels.note(self.state, {}, tabs=set())                                 # a terminal passing through a tab
        self.assertEqual(self.refill(pane("w1:p3", "terminal"), "w1:p3"), ("terminal", False))


class Leave(unittest.TestCase):
    """A tab opened for one program (an editor, gh's prompts, a sign-in): it closes with it, the plugin's panes too, so
    no empty terminal is put in its place."""

    def leave(self, *found, pane="w1:p9"):
        """Whether the tab closed, with herdr's panes FOUND ((id, tab, label)); what was asked of herdr after them."""
        calls = []

        def call(*args):
            calls.append(" ".join(args))
            return {"panes": [{"pane_id": one, "tab_id": tab, "workspace_id": tab.split(":")[0], "label": label}
                              for one, tab, label in found]} if args[:2] == ("pane", "list") else {}
        return panes.leave(call, pane), [one for one in calls if one != "pane list"]

    MAIN = ("w1:p1", "w1:t1", "claude")
    EDITOR = ("w1:p9", "w1:t3", "edit")
    PLUGINS = (("w1:p5", "w1:t3", "spaces"), ("w1:p6", "w1:t3", "sidebar"), ("w1:p7", "w1:t3", "terminal"))

    def test_the_tab_closes_with_its_program_whichever_of_the_plugins_panes_are_there(self):
        for beside in ((), self.PLUGINS[:1], self.PLUGINS):
            self.assertEqual(self.leave(self.MAIN, self.EDITOR, *beside), (True, ["tab close w1:t3"]), beside)

    def test_a_pane_of_the_users_own_keeps_the_tab(self):
        for label in ("build", None):
            found = (self.MAIN, self.EDITOR, *self.PLUGINS, ("w1:p8", "w1:t3", label))
            self.assertEqual(self.leave(*found), (False, []))

    def test_the_spaces_last_tab_stays_as_herdr_ends_a_space_with_it(self):
        self.assertEqual(self.leave(("w2:p1", "w2:t1", "claude"), self.EDITOR, *self.PLUGINS), (False, []))

    def test_a_pane_herdr_no_longer_knows_and_a_herdr_that_refuses_close_nothing(self):
        self.assertEqual(self.leave(self.MAIN, self.EDITOR, pane="w1:p0"), (False, []))
        self.assertFalse(panes.leave(mock.Mock(side_effect=RuntimeError("no")), "w1:p9"))


class Steady(unittest.TestCase):
    """At herdr's start a pane is decided about only once it stays the same: herdr is still resuming chats."""

    def setUp(self):
        set_attrs(self, panes, POLL=0)

    def watch(self, states, starting, pane=None):
        """when_steady over one pane whose foreground programs are STATES, one per look (the last one stays); what
        was done to it."""
        pane, states, acted = pane or {"pane_id": "w1:p1"}, list(states), []

        def herdr(*args):
            names = states.pop(0) if len(states) > 1 else states[0]
            return {"process_info": {"foreground_processes": [{"name": n} for n in names.split(",") if n]}}
        panes.when_steady(herdr, starting, lambda: [(pane, "sidebar")], lambda *done: acted.append(done))
        return acted

    def test_a_shell_is_acted_on_at_once_without_herdr_starting(self):
        self.assertEqual(self.watch(["zsh"], False), [({"pane_id": "w1:p1"}, "sidebar")])
        self.assertEqual(self.watch(["Python"], False), [])                    # running already: left as it is

    def test_at_herdrs_start_a_pane_is_acted_on_once_steady(self):
        self.assertEqual(len(self.watch(["", "claude", "zsh", "zsh", "zsh"], True)), 1)
        self.assertEqual(self.watch(["zsh", "Python"], True), [])              # the sidebar came back by itself

    def test_the_pane_that_took_ones_place_is_not_acted_on_again_while_its_shell_starts(self):
        listed, acted = ["w1:p1"], []

        def act(pane, what):
            acted.append(pane["pane_id"])
            listed[:] = ["w1:p9"]
            return "w1:p9"
        look = lambda: [({"pane_id": one}, "sidebar") for one in [*listed, "w1:p5"]]  # noqa: E731
        busy = iter(["zsh", "claude"] * 4 + ["zsh"] * 40)               # p5 keeps herdr's start going meanwhile
        panes.when_steady(lambda *args: {"process_info": {"foreground_processes": [
            {"name": next(busy) if args[3] == "w1:p5" else "zsh"}]}}, True, look, act)
        self.assertEqual(acted[:1] + sorted(set(acted[1:])), ["w1:p1", "w1:p5"])

    def test_a_pane_herdr_may_still_resume_a_chat_in_is_waited_for(self):
        set_attrs(self, panes, STARTUP_LIMIT=0)
        self.assertEqual(self.watch(["zsh"], True, {"pane_id": "w1:p1", "agent_session": "s1"}), [])


class RestoreAll(unittest.TestCase):
    """restore_all (fake herdr): only the dock's panes, beside agents named by `herdr agent start` (a pane's own name
    does not count): missing columns and their programs rebuilt, a pane closed by hand left closed."""

    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)
        set_attrs(self, panes, POLL=0)

    def restore(self, found, agents=None, cwd=None, starting=False, space="app", scope=""):
        """FOUND: (tab, label, foreground programs, comma-separated) per pane of workspace w1, all in folder CWD;
        AGENTS: {pane: name or None}, the agents herdr reports (a name: one started so); SPACE: the workspace's
        name; SCOPE: a connected machine's. herdr's calls; what it said is in self.said."""
        calls, agents = [], agents or {}
        listed = [{"pane_id": f"w1:p{n}", "tab_id": tab, "label": label, **({"cwd": cwd} if cwd else {})}
                  for n, (tab, label, _) in enumerate(found, 1)]
        programs = {f"w1:p{n}": program for n, (_, _, program) in enumerate(found, 1)}

        def herdr(*args):
            calls.append(args)
            if args[:2] == ("workspace", "list"):
                return {"workspaces": [{"workspace_id": "w1", "label": space}]}
            if args[:2] == ("pane", "list"):
                return {"panes": listed}
            if args[:2] == ("agent", "list"):
                return {"agents": [{"pane_id": p, "agent": "claude", **({"name": n} if n else {})}
                                   for p, n in agents.items()]}
            if args[:2] == ("pane", "process-info"):
                return {"process_info": {"foreground_processes": [{"name": n} for n in programs[args[3]].split(",")]}}
            if args[:2] == ("pane", "split"):
                return {"pane": {"pane_id": f"new{len(calls)}"}}
            if args[:2] == ("pane", "close"):
                listed[:] = [p for p in listed if p["pane_id"] != args[2]]
            return {}
        self.said = []
        panes.restore_all(herdr, self.state, scope=scope, starting=starting, say=lambda *told: self.said.append(told))
        return calls

    def splits_of(self, calls):
        """Where the right columns were built: beside a pane of the tab."""
        return [c[3] for c in calls if c[:2] == ("pane", "split") and "right" in c and not c[3].startswith("new")]

    def changes(self, calls):
        return [c for c in calls if c[:2] not in (("workspace", "list"), ("pane", "list"), ("agent", "list"),
                                                  ("pane", "process-info"), ("pane", "get"))]

    def sidebars_made(self, calls):
        """The new sidebar panes: split off, then named "sidebar"."""
        return [c[2] for c in calls if c[:2] == ("pane", "rename") and c[3] == "sidebar" and c[2].startswith("new")]

    def test_a_started_agent_alone_in_its_tab_gets_the_column(self):
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t2", "", "zsh")], agents={"w1:p1": "app"})
        self.assertEqual(self.splits_of(calls), ["w1:p1"])
        self.assertEqual(self.said, [("ok", "column_next_to", "app", "claude")])

    def test_a_started_agent_by_herdrs_record_not_by_the_pane_name(self):
        calls = self.restore([("w1:t1", "Colors of fruits", "claude"), ("w1:t2", "", "zsh")], agents={"w1:p1": "app"})
        self.assertEqual(self.splits_of(calls), ["w1:p1"])

    def test_a_users_own_agent_alone_gets_no_column(self):
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t2", "", "zsh")], agents={"w1:p1": None})
        self.assertEqual(self.changes(calls), [])

    def test_an_agents_pane_is_left_to_its_agent(self):
        # herdr-fold's Spaces starts it again (restore_panes.py); the dock never types into it
        calls = self.restore([("w1:t1", "claude", "zsh"), ("w1:t1", "sidebar", "Python"),
                              ("w1:t1", "terminal", "zsh")], agents={"w1:p1": "app-claude"})
        self.assertEqual(self.changes(calls), [])

    def test_a_sidebar_running_another_program_keeps_its_tab_as_it_is(self):
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "herdr-sidebar"),
                              ("w1:t1", "terminal", "zsh")], agents={"w1:p1": "app"})
        self.assertEqual([c for c in calls if c[:2] in (("pane", "close"), ("pane", "split"))], [])

    def test_a_fresh_herdrs_only_shell_gets_the_column(self):
        # herdr makes its very first workspace before the plugins start, so the new-tab event never reaches it
        self.assertEqual(self.splits_of(self.restore([("w1:t1", "", "zsh")])), ["w1:p1"])
        self.assertEqual(self.said, [("ok", "done", "app", "column")])

    def test_a_users_own_shell_tabs_get_no_column(self):
        self.assertEqual(self.changes(self.restore([("w1:t1", "", "zsh"), ("w1:t2", "", "zsh")])), [])

    def test_a_tab_with_its_column_is_left_alone(self):
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "Python"),
                              ("w1:t1", "terminal", "zsh")], agents={"w1:p1": "app"})
        self.assertEqual(self.splits_of(calls), [])

    def test_a_pane_already_running_is_not_told_of(self):
        # nothing was done to it, and what program runs there is none of the user's business
        self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "Python"), ("w1:t1", "terminal", "zsh")],
                     agents={"w1:p1": "app"})
        self.assertEqual(self.said, [])

    def test_a_lone_other_program_is_left_alone(self):
        # e.g. the sidebar's file preview tab
        self.assertEqual(self.splits_of(self.restore([("w1:t2", "", "less")])), [])

    def test_an_empty_sidebar_runs_the_sidebar_again(self):
        # herdr brings a plain pane back as a shell after a restart
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "zsh"),
                              ("w1:t1", "terminal", "zsh")], agents={"w1:p1": "app"})
        self.assertEqual(self.changes(calls), [("pane", "run", "w1:p2", panes.sidebar_command())])
        self.assertEqual(self.said, [("ok", "done", "app", "sidebar")])

    def test_a_missing_terminal_is_added_under_the_sidebar(self):
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "Python")], agents={"w1:p1": "app"})
        splits = [c for c in calls if c[:2] == ("pane", "split")]
        self.assertEqual([(c[3], c[5]) for c in splits], [("w1:p2", "down")])
        self.assertIn("terminal", [c[3] for c in calls if c[:2] == ("pane", "rename")])
        self.assertEqual(self.said, [("ok", "terminal_added", "app")])

    def test_a_terminal_whose_sidebar_is_gone_gets_it_back_above(self):
        # e.g. closed by hand: the terminal keeps what runs in it, a new sidebar goes on top
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "terminal", "zsh")], agents={"w1:p1": "app"})
        split = [c for c in calls if c[:2] == ("pane", "split")]
        self.assertEqual([(c[3], "down" in c) for c in split], [("w1:p2", True)])
        new = f"new{calls.index(split[0]) + 1}"
        self.assertIn(("pane", "swap", "--source-pane", new, "--target-pane", "w1:p2"), calls)
        self.assertIn(("pane", "rename", new, "sidebar"), calls)
        self.assertEqual([c[2] for c in calls if c[:2] == ("pane", "run")], [new])
        self.assertEqual(self.said, [("ok", "sidebar_back", "app")])

    def closed_by_hand(self):
        """The tab w1:t1 has had every pane: one missing now was closed by hand."""
        panels.note(self.state, {"w1:t1": set(panels.KINDS)})

    def test_a_sidebar_closed_by_hand_stays_closed(self):
        self.closed_by_hand()
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "terminal", "zsh")], agents={"w1:p1": "app"})
        self.assertEqual(self.sidebars_made(calls), [])

    def test_a_terminal_closed_by_hand_stays_closed(self):
        self.closed_by_hand()
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "Python")], agents={"w1:p1": "app"})
        self.assertNotIn("terminal", [c[3] for c in calls if c[:2] == ("pane", "rename")])

    def test_an_agent_whose_panes_were_all_closed_by_hand_gets_none_back(self):
        self.closed_by_hand()
        self.assertEqual(self.splits_of(self.restore([("w1:t1", "claude", "claude")], agents={"w1:p1": "app"})), [])

    def test_what_each_tab_has_is_kept(self):
        self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "Python"), ("w1:t1", "terminal", "zsh")],
                     agents={"w1:p1": "app"})
        self.assertEqual(panels.had(self.state, "w1:t1"), set(panels.KINDS))

    def test_a_sidebar_on_windows_is_not_typed_into(self):
        # herdr on Windows names only the shell for a program that is not an agent: the sidebar may be running
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "pwsh"),
                              ("w1:t1", "terminal", "pwsh")], agents={"w1:p1": "app"}, cwd="C:\\Users\\dev\\app")
        self.assertEqual([c for c in calls if c[:2] == ("pane", "run")], [])

    def test_a_sidebar_on_windows_starts_when_herdr_starts(self):
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "sidebar", "pwsh"),
                              ("w1:t1", "terminal", "pwsh")], agents={"w1:p1": "app"}, cwd="C:\\Users\\dev\\app",
                             starting=True)
        self.assertEqual([c[2] for c in calls if c[:2] == ("pane", "run")], ["w1:p2"])

    def closed(self, calls):
        return [c[2] for c in calls if c[:2] == ("pane", "close")]

    def test_an_earlier_versions_chat_column_closes_in_every_tab(self):
        # 0.3.0's column: its sidebar restarted into this version (--conversations its folder), or the shell it left
        calls = self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "conversations", "Python"),
                              ("w1:t1", "sidebar", "Python"), ("w1:t1", "terminal", "zsh"),
                              ("w1:t2", "claude", "claude"), ("w1:t2", "conversations", "zsh"),
                              ("w1:t2", "sidebar", "Python"), ("w1:t2", "terminal", "zsh")],
                             agents={"w1:p1": "app", "w1:p5": "app-2"})
        self.assertEqual(self.closed(calls), ["w1:p2", "w1:p6"])
        self.assertEqual(self.said, [("ok", "column_gone", "app")])

    def test_at_herdrs_start_and_on_a_machine_it_closes_too(self):
        found = [("w1:t1", "claude", "claude"), ("w1:t1", "conversations", "zsh"), ("w1:t1", "sidebar", "Python"),
                 ("w1:t1", "terminal", "zsh")]
        self.assertEqual(self.closed(self.restore(found, agents={"w1:p1": "app"}, starting=True)), ["w1:p2"])
        self.assertEqual(self.closed(self.restore(found, agents={"w1:p1": "app"}, scope="lab")), ["w1:p2"])

    def test_an_agents_pane_someone_named_so_stays(self):
        calls = self.restore([("w1:t1", "conversations", "claude"), ("w1:t2", "conversations", "vim")])
        self.assertEqual(self.closed(calls), [])
        self.assertEqual(self.said, [])

    def test_the_right_column_gets_back_its_width_before_its_sidebar_takes_the_room_as_dragged(self):
        tmp = tempfile.mkdtemp(dir="/tmp")                      # a socket's name has room for 104 bytes
        self.addCleanup(shutil.rmtree, tmp)
        set_env(self, HERDR_SOCKET_PATH=os.path.join(tmp, "h.sock"))
        # herdr gave the closed column's room to the right column: 80 of the tab's 200 cells
        right = OnTheRail.split("down", 0.5, OnTheRail.pane("w1:p3", "sidebar"), OnTheRail.pane("w1:p4", "terminal"))
        tab = OnTheRail.split("right", 0.6, OnTheRail.pane("w1:p1", "claude"), right)
        fake = FakeHerdrSocket(os.path.join(tmp, "h.sock"), {"w1:t1": (tab, False)})
        self.addCleanup(fake.server.close)
        self.restore([("w1:t1", "claude", "claude"), ("w1:t1", "conversations", "Python"),
                      ("w1:t1", "sidebar", "Python"), ("w1:t1", "terminal", "zsh")], agents={"w1:p1": "app"})
        tab = column.read("w1:p3")
        self.assertEqual(column.cells(tab)[1], column.room(self.state, tab))

    def test_the_chats_an_earlier_version_archived_stay_archived_and_its_files_go(self):
        with open(os.path.join(self.state, "conversations.json"), "w") as f:
            json.dump({"archived": ["claude:a1", "codex:b2"], "collapsed": True, "width": 34}, f)
        with open(os.path.join(self.state, "conversation-index.json"), "w") as f:
            json.dump({"version": 2}, f)
        with open(os.path.join(self.state, ".conversations.json.x1.tmp"), "w") as f:      # a write cut short
            f.write("{")
        chats.archive(self.state, {"claude:c3"})
        self.restore([("w1:t1", "", "zsh"), ("w1:t2", "", "zsh")], scope="lab")      # a machine's: this Mac's stay
        self.assertTrue(os.path.isfile(os.path.join(self.state, "conversations.json")))
        self.restore([("w1:t1", "", "zsh"), ("w1:t2", "", "zsh")])
        self.assertEqual(chats.archived(self.state), {"claude:a1", "codex:b2", "claude:c3"})
        self.assertFalse([name for name in os.listdir(self.state) if "conversation" in name])

    def test_an_install_from_after_writes_no_chats_file(self):
        self.restore([("w1:t1", "", "zsh"), ("w1:t2", "", "zsh")])
        self.assertNotIn(chats.SETTINGS, os.listdir(self.state))


if __name__ == "__main__":
    unittest.main()
