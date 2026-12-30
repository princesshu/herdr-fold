"""Tests for the TUI's left bar: spaces_view.py (Spaces and Sessions open, the rail of letters folded, the clicks, the
keys, the right click's menu) and leftbar.py (its cells the same in every tab, dragged, folded, set back) through a
stand-in herdr socket."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from support import SRC, FakeHerdrSocket, FakeTerminal, end_jobs, set_attrs, set_env, text

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import column  # noqa: E402
import leftbar  # noqa: E402
import locks  # noqa: E402
import paste  # noqa: E402
import spaces_view  # noqa: E402
import theme  # noqa: E402
from icons import MARKS, glyphs  # noqa: E402
from vt import Focus, Key, Mouse  # noqa: E402


def space(id, label, branch="", **more):
    tokens = {**({"repo_branch": branch} if branch else {}), **more.pop("tokens", {})}
    return {"workspace_id": id, "label": label, "tab_count": 1, "active_tab_id": f"{id}:t1", "tokens": tokens,
            "agent_status": "unknown", **more}


# navigation.html's story: lumen-api's Claude waits and is the space in front, tidepool's works
SPACES = [space("w1", "home"),
          space("w2", "lumen-api", "main", agent_status="blocked", focused=True,
                tokens={"waiting": "waiting 12m", "repo_ahead": "↑2"}),
          space("w3", "tidepool", "feature/a-branch-longer-than-the-bar", agent_status="working", tab_count=2),
          space("w4", "gone", tokens={"folder": "deleted"})]
PANES = [{"pane_id": "w2:p0", "tab_id": "w2:t1", "workspace_id": "w2", "label": "spaces"},
         {"pane_id": "w2:p1", "tab_id": "w2:t1", "workspace_id": "w2", "agent": "claude", "agent_status": "blocked",
          "terminal_title_stripped": "Empty page past the last one", "tokens": {"has_session": "1"}},
         {"pane_id": "w3:p1", "tab_id": "w3:t1", "workspace_id": "w3", "agent": "codex", "agent_status": "working",
          "tokens": {}}]

LOCK = glyphs(True)["lock"]
BACK = ("pane.focus", {"pane_id": "w2:p1"})                 # the keys to the agent again, before the bar's own call


class View(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)
        self.calls, self.now = [], 100.0
        set_attrs(self, column, call=lambda method, params: self.calls.append((method, params)) or {})
        self.addCleanup(end_jobs)

    def bar(self, cols=30, rows=30, rail=False, spaces=SPACES, panes=PANES):
        leftbar.keep(self.state, rail=rail)
        app = spaces_view.SpacesView(FakeTerminal(cols, rows), mock.Mock(), self.state, lambda: self.now, "w2:p0")
        app.listening = True                                        # no thread on a socket here
        app.got((spaces, panes))
        app.draw()
        return app

    def settle(self, app):
        end_jobs()
        app.collect()
        app.draw()

    def rows(self, app):
        return [text(app.canvas, y).rstrip() for y in range(app.canvas.height)]

    def backs(self, app, y):
        return [style.bg for _ch, style in app.canvas.rows[y]]

    def test_open_it_shows_the_spaces_with_their_branches_and_the_sessions_under_a_line(self):
        app = self.bar()
        self.assertEqual(self.rows(app), [
            "", "  Spaces             +    «", "",
            "  · home",
            "  ● lumen-api    waiting 12m", "    main ↑2",
            "  ● tidepool", "    feature/a-branch-longer…",
            "  · gone", "    deleted", "", "", "", "", "",
            "─" * 30, "",                                           # the lower half, as herdr's own bar has it
            "  Sessions", "",
            "  ● Empty page past the las…", "    blocked · claude", "", "", "", "", "", "",
            "", " " * 24 + "Menu", ""])
        for y in (4, 5, 19, 20):                                    # its own space and chat lit, a cell in
            self.assertEqual(self.backs(app, y), ["bar"] + ["selection"] * 28 + ["bar"])
        self.assertEqual([app.canvas.rows[y][4][1].bold for y in (3, 4, 5)], [True, True, False])
        self.assertEqual([app.canvas.rows[y][2][1].fg for y in (4, 6)], ["modified", "accent"])

    def test_another_spaces_chats_are_not_listed(self):
        app = self.bar(panes=[{**pane, "workspace_id": "w3"} if pane.get("agent") else pane for pane in PANES])
        self.assertIn("  No chats in this space", self.rows(app))
        self.assertNotIn("Empty page", "".join(self.rows(app)))

    def test_the_menu_at_the_foot_reloads_herdrs_config_and_tells_the_keys_of_the_rest(self):
        home = os.path.join(self.state, "home")
        os.makedirs(os.path.join(home, ".config", "herdr"))
        with open(os.path.join(home, ".config", "herdr", "config.toml"), "w", encoding="utf-8") as f:
            f.write('[keys]\nprefix = "ctrl+a"\nsettings = ["prefix+alt+s", "f2"]\n')     # theirs, else herdr's own
        set_env(self, HOME=home)
        app = self.bar()
        app.handle(Mouse("move", 25, 28))
        app.draw()
        self.assertEqual(set(self.backs(app, 28)), {"bar"})         # its word alone lighter under the mouse
        self.assertEqual(app.canvas.rows[28][25][1].fg, "text")
        app.handle(Mouse("press", 25, 28))
        app.draw()
        shown = "\n".join(self.rows(app))
        for words, key in (("Settings", "Ctrl+A, Option+S"), ("Keybinds", "Ctrl+A, ?"), ("Detach", "Ctrl+A, Q")):
            self.assertRegex(shown, f"{words} +{re.escape(key)}")
        y = next(y for y, row in enumerate(self.rows(app)) if "Settings" in row)
        app.handle(Mouse("press", 5, y))                            # a key's alone: a click there only closes the menu
        end_jobs()
        self.assertEqual((app.menu, self.calls), (None, []))
        app.handle(Mouse("press", 25, 28))
        app.draw()
        y = next(y for y, row in enumerate(self.rows(app)) if "Reload config" in row)
        app.handle(Mouse("press", 5, y))
        end_jobs()
        self.assertEqual(self.calls, [BACK, ("server.reload_config", {})])

    def test_more_than_fits_turns_by_the_wheel_the_sessions_kept_in_sight(self):
        many = [space(f"w{n}", f"repo-{n}", "main") for n in range(1, 12)]
        app = self.bar(rows=20, spaces=many)
        self.assertIn("  Sessions", self.rows(app))
        self.assertIn("  · repo-1", self.rows(app))
        for _ in range(4):
            app.handle(Mouse("wheel_down", 5, 5))
        app.draw()
        self.assertNotIn("  · repo-1", self.rows(app))
        self.assertIn("  · repo-3", self.rows(app))

    def folded(self, **more):
        with open(os.path.join(self.state, "colors.json"), "w", encoding="utf-8") as f:
            json.dump({"bar": "#1e1e2e"}, f)
        return self.bar(cols=9, rail=True, **more)

    def test_folded_each_space_is_its_letter_on_a_square_with_nothing_beside_or_behind_it(self):
        app = self.folded()
        self.assertEqual(self.rows(app)[:17], [
            "", "    »", "",
            "  ▄▄▄▄▄", "    ~", "  ▀▀▀▀▀", "  ▄▄▄▄▄", "    L", "  ▀▀▀▀▀", "  ▄▄▄▄▄", "    T", "  ▀▀▀▀▀",
            "  ▄▄▄▄▄", "    G", "  ▀▀▀▀▀", "", "    +"])
        own, *others = MARKS.values()
        faint = [theme.mix(color, "#1e1e2e", spaces_view.REST) for color in (own, others[1], others[2])]
        for y, color in zip((4, 7, 10, 13), (faint[0], others[0], *faint[1:])):         # its own space's alone in full
            self.assertEqual(self.backs(app, y), ["bar"] * 2 + [color] * 5 + ["bar"] * 2)
            self.assertEqual([app.canvas.rows[row][2][1].fg for row in (y - 1, y + 1)], [color] * 2)

    def test_under_the_mouse_a_square_is_stronger_until_the_mouse_is_still(self):
        app = self.folded()
        stronger = theme.mix(MARKS["ansi4"], "#1e1e2e", spaces_view.LIT)
        app.handle(Mouse("move", 4, 9))                             # tidepool's upper half row
        app.draw()
        self.assertEqual(self.backs(app, 10)[2:7], [stronger] * 5)
        self.now += spaces_view.TIP_DELAY
        app.tick()
        app.draw()
        self.assertIn("tidepoo", "".join(self.rows(app)))           # the name its letter stands for, under it
        self.now += spaces_view.STILL
        self.assertTrue(app.tick())
        app.draw()
        self.assertNotIn(stronger, self.backs(app, 10))
        self.assertNotIn("tidepoo", "".join(self.rows(app)))

    def test_its_fold_button_is_the_docks_a_block_lit_under_the_mouse_alone(self):
        for app, x in ((self.bar(), 26), (self.folded(), 4)):
            self.assertEqual(set(self.backs(app, 1)), {"bar"})      # herdr's own bar's color
            app.handle(Mouse("move", x, 1))
            app.draw()
            self.assertEqual([n for n, bg in enumerate(self.backs(app, 1)) if bg == "hover"], [*range(x - 2, x + 3)])
            self.assertEqual([text(app.canvas, y)[x - 2:x + 3] for y in (0, 2)], ["▄" * 5, "▀" * 5])

    def test_the_button_folds_every_tabs_bar_this_one_at_once(self):
        folds = []
        set_attrs(self, leftbar, fold=lambda state_dir, rail, first: folds.append((rail, first)))
        app = self.bar()
        app.handle(Mouse("press", 26, 1))
        self.assertTrue(app.railed())
        end_jobs()
        self.assertEqual(folds, [(True, "w2:p0")])

    def test_a_click_shows_a_space_or_a_session_and_plus_asks_for_a_new_space(self):
        app = self.bar()
        for x, y in ((6, 7), (6, 20), (21, 1)):
            app.handle(Mouse("press", x, y))
            end_jobs()
        self.assertEqual(self.calls, [BACK, ("workspace.focus", {"workspace_id": "w3"}),    # the keys back first
                                      BACK, ("agent.focus", {"target": "w2:p1"}),
                                      BACK, ("workspace.create", {"focus": True})])

    def test_the_arrows_go_from_its_own_space_and_enter_shows_the_one_reached(self):
        app = self.bar()
        app.handle(Key("enter"))                                    # nothing reached yet
        app.handle(Key("down"))
        app.draw()
        self.assertEqual(self.backs(app, 6)[1], "hover")
        app.handle(Key("enter"))
        end_jobs()
        self.assertEqual(self.calls, [BACK, ("workspace.focus", {"workspace_id": "w3"})])
        app.handle(Focus(False))
        self.assertIsNone(app.at)

    def test_its_keys_are_those_of_herdrs_own_list_too(self):
        app = self.bar()
        app.handle(Key("char", "s"))
        app.handle(Key("char", "s"))
        app.handle(Key("char", "w"))
        self.assertEqual(app.at, ("space", "w3"))
        app.handle(Key("char", "4"))
        app.handle(Key("char", "9"))                                # no ninth space
        end_jobs()
        self.assertEqual(self.calls, [BACK, ("workspace.focus", {"workspace_id": "w4"})])
        app.handle(Key("esc"))
        end_jobs()
        self.assertEqual((app.at, self.calls[2:]), (None, [BACK]))

    def test_a_right_click_moves_a_space_or_closes_it_once_asked_home_staying_first(self):
        app = self.bar()

        def choices(y):
            app.menu = None
            app.handle(Mouse("press", 6, y, button=2))
            return app.menu and [choice for choice in app.menu[0].choices if choice]
        self.assertIsNone(choices(3))                               # home's
        self.assertEqual(choices(8), ["Move up", "Close space…"])  # the last's
        self.assertEqual(choices(4), ["Move down", "Close space…"])
        app.choose("Move down")
        end_jobs()                                                  # before the one after tidepool, as herdr counts
        self.assertEqual(self.calls, [BACK, ("workspace.move", {"workspace_id": "w2", "insert_index": 3})])
        choices(6)
        app.choose("Close space…")
        app.draw()
        self.assertIn("Close tidepool and its 2 tabs?", " ".join(" ".join(self.rows(app)).split()))
        app.settle_confirm(False)
        self.assertEqual(len(self.calls), 2)
        choices(6)
        app.choose("Close space…")
        app.settle_confirm(True)
        end_jobs()
        self.assertEqual(self.calls[2:], [BACK, ("workspace.close", {"workspace_id": "w3"})])

    def test_on_the_rail_the_right_click_has_the_moves_alone_in_words_that_fit(self):
        app = self.folded()
        app.handle(Mouse("press", 4, 10, button=2))
        app.draw()
        self.assertEqual(app.menu[0].choices, ["Up", "Down"])
        self.assertIn("│ Down  │", self.rows(app))
        app.choose("Up")
        end_jobs()
        self.assertEqual(self.calls, [BACK, ("workspace.move", {"workspace_id": "w3", "insert_index": 1})])
        app.open_menu(("space", "w9"), Mouse("press", 4, 10, button=2))
        app.menu = None
        app.spaces = app.spaces[:2]
        app.open_menu(("space", "w2"), Mouse("press", 4, 7, button=2))
        self.assertIsNone(app.menu)                                 # nowhere to go

    def guarded(self, *shut):
        """Cmd+V herdr's key in a home of its own, a folder for each space, those of SHUT locked."""
        set_env(self, HOME=self.state)
        os.makedirs(os.path.join(self.state, ".config", "ghostty"))
        with open(os.path.expanduser(paste.KEYS), "w", encoding="utf-8"):
            pass
        folder = lambda name: os.path.join(self.state, name)            # noqa: E731
        set_attrs(self, spaces_view.wire, project_folders=lambda _panes: {
            one["workspace_id"]: folder(one["label"]) for one in SPACES})
        for name in shut:
            locks.lock(None, folder(name), True)

    def test_a_right_click_locks_a_space_and_unlocks_it_home_too(self):
        self.guarded()
        app = self.bar()

        def choices(y):
            app.menu = None
            app.handle(Mouse("press", 6, y, button=2))
            return app.menu[0].choices
        self.assertEqual(choices(3), ["Lock"])
        self.assertEqual(choices(8), ["Move up", None, "Lock", "Close space…"])
        app.choose("Lock")
        self.settle(app)
        self.assertEqual(self.rows(app)[8], f"  {LOCK} gone")
        self.assertEqual(choices(8), ["Move up", None, "Unlock", "Close space…"])
        app.choose("Unlock")
        self.settle(app)
        self.assertEqual((locks.kept()["locked"], self.calls), ([], [BACK, BACK]))
        rail = self.bar(cols=9, rail=True)
        rail.handle(Mouse("press", 4, 10, button=2))
        self.assertEqual(rail.menu[0].choices, ["Up", "Down", None, "Lock"])

    def test_a_locked_space_is_gray_its_lock_in_the_states_place_its_wait_still_shown(self):
        self.guarded("lumen-api", "tidepool")
        app = self.bar()
        self.assertEqual(self.rows(app)[4:7:2], [f"  {LOCK} lumen-api    waiting 12m", f"  {LOCK} tidepool"])
        name = lambda y: app.canvas.rows[y][4][1].fg                    # noqa: E731
        self.assertEqual((name(4), name(6)), ("text", "muted"))         # the space in front keeps its own
        rail = self.bar(cols=9, rail=True)
        cells = [rail.canvas.rows[y][x] for y in (7, 10) for x in (3, 5)]
        self.assertEqual([ch for ch, _style in cells], ["L", LOCK, "T", LOCK])
        self.assertEqual([style.bg for _ch, style in cells], [MARKS[rail.marks["lumen-api"]]] * 2 + ["input"] * 2)
        self.assertEqual(rail.tip_for(("space", "w3")), "tidepool · locked")

    def test_without_the_guards_key_nothing_locks_and_a_lock_kept_does_not_show(self):
        self.guarded("tidepool")
        os.remove(os.path.expanduser(paste.KEYS))
        app = self.bar()
        self.assertNotIn(LOCK, "".join(self.rows(app)))
        app.handle(Mouse("press", 6, 3, button=2))
        self.assertIsNone(app.menu)

    def test_a_lock_set_elsewhere_shows_at_the_next_poll(self):
        self.guarded()
        app = self.bar()
        app.look = lambda: None
        locks.lock(None, os.path.join(self.state, "gone"), True)
        self.now += spaces_view.POLL
        self.assertTrue(app.tick())
        app.draw()
        self.assertEqual(self.rows(app)[8], f"  {LOCK} gone")

    def test_an_agent_gone_to_work_in_front_was_written_to(self):
        self.guarded()
        app, last = self.bar(), lambda: column.statefile.read(os.path.join(self.state, paste.WRITTEN)).get("pane")

        def look(status, front="w2"):
            app.got(([{**one, "focused": one["workspace_id"] == front} for one in SPACES],
                     [{**one, "agent_status": status} if one["pane_id"] == "w2:p1" else one for one in PANES]))
            return last()
        self.assertIsNone(last())                                       # tidepool's works, but is not in front
        self.assertEqual(look("working"), "w2:p1")
        os.remove(os.path.join(self.state, paste.WRITTEN))
        self.assertIsNone(look("working"))                              # at it still
        look("done")
        self.assertIsNone(look("working", front="w3"))                  # by itself, another space in front
        look("done", front="w3")
        self.assertIsNone(look("working"))                              # and so while you were coming back

    def test_a_space_keeps_its_color_and_a_new_one_takes_the_fewest_used(self):
        own, first, second, *_ = MARKS
        self.assertEqual(spaces_view.colored(["home", "a", "b"], {}), {"home": own, "a": first, "b": second})
        self.assertEqual(spaces_view.colored(["b", "c", "home"], {"b": second, "gone": first}),
                         {"b": second, "c": first, "home": own})
        self.bar()                                                  # the front tab's bar keeps them for the others
        self.assertEqual(column.kept(self.state)["marks"]["lumen-api"], first)

    def test_herdrs_word_of_a_change_asks_for_a_look_and_a_tab_come_to_the_front_at_once(self):
        app = self.bar()
        app.stale, app.front = False, False
        app.looked = self.now
        app.told(b"not json\n")
        self.assertFalse(app.stale)
        app.told(json.dumps({"data": {"type": "pane_updated"}}).encode())
        self.assertEqual((app.stale, app.front, app.due()), (True, False, self.now + spaces_view.GAP[1]))
        app.told(json.dumps({"data": {"type": "tab_focused", "tab_id": "w2:t1"}}).encode())
        self.assertEqual((app.front, app.due()), (True, self.now + spaces_view.GAP[0]))

    def test_a_machine_saved_meanwhile_brings_herdrs_own_bar_back(self):
        app, started = self.bar(), []
        set_attrs(self, spaces_view.subprocess, Popen=lambda argv, **_: started.append(argv[1:]))
        for told, settles in (("[]", 0), ('[{"label": "vps-edge"}]', 1)):
            app.herdr.text.return_value = told
            self.now = app.machines_at
            app.look_machines()
            self.settle(app)
            self.assertEqual(started, [["-B", leftbar.SETTLER, "settle"]] * settles)
        self.assertTrue(os.path.isfile(os.path.join(SRC, "fold_spaces.py")))


