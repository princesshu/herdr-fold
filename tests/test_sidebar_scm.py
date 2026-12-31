"""Tests for the sidebar's Changes view (src/plugins/sidebar/scm.py): the message field, Commit and its menu, the
changes, staging, Discard and a secret-looking file's commit only after a question, the graph, unusual states, the
branch's pull request and a new one's form."""
import json
import os
import sys
import time
import unittest
from dataclasses import replace

from support import SRC, inset_band, set_attrs, text

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
from git import Change, Commit, Status  # noqa: E402
from github import Pull  # noqa: E402
from pulls import PullForm  # noqa: E402
from scm import MESSAGE_ROWS, Entry, Folder, Gap, Scm, Section  # noqa: E402
from icons import glyphs, icon  # noqa: E402
from screen import CONTENT, Canvas  # noqa: E402
from vt import Key, Mouse  # noqa: E402
import widgets  # noqa: E402
from widgets import Action  # noqa: E402

OPEN, CLOSED = glyphs(False)["open"], glyphs(False)["closed"]     # its folds without a Nerd Font
LETTER = -CONTENT - 1              # git's letter's column, from a row's end: the last one its content has


def key(name, **mods):
    return Key("char", name, **mods) if len(name) == 1 else Key(name, **mods)


def changes():
    return Status(branch="main", upstream="origin/main", ahead=1, staged=[Change("src/new.py", "A")],
                  changes=[Change("src/app.py", "M"), Change("old.txt", "D"), Change("notes.local", "M"),
                           Change("draft.md", "?")])


def history():
    return [Commit(f"{i:07x}", f"commit number {i}", "dev", ("main", "origin/main") if i == 0 else (), i == 0)
            for i in range(20)]


