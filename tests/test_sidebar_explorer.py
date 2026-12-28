"""Tests for the sidebar's file view (src/plugins/sidebar/explorer.py) at 45 and 24 columns: the header, git's marks,
ignored and long names, and what keys and the mouse do (preview, new, rename, Trash, copy path, open, scroll)."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from support import SRC, FakeTerminal, end_jobs, inset_band, psd_in_preview, set_attrs, set_env, text

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import explorer  # noqa: E402
import sidebar  # noqa: E402
from explorer import Explorer  # noqa: E402
from git import NO_FOLDER, Change, Status  # noqa: E402
from tree import git_marks  # noqa: E402
from icons import glyphs, icon  # noqa: E402
from screen import Canvas  # noqa: E402
from tree import Tree  # noqa: E402
from vt import Key, Mouse  # noqa: E402
import widgets  # noqa: E402
from widgets import Action, Turns  # noqa: E402

LONG = "a-very-long-file-name-that-does-not-fit.txt"


def key(name):
    return Key("char", name) if len(name) == 1 else Key(name)


class View(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        self.root = os.path.join(tmp, "project")
        for path in ("src/app.py", "src/util.py", "docs/guide.md", "build/out.bin", "README.md", LONG, ".hidden"):
            os.makedirs(os.path.dirname(os.path.join(self.root, path)), exist_ok=True)
            with open(os.path.join(self.root, path), "w") as f:
                f.write("x\n")
        self.status = Status(branch="main", changes=[Change("src/app.py", "M"), Change(LONG, "?")],
                             ignored={"build/"})
        self.view = Explorer(Tree(self.root), icons=False)

    def path(self, rel):
        return os.path.join(self.root, rel)

    def draw(self, width=45, height=12):
        """The view HEIGHT rows high, its status and marks handed over as the app hands them (take())."""
        self.canvas = Canvas(width, height)
        if self.view.status is not self.status:
            self.view.take(self.status, git_marks(self.status, self.view.repo, self.view.tree.root))
        self.view.draw(self.canvas, 0, height, False)
        return self.canvas

    def row_of(self, name):
        return next(y for y in range(self.canvas.height) if name in text(self.canvas, y))

    def press(self, *names):
        actions = [self.view.handle(key(name)) for name in names]
        return actions[-1]

    def click(self, name, button=0):
        y = self.row_of(name)
        return self.view.handle(Mouse("press", text(self.canvas, y).index(name), y, button))

    def test_a_name_cut_short_says_its_path_whole_and_a_whole_one_nothing(self):
        self.draw()
        rows = {node.name: i for i, node in enumerate(self.view.list.items)}
        self.assertEqual(self.view.tip(("row", rows[LONG])), LONG)
        self.assertIsNone(self.view.tip(("row", rows["README.md"])))
        self.draw(width=80)                                                 # the pane made wider: it fits now
        self.assertIsNone(self.view.tip(("row", rows[LONG])))

    def test_a_folder_gone_is_said_so_and_an_empty_one_is_just_empty(self):
        shutil.rmtree(self.root)
        self.view.tree.reload()
        self.draw()
        self.assertEqual(text(self.canvas, 1).strip(), NO_FOLDER)
        os.mkdir(self.root)
        self.draw()
        self.assertEqual(text(self.canvas, 1).strip(), "")

    def test_an_agents_settings_file_chosen_says_its_checked_way_at_the_foot(self):
        os.makedirs(self.path(".claude"))
        with open(self.path(".claude/settings.json"), "w") as f:
            f.write("{}\n")
        self.view.tree.set_hidden(True)
        self.view.tree.toggle(self.path(".claude"))
        self.draw()
        self.view.select(self.path(".claude/settings.json"))
        canvas = self.draw(width=60)
        foot = text(canvas, canvas.height - 1)
        self.assertTrue(foot.strip().endswith("Show in Agent"))
        self.assertIn("Changes here are not", foot)
        self.assertEqual(self.view.handle(Mouse("press", foot.index("Show"), canvas.height - 1, 0)),
                         Action("show_agent", (self.path(".claude/settings.json"),)))
        self.view.select(self.path("README.md"))
        canvas = self.draw(width=60)
        self.assertNotIn("Show in Agent", text(canvas, canvas.height - 1))

    def test_the_header_names_the_root(self):
        self.assertTrue(text(self.draw(), 0).strip().startswith("project"))

    def test_a_header_button_under_the_mouse_lights_up(self):
        canvas = self.draw()
        marks = [glyphs(self.view.icons)[name] for name in ("new_file", "new_folder", "refresh", "collapse",
                                                             "eye_closed")]
        x = text(canvas, 0).index(marks[2])
        self.view.handle(Mouse("move", x, 0, 3))
        canvas = self.draw()
        colors = [canvas.rows[0][text(canvas, 0).index(mark)][1].fg for mark in marks]
        self.assertEqual(colors, ["muted", "muted", "text", "muted", "muted"])

    def test_the_headers_eye_shows_the_hidden_files_as_dot_does(self):
        canvas = self.draw()
        x = text(canvas, 0).index(glyphs(self.view.icons)["eye_closed"])
        self.assertEqual(self.view.tip("hidden"), "Show Hidden Files")
        self.assertEqual(self.view.handle(Mouse("press", x, 0, 0)), Action("show_hidden", (True,)))
        canvas = self.draw()
        self.assertIn(glyphs(self.view.icons)["eye"], text(canvas, 0))       # open while they show
        self.assertEqual(self.view.tip("hidden"), "Hide Hidden Files")

    def test_the_tree_starts_right_under_its_header(self):
        canvas = self.draw()
        self.assertNotEqual(text(canvas, 1).strip(), "")
        self.assertEqual(canvas.hit(5, 1), ("row", 0))                      # the first entry

    def test_a_nerd_font_icon_keeps_a_cell_of_air_before_the_name(self):
        # the terminal draws a Nerd Font icon two cells wide, over the blank after it: a second blank keeps the air
        self.view = Explorer(Tree(self.root), icons=True)
        canvas = self.draw()
        line = text(canvas, self.row_of("README.md"))
        name = line.index("README.md")
        self.assertEqual(line[name - 2:name], "  ")
        self.assertNotEqual(line[name - 3], " ")                            # the icon, right before the two blanks

    def test_the_chosen_row_stands_a_cell_in_from_each_side_its_content_a_cell_inside(self):
        # as Changes' field and button stand: the guides, the chevron and the name a cell inside the highlight, git's
        # mark a cell inside its end
        self.press("down", "down")                                          # src: its chevron, its ●
        inset_band(self, self.draw(), self.row_of("src"))
        self.press("enter", "down")                                         # app.py under it: its guide, its M
        inset_band(self, self.draw(), self.row_of("app.py"))
        self.view.hover, self.view.list.index = self.view.list.index, 0     # under the mouse: the hover's, the same
        inset_band(self, self.draw(), self.row_of("app.py"), lit="hover")

    def test_the_header_icons_have_room_between_them(self):
        canvas = self.draw()
        icons = [x for x, (ch, _) in enumerate(canvas.rows[0]) if ch.strip() and x > 20]
        self.assertEqual(len(icons), 5)                                     # the eye the fifth, as the app's
        self.assertTrue(all(b - a >= 3 for a, b in zip(icons, icons[1:])), icons)

    def test_git_marks_on_the_right_edge(self):
        canvas = self.draw()
        y = self.row_of("src")
        self.assertEqual(text(canvas, y)[42], "●")
        self.assertEqual(canvas.rows[y][42][1].fg, "modified")
        self.press("down", "down", "enter")                       # open src
        canvas = self.draw()
        y = self.row_of("app.py")
        self.assertEqual(text(canvas, y)[42], "M")
        self.assertEqual(canvas.rows[y][42][1].fg, "modified")
        self.assertEqual(text(canvas, self.row_of("util.py"))[42], " ")

    def test_the_stronger_change_gives_the_mark(self):
        self.status = Status(staged=[Change("src/util.py", "A")],
                             changes=[Change("src/util.py", "M"), Change("src/app.py", "U")])
        self.press("down", "down", "enter")
        canvas = self.draw()
        self.assertEqual(text(canvas, self.row_of("util.py"))[42], "A")       # added, then edited: still new
        self.assertEqual(text(canvas, self.row_of("app.py"))[42], "!")
        self.assertEqual(canvas.rows[self.row_of("src")][42][1].fg, "conflict")

    def test_a_files_icon_wears_its_types_color_and_a_folders_the_accent(self):
        self.view.icons = True
        canvas = self.draw()
        for name, role in (("README.md", "done"), ("src", "accent")):
            y = self.row_of(name)
            x = text(canvas, y).index(icon(name, is_dir=name == "src"))
            self.assertEqual(canvas.rows[y][x][1].fg, role)

    def test_an_ignored_row_is_faint(self):
        canvas = self.draw()
        y = self.row_of("build")
        x = text(canvas, y).index("build")
        self.assertEqual(canvas.rows[y][x][1].fg, "ignored")

    def test_nothing_runs_past_the_edge_at_24_columns(self):
        canvas = self.draw(width=24)
        y = self.row_of("a-very")
        self.assertIn("…", text(canvas, y))
        self.assertEqual(text(canvas, y)[21], "U")                          # a cell inside a highlight's end
        self.assertEqual(canvas.rows[y][21][1].fg, "added")
        self.assertTrue(text(canvas, 0).strip().startswith("project"))

    def test_enter_opens_a_folder_and_previews_a_file(self):
        self.draw()
        self.assertIsNone(self.press("down", "down", "enter"))
        self.draw()
        self.assertEqual(self.row_of("app.py"), self.row_of("src") + 1)
        self.assertEqual(self.press("down", "enter"), Action("open_file", (self.path("src/app.py"),)))

    def test_a_folder_opened_turns_its_chevron_through_45_degrees(self):
        now = [10.0]
        set_attrs(self, widgets, TURN=0.08, TURNS=Turns(clock=lambda: now[0]))
        self.draw()
        self.click("src")
        self.draw()
        self.assertEqual(text(self.canvas, self.row_of("src")).split()[0], "⌟")
        now[0] += widgets.TURN
        self.draw()
        self.assertEqual(text(self.canvas, self.row_of("src")).split()[0], glyphs(False)["open"])

    def test_left_and_right_walk_the_tree(self):
        self.draw()
        self.press("down", "down", "right", "right")             # open src, then step into it
        self.assertEqual(self.view.list.selected().path, self.path("src/app.py"))
        self.press("left")
        self.assertEqual(self.view.list.selected().path, self.path("src"))
        self.press("left")
        self.draw()
        self.assertFalse(any("app.py" in text(self.canvas, y) for y in range(12)))

    def test_a_click_previews_a_file_and_opens_a_folder(self):
        self.draw()
        self.assertEqual(self.click("README.md"), Action("open_file", (self.path("README.md"),)))
        self.assertIsNone(self.click("docs"))
        self.draw()
        self.assertIn("guide.md", text(self.canvas, self.row_of("docs") + 1))

    def test_n_names_a_new_file_in_the_chosen_folder(self):
        self.draw()
        self.press("down", "down", "n")                           # src chosen
        for ch in "new.txt":
            self.press(ch)
        self.draw()
        self.assertEqual(self.row_of("new.txt"), self.row_of("src") + 1)
        self.assertEqual(self.press("enter"), Action("new_file", (self.path("src"), "new.txt")))

    def test_shift_n_names_a_new_folder_next_to_a_file_and_esc_cancels(self):
        self.draw()
        self.press("end", "N", "x")
        self.press("esc")
        self.draw()
        self.assertFalse(any(text(self.canvas, y).strip() == "x" for y in range(12)))
        self.press("N", "x")
        self.assertEqual(self.press("enter"), Action("new_folder", (self.root, "x")))

    def test_a_name_a_question_or_a_menu_takes_the_keys(self):
        self.draw()
        self.assertFalse(self.view.editing)
        self.press("n")
        self.assertTrue(self.view.editing)
        self.press("esc")
        self.assertFalse(self.view.editing)
        self.press("delete")                                     # a question or a menu holds the keys too
        self.assertTrue(self.view.editing)
        self.press("esc", "m")
        self.assertTrue(self.view.editing)

    def test_r_renames(self):
        self.draw()
        self.press("end", "r", "backspace", "backspace", "T", "X", "T")       # the cursor starts at the end
        self.assertEqual(self.press("enter"), Action("rename", (self.path("README.md"), "README.TXT")))

    def test_delete_asks_before_the_trash(self):
        self.draw()
        self.assertIsNone(self.press("end", "delete"))
        self.draw()
        self.assertTrue(any("Move README.md to the Trash?" in text(self.canvas, y) for y in range(12)))
        self.assertEqual(self.press("y"), Action("trash", (self.path("README.md"),)))
        self.assertIsNone(self.press("delete", "enter"))          # Enter presses Cancel unless Tab chose Move
        self.assertIsNone(self.press("delete", "esc"))
        self.draw()
        self.assertFalse(any("Trash?" in text(self.canvas, y) for y in range(12)))

    def test_the_right_click_menu_copies_the_path(self):
        self.draw()
        self.assertIsNone(self.click("README.md", button=2))
        self.draw()
        self.assertEqual(self.click("Copy Path"), Action("copy_path", (self.path("README.md"),)))
        self.draw()
        self.assertFalse(any("Copy Path" in text(self.canvas, y) for y in range(12)))

    def test_over_ssh_nothing_opens_in_a_browser(self):
        set_env(self, SSH_CONNECTION="the client and this machine")
        with open(self.path("page.html"), "w") as f:
            f.write("x\n")
        self.view = Explorer(Tree(self.root), icons=False)
        self.draw()
        self.click("page.html", button=2)
        self.draw()
        self.assertFalse(any("Open in Browser" in text(self.canvas, y) for y in range(12)))

    def test_a_page_a_pdf_or_an_image_opens_in_the_browser(self):
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        for name in ("page.html", "paper.pdf", "shot.webp"):
            with open(self.path(name), "w") as f:
                f.write("x\n")
        self.view = Explorer(Tree(self.root), icons=False)
        for name, offered in (("page.html", True), ("paper.pdf", True), ("shot.webp", True), ("README.md", False)):
            with self.subTest(name=name):
                self.draw()
                self.click(name, button=2)
                self.draw()
                if offered:
                    self.assertEqual(self.click("Open in Browser"), Action("open_browser", (self.path(name),)))
                else:
                    self.assertFalse(any("Open in Browser" in text(self.canvas, y) for y in range(12)))
                    self.view.close_menu()

    def test_a_picture_no_browser_shows_opens_in_preview(self):
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        with open(self.path("art.psd"), "w") as f:
            f.write("x\n")
        self.view = Explorer(Tree(self.root), icons=False)
        self.draw()
        with mock.patch.object(explorer.media, "opener", psd_in_preview):
            self.click("art.psd", button=2)
            self.draw()
            self.assertEqual(self.click("Open in Preview"), Action("open_browser", (self.path("art.psd"),)))

    def test_a_clip_opens_in_the_player(self):
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        with open(self.path("demo.mp4"), "w") as f:
            f.write("x\n")
        self.view = Explorer(Tree(self.root), icons=False)
        self.draw()
        self.click("demo.mp4", button=2)
        self.draw()
        self.assertEqual(self.click("Open in Player"), Action("open_browser", (self.path("demo.mp4"),)))

    def test_close_preview_is_offered_while_the_workspace_shows_one(self):
        def offered(name=None):
            self.view.close_menu()
            self.draw()
            if name:
                self.click(name, button=2)
            else:                                                            # the blank under the tree
                self.view.handle(Mouse("press", 5, 11, 2))
            self.draw()
            return any("Close Preview" in text(self.canvas, y) for y in range(12))
        self.assertFalse(offered("README.md"))                               # the sidebar alone: no preview tab
        self.view.preview = self.path("preview-w1.json")
        self.assertFalse(offered("README.md"))                               # none shown in the workspace now
        with open(self.view.preview, "w") as f:
            f.write("{}")
        self.assertTrue(offered("README.md"))
        self.assertTrue(offered())
        self.assertEqual(self.click("Close Preview"), Action("close_preview"))

    def test_a_folders_menu_offers_a_new_workspace_once_herdr_folds_picker_is_there(self):
        def menu_of(name):
            self.view.close_menu()
            self.draw()
            self.click(name, button=2)
            self.draw()
            return [y for y in range(12) if "New space" in text(self.canvas, y)]
        self.assertEqual(menu_of("src"), [])                     # the sidebar on its own: no folder picker
        self.view.opens_workspace = True
        self.assertTrue(menu_of("src"))
        self.assertEqual(self.view.menu.menu.choices[-1], "New space")       # after the folder's own, as the app's
        self.assertEqual(self.click("New space"), Action("new_workspace", (self.path("src"),)))
        self.assertEqual(menu_of("README.md"), [])               # a file is no workspace

    def test_the_wheel_scrolls_the_list(self):
        for i in range(30):
            with open(self.path(f"file{i:02d}.txt"), "w"):
                pass
        self.view.tree.reload()
        self.draw(height=6)
        second = text(self.canvas, 2)                                       # the first entry is under the header
        self.view.handle(Mouse("wheel_down", 5, 3))
        self.draw(height=6)
        self.assertEqual(text(self.canvas, 1), second)                      # a row a step
        self.assertEqual(self.view.list.index, 0)

    def test_dot_shows_hidden_files_and_the_header_buttons_work(self):
        self.draw()
        self.assertEqual(self.press("."), Action("show_hidden", (True,)))
        self.draw()
        self.row_of(".hidden")
        self.assertEqual(self.press("R"), Action("refresh"))
        self.press("down", "down", "enter")
        self.draw()
        targets = {target: (x0, y) for y, x0, _, target in self.canvas.regions if isinstance(target, str)}
        self.view.handle(Mouse("press", *targets["collapse"]))
        self.draw()
        self.assertFalse(any("app.py" in text(self.canvas, y) for y in range(12)))
        self.assertEqual(self.view.handle(Mouse("press", *targets["refresh"])), Action("refresh"))


class Opening(unittest.TestCase):
    """Files' Enter, a click, a search's hit and the Agent panel's Open: text in the user's editor, in a tab of its own;
    what is drawn in the preview tab; without an editor, the preview and a word why."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())          # the sidebar's root is the folder's real path
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, HERDR_WORKSPACE_ID="w1", EDITOR="code -w", VISUAL=None)
        self.folder = os.path.join(self.tmp, "lumen-api")
        os.makedirs(os.path.join(self.folder, "config"))
        for name, data in (("config/limits.json", b"{}\n"), ("shot.png", b"\x89PNG")):
            with open(os.path.join(self.folder, name), "wb") as f:
                f.write(data)
        self.app = sidebar.App(self.folder, FakeTerminal(60, 40), mock.Mock(call=lambda *args: {}),
                               os.path.join(self.tmp, "state"))
        self.edited, self.previewed, self.laid = [], [], []

        def open_editor(herdr, workspace, root, path, argv, state_dir, lay_out, name=None):
            self.edited.append((root, path, argv, name))
            self.laid.append(lay_out)
            return "w1:p9", "w1:t3"
        set_attrs(self, sidebar.preview, open_editor=open_editor, gone_at_once=lambda herdr, pane: self.gone)
        self.app.open_preview = lambda spec, root: self.previewed.append(spec["title"])
        self.gone = False

    def open(self, name, line=None):
        self.app.open_file(os.path.join(self.folder, name), line)
        end_jobs()
        self.app.collect()

    def test_text_opens_in_the_users_editor_at_its_line(self):
        self.open("config/limits.json", 3)
        self.assertEqual(self.edited, [(self.folder, os.path.join(self.folder, "config/limits.json"), ["code", "-w"],
                                        None)])
        self.assertEqual(self.previewed, [])

    def test_its_tab_gets_this_ones_panes_and_a_sidebar_where_this_one_is(self):
        """The right column stays on screen when a file opens; one closed by hand here stays closed there."""
        set_env(self, HERDR_PANE_ID="w1:p2")
        listed = [{"pane_id": "w1:p1", "tab_id": "w1:t1", "label": "claude"},
                  {"pane_id": "w1:p2", "tab_id": "w1:t1", "label": "sidebar"},
                  {"pane_id": "w1:p8", "tab_id": "w1:t3", "label": "sidebar"}]
        self.app.herdr = mock.Mock(call=lambda *args: {"pane": listed[1], "panes": listed})
        self.open("config/limits.json")
        with mock.patch.object(sidebar.panes, "bring") as bring, mock.patch.object(sidebar.column, "copy") as copy:
            self.laid[0]("w1:t3")
        self.assertEqual(bring.call_args.args[1:], ("w1:t3", {"sidebar"}, self.app.state_dir))
        copy.assert_called_once_with("w1:p2", "w1:p8")
        with open(sidebar.preview.seed_file(self.app.state_dir, "w1:t3")) as f:
            self.assertEqual(json.load(f)["show"], "files")

    def test_an_editor_that_opened_its_own_window_says_so(self):
        os.environ["EDITOR"] = "code"
        self.gone = True
        self.open("config/limits.json")
        self.assertEqual(self.app.note, "Opened in code, outside herdr")

    def test_a_picture_opens_in_the_preview_and_without_an_editor_text_does_too(self):
        self.open("shot.png")
        os.environ.pop("EDITOR")
        with mock.patch.object(sidebar.preview, "editor", return_value=None):
            self.open("config/limits.json")
        self.assertEqual((self.previewed, self.edited), (["shot.png", "config/limits.json"], []))
        self.assertEqual(self.app.note, "No editor found: set $EDITOR")


if __name__ == "__main__":
    unittest.main()
