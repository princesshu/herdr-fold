"""Tests for the dock's layout (src/plugins/sidebar/stack.py): the row of buttons of one size, each icon over its short
name, in its groups with their counts, its cells whatever the width, what each folder keeps (the view shown), and the
dock folded to its rail."""
import itertools
import json
import os
import shutil
import sys
import tempfile
import unittest

from support import SRC, at_once, text

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import column as sidebar_column  # noqa: E402
import stack  # noqa: E402
from dock import PANELS  # noqa: E402
from icons import glyphs  # noqa: E402
from screen import COUNT as ROOM, INSET, MARGIN, Canvas, Style, short_count  # noqa: E402

GROUPS = [("project", ["files", "search"]), ("work", ["changes", "issues"]), ("chats", ["chats"])]
WAITING, CHANGED = ("●", "deleted"), ("●", "modified")         # the dots: chats waiting, Changes' changes
NERD = glyphs(True)
# at its cells (70): buttons a cell in from the pane's side, a cell between two, each name in the very middle of its
# own: 9 cells for an odd name, 10 for an even one
NAMES = "   Files     Search    Changes    Issues     Chats      More"
SPANS = {"files": (1, 10), "search": (11, 21), "changes": (22, 31), "issues": (32, 42), "chats": (43, 52),
         "panels": (53, 63)}
ICONS = set(NERD.values()) | {"⋯"}   # a row's icons, More's ⋯ among them


HALF = Style(fg="hover")                # a half row of the hover color on the views' own background


def halves(canvas, y, mark):
    """The columns of row Y drawn as half rows MARK in the hover color."""
    return [x for x, (ch, style) in enumerate(canvas.rows[y]) if ch == mark and style == HALF]


def icon_columns(canvas, y=1):
    """The columns of the icons on row Y."""
    return [x for x, (ch, _) in enumerate(canvas.rows[y]) if ch in ICONS]


class Count(unittest.TestCase):
    def test_a_count_takes_four_cells_at_most_its_unit_lowercase(self):
        # up to 999 as it is; under ten of a unit one decimal, floored, none for .0; from ten on, whole
        cases = {999: "999", 1000: "1k", 1234: "1.2k", 9999: "9.9k", 18432: "18k", 111000: "111k", 999999: "999k",
                 1300000: "1.3m", 12000000: "12m", 10 ** 10: "999m"}
        self.assertEqual({n: short_count(n) for n in cases}, cases)
        self.assertEqual(max(len(short_count(n)) for n in range(0, 2 * 10 ** 6, 997)), ROOM)