class View(unittest.TestCase):
    def setUp(self):
        set_attrs(self, widgets, TURN=0)                  # each fold at rest at once: Turning has the turn's own tests
        self.view = Scm(icons=False)
        self.status, self.graph = changes(), history()

    def draw(self, width=45, height=40, roomy=True):
        self.canvas = Canvas(width, height)
        self.view.status, self.view.graph = self.status, self.graph       # as the app hands them over
        self.view.draw(self.canvas, 0, height, roomy)
        return self.canvas

    def rows(self):
        return [text(self.canvas, y) for y in range(self.canvas.height)]

    def shown(self):
        """Every row's text, joined: a question may wrap onto the next row."""
        return " ".join(line.strip() for line in self.rows() if line.strip())

    def row_of(self, part):
        return next(y for y, line in enumerate(self.rows()) if part in line)

    def at(self, part, offset=0):
        y = self.row_of(part)
        return text(self.canvas, y).index(part) + offset, y

    def click(self, part, button=0):
        x, y = self.at(part)
        return self.view.handle(Mouse("press", x, y, button))

    def press(self, *names):
        return [self.view.handle(key(name)) for name in names][-1]

    def target(self, name):
        return next((x0, y) for y, x0, _, target in self.canvas.regions if target == name)

    def test_a_chosen_row_stands_a_cell_in_from_each_side_its_content_a_cell_inside(self):
        # as the message and Commit stand above them: a section's chevron and its counts, a change's name and
        # git's letter, a section's hover icons, a commit's line cut short, each a cell inside the highlight
        self.draw()
        for index, part in ((0, "Staged changes"), (1, "new.py")):
            self.view.focus, self.view.list.index = "list", index
            inset_band(self, self.draw(), self.row_of(part))
        self.view.hover = 3                                                 # Changes under the mouse: its icons
        inset_band(self, self.draw(), self.row_of(f"{OPEN} Changes"), lit="hover")
        self.view.hover, self.view.focus, self.view.graph_list.index = None, "graph", 1     # commit number 0
        inset_band(self, self.draw(width=30), self.row_of("commit number 0"))

    def test_the_wheel_over_a_long_message_scrolls_it(self):
        """A message taller than its field (an AI's): the wheel over it shows its other rows; the changes stay."""
        self.view.field.insert("\n".join(f"line {n}" for n in range(12)))
        self.view.field.cursor = 0
        self.draw()
        top = self.view.list.top
        self.view.handle(Mouse("wheel_down", *self.target("input"), 0))
        self.draw()
        self.assertIn("line 1", self.shown())
        self.assertNotIn("line 0", self.shown())
        self.assertEqual(self.view.list.top, top)

    def test_the_wheel_moves_the_message_while_it_is_selected(self):
        """A drag holds the left button: the wheel then moves the message, wherever the mouse is."""
        self.view.field.insert("\n".join(f"line {n}" for n in range(12)))
        self.view.field.cursor = 0
        self.draw()
        self.view.handle(Mouse("press", *self.at("line 0"), 0))
        self.view.handle(Mouse("wheel_down", *self.at("Graph"), 0))
        self.draw()
        self.assertIn("line 1", self.shown())
        self.assertNotIn("line 0", self.shown())

    def test_the_repository_row_stands_above_the_message_as_vs_codes(self):
        """Its heading folds it; under it the repository's name, ⎇ its branch (* with changes), ↻ with how far it is
        from its upstream, and ⋯; nothing of it without a repository."""
        self.draw()
        self.assertNotIn("Repositories", self.shown())
        self.view.repo, self.view.github = "/work/lumen-api", "acme/lumen-api"
        self.draw()
        self.assertEqual(self.row_of(f"{OPEN} Repositories"), 0)
        row = text(self.canvas, 1)
        self.assertEqual(row.split(), ["▣", "lumen-api", "⎇", "main*", "↻", "0↓", "1↑", "⋯"])
        self.assertTrue(text(self.canvas, 2).startswith(" ▄▄▄"))              # the message's edge right under it
        self.assertEqual(min(self.rows_where(5, "input")), 3)
        self.assertIn("Graph", text(self.canvas, self.canvas.height - 1 - len(self.graph)))   # still at the bottom
        self.assertEqual(self.click("Repositories"), Action("remember_folded", (["repositories"],)))
        self.draw()
        self.assertNotIn("lumen-api", self.shown())

    def test_a_long_branch_is_cut_between_the_name_and_the_sync(self):
        """In a narrow pane the branch gives way: the name starts the row, ↻ and ⋯ stay whole at its end, ⋯ its menu."""
        self.view.repo = "/work/lumen-api"
        self.status = Status(branch="claude/issue-42-pagination-empty-page", upstream="origin/main", ahead=1)
        for cells in (36, 24):
            self.draw(width=cells)
            row = text(self.canvas, 1).split()
            self.assertEqual(row[0], "▣", (cells, row))
            self.assertTrue("lumen-api".startswith(row[1].rstrip("…")), (cells, row))
            self.assertEqual(row[-4:], ["↻", "0↓", "1↑", "⋯"], (cells, row))
        self.assertIn("…", text(self.canvas, 1))                               # at 24, the branch cut or gone
        self.draw(width=36)
        self.assertEqual(text(self.canvas, 1).split()[1:3], ["lumen-api", "⎇"])     # the name whole, the branch cut
        self.click("⋯")
        self.draw(width=36)
        self.assertEqual(self.view.menu.choices[:2], ["Pull", "Push"])

    def test_the_repository_rows_menu_pulls_pushes_and_opens_its_page(self):
        self.view.repo, self.view.github = "/work/lumen-api", "acme/lumen-api"
        self.draw()
        self.click("⋯")
        self.draw()
        self.assertEqual(self.view.menu.choices, ["Pull", "Push", "Open on GitHub"])
        self.assertEqual(self.click("Push"), Action("sync", ("push",)))
        self.click("⋯")
        self.draw()
        self.assertEqual(self.click("Open on GitHub"), Action("repo_web", ()))
        self.view.github = None
        self.click("⋯")
        self.assertEqual(self.view.menu.choices, ["Pull", "Push"])

    def test_the_list_follows_the_buttons_edge_and_its_sections_stand_apart(self):
        self.draw()
        rows = self.rows()
        edge = max(self.rows_where(5, "button")) + 1                        # the button's lower edge: its air
        self.assertEqual(self.row_of(f"{OPEN} Staged changes"), edge + 1)
        for header in (f"{OPEN} Changes", f"{OPEN} Graph"):
            self.assertEqual(rows[self.row_of(header) - 1].strip(), "", header)

    def test_the_keys_and_the_mouse_pass_over_the_space_between_sections(self):
        self.draw()
        self.view.focus, self.view.list.index = "list", 1                  # src/new.py, the one staged file
        self.press("down")
        self.assertEqual(self.view.list.selected().title, "Changes")
        self.press("up")
        self.assertEqual(self.view.list.selected().change.path, "src/new.py")
        for name in ("end", "pageup", "home", "pagedown", "pageup"):
            self.press(name)
            self.assertIsInstance(self.view.list.selected(), (Section, Entry, Commit), name)
        self.draw()
        gap = self.row_of(f"{OPEN} Changes") - 1
        self.assertIsNone(self.view.handle(Mouse("press", 5, gap, 0)))
        self.assertEqual([target for y, _, _, target in self.canvas.regions if y == gap], [])

    def test_a_choice_that_goes_away_never_leaves_the_space_chosen(self):
        # the second of two staged files is chosen and unstaged: the rebuilt list must not choose the empty row
        self.status = Status(branch="main", staged=[Change("a.py", "A"), Change("b.py", "A")],
                             changes=[Change("c.py", "M")])
        self.draw()
        self.view.focus, self.view.list.index = "list", 2
        self.status = Status(branch="main", staged=[Change("a.py", "A")],
                             changes=[Change("b.py", "M"), Change("c.py", "M")])
        self.draw()
        self.assertNotIsInstance(self.view.list.selected(), Gap)

    def bg(self, x, y):
        return self.canvas.rows[y][x][1].bg

    def rows_where(self, x, bg, last=12):
        return [y for y in range(last) if self.bg(x, y) == bg]

    def regions_of(self, name):
        return sorted({y for y, _, _, target in self.canvas.regions if target == name})

    def test_a_roomy_pane_gives_the_message_and_the_commit_the_same_square_shape(self):
        self.draw()
        w = self.canvas.width
        side, main = w - 6, w - 8                                          # the AI's and the mode's column; the message
        self.assertEqual(text(self.canvas, 0)[1:1 + main], "▄" * main)     # a half row of edge above
        self.assertEqual(self.rows_where(5, "input"), [1])                 # the text's row between the edges
        self.assertIn("Commit message", text(self.canvas, 1))
        self.assertEqual(text(self.canvas, 2)[1:1 + main], "▀" * main)     # and below
        self.assertEqual(text(self.canvas, 0)[side:side + 5], "▄" * 5)
        self.assertEqual(self.rows_where(side + 1, "selection", 4), [1])
        self.assertEqual(text(self.canvas, 1)[side + 2], "✦")               # in its middle cell
        self.assertEqual(self.regions_of("suggest"), [0, 1, 2])
        self.assertEqual(self.rows_where(5, "button"), [4])                # the commit button: the same shape
        self.assertIn("✓ Commit", text(self.canvas, 4))
        self.assertEqual((text(self.canvas, 4)[side + 2], self.bg(side + 2, 4)), ("⌄", "button"))
        self.assertIsNone(self.bg(side - 1, 4))                             # its mode is a button of its own
        self.assertEqual((self.regions_of("commit"), self.regions_of("mode")), ([3, 4, 5], [3, 4, 5]))
        self.assertIn("Staged changes", text(self.canvas, 6))               # right under the button's edge

    def test_the_star_stands_in_the_middle_of_its_button_however_long_the_message(self):
        # a field of an odd number of rows has a middle one for the star: two lines get three rows, the third empty
        for lines in range(1, 9):
            for roomy in (True, False):
                self.view.set_message("\n".join(f"line {n}" for n in range(lines)))
                self.draw(roomy=roomy)
                button, star = self.regions_of("suggest"), self.row_of("✦")
                self.assertEqual(star - button[0], button[-1] - star, (lines, roomy))
                self.assertIn(f"line {min(lines, MESSAGE_ROWS) - 1}", self.shown(), (lines, roomy))

    def test_the_button_looks_the_same_whether_the_keys_or_the_mouse_brought_the_focus(self):
        self.draw()
        label = self.rows_where(5, "button")[0]
        x = text(self.canvas, label).index("Commit")
        plain = self.canvas.rows[label][x][1]
        self.assertEqual((plain.fg, plain.bg, plain.bold, plain.underline), ("button_text", "button", True, False))
        self.view.focus, self.view.list.index = "list", 0
        self.press("up")                                                    # from the list's top to the button
        self.draw()
        self.assertEqual(self.canvas.rows[label][x][1], plain)              # no mark of its own
        self.view.handle(Mouse("press", 2, label + 6, 0))
        self.draw()
        self.assertEqual(self.canvas.rows[label][x][1], plain)

    def test_a_nerd_font_icon_keeps_a_cell_of_air_before_the_name(self):
        self.view = Scm(icons=True)
        self.draw()
        line = text(self.canvas, self.row_of("draft.md"))
        name = line.index("draft.md")
        self.assertEqual(line[name - 2:name], "  ")
        self.assertNotEqual(line[name - 3], " ")
        header = text(self.canvas, self.row_of("Changes"))
        self.assertEqual(header[header.index("Changes") - 2:header.index("Changes")], "  ")   # after the chevron

    def test_the_graph_lines_up_with_the_files(self):
        self.view = Scm(icons=True)
        self.draw()
        file_icon = text(self.canvas, self.row_of("draft.md")).index("draft.md") - 3
        dot = text(self.canvas, self.row_of("commit number 1")).index("○")
        self.assertEqual(dot, file_icon)

    def test_a_linked_issue_shows_under_the_button_and_x_unlinks_it(self):
        self.view.linked = (42, "Login fails on Safari")
        self.draw()
        line = next(row for row in self.rows() if "Fixes #42" in row)
        self.assertIn("Fixes #42 Login fails on Safari", line)
        self.assertTrue(line.rstrip().endswith("×"))
        self.assertEqual(self.click("×"), Action("unlink", ()))
        self.view.linked = None
        self.draw()
        self.assertFalse(any("Fixes #" in row for row in self.rows()))

    def test_the_ai_button_is_codicons_sparkle(self):
        self.view = Scm(icons=True)
        self.draw()
        self.assertEqual(text(self.canvas, 1)[self.canvas.width - 4], "\uec10")       # Codicons' sparkle
        self.assertEqual(glyphs(False)["ai"], "✦")                         # without a Nerd Font

    def test_a_low_pane_keeps_them_to_one_row_each(self):
        self.draw(height=16, roomy=False)
        side = self.canvas.width - 6
        self.assertEqual((self.rows_where(5, "input"), self.rows_where(side + 2, "selection", 3)), ([0], [0]))
        self.assertEqual(self.rows_where(5, "button"), [2])                 # a row of air between them still
        self.assertEqual(self.row_of(f"{OPEN} Staged changes"), 4)                 # and between the button and the list

    def test_the_counts(self):
        self.draw()
        self.assertTrue(text(self.canvas, self.row_of("Staged changes")).rstrip().endswith(" 1 A"))
        y = self.row_of(f"{OPEN} Changes")
        said, row = text(self.canvas, y), self.canvas.rows[y]
        self.assertTrue(said.rstrip().endswith("  2 M  1 D  1 U"), said)              # each kind, not their sum alone
        self.assertEqual([row[said.index(part) + 2][1].fg for part in ("2 M", "1 D", "1 U")],
                         ["modified", "deleted", "added"])
        self.assertEqual(row[said.index("2 M")][1].fg, "text")

    def test_the_counts_give_way_to_the_sections_name_and_its_icons(self):
        self.draw(width=25)                                                   # no room for each kind: their sum
        self.assertEqual(text(self.canvas, self.row_of(f"{OPEN} Changes")).split(), [OPEN, "Changes", "4"])
        self.draw(width=32)
        self.assertIn("2 M  1 D  1 U", text(self.canvas, self.row_of(f"{OPEN} Changes")))
        self.view.handle(Mouse("move", *self.at(f"{OPEN} Changes")))
        self.draw(width=32)
        y = self.row_of(f"{OPEN} Changes")
        self.assertNotIn("2 M", text(self.canvas, y))
        inset_band(self, self.canvas, y, lit="hover")

    def test_thousands_of_changes_count_as_the_row_does(self):
        self.status = Status(branch="main", changes=[Change(f"f{i}.js", "?") for i in range(18432)])
        self.draw()
        self.assertIn(" 18k U ", text(self.canvas, self.row_of(f"{OPEN} Changes")))

    def test_no_change_says_so_in_the_sections_place_and_a_section_with_none_has_no_head(self):
        self.status = Status(branch="main")
        self.draw()
        y = self.row_of("No uncommitted changes")                           # as the app says it
        self.assertEqual((text(self.canvas, y).index("No"), self.canvas.rows[y][2][1].fg), (2, "muted"))
        self.assertNotIn(f"{OPEN} Changes", self.shown())
        self.view.focus = "button"
        self.press("down")                                                  # past the note, to the Graph
        self.assertEqual(self.view.focus, "graph")
        self.press("up")
        self.assertEqual(self.view.focus, "button")
        self.status = Status(branch="main", staged=[Change("a.txt", "A")])
        self.draw()
        self.assertIn(f"{OPEN} Staged changes", self.shown())
        self.assertNotIn(f"{OPEN} Changes", self.shown())

    def test_a_sections_head_sticks_to_the_lists_top_while_its_rows_show(self):
        self.status = Status(branch="main", changes=[Change(f"f{i}.txt", "M") for i in range(200)])
        self.draw(height=24)
        self.view.list.scroll(30)                                           # the wheel: f29 at the top
        self.draw(height=24)
        y = self.row_of(f"{OPEN} Changes")
        self.assertIn("f30.txt", text(self.canvas, y + 1))                  # the head in f29's place
        self.assertNotIn("f29.txt", self.shown())
        self.click("f30.txt")
        self.press("up")                                                    # onto the row under the head
        self.draw(height=24)
        self.assertIn("f29.txt", text(self.canvas, self.row_of(f"{OPEN} Changes") + 1))   # moved into view
        self.click(f"{OPEN} Changes")
        self.assertIn("changes", self.view.folded)                          # the head works where it sticks

    def flags(self, count=30, code="D"):
        """harbor-web's changes: COUNT files of public/flags alike, the rest a few."""
        self.status = Status(branch="main", changes=[
            Change("README.md", "M"), *(Change(f"public/flags/f{n:02}.svg", code) for n in range(count)),
            Change("public/logo.svg", "M"), Change("src/app.py", "M")])

    def test_many_files_of_a_folder_changed_alike_are_one_row_among_the_others(self):
        self.flags()
        self.draw()
        y = self.row_of(f"{CLOSED} public/flags")
        self.assertTrue(text(self.canvas, y).rstrip().endswith(" 30 D"), self.shown())
        self.assertNotIn("f00.svg", self.shown())
        self.assertIn("README.md", text(self.canvas, y - 1))                       # in the first one's place
        self.assertIn("logo.svg public", text(self.canvas, y + 1))
        self.assertIn("  3 M  30 D", text(self.canvas, self.row_of(f"{OPEN} Changes")))
        letter = len(text(self.canvas, y).rstrip()) - 1
        self.assertEqual((letter, self.canvas.rows[y][letter][1].fg), (45 + LETTER, "deleted"))
        self.assertEqual(self.view.tip(("row", 2)), "public/flags")
        self.flags(9)                                                              # a few: each its own row
        self.draw()
        self.assertIn("f08.svg public/flags", self.shown())

    def test_a_click_opens_a_folders_row_and_folds_it_again(self):
        self.flags()
        self.draw()
        self.assertIsNone(self.click("public/flags"))
        self.draw()
        y = self.row_of(f"{OPEN} public/flags")
        self.assertEqual(text(self.canvas, y + 1).split()[:2], ["f00.svg", "D"])    # its folder not said again
        self.assertEqual(text(self.canvas, y + 1).index("f00.svg"), text(self.canvas, y).index("public/flags"))
        self.assertEqual(self.click("f01.svg"), Action("preview_diff", ("public/flags/f01.svg", False)))
        self.click("public/flags")
        self.draw()
        self.assertNotIn("f00.svg", self.shown())

    def test_the_arrows_open_a_folders_row_and_fold_it_as_in_files(self):
        self.flags()
        self.draw()
        self.view.focus = "list"
        self.press("down", "down", "right")
        self.draw()
        self.assertIsInstance(self.view.list.selected(), Folder)
        self.press("right", "down")
        self.assertEqual(self.view.list.selected().change.path, "public/flags/f01.svg")
        self.press("left")                                                         # up to its row, then folded
        self.assertIsInstance(self.view.list.selected(), Folder)
        self.press("left")
        self.draw()
        self.assertNotIn("f00.svg", self.shown())
        self.press("left", "enter")
        self.draw()
        self.assertIn("f00.svg", self.shown())

    def test_a_folders_row_stages_and_discards_all_its_files(self):
        paths = tuple(f"public/flags/f{n:02}.svg" for n in range(30))
        self.flags()
        self.draw()
        self.view.handle(Mouse("move", *self.at("public/flags")))
        self.draw()
        inset_band(self, self.canvas, self.row_of("public/flags"), lit="hover")
        self.assertEqual(self.view.handle(Mouse("press", *self.target(("stage", 2)))), Action("stage", (paths,)))
        self.assertIsNone(self.view.handle(Mouse("press", *self.target(("discard", 2)))))
        self.draw()
        self.assertIn("Discard changes in 30 files in public/flags? This cannot be undone.", self.shown())
        self.assertEqual(self.press("y"), Action("discard", (paths,)))
        self.flags(code="?")                                                       # new files: to the Trash
        self.view.focus = "list"
        self.draw()
        self.press("home", "down", "down", "d")
        self.draw()
        self.assertIn("Move the 30 new files in public/flags to the Trash?", self.shown())
        self.press("n")
        self.status = Status(branch="main", staged=self.status.changes)
        self.draw()
        self.view.handle(Mouse("move", *self.at("public/flags")))
        self.draw()
        self.assertEqual(self.view.handle(Mouse("press", *self.target(("unstage", 2)))), Action("unstage", (paths,)))

    def test_a_folders_row_stays_open_while_it_is_listed_and_in_the_next_version(self):
        self.view.repo = "/Users/dev/harbor-web"
        self.flags()
        self.draw()
        self.click("public/flags")
        self.flags(29)                                                             # one fewer: still open, still chosen
        self.draw()
        self.assertIn("f00.svg", self.shown())
        self.assertIsInstance(self.view.list.selected(), Folder)
        kept = json.loads(json.dumps(self.view.kept()))
        self.view = Scm(icons=False)
        self.view.repo = "/Users/dev/harbor-web"
        self.view.take(kept)
        self.draw()
        self.assertIn("f00.svg", self.shown())
        self.assertIsInstance(self.view.list.selected(), Folder)
        self.view.repo, here = "/Users/dev/tide-kit", self.status                  # another repository's: its own
        self.status = replace(here)
        self.draw()
        self.assertNotIn("f00.svg", self.shown())
        self.view.repo, self.status = "/Users/dev/harbor-web", here
        self.draw()
        self.assertIn("f00.svg", self.shown())
        self.flags(3)                                                              # settled meanwhile: folded anew
        self.draw()
        self.flags()
        self.draw()
        self.assertNotIn("f00.svg", self.shown())

    def test_a_long_folder_keeps_its_end(self):
        self.status = Status(branch="main", changes=[Change(f"apps/website/public/assets/flags/f{n}.svg", "D")
                                                     for n in range(12)])
        self.draw(width=32)
        self.assertIn("…/assets/flags", text(self.canvas, self.row_of("flags")))

    def test_a_list_longer_than_its_room_has_a_scrollbar(self):
        def thumb():
            return [y for y in range(24) if self.canvas.rows[y][44][0] == "▐"]
        self.draw(height=24)
        self.assertEqual(thumb(), [])                                              # it fits: none
        self.status = Status(branch="main", changes=[Change(f"f{n:02}.txt", "M") for n in range(40)])
        self.draw(height=24)
        top, shown = self.row_of(f"{OPEN} Changes"), self.view.list.height
        self.assertEqual(thumb(), list(range(top, top + shown * shown // 41)))
        self.view.list.scroll(100)
        self.draw(height=24)
        self.assertEqual(thumb()[-1], top + shown - 1)                             # the end: at its foot
        self.assertEqual(self.canvas.rows[thumb()[0]][44][1].fg, "muted")

    def test_a_changed_files_icon_wears_its_types_color(self):
        self.view.icons = True
        canvas = self.draw()
        _x, y = self.at("app.py")
        self.assertEqual(canvas.rows[y][text(canvas, y).index(icon("app.py"))][1].fg, "account")

    def test_the_name_is_plain_and_the_letter_colored(self):
        canvas = self.draw()
        x, y = self.at("app.py")
        self.assertEqual(canvas.rows[y][x][1].fg, "text")
        self.assertEqual(text(canvas, y)[LETTER], "M")
        self.assertEqual(canvas.rows[y][LETTER][1].fg, "modified")
        x, y = self.at("old.txt")
        self.assertTrue(canvas.rows[y][x][1].strike)
        self.assertEqual(text(canvas, y)[LETTER], "D")
        self.assertEqual(text(canvas, self.row_of("draft.md"))[LETTER], "U")
        self.assertEqual(canvas.rows[self.row_of("draft.md")][LETTER][1].fg, "added")

    def test_the_mode_menu_and_the_remembered_mode(self):
        self.draw()
        self.view.handle(Mouse("press", *self.target("mode")))
        self.draw()
        for mode in ("Commit & Push", "Commit & Sync"):
            self.row_of(mode)
        self.assertEqual(self.click("Commit & Push"), Action("remember_mode", ("push",)))
        self.draw()
        self.assertIn("Commit & Push", text(self.canvas, self.rows_where(5, "button")[0]))   # the button's label row
        self.view.set_message("feat: add a thing")
        self.draw()
        self.assertEqual(self.click("Commit & Push"), Action("commit", ("feat: add a thing", "push", ())))
        self.assertEqual(Scm(mode="sync").mode, "sync")

    def test_the_mode_menu_opens_right_under_the_button_whatever_the_graph_holds(self):
        # its top the row after the button's last, as More's under its button: the Graph's commits coming or going
        # (its answer lands after the status) move nothing of it
        tops = set()
        for graph in (history(), history()[:1], []):
            self.graph = graph
            self.draw()
            self.view.menu = None
            self.view.handle(Mouse("press", *self.target("mode")))
            under = self.regions_of("mode")[-1] + 1                     # the row after the button's lower edge
            self.draw()
            tops.add(next(y for y, row in enumerate(self.rows()) if "┌" in row) - under)
        self.assertEqual(tops, {0})

    def test_an_empty_message_does_not_commit(self):
        # it says so on the sidebar's foot line, as every view's failure, not on a row of its own
        self.draw()
        self.assertEqual(self.view.handle(Mouse("press", *self.target("commit"))),
                         Action("fail", ("The message is empty",)))
        self.draw()
        self.assertFalse(any("message is empty" in line for line in self.rows()))

    def test_nothing_moves_the_list_a_run_its_failure_or_the_message_being_written(self):
        # a run spins in the sync glyph's cell, its tip the step, not in the accent nor on a row; who writes the
        # message is the star's tip; folded, the repositories' row spins at its right end: the list never moves
        self.view.repo = "/work/lumen-api"
        self.draw()
        first = self.row_of("new.py")
        self.view.busy("Pushing…", "⠙")
        self.draw()
        x, y = self.target("sync")
        self.assertEqual((self.row_of("new.py"), text(self.canvas, y)[x + 1], self.canvas.rows[y][x + 1][1].fg,
                          self.view.tip("sync")), (first, "⠙", "muted", "Pushing…"))
        self.assertFalse(any("Pushing" in line for line in self.rows()))
        self.view.busy(None)
        self.press("c", "f", "i", "x")
        self.view.writing, self.view.writer = "⠋ Claude is writing the message…", "Claude is writing the message…"
        self.draw()
        self.assertEqual((self.row_of("new.py"), self.view.tip("suggest")), (first, "Claude is writing the message…"))
        self.assertFalse(any("is writing" in line for line in self.rows()))
        self.view.writing = self.view.writer = None
        self.press("esc")
        self.view.folded = {"repositories"}
        self.view.busy("Committing…", "⠹")
        self.draw()
        heading = self.row_of("Repositories")
        self.assertEqual((text(self.canvas, heading)[43], self.canvas.hit(43, heading), self.view.tip("sync")),
                         ("⠹", "sync", "Committing…"))

    def test_typing_alt_enter_and_esc(self):
        self.draw()
        self.press("c")
        self.assertTrue(self.view.editing)
        for ch in "fix: a":
            self.press(ch)
        self.press("enter")
        for ch in "- b":
            self.press(ch)
        self.assertEqual(self.view.handle(key("enter", alt=True)), Action("commit", ("fix: a\n- b", "commit", ())))
        self.press("esc")
        self.assertFalse(self.view.editing)
        self.press("right")                                       # the mode menu holds the keys
        self.assertTrue(self.view.editing)
        self.press("esc")
        self.assertFalse(self.view.editing)
        self.press("x")                                           # any other letter types into the message
        self.assertTrue(self.view.editing)

    def test_a_staged_file_named_like_a_secret_is_committed_only_when_confirmed(self):
        self.status.staged.append(Change("deploy/.env", "A"))
        self.view.set_message("feat: deploy")
        self.draw()
        self.assertIsNone(self.view.handle(Mouse("press", *self.target("commit"))))
        self.draw()
        self.assertIn(".env looks like a secret. Commit it anyway?", self.shown())
        self.assertIsNone(self.press("enter"))                    # Cancel is the default
        self.assertIsNone(self.view.handle(key("enter", alt=True)))
        self.assertEqual(self.press("y"), Action("commit", ("feat: deploy", "commit", ())))

    def test_with_nothing_staged_a_change_named_like_a_secret_is_asked_about_too(self):
        self.status = Status(branch="main", changes=[Change("deploy/.env", "?"), Change("a.txt", "M")])
        self.draw()
        self.view.set_message("feat: deploy")
        self.assertIsNone(self.view.commit())
        self.draw()
        self.assertIn(".env looks like a secret", self.shown())

    def test_with_nothing_staged_a_commit_takes_the_changes_it_showed(self):
        """Only what the question about secrets saw: a file come since (an agent's .env) waits for the next commit."""
        self.status = Status(branch="main", changes=[Change("a.txt", "M"), Change("b.txt", "?"), Change("inner/", "?")])
        self.draw()
        self.view.set_message("feat: a and b")
        self.assertEqual(self.view.commit(), Action("commit", ("feat: a and b", "commit", ("a.txt", "b.txt"))))

    def test_a_busy_line_does_not_stop_a_commit(self):
        self.view.busy("Writing the message…")
        self.view.set_message("fix: mine")
        self.draw()
        self.assertEqual(self.view.handle(Mouse("press", *self.target("commit"))),
                         Action("commit", ("fix: mine", "commit", ())))

    def test_a_nested_repository_has_its_name(self):
        self.status = Status(branch="main", changes=[Change("inner/", "?")])
        self.draw()
        self.row_of("inner")
        self.press("esc", "down", "down", "d")
        self.draw()
        self.assertIn("Move inner to the Trash?", self.shown())

    def test_a_huge_list_answers_the_mouse_at_once(self):
        self.status = Status(branch="main", changes=[Change(f"fresh/f{i}.js", "?") for i in range(50_000)])
        self.draw()
        started = time.perf_counter()
        for x in range(10):
            self.view.handle(Mouse("move", x, 5))
            self.draw()
        self.assertLess((time.perf_counter() - started) / 10, 0.02)

    def test_the_field_says_who_writes_the_message(self):
        """While ✦ writes, the empty field says who writes it, its spinner's frame first; ✦ waits; with text in the
        field, the star's tip says it, no row under the button."""
        self.view.writing = "⠋ Claude is writing the message…"
        self.draw()
        y = self.row_of("⠋ Claude is writing the message…")
        self.assertIn((y, "input"), {(row, target) for row, _, _, target in self.canvas.regions})
        self.assertIsNone(self.press("A"))
        self.press("c", "f", "i", "x")
        self.draw()
        self.assertFalse(any("is writing" in line for line in self.rows()))
        self.assertIn("fix", self.shown())

    def test_suggest_by_the_star_or_a(self):
        self.draw()
        self.assertEqual(self.click("✦"), Action("suggest"))
        self.press("esc")
        self.assertEqual(self.press("A"), Action("suggest"))
        self.view.busy("Writing the message…")
        self.draw()
        self.assertEqual(self.view.tip("sync"), "Writing the message…")
        self.assertIsNone(self.press("A"))
        self.view.busy(None)
        self.draw()
        self.assertFalse(any("Writing" in line for line in self.rows()))

    def test_enter_stages_and_unstages_and_a_click_shows_the_diff(self):
        self.draw()
        self.press("esc", "down", "down")                         # the button, then the staged header, then new.py
        self.assertEqual(self.press("enter"), Action("unstage", (("src/new.py",),)))
        self.press("down", "down")                                # the Changes header, then app.py
        self.assertEqual(self.press("enter"), Action("stage", (("src/app.py",),)))
        self.assertEqual(self.click("app.py"), Action("preview_diff", ("src/app.py", False)))
        self.assertEqual(self.click("new.py"), Action("preview_diff", ("src/new.py", True)))

    def test_the_row_icons_show_on_hover(self):
        self.draw()
        self.assertFalse(any(target[0] == "stage" for _, _, _, target in self.canvas.regions
                             if isinstance(target, tuple)))
        x, y = self.at("app.py")
        self.view.handle(Mouse("move", x, y))
        self.draw()
        stage = next((x0, ry) for ry, x0, _, target in self.canvas.regions
                     if isinstance(target, tuple) and target[0] == "stage")
        self.assertEqual(self.view.handle(Mouse("press", *stage)), Action("stage", (("src/app.py",),)))
        self.view.handle(Mouse("move", *self.at(f"{OPEN} Changes")))
        self.draw()
        stage_all = next((x0, ry) for ry, x0, _, target in self.canvas.regions
                         if isinstance(target, tuple) and target[0] == "stage")
        self.assertEqual(self.view.handle(Mouse("press", *stage_all)),
                         Action("stage", (("src/app.py", "old.txt", "notes.local", "draft.md"),)))

    def test_discard_asks_first(self):
        self.draw()
        self.press("esc", "down", "down", "down", "down")         # app.py
        self.assertIsNone(self.press("d"))
        self.draw()
        self.assertIn("Discard changes in app.py? This cannot be undone.", self.shown())
        self.assertIsNone(self.press("enter"))                    # Cancel is the default
        self.press("down", "down", "down", "d")                   # draft.md, untracked
        self.draw()
        self.assertIn("Move draft.md to the Trash?", self.shown())
        self.assertEqual(self.press("y"), Action("discard", (("draft.md",),)))

    def test_the_graph(self):
        canvas = self.draw()
        head = self.row_of("commit number 0")
        self.assertIn("◉", text(canvas, head))
        self.assertIn("origin/main", text(canvas, head))
        self.assertIn("○", text(canvas, self.row_of("commit number 19")))
        self.assertEqual(self.click("commit number 7"), Action("preview_commit", ("0000007",)))

    def test_each_files_letter_stands_under_its_sections_count(self):
        self.draw()
        names = (f"{OPEN} Staged changes", f"{OPEN} Changes", "new.py", "app.py")
        last = {name: len(self.rows()[self.row_of(name)].rstrip()) - 1 for name in names}
        self.assertEqual(last["new.py"], last[f"{OPEN} Staged changes"])
        self.assertEqual(last["app.py"], last[f"{OPEN} Changes"])

    def test_a_section_folded_turns_its_chevron_through_45_degrees(self):
        now = [5.0]
        set_attrs(self, widgets, TURN=0.08, TURNS=widgets.Turns(clock=lambda: now[0]))
        self.draw()
        self.click(f"{OPEN} Graph")
        self.draw()
        self.assertIsNotNone(self.row_of("⌟ Graph"))
        now[0] += widgets.TURN
        self.draw()
        self.assertIsNotNone(self.row_of(f"{CLOSED} Graph"))

    def test_a_section_folded_is_kept_by_the_app(self):
        self.draw()
        self.assertEqual(self.click(f"{OPEN} Graph"), Action("remember_folded", (["graph"],)))
        self.draw()
        self.assertEqual(self.click(f"{CLOSED} Graph"), Action("remember_folded", ([],)))
        self.assertEqual(Scm(icons=False, folded=["graph", "elsewhere"]).folded, {"graph"})

    def test_a_new_version_comes_back_to_the_same_rows(self):
        self.draw()
        self.view.focus = "list"
        self.press("end")                                                    # draft.md
        self.press("down", "down", "down")                                   # the Graph: commit number 1
        kept = json.loads(json.dumps(self.view.kept()))                      # as the handover file carries it
        self.view = Scm(icons=False)
        self.view.take(kept)
        self.draw()
        self.assertEqual((self.view.focus, self.view.graph_list.selected().subject), ("graph", "commit number 1"))
        self.assertEqual(self.view.list.selected().change.path, "draft.md")

    def test_a_new_version_shows_the_graph_from_its_top(self):
        self.draw(height=24)                                                   # the Graph scrolls: 9 rows of 21
        self.view.focus, self.view.graph_list.index = "graph", 1                # commit number 0
        kept = self.view.kept()
        self.view = Scm(icons=False)
        self.view.take(kept)
        self.draw(height=24)
        self.assertEqual(self.row_of("commit number 0"), self.row_of(f"{OPEN} Graph") + 1)

    def test_the_graph_stays_at_the_panels_bottom(self):
        self.draw()
        self.assertEqual(self.row_of("commit number 19"), self.canvas.height - 1)
        between = range(self.row_of("draft.md") + 1, self.row_of(f"{OPEN} Graph"))
        self.assertGreater(len(between), 1)                                   # few changes: the room stays empty
        self.assertTrue(all(not self.rows()[y].strip() for y in between))

    def test_many_changes_leave_the_graph_its_room(self):
        self.status = Status(branch="main", changes=[Change(f"f{i}.txt", "M") for i in range(200)])
        self.draw()
        graph = self.row_of(f"{OPEN} Graph")
        self.assertGreaterEqual(self.canvas.height - graph, 10)              # a third of the list's room at least
        self.assertEqual(self.row_of("commit number 0"), graph + 1)
        self.view.focus = "list"
        self.press("end")                                                    # the changes scroll on their own
        self.draw()
        self.assertIn("f199.txt", self.shown())
        self.assertEqual(self.row_of(f"{OPEN} Graph"), graph)

    def test_the_keys_go_from_the_changes_into_the_graph_and_back(self):
        self.draw()
        self.view.focus = "list"
        self.press("end")                                                    # the last change: draft.md
        self.assertEqual(self.view.list.selected().change.path, "draft.md")
        self.press("down")
        self.assertEqual((self.view.focus, self.view.graph_list.selected().title), ("graph", "Graph"))
        self.press("down")
        self.assertEqual(self.press("enter"), Action("preview_commit", ("0000000",)))
        self.press("up", "up")
        self.assertEqual((self.view.focus, self.view.list.selected().change.path), ("list", "draft.md"))

    def test_the_unusual_states(self):
        self.status = Status(branch="main", staged=[Change("a.txt", "A")])          # no commit yet
        self.graph = []
        self.draw()
        self.row_of("Graph")
        self.status = Status(branch=None, changes=[Change("a.txt", "M")])           # detached
        self.draw()
        self.row_of("detached HEAD")
        self.status = Status(branch="main", changes=[Change("a.txt", "U")])         # a conflict
        canvas = self.draw()
        y = self.row_of("a.txt")
        self.assertEqual((text(canvas, y)[LETTER], canvas.rows[y][LETTER][1].fg), ("!", "conflict"))
        self.status = Status(error="fatal: not a git repository (or any of the parent directories): .git")
        self.draw()
        self.assertEqual(text(self.canvas, 0).strip(), "Not a git repository")
        self.assertFalse(any("Commit" in line for line in self.rows()))
        self.status = Status(error="git is not installed")
        self.draw()
        self.assertEqual(text(self.canvas, 0).strip(), "git is not installed")
        self.assertIsNone(self.press("A"))

    def test_nothing_runs_past_the_edge_at_24_columns(self):
        self.status.changes.append(Change("src/a-very-long-file-name-for-a-narrow-pane.py", "M"))
        canvas = self.draw(width=24)
        y = self.row_of("a-very")
        self.assertIn("…", text(canvas, y))
        self.assertEqual(text(canvas, y)[LETTER], "M")
        self.assertTrue(text(canvas, self.rows_where(5, "button")[0]).rstrip().endswith("⌄"))
        self.assertLessEqual(len(text(canvas, self.row_of("commit number 0")).rstrip()), 24 - 3)   # its refs left out


if __name__ == "__main__":
    unittest.main()


class PullRequestRow(unittest.TestCase):
    """The branch's pull request under the repository, as the app's: none yet, and the way to open one; its checks,
    number, title and state; a new one's form in the message's place; Commit unlit while nothing is to commit."""
    draw, rows, shown, row_of, at, click, press = (View.draw, View.rows, View.shown, View.row_of, View.at, View.click,
                                                   View.press)

    def setUp(self):
        View.setUp(self)
        self.view.repo, self.view.github = "/Users/dev/lumen-api", "lumenworks/lumen-api"
        self.status = Status(branch="fix/page-past-end", upstream="origin/fix/page-past-end")
        self.view.pull = (None, "main")

    def test_none_yet_offers_one_and_p_or_a_press_asks_for_it(self):
        self.draw()
        self.assertGreater(self.row_of("No pull request"), self.row_of("lumen-api"))
        self.assertLess(self.row_of("No pull request"), self.row_of("Commit message"))
        self.assertIn("Create pull request…", self.rows()[self.row_of("No pull request")])
        self.assertEqual(self.click("Create pull request…"), Action("pull_row", ()))
        self.assertEqual(self.press("P"), Action("pull_row", ()))

    def test_the_default_branch_or_one_never_pushed_has_no_row(self):
        for status in (Status(branch="main", upstream="origin/main"), Status(branch="fix/x", upstream=None)):
            with self.subTest(status.branch):
                self.status = status
                self.draw()
                self.assertFalse(any("pull request" in line for line in self.rows()))
                self.assertIsNone(self.press("P"))

    def test_a_pull_request_its_checks_state_and_review(self):
        self.view.pull = (Pull(58, "Keep a page past the last one in range", "fix/page-past-end", "dev", draft=True,
                               checks=(2, 1, 0)), "main")
        self.draw(width=60)
        y = self.row_of("#58 Keep a page")
        self.assertTrue(self.rows()[y].rstrip().endswith("Draft"))
        self.assertEqual(self.rows()[y][2], "●")
        self.assertEqual(self.rows()[y + 1].strip(), "checks 2 of 3")              # Draft says what it waits on
        self.assertEqual(self.click("#58 Keep a page"), Action("pull_row", ()))
        self.view.pull = (replace(self.view.pull[0], draft=False, decision="REVIEW_REQUIRED"), "main")
        self.draw(width=60)
        self.assertIn("checks 2 of 3 · no review yet", self.rows()[y + 1])      # core's words, the app's too
        self.view.pull = (replace(self.view.pull[0], decision=""), "main")      # a repository that requires none
        self.draw(width=60)
        self.assertEqual(self.rows()[y + 1].strip(), "checks 2 of 3")

    def test_its_row_under_the_mouse_stands_a_cell_in_from_each_side(self):
        # as the message and Commit under it: the way to open one, or the pull request's two rows, a cell inside
        self.view.hover = "pull"
        self.draw()
        inset_band(self, self.canvas, self.row_of("No pull request"), lit="hover")
        self.view.pull = (Pull(58, "Keep a page past the last one in range", "fix/page-past-end", "dev", draft=True,
                               checks=(2, 1, 0)), "main")
        self.draw(width=40)
        for y in (self.row_of("#58 Keep a page"), self.row_of("#58 Keep a page") + 1):
            inset_band(self, self.canvas, y, lit="hover")

    def test_commit_is_unlit_while_there_is_nothing_to_commit(self):
        label = f"{glyphs(False)['check']} Commit"
        for status, fill in ((self.status, "input"), (changes(), "button")):
            self.status = status
            self.draw()
            y = self.row_of(label)
            self.assertEqual(self.canvas.rows[y][self.rows()[y].index(label)][1].bg, fill)

    def form(self):
        self.view.form = PullForm("fix/page-past-end", ["main", "release"], icons=False)
        self.view.form.fill({"title": "Keep a page past the last one in range", "body": "Fixes #42",
                             "backend": "claude", "commits": 3, "note": "Claude wrote it from 3 commits"})
        return self.view.form

    def test_the_form_in_the_messages_place_written_by_the_agent(self):
        self.form()
        self.draw()
        shown = " ".join(self.shown().split())
        self.assertNotIn("Commit message", shown)
        for part in ("New pull request", "Into ‹ main › from fix/page-past-end", "Title Keep a page",
                     "Body Fixes #42", "As Draft Ready for review", "Claude wrote it from 3 commits",
                     "Create draft pull request"):
            self.assertIn(part, shown)

    def test_tab_goes_on_arrows_choose_and_the_button_follows_the_choice(self):
        form = self.form()
        self.draw()
        self.assertEqual(form.focus, "title")
        self.press("tab", "tab")
        self.assertEqual(form.focus, "as")
        self.press("right")
        self.assertFalse(form.draft)
        self.draw()
        self.assertIn("Create pull request", self.shown())
        self.press("tab")
        self.assertEqual(self.press("enter"), Action("open_pull", ("main", "fix/page-past-end",
                                                                   "Keep a page past the last one in range",
                                                                   "Fixes #42", False)))
        self.press("tab")                                    # round to Into: another branch, written again
        self.assertEqual(self.press("right"), Action("write_pull", ("release",)))
        self.assertEqual(self.press("esc"), Action("pull_cancel", ()))

    def test_the_forms_one_button_sits_at_its_rows_right_end_the_hint_before_it(self):
        self.form()
        for cells in (60, 30):
            self.draw(width=cells)
            row, title = self.rows()[self.row_of("Create draft pull request")], self.canvas.rows[self.row_of("Title")]
            self.assertTrue(row.rstrip().endswith("Create draft pull request"), row)
            edge = max(n for n, cell in enumerate(title) if cell[1].bg in ("input", "hover"))     # the fields'
            self.assertEqual(len(row.rstrip()), edge)          # its last cell, a pad, on the fields' last column
            if cells == 60:                                     # narrow, the hint gives the button its room
                self.assertTrue(row.lstrip().startswith("Esc cancels"), row)

    def test_no_title_no_pull_request(self):
        form = self.form()
        form.title.clear()
        form.focus = "create"
        self.assertIsNone(self.press("enter"))
