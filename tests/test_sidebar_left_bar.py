"""Tests for the TUI's left rail, herdr's own bar folded: spaces_view.py (the letters, the clicks, the keys, the right
click's menu) and leftbar.py (its cells, set back after a drag or a resize) through a stand-in herdr socket."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from support import SRC, FakeHerdrSocket, FakeTerminal, end_jobs, set_attrs, set_env, text

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import column  # noqa: E402
import leftbar  # noqa: E402
import spaces_view  # noqa: E402
import theme  # noqa: E402
from icons import MARKS  # noqa: E402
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
         {"pane_id": "w2:p1", "tab_id": "w2:t1", "workspace_id": "w2", "agent": "claude"},
         {"pane_id": "w3:p1", "tab_id": "w3:t1", "workspace_id": "w3", "agent": "codex"}]

BACK = ("pane.focus", {"pane_id": "w2:p1"})                 # the keys to the agent again, before the rail's own call


class View(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)
        self.calls, self.now = [], 100.0
        set_attrs(self, column, call=lambda method, params: self.calls.append((method, params)) or {})
        self.addCleanup(end_jobs)

    def rail(self, rows=30, spaces=SPACES):
        with open(os.path.join(self.state, "colors.json"), "w", encoding="utf-8") as f:
            json.dump({"panel": "#1e1e2e"}, f)
        app = spaces_view.SpacesView(FakeTerminal(9, rows), mock.Mock(), self.state, lambda: self.now, "w2:p0")
        app.listening = True                                        # no thread on a socket here
        app.got((spaces, PANES))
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

    def test_each_space_is_its_letter_on_a_square_with_nothing_beside_or_behind_it(self):
        app = self.rail()
        self.assertEqual(self.rows(app)[:17], [
            "", "    »", "",
            "  ▄▄▄▄▄", "    ~", "  ▀▀▀▀▀", "  ▄▄▄▄▄", "    L", "  ▀▀▀▀▀", "  ▄▄▄▄▄", "    T", "  ▀▀▀▀▀",
            "  ▄▄▄▄▄", "    G", "  ▀▀▀▀▀", "", "    +"])
        own, *others = MARKS.values()
        paler = [theme.mix(color, "#1e1e2e", theme.PALER) for color in (own, others[1], others[2])]
        for y, color in zip((4, 7, 10, 13), (paler[0], "selection", *paler[1:])):
            self.assertEqual(self.backs(app, y), ["bar"] * 2 + [color] * 5 + ["bar"] * 2)
            self.assertEqual([app.canvas.rows[row][2][1].fg for row in (y - 1, y + 1)], [color] * 2)

    def test_under_the_mouse_a_square_has_its_full_color_until_the_mouse_is_still(self):
        app = self.rail()
        full = MARKS["ansi4"]
        app.handle(Mouse("move", 4, 9))                             # tidepool's upper half row
        app.draw()
        self.assertEqual(self.backs(app, 10)[2:7], [full] * 5)
        self.now += spaces_view.TIP_DELAY
        app.tick()
        app.draw()
        self.assertIn("tidepoo", "".join(self.rows(app)))           # the name its letter stands for, under it
        self.now += spaces_view.STILL
        self.assertTrue(app.tick())
        app.draw()
        self.assertNotIn(full, self.backs(app, 10))
        self.assertNotIn("tidepoo", "".join(self.rows(app)))

    def test_its_button_is_the_docks_a_block_lit_under_the_mouse_alone(self):
        app = self.rail()
        self.assertEqual(set(self.backs(app, 1)), {"bar"})
        app.handle(Mouse("move", 4, 1))
        app.draw()
        self.assertEqual(self.backs(app, 1), ["bar"] * 2 + ["hover"] * 5 + ["bar"] * 2)
        self.assertEqual([text(app.canvas, y)[2:7] for y in (0, 2)], ["▄" * 5, "▀" * 5])

    def test_more_than_fits_turns_by_the_wheel(self):
        app = self.rail(rows=16, spaces=[space(f"w{n}", f"{n} repo", "main") for n in range(1, 10)])
        self.assertEqual([row.strip() for row in self.rows(app)[4::3]], ["1", "2", "3", "4"])
        for _ in range(9):
            app.handle(Mouse("wheel_down", 5, 5))
        app.draw()
        self.assertEqual([row.strip() for row in self.rows(app)[4::3]], ["7", "8", "9", "+"])

    def test_its_button_opens_herdrs_own_bar_again(self):
        started, app = [], self.rail()
        set_attrs(self, spaces_view.subprocess, Popen=lambda argv, **_: started.append(argv[1:]))
        app.handle(Mouse("press", 4, 1))
        self.assertEqual(started, [["-B", spaces_view.FOLDER]])
        self.assertTrue(os.path.isfile(os.path.join(SRC, "fold_spaces.py")))

    def test_a_click_shows_a_space_and_plus_asks_for_a_new_one(self):
        app = self.rail()
        for y in (10, 16):
            app.handle(Mouse("press", 4, y))
            end_jobs()
        self.assertEqual(self.calls, [BACK, ("workspace.focus", {"workspace_id": "w3"}),    # the keys back first
                                      BACK, ("workspace.create", {"focus": True})])

    def test_the_arrows_go_from_its_own_space_and_enter_shows_the_one_reached(self):
        app = self.rail()
        app.handle(Key("enter"))                                    # nothing reached yet
        app.handle(Key("down"))
        app.draw()
        self.assertEqual(self.backs(app, 10)[2:7], [MARKS["ansi4"]] * 5)
        app.handle(Key("enter"))
        end_jobs()
        self.assertEqual(self.calls, [BACK, ("workspace.focus", {"workspace_id": "w3"})])
        app.handle(Focus(False))
        self.assertIsNone(app.at)

    def test_its_keys_are_those_of_herdrs_own_list_too(self):
        app = self.rail()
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

    def test_a_right_click_moves_a_space_home_staying_first(self):
        app = self.rail()

        def choices(y):
            app.menu = None
            app.handle(Mouse("press", 4, y, button=2))
            app.draw()
            return app.menu and app.menu[0].choices
        self.assertIsNone(choices(4))                               # home's
        self.assertEqual((choices(7), choices(13), choices(10)), (["Down"], ["Up"], ["Up", "Down"]))
        self.assertIn("│ Down  │", self.rows(app))
        app.choose("Up")
        end_jobs()
        self.assertEqual(self.calls, [BACK, ("workspace.move", {"workspace_id": "w3", "insert_index": 1})])
        choices(7)
        app.choose("Down")
        end_jobs()                                                  # before the one after tidepool, as herdr counts
        self.assertEqual(self.calls[2:], [BACK, ("workspace.move", {"workspace_id": "w2", "insert_index": 3})])
        choices(7)
        app.handle(Mouse("press", 4, 20))                           # beside the menu: it goes, nothing asked
        self.assertEqual((app.menu, len(self.calls)), (None, 4))
        app.spaces = app.spaces[:2]
        self.assertIsNone(choices(7))                               # nowhere to go

    def test_a_space_keeps_its_color_and_a_new_one_takes_the_fewest_used(self):
        own, first, second, *_ = MARKS
        self.assertEqual(spaces_view.colored(["home", "a", "b"], {}), {"home": own, "a": first, "b": second})
        self.assertEqual(spaces_view.colored(["b", "c", "home"], {"b": second, "gone": first}),
                         {"b": second, "c": first, "home": own})
        self.rail()                                                 # the front tab's bar keeps them for the others
        self.assertEqual(column.kept(self.state)["marks"]["lumen-api"], first)

    def test_herdrs_word_of_a_change_asks_for_a_look_and_a_tab_come_to_the_front_at_once(self):
        app = self.rail()
        app.stale, app.front = False, False
        app.looked = self.now
        app.told(b"not json\n")
        self.assertFalse(app.stale)
        app.told(json.dumps({"data": {"type": "pane_updated"}}).encode())
        self.assertEqual((app.stale, app.front, app.due()), (True, False, self.now + spaces_view.GAP[1]))
        app.told(json.dumps({"data": {"type": "tab_focused", "tab_id": "w2:t1"}}).encode())
        self.assertEqual((app.front, app.due()), (True, self.now + spaces_view.GAP[0]))

    def test_a_machine_saved_meanwhile_brings_herdrs_own_bar_back(self):
        app, started = self.rail(), []
        set_attrs(self, spaces_view.subprocess, Popen=lambda argv, **_: started.append(argv[1:]))
        for told, settles in (("[]", 0), ('[{"label": "vps-edge"}]', 1)):
            app.herdr.text.return_value = told
            self.now = app.machines_at
            app.look_machines()
            self.settle(app)
            self.assertEqual(started, [["-B", spaces_view.FOLDER, "settle"]] * settles)
        self.assertTrue(os.path.isfile(os.path.join(SRC, "fold_spaces.py")))


def pane(pane_id, label):
    return {"type": "pane", "pane_id": pane_id, "label": label}


def split(direction, ratio, first, second):
    return {"type": "split", "direction": direction, "ratio": ratio, "first": first, "second": second}


def tab(n, left=0.32, right=0.5):
    """The left rail and the agent, the right column beside both; panes wN:p0…3."""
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

    def test_it_is_a_mark_wide_or_the_least_herdr_gives_a_mark_on_its_middle(self):
        for total, cells in ((30, 11), (100, 11), (160, 17)):
            self.assertEqual(leftbar.wanted(total), cells)

    def test_its_own_tabs_is_set_back_after_a_drag_or_a_resize_the_right_column_untouched(self):
        leftbar.settle("w1:p0")
        self.assertEqual(self.cells(), [11, 32])
        self.fake.width = 300
        leftbar.settle("w1:p0")
        self.assertEqual(self.cells(), [leftbar.wanted(150), 48])
        leftbar.settle("w1:p0")                                     # as it is to be: herdr is not asked again
        self.assertEqual([params["path"] for method, params in self.fake.calls if method == "layout.set_split_ratio"],
                         [[False]] * 2)

    def test_beside_the_right_column_alone_it_is_left_as_it_is(self):
        root = split("right", 0.5, pane("w1:p0", "spaces"),
                     split("down", 0.5, pane("w1:p2", "sidebar"), pane("w1:p3", "terminal")))
        self.fake.tabs["w1:t1"][0] = root
        self.assertIsNone(leftbar.read("w1:p0"))                    # the agent closed: that split is the column's

    def test_it_is_on_while_herdrs_own_bar_is_put_away(self):
        self.assertFalse(leftbar.on())
        os.makedirs(os.path.join(self.tmp, ".config", "herdr"))
        with open(os.path.join(self.tmp, ".config", "herdr", "config.toml"), "w", encoding="utf-8") as f:
            f.write(f"[ui]\nsidebar_min_width = 0{leftbar.PUT_AWAY}\n")
        self.assertTrue(leftbar.on())
        self.assertIn("spaces_view.py", leftbar.command())


if __name__ == "__main__":
    unittest.main()
