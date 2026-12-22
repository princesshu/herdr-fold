"""Tests for fold_spaces.py (Cmd+B): herdr's own bar put away for the left one, or folded and opened again, in herdr's
config.toml, the file as it was after it; which it is by the machines saved; what cannot fold said and left alone; herdr
is a recorder. (An install and a theme set meanwhile: test_install.py, test_uninstall.py, test_themes.py.)"""
import contextlib
import io
import json
import os
import tempfile
import unittest

from support import set_attrs, set_env

import fold_spaces
import herdr_config
import herdr_toml
import leftbar

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "herdr", "config.toml"),
          encoding="utf-8") as f:
    PACKAGE = f.read()


def said(text, table, key):
    """TABLE's KEY in TEXT as herdr reads it."""
    return herdr_toml.parse(text)[0].get(table, {}).get(key)


class Fold(unittest.TestCase):
    def test_folded_the_bar_is_narrow_with_a_letter_a_space_and_opened_the_file_is_as_it_was(self):
        text = fold_spaces.put(PACKAGE, "fold")
        self.assertEqual([said(text, "ui", key) for key in ("sidebar_min_width", "sidebar_max_width", "sidebar_width")],
                         ["10  # bar folded", "10  # bar folded", "30"])        # the open width stays for opening it
        self.assertIn('[["state_icon", { token = "$initial", fg = "#cdd6f4", bold = true }]]',
                      said(text, "ui.sidebar.spaces", "rows"))
        self.assertIn('token = "pane"', said(text, "ui.sidebar.agents", "rows"))
        self.assertEqual(said(text, "ui.sidebar.agents", "row_gap"), "1")
        self.assertEqual(fold_spaces.put(text, "fold"), text)                          # folded already
        self.assertEqual(fold_spaces.opened(text), PACKAGE)
        self.assertEqual(fold_spaces.opened(PACKAGE), PACKAGE)

    def test_their_own_widths_and_missing_tables_come_back_too(self):
        for theirs in ("", "onboarding = false\n",
                       "[ui]\nsidebar_min_width = 22 # mine\n\n[keys]\nquit = \"prefix+q\"\n",
                       '[ui.sidebar.spaces]\nrows = [\n  ["workspace"],\n]\n# bar open: my own words\n', "[ui]"):
            with self.subTest(theirs):
                text = fold_spaces.put(theirs, "fold")
                self.assertTrue(said(text, "ui", "sidebar_min_width").startswith("10"))
                self.assertIn("$initial", said(text, "ui.sidebar.spaces", "rows"))
                self.assertIn('"pane"', said(text, "ui.sidebar.agents", "rows"))
        for theirs in ("", "onboarding = false\n", "[ui]", '[ui]\nsidebar_min_width = 22 # mine\n'):
            for how in ("fold", "away"):
                self.assertEqual(fold_spaces.opened(fold_spaces.put(theirs, how)), theirs)

    def test_put_away_the_bar_takes_no_cell_and_nothing_else_of_it_changes(self):
        text = fold_spaces.put(PACKAGE, "away")
        self.assertEqual([said(text, "ui", key) for key in ("sidebar_min_width", "sidebar_max_width", "sidebar_width")],
                         ["0  # bar put away", "0  # bar put away", "30"])
        for table in ("ui.sidebar.spaces", "ui.sidebar.agents"):
            self.assertEqual(said(text, table, "rows"), said(PACKAGE, table, "rows"))
        self.assertEqual([fold_spaces.state(one) for one in (PACKAGE, text, fold_spaces.put(text, "fold"))],
                         [None, "away", "fold"])
        self.assertEqual(fold_spaces.put(fold_spaces.put(text, "fold"), "away"), text)    # from either to the other
        self.assertEqual(fold_spaces.opened(text), PACKAGE)

    def test_a_file_not_read_for_sure_or_its_tables_inline_is_left_alone(self):
        for how in ("fold", "away"):
            self.assertIsNone(fold_spaces.put('text = """\nx\n"""\n', how))
            self.assertIsNone(fold_spaces.put("ui = { sidebar_width = 30 }\n", how))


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
        self.calls, self.saved, self.bars = [], [], []
        set_attrs(self, fold_spaces, herdr=lambda *args, check=True: self.calls.append(args) or {},
                  machines=lambda: self.saved, PLUGIN_STATE=os.path.join(home.name, "state"))
        set_attrs(self, fold_spaces.panes, left_bars=lambda call, state_dir: self.bars.append(leftbar.on()))

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self):
        with open(self.path, encoding="utf-8") as f:
            return f.read()

    def test_the_key_folds_then_opens_and_herdr_reads_it_each_time(self):
        self.assertEqual(fold_spaces.main([]), 0)
        self.assertTrue(fold_spaces.state(self.read()) == "fold")
        fold_spaces.main([])
        self.assertEqual(self.read(), PACKAGE)
        self.assertEqual(self.calls, [("server", "reload-config")] * 2)

    def test_with_herdrs_bar_put_away_the_key_folds_the_left_bar_the_front_tabs_first(self):
        self.write(fold_spaces.put(PACKAGE, "away"))
        set_env(self, HERDR_ACTIVE_TAB_ID="w1:t2")
        folded = []
        set_attrs(self, leftbar, fold=lambda state_dir, rail, first: folded.append((rail, first)))
        listed = {"panes": [{"pane_id": f"w1:p{n}", "tab_id": f"w1:t{n}", "label": "spaces"} for n in (1, 2)]}
        set_attrs(self, fold_spaces, herdr=lambda *args, check=True: listed)
        fold_spaces.main([])
        leftbar.keep(fold_spaces.PLUGIN_STATE, rail=True)
        fold_spaces.main([])
        self.assertEqual(folded, [(True, "w1:p2"), (False, "w1:p2")])
        self.assertEqual(self.read(), fold_spaces.put(PACKAGE, "away"))         # herdr's own stays as it is

    def test_its_lists_key_goes_to_the_left_bar_while_herdrs_is_put_away(self):
        for theirs, chord in ((PACKAGE, "prefix+w"), ('[keys]\nworkspace_picker = "prefix+e"\n', "prefix+e"),
                              ('[keys]\nworkspace_picker = ""\n', None),
                              ('[[keys.command]]\nkey = "prefix+w"\ncommand = "mine"\n', None)):
            with self.subTest(theirs[:40]):
                away = fold_spaces.put(theirs, "away")
                self.assertEqual(f'key = "{chord}"  # bar put away' in away, bool(chord))
                self.assertEqual("fold_spaces.py list" in away, bool(chord))
                self.assertEqual(fold_spaces.opened(away), theirs)
                self.assertNotIn("fold_spaces.py list", fold_spaces.put(theirs, "fold"))

    def test_that_key_focuses_the_left_bar_of_the_tab_in_front_brought_back_where_it_was_closed(self):
        listed, focused = [], []
        set_env(self, HERDR_ACTIVE_TAB_ID="w1:t1")
        set_attrs(self, fold_spaces, herdr=lambda *args, check=True: {"panes": listed})
        set_attrs(self, leftbar.column, call=lambda method, params: focused.append((method, params["pane_id"])))
        set_attrs(self, fold_spaces.panes, bring=lambda call, tab, kinds, state_dir: listed.append(
            {"pane_id": "w1:p9", "tab_id": tab, "label": "spaces"}))
        fold_spaces.main(["list"])
        fold_spaces.main(["list"])
        self.assertEqual((focused, len(listed)), ([("pane.focus", "w1:p9")] * 2, 1))

    def test_a_machine_saved_brings_herdrs_bar_back_and_the_last_one_gone_puts_it_away(self):
        fold_spaces.main(["settle"])
        self.assertEqual((fold_spaces.state(self.read()), self.bars), ("away", [True]))
        fold_spaces.main(["settle"])                                            # so already: herdr is not asked again
        self.assertEqual((self.calls, self.bars), ([("server", "reload-config")], [True]))
        self.saved = [{"label": "vps-edge"}]
        fold_spaces.main(["settle"])
        self.assertEqual((self.read(), self.bars), (PACKAGE, [True, False]))
        fold_spaces.main([])
        fold_spaces.main(["settle"])                                            # folded by the key: it stays folded
        self.assertEqual((fold_spaces.state(self.read()), self.bars), ("fold", [True, False]))

    def test_the_uninstaller_brings_herdrs_bar_back_and_the_left_bars_close(self):
        self.write(fold_spaces.put(PACKAGE, "away"))
        fold_spaces.main(["off"])
        self.assertEqual((self.read(), self.bars, self.calls), (PACKAGE, [False], [("server", "reload-config")]))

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

    def test_the_installers_words_say_what_the_bar_was_and_put_it_back(self):
        def ran(*args):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = fold_spaces.main([*args[:1], self.path, *args[1:]])
            return code, out.getvalue().strip()
        self.assertEqual(ran("open"), (1, ""))                                  # open already
        self.assertEqual([ran("away"), ran("fold"), ran("open")], [(0, "open"), (0, "away"), (0, "fold")])
        self.assertEqual((self.read(), self.calls), (PACKAGE, []))
        for was in ((), ("fold",)):                                             # an install's: by the machines saved
            for self.saved, now in (([{"label": "vps-edge"}], was[0] if was else None), ([], "away")):
                ran("settle", *was)
                self.assertEqual(fold_spaces.state(self.read()), now)
            ran("open")

    def test_the_package_binds_it_and_herdrs_own_fold_keeps_a_key(self):
        self.assertIn('key = "prefix+b"\ntype = "shell"\n'
                      'command = "/usr/bin/python3 ~/.config/herdr-fold/fold_spaces.py"',
                      PACKAGE)
        self.assertEqual(said(PACKAGE, "keys", "toggle_sidebar"), '"prefix+alt+b"')
        added, _ = herdr_config.add(PACKAGE, '[keys]\ntoggle_sidebar = "prefix+b"\n')
        self.assertNotIn("fold_spaces.py", added)                               # their Ctrl+B, b stays theirs


if __name__ == "__main__":
    unittest.main()
