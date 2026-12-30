"""Tests for core/locks.py: where a paste goes in, asks or is refused (one table with the app's tests), and the locks
both clients keep in one file: a folder's or a whole machine's, whatever is wrong with that file."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

from support import PACKAGE, at_once, set_env

sys.path.insert(0, os.path.join(PACKAGE, "core"))
import locks  # noqa: E402


class Verdict(unittest.TestCase):
    def test_a_paste_goes_in_asks_or_is_refused(self):
        with open(os.path.join(PACKAGE, "tests", "paste_cases.json"), encoding="utf-8") as f:
            for case in json.load(f):
                with self.subTest(case["case"]):
                    self.assertEqual(locks.verdict(case["here"], case["last"], case["locked"], case["ask"]), case["is"])


class Kept(unittest.TestCase):
    def setUp(self):
        self.home = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        set_env(self, HOME=self.home)

    def written(self, text):
        os.makedirs(os.path.dirname(locks.place()), exist_ok=True)
        with open(locks.place(), "w", encoding="utf-8") as f:
            f.write(text)

    def test_nothing_kept_asks_and_locks_nothing(self):
        self.assertEqual(locks.kept(), {"ask": True, "locked": []})
        for text in ("", "[]", "{", '{"locked": 3, "ask": "no"}', '{"locked": [1, {"folder": 2}, {}, {"machine": 5}]}'):
            with self.subTest(text):
                self.written(text)
                self.assertEqual(locks.kept(), {"ask": True, "locked": []})

    def test_a_lock_is_a_folder_s_on_its_machine_and_opens_again(self):
        locks.lock(None, "/work/harbor-web", True)
        held = locks.lock("vps-edge", "/work/harbor-web", True)["locked"]
        self.assertTrue(locks.is_locked(held, None, "/work/harbor-web"))
        self.assertFalse(locks.is_locked(held, None, "/work/lumen-api"))
        self.assertFalse(locks.is_locked(held, "studio", "/work/harbor-web"))
        held = locks.lock(None, "/work/harbor-web", False)["locked"]
        self.assertFalse(locks.is_locked(held, None, "/work/harbor-web"))
        self.assertTrue(locks.is_locked(held, "vps-edge", "/work/harbor-web"))

    def test_locked_twice_is_one_lock(self):
        locks.lock(None, "/work/harbor-web", True)
        self.assertEqual(len(locks.lock(None, "/work/harbor-web", True)["locked"]), 1)

    def test_a_folder_here_is_one_however_it_is_reached(self):
        folder, link = os.path.join(self.home, "harbor-web"), os.path.join(self.home, "link")
        os.mkdir(folder)
        os.symlink(folder, link)
        held = locks.lock(None, link, True)["locked"]
        self.assertTrue(locks.is_locked(held, None, folder))
        self.assertTrue(locks.is_locked(held, None, link + "/"))
        self.assertEqual(locks.lock(None, folder, False)["locked"], [])

    def test_a_machine_s_lock_covers_its_spaces_alone(self):
        held = locks.lock("vps-edge", None, True)["locked"]
        self.assertTrue(locks.is_locked(held, "vps-edge", "/root"))
        self.assertTrue(locks.is_locked(held, "vps-edge", None))
        self.assertFalse(locks.is_locked(held, None, "/root"))

    def test_a_space_unlocked_under_its_machine_s_lock_stays_locked(self):
        locks.lock("vps-edge", None, True)
        held = locks.lock("vps-edge", "/root", False)["locked"]
        self.assertTrue(locks.is_locked(held, "vps-edge", "/root"))

    def test_the_setting_and_the_locks_leave_each_other_alone(self):
        locks.lock(None, "/work/harbor-web", True)
        self.assertEqual(locks.ask(False)["locked"], [{"machine": None, "folder": "/work/harbor-web"}])
        self.assertIs(locks.lock(None, "/work/tidepool", True)["ask"], False)

    def test_two_changes_at_once_are_both_kept(self):
        at_once(locks.statefile, lambda: locks.lock(None, "/work/harbor-web", True), lambda: locks.ask(False))
        self.assertEqual(locks.kept(), {"ask": False, "locked": [{"machine": None, "folder": "/work/harbor-web"}]})

    def test_the_app_s_commands_answer_what_is_kept(self):
        def told(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(locks.main(["locks.py", *args]), 0)
            return json.loads(out.getvalue())
        folder = os.path.join(os.path.realpath(self.home), "work")
        os.mkdir(folder)
        os.symlink(folder, folder + "-link")
        self.assertEqual(told("read", folder + "-link"), {"ask": True, "locked": [], "file": locks.place(),
                                                          "real": {folder + "-link": folder}})
        self.assertEqual(told("lock", "vps-edge", "", "on")["locked"], [{"machine": "vps-edge", "folder": None}])
        self.assertEqual(told("lock", "", "/work/harbor-web", "on")["locked"][1],
                         {"machine": None, "folder": "/work/harbor-web"})
        self.assertEqual(told("lock", "vps-edge", "", "off")["locked"],
                         [{"machine": None, "folder": "/work/harbor-web"}])
        self.assertIs(told("ask", "off")["ask"], False)
        with contextlib.redirect_stderr(io.StringIO()):
            for wrong in ([], ["lock", "", "", "on"], ["lock", "", "/x", "maybe"], ["ask", "later"]):
                self.assertEqual(locks.main(["locks.py", *wrong]), 2, wrong)


if __name__ == "__main__":
    unittest.main()
