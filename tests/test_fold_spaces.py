"""Tests for fold_spaces.py (Cmd+B): the bar folded and opened again in herdr's config.toml, the file as it was after
it; what cannot fold said and left alone; herdr is a recorder. (An install and a theme set while it
is folded: test_install.py, test_uninstall.py, test_themes.py.)"""
import json
import os
import tempfile
import unittest

from support import set_attrs, set_env

import fold_spaces
import herdr_config
import herdr_toml

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "herdr", "config.toml"),
          encoding="utf-8") as f:
    PACKAGE = f.read()


def said(text, table, key):
    """TABLE's KEY in TEXT as herdr reads it."""
    return herdr_toml.parse(text)[0].get(table, {}).get(key)


class Fold(unittest.TestCase):
    def test_folded_the_bar_is_narrow_with_a_letter_a_space_and_opened_the_file_is_as_it_was(self):
        text = fold_spaces.fold(PACKAGE)
        self.assertEqual([said(text, "ui", key) for key in ("sidebar_min_width", "sidebar_max_width", "sidebar_width")],
                         ["10  # bar folded", "10  # bar folded", "30"])        # the open width stays for opening it
        self.assertIn('[["state_icon", { token = "$initial", fg = "#cdd6f4", bold = true }]]',
                      said(text, "ui.sidebar.spaces", "rows"))
        self.assertIn('token = "pane"', said(text, "ui.sidebar.agents", "rows"))
        self.assertEqual(said(text, "ui.sidebar.agents", "row_gap"), "1")
        self.assertEqual(fold_spaces.fold(text), text)                          # folded already
        self.assertEqual(fold_spaces.opened(text), PACKAGE)
        self.assertEqual(fold_spaces.opened(PACKAGE), PACKAGE)

    def test_their_own_widths_and_missing_tables_come_back_too(self):
        for theirs in ("", "onboarding = false\n",
                       "[ui]\nsidebar_min_width = 22 # mine\n\n[keys]\nquit = \"prefix+q\"\n",
                       '[ui.sidebar.spaces]\nrows = [\n  ["workspace"],\n]\n# bar open: my own words\n', "[ui]"):
            with self.subTest(theirs):
                text = fold_spaces.fold(theirs)
                self.assertTrue(said(text, "ui", "sidebar_min_width").startswith("10"))
                self.assertIn("$initial", said(text, "ui.sidebar.spaces", "rows"))
                self.assertIn('"pane"', said(text, "ui.sidebar.agents", "rows"))
        for theirs in ("", "onboarding = false\n", "[ui]", '[ui]\nsidebar_min_width = 22 # mine\n'):
            self.assertEqual(fold_spaces.opened(fold_spaces.fold(theirs)), theirs)

    def test_a_file_not_read_for_sure_or_its_tables_inline_is_left_alone(self):
        self.assertIsNone(fold_spaces.fold('text = """\nx\n"""\n'))
        self.assertIsNone(fold_spaces.fold("ui = { sidebar_width = 30 }\n"))


class Key(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        set_env(self, HOME=home.name)
        self.path = os.path.join(home.name, ".config", "herdr", "config.toml")
        self.views = os.path.join(home.name, ".local", "state", "herdr", "client-shell")
        for folder in (os.path.dirname(self.path), self.views):
            os.makedirs(folder)
        self.write(PACKAGE)
        self.calls = []
        set_attrs(self, fold_spaces, herdr=lambda *args, check=True: self.calls.append(args) or {})

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self):
        with open(self.path, encoding="utf-8") as f:
            return f.read()

    def test_the_key_folds_then_opens_and_herdr_reads_it_each_time(self):
        self.assertEqual(fold_spaces.main([]), 0)
        self.assertTrue(fold_spaces.folded(self.read()))
        fold_spaces.main([])
        self.assertEqual(self.read(), PACKAGE)
        self.assertEqual(self.calls, [("server", "reload-config")] * 2)

    def test_under_herdrs_own_fold_it_says_what_opens_the_bar_and_changes_nothing(self):
        with open(os.path.join(self.views, "local-1.json"), "w", encoding="utf-8") as f:
            json.dump({"sidebar_collapsed": True}, f)
        fold_spaces.main([])
        self.assertEqual(self.read(), PACKAGE)
        self.assertEqual([call[:2] for call in self.calls], [("notification", "show")])
        self.assertIn("»", self.calls[0][4])

    def test_a_file_it_leaves_alone_is_said(self):
        self.write("ui = { sidebar_width = 30 }\n")
        fold_spaces.main([])
        self.assertEqual([call[:2] for call in self.calls], [("notification", "show")])

    def test_the_installers_words_say_whether_there_was_something_to_change(self):
        self.assertEqual(fold_spaces.main(["open", self.path]), 1)              # open already
        self.assertEqual(fold_spaces.main(["fold", self.path]), 0)
        self.assertEqual(fold_spaces.main(["open", self.path]), 0)
        self.assertEqual((self.read(), self.calls), (PACKAGE, []))

    def test_the_package_binds_it_and_herdrs_own_fold_keeps_a_key(self):
        self.assertIn('key = "prefix+b"\ntype = "shell"\n'
                      'command = "/usr/bin/python3 ~/.config/herdr-fold/fold_spaces.py"',
                      PACKAGE)
        self.assertEqual(said(PACKAGE, "keys", "toggle_sidebar"), '"prefix+alt+b"')
        added, _ = herdr_config.add(PACKAGE, '[keys]\ntoggle_sidebar = "prefix+b"\n')
        self.assertNotIn("fold_spaces.py", added)                               # their Ctrl+B, b stays theirs


if __name__ == "__main__":
    unittest.main()
