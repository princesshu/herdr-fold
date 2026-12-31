"""Tests for Cmd+V in the TUI (src/plugins/sidebar/paste.py) and its question (paste_view.py, herdr's popup), as
navigation.html draws it: where a paste goes in, asks or is refused, every key of the question, a key held down; a
stand-in for herdr's socket and for the clipboard, the text never handed on in an argument or a file."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from support import SRC, FakeTerminal, end_jobs, set_env, text

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import clipboard  # noqa: E402
import locks  # noqa: E402
import paste  # noqa: E402
import paste_view  # noqa: E402
import wire  # noqa: E402
from icons import MARKS  # noqa: E402
from vt import Focus, Key  # noqa: E402

FIX = ("Fix #42: GET /books returns an empty page past the last one. "
       "A page past the end should give the last page, and page=0 the first.")
CLOSE, LOCK = "\uea76", "\uea75"          # Codicons' close and lock
SPACES = {"w1": "lumen-api", "w2": "harbor-web", "w3": "tidepool"}


def pane(id, label="", agent=None):
    space = id.split(":")[0]
    return {"pane_id": id, "workspace_id": space, "label": label, "agent": agent, "cwd": f"/work/{SPACES[space]}"}


class Herdr:
    """herdr's socket, as wire.call() asks it: three spaces, each a Claude, a sidebar and a terminal."""

    def __init__(self):
        self.panes = [one for space in SPACES for one in (
            pane(f"{space}:p1", "claude", "claude"), pane(f"{space}:p2", "sidebar"), pane(f"{space}:p3", "terminal"),
            pane(f"{space}:p4", "spaces"))]
        self.calls, self.refuses = [], None

    def __call__(self, method, params):
        if method == "pane.list":
            return {"panes": self.panes}
        if method == "workspace.list":
            return {"workspaces": [{"workspace_id": id, "label": name, "tokens": {"repo_branch": "main"}}
                                   for id, name in SPACES.items()]}
        self.calls.append((method, params))
        if method == self.refuses:
            raise OSError("No such pane")
        return {}


class Case(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home)
        self.state = os.path.join(self.home, "state")
        set_env(self, HOME=self.home, HERDR_PLUGIN_STATE_DIR=self.state)
        self.herdr, self.copied = Herdr(), FIX
        for where, name, value in ((wire, "call", self.herdr), (clipboard, "read", lambda: self.copied)):
            held = mock.patch.object(where, name, value)
            held.start()
            self.addCleanup(held.stop)
        self.addCleanup(end_jobs)

    def written(self):
        return paste.statefile.read(os.path.join(self.state, paste.WRITTEN))

    def press(self, pane):
        """Cmd+V in PANE: what herdr was asked for."""
        self.herdr.calls.clear()
        set_env(self, HERDR_ACTIVE_PANE_ID=pane)
        paste.main()
        return self.herdr.calls


class Command(Case):
    def test_the_first_paste_goes_in_and_makes_its_space_the_one_written_in(self):
        self.assertEqual(self.press("w1:p1"), [("pane.send_input", {"pane_id": "w1:p1", "text": FIX})])
        self.assertEqual(self.written(), {"space": "w1", "pane": "w1:p1"})
        self.assertEqual(self.press("w1:p3")[0][0], "pane.send_input")            # its terminal is the same space
        self.assertEqual(self.written()["pane"], "w1:p3")

    def test_another_space_asks_and_nothing_goes_in(self):
        self.press("w1:p1")
        [(method, asked)] = self.press("w2:p1")
        self.assertEqual((method, asked["entrypoint"], asked["placement"]), ("plugin.pane.open", "paste", "popup"))
        self.assertEqual(asked["env"], {paste_view.INTO: "w2:p1"})
        self.assertNotIn("Fix", json.dumps(asked))                                # the text is the popup's own to read
        self.assertEqual((asked["width"], asked["height"]), (59, 15))             # herdr-plugin.toml's
        self.assertEqual(self.written()["space"], "w1")

    def test_a_locked_space_is_refused_the_one_written_in_too(self):
        self.press("w1:p1")
        locks.lock(None, "/work/lumen-api", True)
        [(method, asked)] = self.press("w1:p1")
        self.assertEqual((method, asked["height"]), ("plugin.pane.open", 9))

    def test_the_space_written_in_closed_the_next_paste_goes_in(self):
        self.press("w1:p1")
        self.herdr.panes = [one for one in self.herdr.panes if one["workspace_id"] != "w1"]
        self.assertEqual(self.press("w2:p1")[0][0], "pane.send_input")
        self.assertEqual(self.written()["space"], "w2")

    def test_the_setting_off_every_paste_goes_in(self):
        self.press("w1:p1")
        locks.lock(None, "/work/harbor-web", True)
        locks.ask(False)
        self.assertEqual(self.press("w2:p1")[0][0], "pane.send_input")

    def test_herdr_folds_own_fields_take_it_and_change_nothing(self):
        self.press("w1:p1")
        locks.lock(None, "/work/harbor-web", True)
        self.assertEqual(self.press("w2:p2"), [("pane.send_input", {"pane_id": "w2:p2", "text": FIX})])
        self.assertEqual(self.written()["space"], "w1")

    def test_its_own_panes_are_named_as_the_manifest_titles_them(self):
        with open(os.path.join(SRC, "plugins", "sidebar", "herdr-plugin.toml"), encoding="utf-8") as f:
            entries = [dict(re.findall(r'^(title|placement|id) = "(.*)"$', part.split("[[actions]]")[0], re.M))
                       for part in f.read().split("[[panes]]")[1:]]
        titles = {one["id"]: one["title"] for one in entries if one["placement"] != "popup"}
        self.assertNotIn(titles.pop("program"), paste.FIELDS)       # the user's editor runs there: a paste is guarded
        self.assertEqual(set(titles.values()), set(paste.FIELDS))
        self.assertIn(paste_view.ENTRY, [one["id"] for one in entries])

    def test_nothing_to_paste_does_nothing(self):
        self.press("w1:p1")
        self.copied = ""
        self.assertEqual(self.press("w2:p1"), [])
        self.assertEqual(self.press(None), [])


