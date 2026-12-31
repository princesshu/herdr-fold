"""Tests for open_file.py (Cmd+Shift+L): the files a pane's output names that are there, the newest first, with their
lines, in a list as the folder picker's; Open shows the file at its line, laid out as the pane's tab, Files on it. And
for the sidebar's open_link.py, a link clicked in a pane: a page in the browser, a file as the list opens it."""
import contextlib
import fcntl
import io
import json
import ntpath
import os
import pty
import re
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest
from unittest import mock

from support import ANSI, catalog_text, set_attrs, set_env

import open_file
import named_files  # noqa: E402  the sidebar's copy of core's, on the path open_file's herdrlib gives
import open_link  # noqa: E402  the sidebar's


class Root(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for rel in ("src/app.py", "src/web/page.tsx", "README.md", "lib/db.rs", "docs/shot.png"):
            os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
            with open(self.path(rel), "w") as f:
                f.write("x\n")
        os.makedirs(self.path(".git"))
        os.makedirs(self.path("src/sub"))

    def path(self, rel):
        return os.path.join(self.root, rel)


class Named(Root):
    def names(self, text, cwd=None):
        return [(os.path.relpath(found.path, self.root), found.line)
                for found in named_files.named(text, named_files.folders(cwd or self.root))]

    def test_a_path_with_its_line_as_tools_write_it(self):
        text = "src/app.py:42:7 failed\nsee src/web/page.tsx(12,5): error\nREADME.md#L3\nlib/db.rs:10-20"
        self.assertEqual(self.names(text), [("lib/db.rs", 10), ("README.md", 3), ("src/web/page.tsx", 12),
                                            ("src/app.py", 42)])

    def test_a_python_traceback_names_its_line(self):
        self.assertEqual(self.names('  File "src/app.py", line 9, in main'), [("src/app.py", 9)])

    def test_only_files_that_are_there(self):
        self.assertEqual(self.names("src/gone.py:3, the folder src/sub and the end. https://example.com/a.py"), [])

    def test_the_newest_first_each_once_a_bare_name_left_out_once_its_line_is_named(self):
        text = "Update(src/app.py)\nsrc/app.py:42\nREADME.md\nsrc/app.py:42"
        self.assertEqual(self.names(text), [("src/app.py", 42), ("README.md", None)])

    def test_quotes_brackets_and_a_sentence_end_around_it(self):
        text = "Edited `src/app.py`, (README.md) and lib/db.rs."
        self.assertEqual(self.names(text), [("lib/db.rs", None), ("README.md", None), ("src/app.py", None)])

    def test_relative_to_the_repository_from_a_subfolder_and_a_diffs_sides(self):
        self.assertEqual(self.names("src/app.py:1", cwd=self.path("src/web")), [("src/app.py", 1)])
        self.assertEqual(self.names("--- a/src/app.py\n+++ b/src/app.py"), [("src/app.py", None)])

    def test_an_absolute_path(self):
        self.assertEqual(self.names(f"wrote {self.path('lib/db.rs')}:7"), [("lib/db.rs", 7)])

    def test_the_herdr_app_asks_core_for_them_with_their_rows_words(self):
        """core/named_files.py is the one set of rules: the TUI's picker imports it, the Herdr app mod runs it on the
        terminal's machine (CWD, the output's text) and gets JSON back, each file with the name its row shows."""
        set_attrs(self, named_files, HOME=os.path.dirname(self.root))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(named_files.main(["named_files.py", self.root, "src/app.py:42\nREADME.md"]), 0)
        self.assertEqual(json.loads(out.getvalue()), {"files": [
            {"path": self.path("README.md"), "line": None, "name": "README.md", "words": ""},
            {"path": self.path("src/app.py"), "line": 42, "name": "src/app.py:42", "words": ""}]})
        self.assertIs(open_file.listed, named_files.listed)                      # no copy of them in the picker
        self.assertEqual(named_files.main(["named_files.py"]), 2)


class Linked(Root):
    """The file a link's address names: as Markdown writes a path, or a file: address."""

    def file(self, address, cwd=None):
        found = named_files.linked(address, named_files.folders(cwd or self.root))
        return found and (os.path.relpath(found.path, self.root), found.line)

    def test_a_path_as_markdown_writes_it(self):
        with open(self.path("docs/two words.png"), "w") as f:
            f.write("x")
        with open(self.path("docs/50%25.png"), "w") as f:                # its name as it is comes before its decoding
            f.write("x")
        for address, found in (("docs/shot.png", ("docs/shot.png", None)),
                               (self.path("lib/db.rs"), ("lib/db.rs", None)),
                               ("./src/app.py:42", ("src/app.py", 42)), ("src/app.py:42:7", ("src/app.py", 42)),
                               ("src/app.py#L12-L20", ("src/app.py", 12)), ("README.md#usage", ("README.md", None)),
                               ("docs/two%20words.png", ("docs/two words.png", None)),
                               ("docs/50%25.png", ("docs/50%25.png", None))):
            with self.subTest(address):
                self.assertEqual(self.file(address), found)
        self.assertEqual(self.file("docs/shot.png", self.path("src/sub")), ("docs/shot.png", None))

    def test_a_file_address_of_this_computers_alone(self):
        page = self.path("src/app.py")
        for host in ("", "localhost", named_files.socket.gethostname()):
            self.assertEqual(self.file(f"file://{host}{page}#L3"), ("src/app.py", 3), host)
        self.assertIsNone(self.file(f"file://lumen-ci{page}"))

    def test_nothing_else_is_a_file(self):
        for address in ("https://lumen.example/README.md", "mailto:README.md", "javascript:README.md", "", "#usage",
                        "docs", "gone.png", "README.md\0.png", "file://"):
            with self.subTest(address):
                self.assertIsNone(self.file(address))

    def test_another_computers_share_is_never_even_looked_for(self):
        # on Windows a look at \\\\host\\share signs in there, with the user's own name and password hash
        looked, real = [], os.path.isfile
        places = named_files.folders(self.root)
        with mock.patch.object(named_files.os.path, "isfile", lambda path: looked.append(path) or real(path)):
            for address in ("file:////lumen-ci/share/a.png", "//lumen-ci/share/a.png", r"\\lumen-ci\share\a.png",
                            r"/\lumen-ci/share/a.png", "%5C%5Clumen-ci/share/a.png", "file:///%5Clumen-ci/share/a.png",
                            "a///lumen-ci/share/a.png"):
                self.assertIsNone(named_files.linked(address, places), address)
            named_files.named(r'https://lumen-ci/share/a.png File "\\lumen-ci\share\a.py", line 3', places)
        self.assertEqual([path for path in looked if re.match(r"[\\/]{2}", path)], [])

    def test_a_share_written_as_windows_own_device_path_is_not_looked_for_either(self):
        # \??\UNC\host is the same share, and a Python before 3.13 reads /?? on Windows as a whole path
        looked = []
        with mock.patch.object(named_files.os, "path", ntpath), mock.patch.object(ntpath, "isfile", looked.append), \
                mock.patch.object(ntpath, "isabs", lambda path: path[:1] in ("/", "\\") or path[1:2] == ":"):
            for address in ("/??/UNC/lumen-ci/share/a.png", r"\??\UNC\lumen-ci\share\a.png",
                            "file:///%3F%3F/UNC/lumen-ci/share/a.png", "/x/../%3F%3F/UNC/lumen-ci/share/a.png",
                            "/./??/UNC/lumen-ci/share/a.png", "a//??/UNC/lumen-ci/share/a.png"):
                self.assertIsNone(named_files.linked(address, [r"C:\harbor-web"]), address)
            named_files.linked("docs/a.png", [r"C:\harbor-web"])
        self.assertIn(r"C:\harbor-web\docs\a.png", looked)
        self.assertEqual([path for path in looked if re.match(r"[\\/](?:[\\/]|\?\?)", path)], [])

    def test_the_herdr_app_asks_core_for_it(self):
        for address, file in (("src/app.py:42", {"path": self.path("src/app.py"), "line": 42}), ("gone.png", None)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(named_files.main(["named_files.py", "--link", self.root, address]), 0)
            self.assertEqual(json.loads(out.getvalue()), {"file": file})


class Answered(Root):
    """What the pane's agent links to in its answers: Codex shows a link's words alone, a picture without a link."""

    def setUp(self):
        super().setUp()
        self.home = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        set_env(self, HOME=self.home, CODEX_HOME=None, CLAUDE_CONFIG_DIR=None)

    def chat(self, rel, *entries):
        path = os.path.join(self.home, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(one) + "\n" for one in entries))

    def codex(self, *said, role="assistant", kind="output_text"):
        self.chat(".codex/sessions/2026/10/26/rollout-1.jsonl",
                  {"type": "session_meta", "payload": {"id": "1", "cwd": self.root, "source": "cli"}},
                  *({"type": "response_item", "payload": {"type": "message", "role": role, "content": [
                      {"type": kind, "text": text}]}} for text in said))

    def names(self, text="", agent="codex", session=None, cwd=None):
        return [(os.path.relpath(one.path, self.root), one.line, one.words)
                for one in named_files.listed(text, cwd or self.root, agent, session, self.root)]

    def test_codex_pictures_and_links_the_last_linked_first_then_what_the_output_names(self):
        self.codex("See [the page](src/web/page.tsx#L12).",
                   "[Dark  view](docs/shot.png) and [docs](https://example.com)\n\n![Board](docs/shot.png)\n"
                   "[gone](docs/gone.png) [notes](<README.md> \"Notes\")")
        self.assertEqual(self.names("src/app.py:4 and docs/shot.png", cwd=self.path("src")), [
            ("README.md", None, "notes"), ("docs/shot.png", None, "Board"), ("src/web/page.tsx", 12, "the page"),
            ("src/app.py", 4, "")])

    def test_only_what_the_agent_said_and_only_in_an_agents_pane(self):
        self.codex("[mine](README.md)", role="user", kind="input_text")
        self.assertEqual(self.names(), [])
        self.codex("[its own](README.md)")
        self.assertEqual(self.names(agent=None), [])
        self.assertEqual(self.names(agent="zsh"), [])

    def test_the_chat_herdr_names_not_the_folders_newest(self):
        for session, name in (("a1", "README.md"), ("b2", "lib/db.rs")):
            self.chat(f".claude/projects/-work/{session}.jsonl", {"type": "assistant", "message": {"content": [
                {"type": "text", "text": f"[{session}]({name})"}]}})
        self.assertEqual(self.names(agent="claude", session="a1"), [("README.md", None, "a1")])
        self.assertEqual(self.names("lib/db.rs", agent="claude", session="none"), [("lib/db.rs", None, "")])

    def test_a_links_address_is_read_with_its_title_and_brackets_and_no_text_takes_long(self):
        for text, held, plain in (('[a](<two words.png> "Its title")', "two words.png", ""),
                                  ('[a](shot (1).png "Its title")', "", "shot (1).png"), ("[a]( x.png )", "", "x.png")):
            [(_, one, other)] = named_files.LINK.findall(text)
            self.assertEqual((one, named_files.TITLE.sub("", other.strip())), (held, plain), text)
        began = time.monotonic()
        for text in ("[x](" + " " * 5000, "[x](a" + " " * 5000 + "b)", "[x](a" + ' "' * 5000 + ")", "[x](<a>" * 5000):
            for _, _, plain in named_files.LINK.findall(text):
                named_files.TITLE.sub("", plain.strip())
        self.assertLess(time.monotonic() - began, 2)

    def test_long_words_are_cut_and_the_app_gets_them_beside_the_name(self):
        self.codex("[The dashboard as it looks once every shelf is full](docs/shot.png)")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(named_files.main(["named_files.py", self.root, "", "codex"]), 0)
        self.assertEqual(json.loads(out.getvalue())["files"], [{
            "path": self.path("docs/shot.png"), "line": None, "name": "docs/shot.png",
            "words": "The dashboard as it looks once every…"}])


class Picker(Root):
    def setUp(self):
        super().setUp()
        for module in (named_files, open_file):                     # a row's name, the title's folder
            set_attrs(self, module, HOME=os.path.dirname(self.root))
        set_attrs(self, open_file, icons_on=lambda state_dir: False)
        self.picker = open_file.Picker([named_files.Found(self.path("src/app.py"), 42),
                                        named_files.Found(self.path("README.md"), None)], self.root)

    def lines(self, width=60):
        return ANSI.sub("", open_file.screen(self.picker, 10, width)).split("\n")

    def press(self, *keys):
        return [self.picker.press(key, 10) for key in keys][-1]

    def test_the_title_is_the_folder_each_file_under_it_with_its_line(self):
        lines = self.lines()
        self.assertEqual(lines[0].rstrip(), " ~/" + os.path.basename(self.root))     # a cell clear at the edge
        self.assertEqual([line.strip() for line in lines[2:4]], ["src/app.py:42", "README.md"])

    def test_typing_narrows_the_list_and_shows_what_was_typed(self):
        self.press("r", "e", "a")
        lines = self.lines()
        self.assertTrue(lines[1].startswith(" rea"), lines[1])
        self.assertEqual([line.strip() for line in lines[2:4]], ["README.md", ""])
        self.assertEqual(self.picker.chosen_file().path, self.path("README.md"))

    def test_enter_opens_the_chosen_one_esc_first_clears_what_was_typed_then_cancels(self):
        self.assertIsNone(self.press("\x1b[B"))
        self.assertEqual(self.press("\r"), "open")
        self.assertEqual(self.picker.chosen_file().path, self.path("README.md"))
        self.press("x")
        self.assertIsNone(self.press("\x1b"))
        self.assertEqual(self.picker.filt, "")
        self.assertEqual(self.press("\x1b"), "cancel")

    def test_a_click_chooses_a_second_one_at_once_opens_it_and_the_buttons(self):
        lines = self.lines()
        self.assertIsNone(self.picker.click((0, 5, 4, True), 10.0, 60, 10))
        self.assertEqual(self.picker.chosen_file().path, self.path("README.md"))
        self.assertEqual(self.picker.click((0, 5, 4, True), 10.3, 60, 10), "open")
        last = len(lines)
        self.assertEqual(self.picker.click((0, lines[-1].index("Cancel") + 1, last, True), 20.0, 60, 10), "cancel")
        self.assertEqual(self.picker.click((0, lines[-1].index("Open") + 1, last, True), 20.0, 60, 10), "open")
        self.picker.click((65, 1, 3, True), 30.0, 60, 10)
        self.assertEqual(self.picker.chosen, 1)

    def test_every_row_fits_the_width_with_the_icons_too(self):
        # a row one cell too wide wraps, and every click below it lands a row off
        set_attrs(self, open_file, icons_on=lambda state_dir: True)
        self.picker.files.append(named_files.Found(self.path("src/web/page.tsx"), 12))
        for width in (40, 60):
            self.assertLessEqual(max(len(line) for line in self.lines(width)), width, width)

    def test_a_linked_files_words_after_it_as_far_as_they_fit_found_by_typing_them(self):
        self.picker.files.insert(0, named_files.Found(self.path("docs/shot.png"), None, "Dark view of the board"))
        lines = [ANSI.sub("", one) for one in open_file.screen(self.picker, 8, 60).split("\n")]
        self.assertIn("docs/shot.png  Dark view of the board", lines[2])
        for width in range(20, 60):
            row = ANSI.sub("", open_file.row(self.picker.files[0], self.root, False, width, False))
            self.assertLessEqual(len(row), width)
        self.assertNotIn("Dark", ANSI.sub("", open_file.row(self.picker.files[0], self.root, False, 24, False)))
        self.picker.filt = "dark"
        self.assertEqual([one.words for one in self.picker.rows()], ["Dark view of the board"])

    def test_the_wheel_on_an_empty_list_stays_on_the_top(self):
        self.press("z", "z")
        self.picker.click((65, 1, 3, True), 10.0, 60, 10)
        self.assertEqual(self.picker.chosen, 0)
        self.assertEqual(self.lines()[2].strip(), "")

    def test_the_buttons_and_no_line_of_keys(self):
        self.assertTrue(self.lines()[-1].rstrip().endswith("Cancel    Open"), self.lines()[-1])
        self.assertEqual(self.lines()[-1].split("Cancel")[0].strip(), "")

    def test_no_file_named_says_so_and_offers_only_cancel(self):
        self.picker = open_file.Picker([], self.root)
        lines = self.lines()
        self.assertIn(catalog_text("named.none"), lines[2])
        self.assertTrue(lines[-1].rstrip().endswith("Cancel"))
        self.assertNotIn("Open", lines[-1])
        self.assertEqual(self.press("\r"), None)

    def test_a_file_name_cannot_send_terminal_codes(self):
        name = "\x1b]52;c;ZWNobyBoaQ==\x07app.py"
        with open(self.path(name), "w") as f:
            f.write("x\n")
        self.picker = open_file.Picker([named_files.Found(self.path(name), 1)], self.root)
        shown = open_file.screen(self.picker, 10, 60)
        self.assertNotIn("\x1b]", shown)
        self.assertIn("?]52;c;ZWNobyBoaQ==?app.py:1", re.sub(r"\x1b\[[0-9;]*m", "", shown))


class Open(Root):
    """A file opened from the list, or from a link clicked (open_link.py): one way for both."""

    def setUp(self):
        super().setUp()
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)
        self.brought = []
        set_attrs(self, open_link.panes, bring=lambda call, tab, kinds, state_dir: self.brought.append(
            (tab, set(kinds), state_dir)))

    class Herdr:
        def call(self, *args):
            if args[:2] == ("pane", "get"):
                return {"pane": {"pane_id": "w1:p1", "workspace_id": "w1", "tab_id": "w1:t1"}}
            if args[:2] == ("pane", "list"):
                return {"panes": [{"pane_id": "w1:p1", "tab_id": "w1:t1", "label": "claude"},
                                  {"pane_id": "w1:p2", "tab_id": "w1:t1", "label": "sidebar"}]}
            return {}

    def seed(self):
        with open(open_file.preview.seed_file(self.state, "w1:t5")) as f:
            return json.load(f)

    def test_text_opens_at_its_line_in_the_users_editor_laid_out_as_the_panes_and_files_on_it(self):
        edited = []

        def open_editor(herdr, workspace, root, path, argv, state_dir, lay_out):
            edited.append((workspace, root, path, argv, state_dir))
            lay_out("w1:t5")
        set_env(self, VISUAL=None, EDITOR="vim")
        set_attrs(self, open_file.preview, open_editor=open_editor)
        page = self.path("src/web/page.tsx")
        open_file.open_found(self.Herdr(), named_files.Found(page, 12), self.root, "w1:p1", self.state)
        self.assertEqual(edited, [("w1", self.root, page, ["vim", "+12"], self.state)])
        self.assertEqual(self.brought, [("w1:t5", {"sidebar"}, self.state)])
        self.assertEqual(self.seed(), {"show": "files", "selected": page,
                                       "expanded": [self.path("src"), self.path("src/web")]})

    def test_a_dock_folded_to_its_rail_stays_folded(self):
        """A view named in the seed would open the dock, in every tab."""
        self.assertTrue(open_file.preview.column.keep(self.state, {"rail": True}))
        lay_out = open_file.preview.as_tab(self.Herdr(), "w1:t1", self.root, self.path("docs/shot.png"), self.state,
                                           open_link.panes.bring)
        lay_out("w1:t5")
        self.assertEqual(self.seed(), {"selected": self.path("docs/shot.png"), "expanded": [self.path("docs")]})

    def test_a_picture_shows_in_the_preview_tab_laid_out_as_the_panes_and_files_on_it(self):
        opened = []

        def open_preview(herdr, workspace, root, spec, state_dir, lay_out=None, here=None):
            opened.append((workspace, root, spec["title"], spec["line"], state_dir, here))
            lay_out("w1:t5")
        set_attrs(self, open_file.preview, open_preview=open_preview)
        shot = self.path("docs/shot.png")
        open_file.open_found(self.Herdr(), named_files.Found(shot, None), self.root, "w1:p1", self.state)
        self.assertEqual(opened, [("w1", self.root, os.path.join("docs", "shot.png"), None, self.state, "w1:t1")])
        self.assertEqual(self.brought, [("w1:t5", {"sidebar"}, self.state)])
        self.assertEqual(self.seed(), {"show": "files", "selected": shot, "expanded": [self.path("docs")]})

    def click(self, address):
        """What open_link says of ADDRESS, the pages it opened and the files."""
        pages, files = [], []
        with mock.patch.object(open_link.media, "open_in_browser", lambda url: pages.append(url) or self.browser), \
                mock.patch.object(open_link, "open_found", lambda *args: files.append(args[1:4])):
            return open_link.open_link(self.Herdr(), address, self.root, "w1:p1", self.state), pages, files

    def test_a_link_clicked_opens_its_page_in_the_browser_its_file_as_the_list_does(self):
        self.browser = True
        page = "https://github.com/lumenworks/lumen-api/pull/58"
        self.assertEqual(self.click(page), (None, [page], []))
        shot = self.path("docs/shot.png")
        self.assertEqual(self.click(f"file://{shot}"),
                         (None, [], [(named_files.Found(shot, None), self.root, "w1:p1")]))

    def test_a_link_that_cannot_open_says_why(self):
        self.browser = False
        self.assertEqual(self.click("https://lumen.example")[0], "No browser to open it in")
        said, pages, files = self.click("file:///gone/shot.png")
        self.assertEqual((said, pages, files), ("The file the link names is not on this computer", [], []))

    def test_herdr_gives_the_address_and_the_pane(self):
        set_env(self, HERDR_PLUGIN_CLICKED_URL="file:///gone.png", HERDR_PANE_ID="w1:p1",
                HERDR_PLUGIN_CONTEXT_JSON=json.dumps({"focused_pane_cwd": self.root}))
        with mock.patch.object(open_link.preview, "Herdr") as herdr:
            open_link.main()
        self.assertEqual(herdr().call.call_args.args[:3], ("notification", "show", "The link was not opened"))
        set_env(self, HERDR_PLUGIN_CLICKED_URL=None)                      # run from the palette: no link, nothing
        with mock.patch.object(open_link.preview, "Herdr") as herdr:
            open_link.main()
        herdr.assert_not_called()


