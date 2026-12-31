"""Tests for the sidebar plugin's panels.py: the panes each tab has had (so a pane closed by hand stays closed) and
bringing a pane back. herdr is a recorder."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from support import SRC, at_once, set_attrs

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import panels  # noqa: E402


class Herdr:
    def __init__(self):
        self.calls, self.made = [], 0

    def __call__(self, *args):
        self.calls.append(" ".join(args))
        if args[:2] == ("pane", "list"):
            return {"panes": getattr(self, "listed", [])}
        if args[:2] == ("pane", "split"):
            self.made += 1
            return {"pane": {"pane_id": f"new{self.made}"}}
        return {}


class Record(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)

    def test_two_tabs_noting_at_once_are_both_kept(self):
        at_once(panels.statefile, lambda: panels.note(self.state, {"w1:t1": {"sidebar"}}),
                lambda: panels.note(self.state, {"w1:t2": {"terminal"}}))
        self.assertEqual((panels.had(self.state, "w1:t1"), panels.had(self.state, "w1:t2")),
                         ({"sidebar"}, {"terminal"}))

    def test_what_a_tab_has_had_is_kept_and_a_pane_gone_from_it_was_closed(self):
        panels.note(self.state, {"w1:t1": {"sidebar", "terminal"}, "w1:t2": {"claude"}})
        self.assertEqual(panels.had(self.state, "w1:t1"), {"sidebar", "terminal"})
        self.assertEqual(panels.load(self.state)["w1:t2"], set())               # none of the plugin's: known, with none
        self.assertEqual(panels.closed(self.state, "w1:t1", {"sidebar"}), {"terminal"})

    def test_a_kind_an_older_version_kept_is_not_taken(self):
        # the Chats column, before it was a panel of the sidebar: never brought back, gone on the next note
        with open(os.path.join(self.state, panels.FILE), "w") as f:
            json.dump({"w1:t1": ["chats", "sidebar"]}, f)
        self.assertEqual(panels.had(self.state, "w1:t1"), {"sidebar"})
        panels.note(self.state, {"w1:t2": {"terminal"}})
        with open(os.path.join(self.state, panels.FILE)) as f:
            self.assertEqual(json.load(f), {"w1:t1": ["sidebar"], "w1:t2": ["terminal"]})

    def test_a_machines_tabs_are_kept_apart_and_the_tabs_gone_forgotten(self):
        panels.note(self.state, {"w1:t1": {"sidebar"}})
        panels.note(self.state, {"w1:t1": {"terminal"}}, "box")
        self.assertEqual((panels.had(self.state, "w1:t1"), panels.had(self.state, "w1:t1", "box")),
                         ({"sidebar"}, {"terminal"}))
        panels.note(self.state, {}, "box", tabs=set())                          # the machine's tab is gone
        self.assertEqual((panels.had(self.state, "w1:t1"), panels.had(self.state, "w1:t1", "box")),
                         ({"sidebar"}, set()))

    def test_the_kinds_each_tab_has_now(self):
        listed = [{"pane_id": "p1", "tab_id": "t1", "label": "claude"},
                  {"pane_id": "p2", "tab_id": "t1", "label": "sidebar"},
                  {"pane_id": "p3", "tab_id": "t2"}]
        self.assertEqual(panels.present(listed), {"t1": {"sidebar"}, "t2": set()})


class Menu(unittest.TestCase):
    def test_each_other_pane_closed_or_shown_back_in_screen_order(self):
        set_attrs(self, panels.leftbar, on=lambda: False)
        every = {"sidebar", "terminal"}
        self.assertEqual(panels.menu(every), ["Close terminal"])
        self.assertEqual(panels.menu({"sidebar"}), ["Show terminal", "Restore panels"])
        self.assertEqual(panels.chosen("Close terminal", every), ("close", "terminal"))
        self.assertEqual(panels.chosen("Restore panels", {"sidebar"}), ("show", {"terminal"}))
        self.assertIsNone(panels.chosen("Copy chat", every))

    def test_a_pane_closes_as_by_hand(self):
        herdr = Herdr()
        herdr.listed = [{"pane_id": "w1:p3", "tab_id": "w1:t1", "label": "terminal"},
                        {"pane_id": "w2:p3", "tab_id": "w2:t1", "label": "terminal"}]
        panels.close(herdr, "w1:t1", "terminal")
        self.assertEqual(herdr.calls[-1], "pane close w1:p3")


class Bring(unittest.TestCase):
    def test_the_sidebar_back_above_the_terminal_which_keeps_running(self):
        herdr = Herdr()
        self.assertEqual(panels.show_sidebar(herdr, "w1:p3", "/repo", "sidebar.sh"), "new1")
        self.assertEqual(herdr.calls, ["pane split --pane w1:p3 --direction down --ratio 0.5 --cwd /repo --no-focus",
                                       "pane rename new1 sidebar", "pane swap --source-pane new1 --target-pane w1:p3",
                                       "pane run new1 sidebar.sh"])

    def test_a_terminal_back_under_the_sidebar(self):
        herdr = Herdr()
        panels.show_terminal(herdr, "w1:p2", None)
        self.assertEqual(herdr.calls, ["pane split --pane w1:p2 --direction down --ratio 0.5 --no-focus",
                                       "pane rename new1 terminal"])

    def test_the_right_column_back_beside_a_pane(self):
        herdr = Herdr()
        self.assertEqual(panels.show_column(herdr, "w1:p4", "/repo", "sidebar.sh", 0.4737), "new1")
        self.assertEqual(herdr.calls[0], "pane split --pane w1:p4 --direction right --ratio 0.4737 --cwd /repo "
                                         "--no-focus")
        self.assertIn("pane rename new2 terminal", herdr.calls)
        self.assertEqual(herdr.calls[-1], "pane run new1 sidebar.sh")               # once all is in place


class Started(unittest.TestCase):
    """The sidebar's pane opened by herdr with its program in it, through the user's own shell: no line typed."""

    def put(self, refused=(), shell="/bin/zsh"):
        """put_sidebar() left of nothing yet, REFUSED the methods herdr refuses: what was asked on its socket, and by
        its command line with SETTLE's own mark; the pane."""
        asked, herdr = [], Herdr()
        answers = {"layout.export": {"layout": {"tab_id": "w1:t1", "root": {
                       "type": "split", "direction": "right", "first": {"type": "pane", "pane_id": "w1:p0"},
                       "second": {"type": "pane", "pane_id": "w1:p1"}}}},
                   "plugin.pane.open": {"plugin_pane": {"pane": {"pane_id": "w1:p9"}}}}

        def call(method, params):
            asked.append((method, params))
            if method in refused:
                raise OSError("refused")
            return answers.get(method, {})
        set_attrs(self, panels.column, call=call)
        made = panels.put_sidebar(herdr, "w1:p1", "right", 0.75, "/repo", "bash ~/sidebar.sh", shell,
                                  lambda side: herdr("settled", side))
        return asked, herdr.calls, made

    def test_the_users_shell_reads_its_files_runs_it_and_stays_after_it(self):
        asked, typed, made = self.put()
        self.assertEqual((typed, made), (["settled w1:p9"], "w1:p9"))
        self.assertEqual([method for method, _ in asked], ["layout.export", "plugin.pane.open",
                                                           "layout.set_split_ratio"])
        opened = asked[1][1]
        self.assertEqual((opened["entrypoint"], opened["target_pane_id"], opened["direction"], opened["cwd"],
                          opened["focus"], opened["env"]["SHELL"]),
                         ("sidebar", "w1:p1", "right", "/repo", False, "/bin/zsh"))
        first, *then = opened["env"]["RUN"].split("; ")
        self.assertEqual(then, ["bash ~/sidebar.sh", "exec /bin/zsh -l"])
        self.assertEqual(first.split()[0], "unset")                     # a plugin's own: not the sidebar's, nor the
        self.assertLessEqual({"RUN", "HERDR_PLUGIN_ROOT", "HERDR_PLUGIN_STATE_DIR"}, set(first.split()))    # shell's
        self.assertEqual(asked[2][1], {"tab_id": "w1:t1", "path": [True], "ratio": 0.75})

    def test_with_no_shell_known_or_where_herdr_refuses_its_line_is_typed_once_all_is_in_place(self):
        typed = ["pane split --pane w1:p1 --direction right --ratio 0.75 --cwd /repo --no-focus",
                 "pane rename new1 sidebar", "settled new1", "pane run new1 bash ~/sidebar.sh"]
        self.assertEqual(self.put(shell=None), ([], typed, "new1"))
        self.assertEqual(self.put({"plugin.pane.open"})[1:], (typed, "new1"))
        self.assertEqual(self.put({"layout.set_split_ratio"})[1:], (["settled w1:p9"], "w1:p9"))    # never a second