def pane(pane_id, label):
    return {"type": "pane", "pane_id": pane_id, "label": label}


def split(direction, ratio, first, second):
    return {"type": "split", "direction": direction, "ratio": ratio, "first": first, "second": second}


def tab(n, left=0.32, right=0.5):
    """The left bar and the agent, the right column beside both; panes wN:p0…3."""
    return split("right", right, split("right", left, pane(f"w{n}:p0", "spaces"), pane(f"w{n}:p1", "claude")),
                 split("down", 0.5, pane(f"w{n}:p2", "sidebar"), pane(f"w{n}:p3", "terminal")))


class Cells(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir="/tmp")             # a short path: a socket's name has room for 104 bytes
        self.addCleanup(shutil.rmtree, self.tmp)
        self.state = os.path.join(self.tmp, "state")
        sock = os.path.join(self.tmp, "h.sock")
        set_env(self, HERDR_SOCKET_PATH=sock, HOME=self.tmp)
        set_attrs(self, column, SETTLE=0)
        self.fake = FakeHerdrSocket(sock, {"w1:t1": (tab(1), False), "w2:t1": (tab(2), False)})
        self.addCleanup(self.fake.server.close)

    def cells(self):
        return [leftbar.read(f"w{n}:p0").cells for n in (1, 2)]

    def test_it_is_as_wide_as_kept_never_over_half_of_the_agents_side(self):
        for held, total, cells in (({"open": None, "rail": False}, 100, 32), ({"open": 41, "rail": False}, 100, 41),
                                   ({"open": 80, "rail": False}, 100, 50), ({"open": None, "rail": False}, 30, 22),
                                   ({"open": 41, "rail": True}, 100, 11), ({"open": 41, "rail": True}, 160, 17)):
            self.assertEqual(leftbar.wanted(held, total), cells)

    def test_folded_and_opened_it_is_the_same_in_every_tab_the_right_column_untouched(self):
        self.assertEqual(self.cells(), [32, 32])
        leftbar.fold(self.state, True, "w2:p0")
        self.assertEqual(self.cells(), [11, 11])
        sets = [params for method, params in self.fake.calls if method == "layout.set_split_ratio"]
        self.assertEqual([(one["tab_id"], one["path"]) for one in sets], [("w2:t1", [False]), ("w1:t1", [False])])
        leftbar.fold(self.state, False)
        self.assertEqual(self.cells(), [32, 32])

    def test_a_drag_is_kept_for_every_tab_and_past_the_least_it_folds(self):
        seen = leftbar.settle(self.state, "w1:p0", None)
        for ratio, cells, held in ((0.4, [40, 40], {"open": 40, "rail": False}),
                                   (0.15, [11, 11], {"open": 40, "rail": True}),
                                   (0.3, [30, 30], {"open": 30, "rail": False})):
            self.fake.tabs["w1:t1"][0]["first"]["ratio"] = ratio
            seen = leftbar.settle(self.state, "w1:p0", seen)
            self.assertEqual((self.cells(), leftbar.kept(self.state)), (cells, held))

    def test_a_window_or_a_right_column_changed_sets_it_back_as_kept(self):
        seen = leftbar.settle(self.state, "w1:p0", None)
        self.fake.width = 300
        self.assertEqual(leftbar.settle(self.state, "w1:p0", seen).cells, 32)
        self.assertIsNone(leftbar.kept(self.state)["open"])

    def test_beside_the_right_column_alone_it_is_left_as_it_is(self):
        root = split("right", 0.5, pane("w1:p0", "spaces"),
                     split("down", 0.5, pane("w1:p2", "sidebar"), pane("w1:p3", "terminal")))
        self.fake.tabs["w1:t1"][0] = root
        self.assertIsNone(leftbar.read("w1:p0"))                    # the agent closed: that split is the column's

    def test_it_is_on_where_herdrs_own_bar_is_put_away(self):
        self.assertFalse(leftbar.on())
        os.makedirs(os.path.join(self.tmp, ".config", "herdr"))
        with open(os.path.join(self.tmp, ".config", "herdr", "config.toml"), "w", encoding="utf-8") as f:
            f.write(f"[ui]\nsidebar_min_width = 0{leftbar.PUT_AWAY}\n")
        self.assertTrue(leftbar.on())


if __name__ == "__main__":
    unittest.main()