FAKE_HERDR = r'''#!/usr/bin/python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps(args) + "\n")
if args[:2] == ["pane", "read"]:
    print("⏺ Update(README.md)\n  ⎿  README.md changed; the call is in src/app.py:42")
    sys.exit(0)
answers = {("pane", "get"): {"pane": {"pane_id": "w1:p1", "workspace_id": "w1", "tab_id": "w1:t1"}},
           ("pane", "list"): {"panes": [{"pane_id": "w1:p1", "tab_id": "w1:t1", "label": "claude"}]},
           ("tab", "list"): {"tabs": []},
           ("tab", "create"): {"tab": {"tab_id": "w1:t5"}, "root_pane": {"pane_id": "w1:p9"}}}
print(json.dumps({"result": answers.get(tuple(args[:2]), {})}))
'''


class Popup(Root):
    """The popup in a terminal, herdr a stand-in: it reads the focused pane, lists what it names, and Enter opens the
    newest at its line in the user's editor, in a tab of its own."""

    def run_popup(self, typed):
        """The popup in an 80 x 24 terminal: TYPED once both files show; what it wrote, and herdr's calls."""
        home = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home)
        fake, log = os.path.join(home, "herdr"), os.path.join(home, "calls.jsonl")
        with open(fake, "w") as f:
            f.write(FAKE_HERDR)
        os.chmod(fake, 0o755)
        env = {"HOME": home, "PATH": "/usr/bin:/bin", "TERM": "xterm-256color", "HERDR_BIN_PATH": fake,
               "FAKE_LOG": log, "HERDR_ACTIVE_PANE_ID": "w1:p1", "HERDR_ACTIVE_PANE_CWD": self.root,
               "PYTHONDONTWRITEBYTECODE": "1"}
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        proc = subprocess.Popen(["/usr/bin/python3", "-B", open_file.__file__], stdin=slave, stdout=slave,
                                stderr=slave, env=env, start_new_session=True)
        os.close(slave)
        out, sent, deadline = b"", False, time.monotonic() + 30
        while time.monotonic() < deadline and proc.poll() is None:
            if select.select([master], [], [], 0.1)[0]:
                try:
                    out += os.read(master, 65536)
                except OSError:
                    break
            if not sent and b"README.md" in out:
                time.sleep(0.3)
                os.write(master, typed)
                sent = True
        proc.wait(10)
        os.close(master)
        with open(log) as f:
            return out.decode("utf-8", "replace"), [json.loads(one) for one in f]

    def test_its_close_button_closes_it_and_opens_nothing(self):
        # every popup's: air, Codicons' close, air, a cell from the right edge of its first row
        shown, calls = self.run_popup(b"src\x1b[<0;77;1M")                 # a filter typed first: Esc would clear it
        self.assertIn("\x1b[1;77H", shown)
        self.assertIn(" \uea76 ", shown)
        self.assertFalse([call for call in calls if call[:2] == ["tab", "create"]])

    def test_enter_opens_the_newest_file_named_at_its_line(self):
        home = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home)
        fake, log = os.path.join(home, "herdr"), os.path.join(home, "calls.jsonl")
        with open(fake, "w") as f:
            f.write(FAKE_HERDR)
        os.chmod(fake, 0o755)
        env = {"HOME": home, "PATH": "/usr/bin:/bin", "TERM": "xterm-256color", "HERDR_BIN_PATH": fake,
               "FAKE_LOG": log, "HERDR_ACTIVE_PANE_ID": "w1:p1", "HERDR_ACTIVE_PANE_CWD": self.root,
               "PYTHONDONTWRITEBYTECODE": "1", "EDITOR": "vim"}
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        proc = subprocess.Popen(["/usr/bin/python3", "-B", open_file.__file__], stdin=slave, stdout=slave,
                                stderr=slave, env=env, start_new_session=True)
        os.close(slave)
        out, sent, deadline = b"", False, time.monotonic() + 30
        while time.monotonic() < deadline and proc.poll() is None:
            if select.select([master], [], [], 0.1)[0]:
                try:
                    out += os.read(master, 65536)
                except OSError:
                    break
            if not sent and b"README.md" in out:              # both rows drawn, the newest chosen
                time.sleep(0.3)
                os.write(master, b"\r")
                sent = True
        proc.wait(10)
        os.close(master)
        self.assertTrue(sent, out.decode("utf-8", "replace"))
        with open(log) as f:
            calls = [json.loads(one) for one in f]
        self.assertIn(["pane", "read", "w1:p1", "--source", "recent-unwrapped", "--lines", str(open_file.LINES)],
                      calls)
        created = next(call for call in calls if call[:2] == ["tab", "create"])
        self.assertEqual(created[2:], ["--workspace", "w1", "--cwd", self.root, "--label",
                                       os.path.join("src", "app.py"), "--env", "HERDR_FOLD_PROGRAM=vim", "--env",
                                       f"HERDR_FOLD_FILE={self.path('src/app.py')}", "--env",
                                       f"HERDR_FOLD_PYTHON={sys.executable}", "--env",
                                       f"HERDR_FOLD_PANES={open_file.preview.PANES}", "--no-focus"])
        self.assertIn(["pane", "rename", "w1:p9", "edit"], calls)
        typed = next(call for call in calls if call[:3] == ["pane", "run", "w1:p9"])[3]
        self.assertTrue(typed.startswith('"$HERDR_FOLD_PROGRAM" +42 "$HERDR_FOLD_FILE" && '), typed)


if __name__ == "__main__":
    unittest.main()