class Question(Case):
    def open(self, pane="w2:p1", last="w1", at="w1:p1", shut=()):
        """The popup as opened over PANE, the LAST space written in, its pane AT, the folders SHUT locked."""
        if last:
            paste.wrote(self.state, last, at)
        for folder in shut:
            locks.lock(None, f"/work/{folder}", True)
        self.now = 100.0
        found = wire.call("pane.list", {})["panes"]
        seen = paste.look(self.state, found, pane)
        cells, rows = paste_view.size(paste_view.words_for(self.state, seen, found),
                                      self.copied if seen.verdict == "ask" else None)
        app = paste_view.PasteView(FakeTerminal(cells, rows), mock.Mock(), self.state, pane, clock=lambda: self.now)
        self.herdr.calls.clear()
        app.draw()
        return app

    def type(self, app, *keys, wait=1.0):
        """KEYS typed, each WAIT seconds after the one before, then a pause; whether the popup went."""
        for key in keys:
            self.now += wait
            app.tick()
            app.handle(key)
        self.now += 1.0
        app.tick()
        end_jobs()
        app.collect()
        return app.quit

    def rows(self, app):
        return [text(app.canvas, y).rstrip() for y in range(app.canvas.height)]

    def test_it_draws_as_navigation_htmls_frame(self):
        app = self.open()
        self.assertEqual(self.rows(app), [
            " " * 54 + CLOSE,
            "   H   Paste into harbor-web?  main · Claude",
            "",
            "  You last wrote in lumen-api",
            "",
            "  " + "▄" * 52,
            "   Fix #42: GET /books returns an empty page past the",
            "   last one. A page past the end should give the last",
            "   page, and page=0 the first.",
            "  " + "▀" * 52,
            "",
            "  ⌘V Paste here   Tab Paste in lumen-api   Esc Cancel",
            ""])
        self.assertEqual(app.canvas.rows[1][3][1].bg, next(iter(MARKS.values())))     # no color kept for it yet

    def test_a_locked_space_draws_its_lock_and_no_text(self):
        app = self.open(shut=("harbor-web",))
        self.assertEqual(self.rows(app), [
            " " * 54 + CLOSE,
            f"   {LOCK}   harbor-web is locked  main · Claude",
            "",
            "  Nothing was pasted. You last wrote in lumen-api",
            "",
            "  Tab Paste in lumen-api   U Unlock   Esc Cancel",
            ""])

    def test_a_second_cmd_v_pastes_here_what_was_shown(self):
        app = self.open()
        self.copied = "something copied since"
        self.assertTrue(self.type(app, Key("cmd+v")))
        self.assertEqual(self.herdr.calls, [("pane.send_input", {"pane_id": "w2:p1", "text": FIX})])
        self.assertEqual(self.written(), {"space": "w2", "pane": "w2:p1"})

    def test_a_cmd_v_held_down_is_no_answer(self):
        self.assertFalse(self.type(self.open(), Key("cmd+v"), wait=0.2))               # the one that opened it
        self.assertFalse(self.type(self.open(), *[Key("cmd+v")] * 20, wait=0.09))      # and its repeats after it
        self.assertEqual(self.herdr.calls, [])

    def test_tab_goes_to_the_last_space_and_pastes_there(self):
        self.assertTrue(self.type(self.open(), Key("tab")))
        self.assertEqual(self.herdr.calls, [("pane.focus", {"pane_id": "w1:p1"}),
                                            ("pane.send_input", {"pane_id": "w1:p1", "text": FIX})])
        self.assertEqual(self.written()["space"], "w1")

    def test_tab_goes_to_the_agent_where_the_pane_written_in_is_closed(self):
        self.assertTrue(self.type(self.open(at="w1:p9"), Key("tab")))
        self.assertEqual(self.herdr.calls[1][1]["pane_id"], "w1:p1")

    def test_no_tab_where_the_last_space_is_locked_or_this_one(self):
        for last, shut, said in (("w1", "lumen-api", "You last wrote in lumen-api"),
                                 ("w2", "harbor-web", "Nothing was pasted."), (None, None, "Nothing was pasted.")):
            with self.subTest(last):
                app = self.open(last=last, at=f"{last}:p1", shut=[shut] * bool(shut))
                self.assertNotIn("Tab", "".join(self.rows(app)))
                self.assertEqual(self.rows(app)[3], f"  {said}")
                self.assertFalse(self.type(app, Key("tab")))
                self.assertEqual(self.herdr.calls, [])
                os.remove(os.path.join(self.state, paste.WRITTEN)) if last else None

    def test_u_unlocks_and_does_not_paste(self):
        self.assertTrue(self.type(self.open(shut=("harbor-web",)), Key("char", "u")))
        self.assertEqual((locks.kept()["locked"], self.herdr.calls), ([], []))

    def test_cmd_v_into_a_locked_space_does_nothing_there(self):
        self.assertFalse(self.type(self.open(shut=("harbor-web",)), Key("cmd+v")))
        self.assertEqual(self.herdr.calls, [])

    def test_enter_and_every_other_key_do_nothing(self):
        app = self.open()
        self.assertFalse(self.type(app, Key("enter"), Key("char", "y"), Key("char", "u"), Key("char", "q"),
                                   Key("paste", "text"), Key("down")))
        self.assertEqual((self.herdr.calls, locks.kept()["locked"]), ([], []))

    def test_esc_and_a_click_outside_cancel(self):
        for event in (Key("esc"), Focus(False)):
            self.assertTrue(self.type(self.open(), event))
        self.assertEqual(self.herdr.calls, [])

    def test_the_foots_keys_by_the_mouse(self):
        for y, words, method in ((11, "Paste here", "pane.send_input"), (11, "Paste in", "pane.focus")):
            app = self.open()
            app.press(app.canvas.hit(self.rows(app)[y].index(words), y))
            end_jobs()
            self.assertEqual(self.herdr.calls[0][0], method)

    def test_a_refusal_shows_herdrs_words_and_keeps_the_question(self):
        app = self.open()
        self.herdr.refuses = "pane.send_input"
        self.assertFalse(self.type(app, Key("cmd+v")))
        app.draw()
        self.assertEqual(self.rows(app)[11], "  No such pane")
        self.assertEqual(self.written()["space"], "w1")

    def test_the_text_shown_is_three_rows_at_most_whatever_it_is(self):
        for copied, rows in (("\n\n\tone\r\ntwo\n\n", ["    one", "two"]),
                             ("a\nb\nc\nd", ["a", "b", "c…"]),
                             ("x" * 500_000, ["x" * 50, "x" * 50, "x" * 49 + "…"]),
                             ("\n" * 5, [""])):
            self.assertEqual(paste_view.first_lines(copied, 56), rows)

    def test_a_long_name_widens_it_and_is_cut_at_last(self):
        with mock.patch.dict(SPACES, {"w1": "a-rather-long-repository-name", "w2": "n" * 100}):
            app = self.open()
            self.assertEqual(app.canvas.width, paste_view.WIDEST)
            self.assertIn("Tab Paste in a-rather-long-repository-name   Esc Cancel", self.rows(app)[-2])
            self.assertTrue(self.rows(app)[1].endswith("…"))

    def test_the_pane_closed_meanwhile_it_goes(self):
        self.assertTrue(paste_view.PasteView(FakeTerminal(56, 13), mock.Mock(), self.state, "w9:p1").quit)


if __name__ == "__main__":
    unittest.main()