class StartedInATab(unittest.TestCase):
    """A tab's one program, opened by herdr with it in it (open_tab()): the preview's pager, an editor, gh."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.hold, self.asked = os.path.join(self.tmp, "hold"), []
        os.makedirs(os.path.join(self.hold, "laying-out"))

    def open(self, run="true", shell="/bin/bash", refused=()):
        def call(method, params):
            self.asked.append((method, params))
            if method in refused:
                raise OSError("refused")
            return {"plugin_pane": {"pane": {"pane_id": "w1:p9", "tab_id": "w1:t3"}}}
        set_attrs(self, panels.column, call=call)
        return panels.open_tab("w1", "/repo", "preview: a.py", run, shell, self.hold, {"HERDR_FOLD_FILE": "/repo/a.py"})

    def test_herdr_makes_the_tab_with_the_program_in_it_and_it_is_named(self):
        self.assertEqual(self.open(), ("w1:p9", "w1:t3"))
        (method, opened), named = self.asked
        self.assertEqual((method, opened["entrypoint"], opened["placement"], opened["workspace_id"], opened["cwd"],
                          opened["focus"], opened["env"]["SHELL"], opened["env"]["HERDR_FOLD_FILE"]),
                         ("plugin.pane.open", "program", "tab", "w1", "/repo", False, "/bin/bash", "/repo/a.py"))
        self.assertEqual(named, ("tab.rename", {"tab_id": "w1:t3", "label": "preview: a.py"}))
        self.assertEqual(self.open(refused={"tab.rename"}), ("w1:p9", "w1:t3"))         # never a second tab

    def test_with_no_shell_known_or_where_herdr_refuses_the_line_is_to_be_typed(self):
        self.assertIsNone(self.open(shell=None))
        self.assertEqual(self.asked, [])
        self.assertIsNone(self.open(refused={"plugin.pane.open"}))

    def test_the_program_starts_once_the_tab_is_laid_out_and_tells_it(self):
        for shell in [path for path in ("/bin/bash", "/bin/zsh") if os.path.exists(path)]:
            os.makedirs(os.path.join(self.hold, "laying-out"), exist_ok=True)
            self.open(f"[ -d {self.hold} ] || echo started; exit", shell)
            ran = subprocess.Popen([shell, "-c", self.asked[-2][1]["env"]["RUN"]], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, text=True, env={"HOME": self.tmp, "PATH": "/usr/bin:/bin"})
            time.sleep(0.3)
            self.assertIsNone(ran.poll(), shell)
            os.rmdir(os.path.join(self.hold, "laying-out"))
            self.assertEqual(ran.communicate(timeout=10)[0], "started\n", shell)

    def test_with_nothing_to_wait_for_it_starts_at_once(self):
        shutil.rmtree(self.hold)                                    # the one that opened it waited no longer
        self.open("echo started; exit")
        ran = subprocess.run(["/bin/bash", "-c", self.asked[0][1]["env"]["RUN"]], stdin=subprocess.DEVNULL, timeout=2,
                             capture_output=True, text=True, env={"HOME": self.tmp, "PATH": "/usr/bin:/bin"})
        self.assertEqual(ran.stdout, "started\n")


class LeftRail(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)
        self.listed = [{"pane_id": "w1:p1", "tab_id": "w1:t1", "focused": True},
                       {"pane_id": "w2:p4", "tab_id": "w2:t1"}]
        self.asked, self.root, self.refused = [], {"type": "pane", "pane_id": "w1:p1"}, None
        answers = {"pane.list": lambda: {"panes": self.listed},
                   "plugin.pane.open": lambda: {"plugin_pane": {"pane": {"pane_id": "new1"}}},
                   "layout.export": lambda: {"layout": {"tab_id": "w1:t1", "root": self.root}}}

        def call(method, params):
            if method not in ("pane.list", "layout.export"):
                self.asked.append((method, *params.values()))
            if method == self.refused:
                raise OSError("no room")
            return answers.get(method, dict)()
        set_attrs(self, panels.column, call=call)
        set_attrs(self, panels.leftbar, on=lambda: True, share=lambda state_dir, pane: 0.125)
        self.made = [("plugin.pane.open", panels.PLUGIN, "spaces", "split", "w1:p1", "right", "/repo", {}, False),
                     ("layout.set_split_ratio", "w1:t1", 0.125, [])]

    def show(self, agent="w1:p1"):
        self.herdr = Herdr()
        return panels.show_left(self.herdr, agent, "/repo", self.state)

    def test_it_goes_left_of_the_agent_noted_as_the_tabs(self):
        self.assertTrue(self.show())
        self.assertEqual(self.asked, [*self.made, ("pane.swap", "w1:p1", "new1")])
        self.assertEqual(self.herdr.calls, [])                  # nothing typed into a shell: no line of code shows
        self.assertEqual(panels.load(self.state), {"w1:t1": {"spaces"}})

    def test_with_no_room_for_it_the_tab_stays_as_it_is(self):
        self.refused = "plugin.pane.open"
        self.assertFalse(self.show())
        self.assertEqual((self.asked, panels.load(self.state)), (self.made[:1], {}))

    def test_the_keys_stay_where_they_were(self):
        self.listed[0]["focused"] = False
        self.listed.append({"pane_id": "w1:p2", "tab_id": "w1:t1", "label": "sidebar", "focused": True})
        self.assertTrue(self.show())
        self.assertEqual(self.asked[-1], ("pane.focus", "w1:p2"))

    def test_never_in_a_tab_behind_nor_twice_nor_while_herdrs_own_bar_is_open(self):
        self.assertFalse(self.show("w2:p4"))                    # herdr would bring its tab to the front
        self.listed.append({"pane_id": "w1:p9", "tab_id": "w1:t1", "label": "spaces"})
        self.assertFalse(self.show())
        self.listed.pop()
        panels.leftbar.on = lambda: False
        self.assertFalse(self.show())
        self.assertEqual((self.asked, self.herdr.calls, panels.load(self.state)), ([], [], {}))

    def test_a_terminal_under_the_agent_goes_aside_for_it_and_back_as_high_as_it_was(self):
        self.root = {"type": "split", "direction": "down", "ratio": 0.7, "first": self.root,
                     "second": {"type": "pane", "pane_id": "w1:p3", "label": "terminal"}}
        self.assertTrue(self.show())
        self.assertEqual(self.herdr.calls, ["pane move w1:p3 --new-tab --no-focus",
                                            "pane move w1:p3 --tab w1:t1 --target-pane w1:p1 --split down --ratio 0.7 "
                                            "--no-focus"])


if __name__ == "__main__":
    unittest.main()