class Row(unittest.TestCase):
    """The buttons on two rows a cell in from the pane's sides, a cell between two, as the first version's tabs: its
    icon over its short name in its middle, else its icon alone in 5 cells; its dot beside the icon inside it."""

    def row(self, cells=70, chosen="files", marks=None, groups=GROUPS, opened=None, pointed=None, icons=True):
        """The row on rows 1 and 2 of a canvas with the blank rows round it (0 and 3)."""
        canvas = Canvas(cells, 4)
        stack.button_row(canvas, 1, groups, chosen, marks or {}, opened, pointed, icons)
        return canvas

    def look(self, canvas, y, part):
        return canvas.rows[y][text(canvas, y).index(part)][1]

    def lit(self, canvas):
        """The cells in the hover background: {(row, column)}."""
        return {(y, x) for y, row in enumerate(canvas.rows) for x, (_, style) in enumerate(row) if style.bg == "hover"}

    def blocks(self, canvas, panels=SPANS):
        """Each button's cells on its icon's row, as the mouse finds them."""
        return [sorted(x for x in range(canvas.width) if canvas.hit(x, 1) == ("panels" if panel == "panels"
                                                                             else f"button:{panel}"))
                for panel in panels]

    def test_each_name_stands_in_the_very_middle_of_its_button_its_icon_over_it(self):
        # as much air left of a name as right of it; its icon on its middle cell, or an even one's left middle (a
        # glyph of one cell cannot stand over an even name's very middle)
        canvas = self.row(marks={"chats": WAITING, "changes": CHANGED})
        self.assertEqual(text(canvas, 2).rstrip(), NAMES)
        self.assertEqual(text(canvas, 1).rstrip(), f"     {NERD['files']}         {NERD['search']}          "
                                                   f"{NERD['git']} ●       {NERD['issues']}          "
                                                   f"{NERD['ai']} ●       {'⋯'}")
        self.assertEqual(self.blocks(canvas), [list(range(*span)) for span in SPANS.values()])
        icons = icon_columns(canvas)
        for n, (panel, (first, end)) in enumerate(SPANS.items()):
            name = NAMES.split()[n]
            at = text(canvas, 2).index(name)
            self.assertEqual((at - first, end - first), (end - at - len(name), 9 + (len(name) + 1) % 2), name)
            self.assertEqual(icons[n], at + (len(name) - 1) // 2, name)
        self.assertEqual([canvas.hit(x, 2) for x in (0, 10, 21, 63)], [None] * 4)    # the edge, between two, after

    def test_a_dot_stands_right_of_its_icon_inside_its_button_its_color_its_counts_and_moves_nothing(self):
        for cells in (70, 43):                                    # names, and the icons alone
            bare = self.row(cells)
            for marks in ({"changes": CHANGED}, {"chats": WAITING}, {"changes": CHANGED, "chats": WAITING}):
                with self.subTest(cells=cells, marks=marks):
                    canvas = self.row(cells, marks=marks)
                    self.assertEqual((icon_columns(canvas), text(canvas, 2)), (icon_columns(bare), text(bare, 2)))
                    blocks = dict(zip(SPANS, self.blocks(canvas)))
                    for panel, (dot, role) in marks.items():     # a cell of air after its icon, then the dot
                        icon = icon_columns(canvas)[list(SPANS).index(panel)]
                        self.assertEqual((text(canvas, 1)[icon + 1:icon + 3], canvas.rows[1][icon + 2][1]),
                                         (" " + dot, Style(fg=role)))
                        self.assertLessEqual(icon + 2, blocks[panel][-1])

    def test_a_count_is_as_short_as_its_room_needs_else_its_dot_never_cut(self):
        # icons alone: one cell after the icon's air, a digit; with the names three, thousands whole (1k, 12k)
        def beside(cells, count):
            canvas = self.row(cells, marks={"changes": (count, "accent", "●")})
            icon = icon_columns(canvas)[list(SPANS).index("changes")]
            return text(canvas, 1)[icon + 2:icon + 6].rstrip(), canvas.rows[1][icon + 2][1]
        self.assertEqual([beside(43, n)[0] for n in (5, 71)], ["5", "●"])
        self.assertEqual([beside(70, n)[0] for n in (71, 999, 1234, 12345, 123456)], ["71", "999", "1k", "12k", "●"])
        self.assertEqual(beside(43, 71)[1], Style(fg="accent"))
        self.assertEqual((short_count(1234), short_count(1234, 3), short_count(10, 1)), ("1.2k", "1k", None))

    def test_its_names_from_its_ideal_width_its_icons_alone_down_to_its_least(self):
        # names: 9 or 10 cells each, a cell between two, else the icons alone in 5 cells each, the first version's
        # tabs; a cell in from the pane's side, then a cell of air and »'s block of an icon alone a cell in from the
        # other: the column first opens at the names, never narrower than the icons
        without = [GROUPS[0], ("work", ["changes"]), GROUPS[2]]
        self.assertEqual((stack.BUTTON, stack.ICON_BUTTON, stack.GAP), (7 + 2 * 1, 5, 1))
        self.assertEqual([stack.cells(groups, names) for groups in (GROUPS, without) for names in (True, False)],
                         [70, 43, 59, 37])
        self.assertEqual((stack.named(GROUPS, 70), stack.named(GROUPS, 69)), (True, False))
        for cells, names in ((70, True), (43, False)):            # the last button a cell of air before »'s block
            self.assertEqual(stack.laid(GROUPS, cells)[-1][2] + stack.GAP, stack.corner(cells), names)
        self.assertEqual([stack.corner(cells) for cells in (70, 43)], [64, 37])     # a cell of air after it

    def test_at_its_least_its_icons_alone_as_the_first_versions_tabs(self):
        # 5 cells each a cell in from the pane's side, a cell between two, the icon on the middle cell, a dot last
        canvas = self.row(43, marks={"chats": WAITING, "changes": CHANGED})
        self.assertEqual(text(canvas, 1).rstrip(), f"   {NERD['files']}     {NERD['search']}     {NERD['git']} ●   "
                                                   f"{NERD['issues']}     {NERD['ai']} ●   {'⋯'}")
        self.assertEqual(text(canvas, 2).strip(), "")                   # no names: the tip names one
        blocks = self.blocks(canvas)
        self.assertEqual(blocks, [list(range(x, x + 5)) for x in (1, 7, 13, 19, 25, 31)])
        self.assertEqual(icon_columns(canvas), [x + 2 for x in (1, 7, 13, 19, 25, 31)])     # the very middle

    def test_at_every_width_the_row_starts_at_the_panes_side_a_cell_between_two(self):
        # from the widest down to the least: names from 70 cells, else the icons alone, the same at every width
        # (what is left is at the right); each name in its block's middle
        marks = {"chats": WAITING, "changes": CHANGED}
        names_row, icons_row = self.row(70, marks=marks), self.row(43, marks=marks)
        for cells in range(100, 42, -1):
            with self.subTest(cells=cells):
                canvas, like = self.row(cells, marks=marks), names_row if cells >= 70 else icons_row
                self.assertEqual([text(canvas, y)[:like.width].rstrip() for y in (1, 2)],
                                 [text(like, y).rstrip() for y in (1, 2)])
                self.assertEqual(self.blocks(canvas), self.blocks(like))
                self.assertEqual(text(canvas, 1)[like.width:].strip(), "")

    def test_the_chosen_one_is_in_the_accent_its_name_bold_the_one_under_the_mouse_lit(self):
        canvas = self.row(chosen="changes", marks={"chats": WAITING, "changes": CHANGED}, pointed="button:search")
        icons = {name: self.look(canvas, 1, NERD[glyph]) for name, glyph in (("Chats", "ai"), ("Files", "files"),
                                                                              ("Search", "search"), ("Changes", "git"))}
        names = {name: self.look(canvas, 2, name) for name in icons}
        self.assertEqual(icons, {"Chats": Style(fg="subtext"), "Files": Style(fg="subtext"),
                                 "Search": Style(fg="text", bg="hover"), "Changes": Style(fg="accent")})
        self.assertEqual(names, {"Chats": Style(fg="muted"), "Files": Style(fg="muted"),
                                 "Search": Style(fg="text", bg="hover"), "Changes": Style(fg="accent", bold=True)})
        line = text(canvas, 1)
        self.assertEqual([canvas.rows[1][x][1] for x, ch in enumerate(line) if ch == "●"],
                         [Style(fg="modified"), Style(fg="deleted")])               # Changes' dot, then Chats'

    def test_the_star_with_its_list_open_is_in_the_accent_beside_the_chosen_one(self):
        canvas = self.row(opened="chats")
        self.assertEqual([self.look(canvas, 1, NERD["ai"]), self.look(canvas, 2, "Chats")],
                         [Style(fg="accent"), Style(fg="accent")])            # open, not chosen: never bold
        self.assertEqual(self.look(canvas, 2, "Files"), Style(fg="accent", bold=True))

    def test_the_button_under_the_mouse_is_lit_all_of_it(self):
        # its cells, as the first version's tall control: half a row of the hover color above (▄), its lines on it,
        # half a row below (▀), on the blank rows round the row, the last one's too (» is on the icons' line); the
        # chosen one keeps the accent; with the mouse elsewhere those rows are blank again
        marks = {"chats": WAITING, "changes": CHANGED}
        for cells, groups, names in ((70, GROUPS, True), (59, [GROUPS[0], ("work", ["changes"]), GROUPS[2]], True),
                                     (43, GROUPS, False)):
            bare, lines = self.row(cells, marks=marks, groups=groups), (1, 2) if names else (1,)
            self.assertEqual((self.lit(bare), halves(bare, 0, "▄"), halves(bare, lines[-1] + 1, "▀")), (set(), [], []))
            buttons = [panel for _group, panels in groups for panel in panels] + ["panels"]
            for panel, block in zip(buttons, self.blocks(bare, buttons)):
                with self.subTest(cells=cells, button=panel):
                    target = "panels" if panel == "panels" else f"button:{panel}"
                    canvas = self.row(cells, marks=marks, groups=groups, pointed=target)
                    self.assertEqual(self.lit(canvas), {(y, x) for y in lines for x in block})
                    self.assertTrue(0 < block[0] and block[-1] < cells - 1)          # never on the frame
                    self.assertEqual((halves(canvas, 0, "▄"), halves(canvas, lines[-1] + 1, "▀")), (block, block))
                    self.assertEqual([text(canvas, y) for y in lines], [text(bare, y) for y in lines])
        canvas = self.row(marks=marks, pointed="button:files")
        self.assertEqual(self.look(canvas, 2, "Files"), Style(fg="accent", bg="hover", bold=True))
        self.assertEqual(self.look(self.row(marks=marks, pointed="button:changes"), 1, "●"),
                         Style(fg="modified", bg="hover"))

    def test_without_a_nerd_font_the_icons_are_plain_marks(self):
        canvas = self.row(marks={"chats": WAITING, "changes": CHANGED}, icons=False)
        self.assertEqual(text(canvas, 1).rstrip(), "     ▤         ⌕          ⎇ ●       #          ✦ ●       ⋯")
        self.assertEqual(text(canvas, 2).rstrip(), NAMES)

    def test_a_group_left_without_a_view_leaves_no_gap(self):
        canvas = self.row(groups=[("work", ["changes"]), ("chats", ["chats"])], chosen="changes")
        self.assertEqual(text(canvas, 2).rstrip(), "  Changes    Chats      More")


class Kept(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)
        self.one, self.two = (os.path.join(self.state, name) for name in ("one", "two"))
        for folder in (self.one, self.two):
            os.mkdir(folder)

    def kept(self):
        with open(os.path.join(self.state, stack.FILE), encoding="utf-8") as f:
            return json.load(f)

    def test_each_folder_keeps_the_panel_it_shows(self):
        stack.keep(self.state, self.one, "issues")
        stack.keep(self.state, self.two, "search")
        self.assertEqual([stack.state(self.state, folder) for folder in (self.one, self.two)],
                         [{"shown": "issues"}, {"shown": "search"}])
        self.assertEqual(stack.state(self.state, os.path.join(self.state, "three")), {"shown": None})

    def test_a_folder_keeps_its_issues_count_beside_its_view(self):
        told = {"repo": "acme/app", "at": 1000.0, "totals": {"open": 6, "closed": 4}}
        stack.keep(self.state, self.one, issues=told)                           # no view chosen there yet
        self.assertEqual(stack.state(self.state, self.one), {"shown": None, "issues": told})
        stack.keep(self.state, self.one, "search")
        stack.keep(self.state, self.two, "files")
        self.assertEqual(self.kept(), {self.one: {"shown": "search", "issues": told}, self.two: {"shown": "files"}})
        for wrong in ("6", {**told, "repo": None}, {**told, "at": "now"}, {**told, "totals": {"open": 6}},
                      {**told, "totals": {"open": True, "closed": 4}}):
            self.assertEqual(stack.parsed({"shown": "files", "issues": wrong}), {"shown": "files"}, wrong)

    def test_a_gone_folder_is_forgotten(self):
        stack.keep(self.state, self.one, "changes")
        os.rmdir(self.one)
        stack.keep(self.state, self.two, "files")
        self.assertEqual(self.kept(), {self.two: {"shown": "files"}})

    def test_two_sidebars_changing_at_once_keep_both_changes(self):
        at_once(stack.statefile, lambda: stack.keep(self.state, self.one, "changes"),
                lambda: stack.keep(self.state, self.two, "issues"))
        self.assertEqual(self.kept(), {self.one: {"shown": "changes"}, self.two: {"shown": "issues"}})

    def test_what_it_cannot_read_is_nothing_kept(self):
        with open(os.path.join(self.state, stack.FILE), "w", encoding="utf-8") as f:
            f.write('{"%s": {"shown": [1]}, "%s": "files"}' % (self.one, self.two))
        self.assertEqual([stack.state(self.state, folder) for folder in (self.one, self.two)], [{"shown": None}] * 2)

    def test_what_it_cannot_read_goes_at_the_next_write(self):
        unread = {"shown": {"work": "issues"}, "folded": ["project"]}
        with open(os.path.join(self.state, stack.FILE), "w", encoding="utf-8") as f:
            json.dump({self.one: unread, self.two: unread}, f)
        self.assertEqual(stack.state(self.state, self.one), {"shown": None})
        stack.keep(self.state, self.one, "files")
        self.assertEqual(self.kept(), {self.one: {"shown": "files"}})


ORDER = ["files", "search", "changes", "issues", "chats"]          # GROUPS' panels, as the rail stacks them
SIDES = (sidebar_column.RAIL, 13, 19)     # the rail's cells: its own, a 155-cell tab's tenth, a 200-cell one's


def painted(canvas):
    """The cells the hover paints: its background and its half rows."""
    return {(y, x) for y, row in enumerate(canvas.rows) for x, (ch, style) in enumerate(row)
            if style.bg == "hover" or style == HALF}


class Rail(unittest.TestCase):
    """The dock folded to its rail: the row's icons alone stacked, each a block of three rows (its own half rows round
    its icon), on the middle of its five cells (the App's own: test_sidebar.py, Rail)."""

    def test_every_item_is_its_icon_on_five_cells_three_rows_apart(self):
        # the row's icon alone on its block's middle cell, no name, a dot on the last; its own half rows, the next
        # block right under (half a row of air between two lit ones, as the row's cell); the hover paints the block,
        # all of it answers; the ones with no room left out from the end
        dots = {"changes": CHANGED, "chats": WAITING}
        self.assertEqual(sidebar_column.RAIL, stack.ICON_BUTTON + 2 * MARGIN)
        for cells, rows in itertools.product(SIDES, (15, 16, 9, 6, 3, 2)):
            shown, middle = ORDER[:rows // 3], cells // 2
            block = list(range(middle - 2, middle + 3))
            with self.subTest(cells=cells, rows=rows):
                canvas = Canvas(cells, rows)
                stack.rail(canvas, 0, rows, GROUPS, dots)
                self.assertEqual([(y, x) for y, row in enumerate(canvas.rows) for x, (ch, _) in enumerate(row)
                                  if ch in ICONS], [(1 + 3 * n, middle) for n in range(len(shown))])
                self.assertEqual([text(canvas, 1 + 3 * n)[middle + 1:].rstrip() for n in range(len(shown))],
                                 [f" {dots[panel][0]}" if panel in dots else "" for panel in shown])
                self.assertEqual("".join(text(canvas, 1 + 3 * n)[:middle] for n in range(len(shown))).strip(), "")
                blank = [y for y in range(rows) if y % 3 != 1 or y >= 3 * len(shown)]    # all but the icons' lines
                self.assertEqual([text(canvas, y).strip() for y in blank], [""] * len(blank))
                for n, panel in enumerate(shown):
                    canvas, top = Canvas(cells, rows), 3 * n
                    stack.rail(canvas, 0, rows, GROUPS, dots, pointed=f"icon:{panel}")
                    self.assertEqual(painted(canvas), {(y, x) for y in range(top, top + 3) for x in block})
                    self.assertEqual((halves(canvas, top, "▄"), halves(canvas, top + 2, "▀")), (block, block))
                    self.assertEqual(canvas.rows[top + 1][middle][1].fg, "text")
                    self.assertEqual([canvas.hit(middle, y) for y in range(top, top + 3)], [f"icon:{panel}"] * 3)

    def test_two_neighbours_keep_their_own_half_rows(self):
        # the one above's ▀ and the one below's ▄ on rows of their own: lighting one leaves the other's rows blank
        for n in range(1, len(ORDER)):
            seen = {}
            for pointed in (None, ORDER[n - 1], ORDER[n]):
                canvas = Canvas(sidebar_column.RAIL, 15)
                stack.rail(canvas, 0, 15, GROUPS, pointed=pointed and f"icon:{pointed}")
                seen[pointed] = (text(canvas, 3 * n - 1), text(canvas, 3 * n))
            with self.subTest(between=ORDER[n - 1:n + 1]):
                self.assertEqual(seen, {None: (" " * 5, " " * 5), ORDER[n - 1]: ("▀" * 5, " " * 5),
                                        ORDER[n]: (" " * 5, "▄" * 5)})

    def test_the_tabs_terminal_comes_after_the_views_lit_while_raised(self):
        # its own block, as theirs, the last; the accent while it stands raised under the agent
        for raised in (False, True):
            canvas = Canvas(sidebar_column.RAIL, 21)
            stack.rail(canvas, 0, 21, GROUPS, terminal=raised, pointed="terminal")
            with self.subTest(raised=raised):
                self.assertEqual([text(canvas, y).strip() for y in (16, 19)], [NERD["terminal"], ""])
                self.assertEqual((canvas.rows[16][2][1].fg, canvas.hit(2, 15), canvas.hit(2, 17)),
                                 ("accent" if raised else "text", "terminal", "terminal"))
                self.assertEqual(painted(canvas), {(y, x) for y in range(15, 18) for x in range(5)})

    def test_on_its_own_cells_every_item_has_as_much_air_left_as_right(self):
        # from the rail's sides: its icon on the very middle, its block as much each side inside the margins; a dot (on
        # the block's last cell) moves nothing
        dots = {"changes": CHANGED, "chats": WAITING}
        for cells, marks, (n, panel) in itertools.product(SIDES, ({}, dots), enumerate(ORDER)):
            with self.subTest(cells=cells, dots=bool(marks), panel=panel):
                canvas, y, last = Canvas(cells, 15), 1 + 3 * n, cells - 1
                stack.rail(canvas, 0, 15, GROUPS, marks, pointed=f"icon:{panel}")
                icons = {x for row in canvas.rows for x, (ch, _) in enumerate(row) if ch in ICONS}
                self.assertEqual(icons, {last - x for x in icons})
                lit_cells = sorted({x for _, x in painted(canvas)})
                self.assertEqual((lit_cells[0], last - lit_cells[-1]),
                                 (MARGIN + (cells - sidebar_column.RAIL) // 2,) * 2)
                if panel in marks:
                    self.assertEqual(text(canvas, y).index("●"), lit_cells[-1])     # inside it, its last cell


if __name__ == "__main__":
    unittest.main()
