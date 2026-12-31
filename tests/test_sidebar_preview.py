"""Tests for the sidebar's preview (preview.py, pager.py): files, diffs and commits go to the pager through a file named
in the tab's environment, so the typed shell line holds no path; one preview tab per workspace; the pager's line jump,
search and color-only output, with no stall on a binary or huge file; an agent's and the machines' graphs as trees."""
import json
import os
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from support import PACKAGE, SRC, FakeTerminal, end_child, finished, hooked, index_of, lacking, logged, \
    psd_in_preview, set_attrs, set_env, sign_head, stubs, trap, trapped_submodule
from test_core_media import mp4, pdf, png, wav
from test_sidebar_machines import NOW as LOOKED, here as machines_look

import cmd_keys

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import layers  # noqa: E402
import machine_graph  # noqa: E402
import machines_view  # noqa: E402
import media  # noqa: E402
import pager  # noqa: E402
import preview  # noqa: E402
from screen import width  # noqa: E402
from vt import Key, Mouse  # noqa: E402

# a workspace with a preview tab (w1:t2) beside its files tab; its pager runs ($PAGING=1) or herdr has started again
# and left a shell there
FAKE_HERDR = """#!/bin/sh
printf '%s\\n' "$*" >> "$HERDR_LOG"
case "$1 $2" in
  "tab list") echo '{"result": {"tabs": [{"tab_id": "w1:t1", "label": "files"},'\
                   '{"tab_id": "w1:t2", "label": "preview: old.md"},'\
                   '{"tab_id": "w1:t5", "label": "config/limits.json"}]}}' ;;
  "pane list") echo '{"result": {"panes": [{"pane_id": "w1:p1", "tab_id": "w1:t1", "label": "sidebar"},'\
                    '{"pane_id": "w1:p4", "tab_id": "w1:t2", "label": "preview"},'\
                    '{"pane_id": "w1:p5", "tab_id": "w1:t5", "label": "'"${EDITING:-shell}"'"}'"$OWN"']}}' ;;
  "pane process-info") if [ "$PAGING" = 1 ]; then name=Python; else name=-zsh; fi
                       echo '{"result": {"process_info": {"foreground_processes": [{"name": "'$name'"}]}}}' ;;
  "tab create") [ "$CREATE" = fails ] && { echo "herdr said no" >&2; exit 2; }
                echo '{"result": {"tab": {"tab_id": "w1:t3"}, "root_pane": {"pane_id": "w1:p9"}}}' ;;
  "tab close"|"tab rename"|"tab focus"|"pane run"|"pane rename") echo '{"result": {}}' ;;
  *) echo "no such command" >&2; exit 2 ;;
esac
"""


SPEC = {"title": "a.py", "line": 3, "file": "/repo/a.py", "pipeline": []}
WRAPPED = ["-softwrap", "true", "-wordwrap", "true"]            # micro's words that break a long line
COLORED = ["-colorscheme", "herdr-fold"]                         # and those for the theme's colors


def setUpModule():
    # a zoom's 100% is a point of a Retina screen here, never this machine's own answer: the same places everywhere
    dense = mock.patch.object(pager, "density", return_value=2.0)
    dense.start()
    unittest.addModuleCleanup(dense.stop)


def tools(*present):
    return lambda name: f"/opt/bin/{name}" if name in present else None


class Commands(unittest.TestCase):
    def setUp(self):
        set_attrs(self, preview, no_filters=lambda root: [])         # /repo is no repository to ask

    def test_a_file_with_bat_or_plain(self):
        spec = preview.file_spec("/repo", "/repo/a.py", 40, which=tools("bat"))
        self.assertEqual(spec["pipeline"][0][:2], ["/opt/bin/bat", "--color=always"])
        self.assertEqual((spec["line"], spec["title"]), (40, "a.py"))
        plain = preview.file_spec("/repo", "/repo/a.py", None, which=tools())
        self.assertEqual((plain["pipeline"], plain["file"]), ([], "/repo/a.py"))

    def test_over_ssh_no_page_offers_a_browser(self):
        set_env(self, SSH_CONNECTION="the client and this machine")
        self.assertNotIn("open", preview.file_spec("/repo", "/repo/site/index.html", None, which=tools("bat")))

    def test_a_page_opens_in_the_browser_with_o(self):
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        spec = preview.file_spec("/repo", "/repo/site/index.html", None, which=tools("bat"))
        self.assertEqual(spec["open"], "/repo/site/index.html")
        self.assertNotIn("open", preview.file_spec("/repo", "/repo/a.py", None, which=tools("bat")))
        page = pager.Pager(["<html>"], "index.html", opens="/repo/site/index.html")
        self.assertIn("o: open in browser", page.status())
        with mock.patch.object(pager.media, "open_in_browser", return_value=True) as opened:
            page.handle(Key("char", "o"))
        opened.assert_called_once_with("/repo/site/index.html")

    def test_an_image_or_a_pdf_is_a_picture(self):
        spec = preview.file_spec("/repo", "/repo/docs/shot.webp", None, which=tools("bat"))
        self.assertEqual((spec["picture"], spec["title"]), ("/repo/docs/shot.webp", "docs/shot.webp"))
        self.assertEqual(preview.file_spec("/repo", "/repo/a.pdf", None, which=tools("bat"))["picture"], "/repo/a.pdf")
        for clip in ("renders/voice-over.mp3", "renders/hero-shot.mp4"):          # audio and video: drawn too
            self.assertEqual(preview.file_spec("/repo", f"/repo/{clip}", None, which=tools("bat"))["picture"],
                             f"/repo/{clip}")
            self.assertFalse(preview.editable(f"/repo/{clip}", "/repo"))
        self.assertNotIn("picture", preview.file_spec("/repo", "/repo/a.py", None, which=tools("bat")))

    def test_an_svg_or_a_page_is_a_picture_with_its_code(self):
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        for name in ("logo.svg", "site/index.html"):
            with mock.patch.object(preview.media, "drawable", return_value=True):
                spec = preview.file_spec("/repo", f"/repo/{name}", None, which=tools("bat"))
            self.assertEqual((spec["picture"], spec["open"]), (f"/repo/{name}", f"/repo/{name}"))
            self.assertEqual(spec["pipeline"][0][:2], ["/opt/bin/bat", "--color=always"])
            with mock.patch.object(preview.media, "drawable", return_value=False):     # no WebKit: Linux, Windows
                self.assertNotIn("picture", preview.file_spec("/repo", f"/repo/{name}", None, which=tools("bat")))

    @unittest.skipIf(os.name == "nt", "no named pipes here on Windows")
    def test_a_pipe_is_never_handed_to_bat(self):
        # bat would wait on it for good; the pager says what it is instead
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        os.mkfifo(os.path.join(folder, "pipe"))
        spec = preview.file_spec(folder, os.path.join(folder, "pipe"), None, which=tools("bat"))
        self.assertEqual((spec["pipeline"], spec["file"]), ([], os.path.join(folder, "pipe")))

    def test_code_is_in_the_terminals_own_colors_one_row_per_line(self):
        # bat's and delta's own theme is Monokai, as bright in every theme; the terminal's palette follows the theme
        argv = preview.file_spec("/repo", "/repo/a.py", 40, which=tools("bat"))["pipeline"][0]
        self.assertIn("--theme=ansi", argv)
        self.assertIn("--wrap=never", argv)
        for spec in (preview.diff_spec("/repo", "a.py", staged=True, which=tools("git", "delta")),
                     preview.commit_spec("/repo", "abc1234", which=tools("git", "delta"))):
            self.assertIn("--syntax-theme=ansi", spec["pipeline"][1])

    def test_a_diff_with_delta_or_git_colors(self):
        spec = preview.diff_spec("/repo", "a.py", staged=True, which=tools("git", "delta"))
        git = spec["pipeline"][0]
        self.assertEqual((git[0], git[git.index("-C") + 1]), ("/opt/bin/git", "/repo"))
        self.assertEqual(git[git.index("diff"):][-3:], ["--cached", "--", "a.py"])
        self.assertEqual(spec["pipeline"][1][0], "/opt/bin/delta")
        plain = preview.diff_spec("/repo", "a.py", staged=False, which=tools("git"))
        self.assertEqual(len(plain["pipeline"]), 1)
        self.assertIn("--color=always", plain["pipeline"][0])

    def test_delta_numbers_the_lines_and_heads_a_hunk_without_a_box(self):
        # delta's own hunk header is a box open on the left, its line number flush against the edge: it read as
        # shifted; the lines numbered as GitHub's, a hunk headed by its function alone
        for spec in (preview.diff_spec("/repo", "a.py", staged=True, which=tools("git", "delta")),
                     preview.commit_spec("/repo", "abc1234", which=tools("git", "delta"))):
            self.assertEqual(spec["pipeline"][1][:4], ["/opt/bin/delta", "--paging=never", "--line-numbers",
                                                       "--hunk-header-decoration-style=none"])
        self.assertEqual(spec["pipeline"][1][-1], "--hunk-header-style=syntax")       # a commit's hunks

    def test_a_changed_file_is_shown_whole_from_its_first_change_and_n_goes_to_the_next(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        set_env(self, GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="dev", GIT_AUTHOR_EMAIL="dev@example.com",
                GIT_COMMITTER_NAME="dev", GIT_COMMITTER_EMAIL="dev@example.com")
        lines = [f"line {n}\n" for n in range(1, 61)]
        for text, commands in ((lines, (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "init"])),
                               (lines[:29] + ["new 30\n"] + lines[30:49] + lines[50:], ())):
            with open(os.path.join(root, "a.txt"), "w") as f:
                f.writelines(text)
            for args in commands:
                subprocess.run(["git", "-C", root, *args], check=True)
        for programs in {("git",), ("git",) + (("delta",) if shutil.which("delta") else ())}:
            with self.subTest(programs):
                view = pager.viewer(preview.diff_spec(root, "a.txt", False, which=lambda name: shutil.which(name) if (
                    name in programs) else None))
                shown = [pager.plain(line) for line in view.lines]
                self.assertEqual([sum(f"line {n}" in line for line in shown) > 0 for n in (1, 30, 50, 60)], [True] * 4)
                self.assertIn("line 27", pager.plain(view.rows(60, 20)[0]))             # three lines over it
                self.assertIn("n: next change", view.status())
                view.handle(Key("char", "n"))
                self.assertIn("line 47", pager.plain(view.rows(60, 10)[0]))
                view.handle(Key("char", "n"))                                           # round to the first
                self.assertIn("line 27", pager.plain(view.rows(60, 10)[0]))

    def test_a_line_of_blanks_is_read_as_fast_as_any(self):
        started = time.monotonic()
        lines = [" " * 200000, "  12 ⋮    │gone", "     ⋮ 12 │here", "  13 ⋮ 13 │as it was"]
        self.assertEqual(pager.changes(lines), [1])
        self.assertLess(time.monotonic() - started, 5)                  # minutes, were its blanks tried in pairs

    def test_a_diff_reads_the_name_as_a_name(self):
        argv = preview.diff_spec("/repo", "pages/[id].tsx", staged=False, which=tools("git"))["pipeline"][0]
        self.assertLess(argv.index("--literal-pathspecs"), argv.index("diff"))

    def test_powershell_quotes_its_curly_quotes_too(self):
        launch = preview.interactive(["gh", "issue", "comment", "O\u2019Brien"], windows=True)
        self.assertIn("'O\u2019\u2019Brien'", launch.line)

    def test_a_commit(self):
        argv = preview.commit_spec("/repo", "abc1234", which=tools("git"))["pipeline"][0]
        self.assertEqual(argv[argv.index("show"):][-2:], ["--color=always", "abc1234"])

    def test_the_typed_line_holds_no_path_and_nothing_shown(self):
        # the line shows on screen and stays in the shell's history: a path may name the account (a home folder)
        path = "/srv/someone/state/preview-w1.json"
        for windows in (False, True):
            launch = preview.command(path, windows=windows)
            self.assertNotIn("/", launch.line.replace("$env:", ""))
            self.assertNotIn("someone", launch.line)
            self.assertEqual(launch.env["HERDR_FOLD_SPEC_FILE"], path)
            self.assertEqual(launch.env["HERDR_FOLD_PAGER"], preview.PAGER)

    def test_the_pager_leaves_no_python_cache_next_to_the_plugin(self):
        for windows in (False, True):
            self.assertIn(" -B ", preview.command("/state/preview-w1.json", windows=windows).line)

    LEAVE = '"$HERDR_FOLD_PYTHON" -B "$HERDR_FOLD_PANES" --leave && exit'
    LEAVE_WINDOWS = "if ($?) { & $env:HERDR_FOLD_PYTHON -B $env:HERDR_FOLD_PANES --leave; exit }"

    def test_an_interactive_command_closes_its_tab_only_when_it_ends_well(self):
        unix = preview.interactive(["/srv/someone/bin/gh", "issue", "comment", "42"], windows=False)
        self.assertEqual(unix.line, f'"$HERDR_FOLD_PROGRAM" issue comment 42 && {self.LEAVE}')
        self.assertEqual(unix.env, {"HERDR_FOLD_PROGRAM": "/srv/someone/bin/gh", "HERDR_FOLD_PYTHON": sys.executable,
                                    "HERDR_FOLD_PANES": preview.PANES})
        self.assertTrue(os.path.isfile(preview.PANES))
        windows = preview.interactive(["D:\\tools\\gh.exe", "issue", "create"], windows=True)
        self.assertEqual(windows.line, f"& $env:HERDR_FOLD_PROGRAM 'issue' 'create'; {self.LEAVE_WINDOWS}")

    def test_the_editors_line_names_its_file_by_the_environment(self):
        unix = preview.interactive(["/opt/bin/code", "-w"], "/srv/someone/notes.md", windows=False)
        self.assertEqual(unix.line, f'"$HERDR_FOLD_PROGRAM" -w "$HERDR_FOLD_FILE" && {self.LEAVE}')
        self.assertEqual(unix.env["HERDR_FOLD_FILE"], "/srv/someone/notes.md")
        windows = preview.interactive(["notepad.exe"], "D:\\notes.md", windows=True)
        self.assertEqual(windows.line, f"& $env:HERDR_FOLD_PROGRAM $env:HERDR_FOLD_FILE; {self.LEAVE_WINDOWS}")

    def test_the_users_editor_visual_then_editor_then_micro_nano_vim(self):
        found = tools("nano", "vim")
        self.assertEqual(preview.editor(None, {"VISUAL": "hx", "EDITOR": "nano"}, found, mac=False), ["hx"])
        self.assertEqual(preview.editor(None, {"EDITOR": "code -w"}, found, mac=False), ["code", "-w"])
        self.assertEqual(preview.editor(None, {}, found, mac=False), ["/opt/bin/nano"])
        self.assertEqual(preview.editor(None, {}, tools("micro", "nano", "vim"), mac=False), ["/opt/bin/micro"])
        self.assertEqual(preview.editor(None, {}, tools("vim"), mac=False), ["/opt/bin/vim"])
        self.assertIsNone(preview.editor(None, {}, tools(), mac=False))

    def test_the_line_where_the_editor_takes_it(self):
        self.assertEqual(preview.editor(12, {"EDITOR": "/usr/bin/vim"}, tools(), mac=False), ["/usr/bin/vim", "+12"])
        self.assertEqual(preview.editor(12, {}, tools("micro"), mac=False), ["/opt/bin/micro", "+12"])
        self.assertEqual(preview.editor(12, {"EDITOR": "code -w"}, tools(), mac=False), ["code", "-w"])

    def test_micro_closes_its_tab_on_esc_with_the_users_own_config_otherwise(self):
        # its own folder: each of the user's entries linked in, their bindings with Esc a selection off, else Quit
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        own = os.path.join(home, ".config", "micro")
        os.makedirs(os.path.join(own, "plug"))
        with open(os.path.join(own, "settings.json"), "w") as f:
            f.write('{"tabsize": 2}')
        with open(os.path.join(own, "bindings.json"), "w") as f:
            f.write('{"Ctrl-q": "Quit"}')
        argv = preview.editor(None, {"HOME": home}, tools("micro"), mac=False)
        folder = os.path.join(home, ".local", "state", "herdr-fold", "micro")
        self.assertEqual(argv, ["/opt/bin/micro", "-config-dir", folder, *WRAPPED, *COLORED])
        with open(os.path.join(folder, "bindings.json")) as f:
            self.assertEqual(json.load(f), {"Ctrl-q": "Quit", "Esc": "Deselect|Quit"})
        for name in ("settings.json", "plug", "buffers", "backups"):        # their history and backups stay theirs
            self.assertEqual(os.readlink(os.path.join(folder, name)), os.path.join(own, name))
        os.remove(os.path.join(own, "settings.json"))
        preview.editor(None, {"HOME": home}, tools("micro"), mac=False)    # made again as their folder is now
        self.assertFalse(os.path.lexists(os.path.join(folder, "settings.json")))
        with open(os.path.join(own, "bindings.json"), "w") as f:
            f.write('{"Esc": "Escape"}')                                    # their own Esc: their folder as it is
        self.assertEqual(preview.editor(None, {"HOME": home}, tools("micro"), mac=False), ["/opt/bin/micro", *WRAPPED])
        with open(os.path.join(own, "bindings.json"), "w") as f:
            f.write("{not json")                                            # unreadable: the same
        self.assertEqual(preview.editor(None, {"HOME": home}, tools("micro"), mac=False), ["/opt/bin/micro", *WRAPPED])
        self.assertEqual(preview.editor(None, {"HOME": home, "EDITOR": "vim"}, tools("micro"), mac=False), ["vim"])

    def test_micro_breaks_a_long_line_unless_the_users_settings_say(self):
        # it has no way sideways but its cursor's, so a line past the tab's edge could not be read by the wheel
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        os.makedirs(os.path.join(home, ".config", "micro"))
        for settings, words in ((None, WRAPPED + COLORED), ('{"tabsize": 2}', WRAPPED + COLORED),
                                ('{"softwrap": false}', WRAPPED[2:] + COLORED),
                                ('{"softwrap": true, "wordwrap": false}', COLORED),
                                ('{"colorscheme": "simple"}', WRAPPED), ("{not json", []), ("[]", [])):
            if settings:
                with open(os.path.join(home, ".config", "micro", "settings.json"), "w") as f:
                    f.write(settings)
            argv = preview.editor(7, {"HOME": home}, tools("micro"), mac=False)
            self.assertEqual((argv[3:-1], argv[-1]), (words, "+7"), settings)

    def test_micro_wears_the_theme_on_the_panes_own_background(self):
        # its own scheme paints a grey page; this one, in its folder beside the user's own, names no background but a
        # mark's, and follows colors.json, without one the terminal's own 16 colors
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        theirs = os.path.join(home, ".config", "micro", "colorschemes")
        os.makedirs(theirs)
        with open(os.path.join(theirs, "mine.micro"), "w") as f:
            f.write('color-link default "white"\n')
        set_env(self, HERDR_PLUGIN_STATE_DIR=home)

        def scheme():
            argv = preview.editor(None, {"HOME": home}, tools("micro"), mac=False)
            folder = os.path.join(argv[2], "colorschemes")
            self.assertEqual(sorted(os.listdir(folder)), ["herdr-fold.micro", "mine.micro"])
            with open(os.path.join(folder, "herdr-fold.micro"), encoding="utf-8") as f:
                return dict(re.findall(r'^color-link (\S+) "([^"]+)"$', f.read(), re.MULTILINE))

        plain = scheme()
        self.assertEqual([plain[name] for name in ("default", "comment", "statement", "hlsearch", "cursor-line")],
                         ["default", "8", "5", "0,5", "default"])
        with open(os.path.join(home, "colors.json"), "w") as f:
            json.dump({"text": "#cdd6f4", "accent": "#cba6f7", "hover": "#313244", "selection": "#4a4060"}, f)
        themed = scheme()
        self.assertEqual([themed[name] for name in ("default", "statement", "cursor-line", "selection")],
                         ["#cdd6f4", "#cba6f7", "#313244", "#cdd6f4,#4a4060"])
        self.assertEqual({name for name, value in themed.items() if "," in value},
                         {"statusline", "tabbar", "selection", "match-brace", "hlsearch"})

    def test_on_a_mac_micros_status_line_says_the_file_and_the_tabs_keys(self):
        # the Cmd keys cmd_keys.py gives micro, on its command line alone (never its settings), before +N: its flags
        # end at the first word that is none
        argv = preview.editor(12, {}, tools("micro"), mac=True)                 # no HOME: micro as it is
        self.assertEqual((argv[0], argv[-1]), ("/opt/bin/micro", "+12"))
        options = dict(zip(argv[1:-1:2], argv[2:-1:2]))
        self.assertEqual(sorted(options), ["-basename", "-statusformatl", "-statusformatr"])
        self.assertEqual(options["-basename"], "true")
        self.assertEqual(options["-statusformatl"], " $(filename) $(modified)Ln $(line), Col $(col)")
        named = re.findall(r"Cmd\+(\w) (\w+)", options["-statusformatr"])
        self.assertEqual(named, [("S", "Save"), ("F", "Find"), ("Z", "Undo"), ("W", "Close")])
        self.assertEqual([key for key, _ in named if key.lower() not in cmd_keys.EDITORS["micro"]], [])
        self.assertLessEqual(len(options["-statusformatr"]) + len(" notes.md + Ln 120, Col 40"), 80)
        self.assertEqual(preview.editor(None, {"EDITOR": "micro"}, tools(), mac=True)[:2], ["micro", "-basename"])

    def test_on_a_mac_nanos_help_lines_are_hidden_elsewhere_it_is_as_it_was(self):
        # nano's (and pico's, macOS's nano) two help lines name none of the tab's keys
        self.assertEqual(preview.editor(5, {}, tools("nano"), mac=True), ["/opt/bin/nano", "-x", "+5"])
        self.assertEqual(preview.editor(5, {}, tools("nano"), mac=False), ["/opt/bin/nano", "+5"])
        self.assertEqual(preview.editor(None, {}, tools("micro"), mac=False), ["/opt/bin/micro"])
        self.assertEqual(preview.editor(None, {}, tools("vim"), mac=True), ["/opt/bin/vim"])

    def test_text_opens_in_the_editor_what_is_drawn_in_the_preview(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        for name, data in (("limits.json", b"{}\n"), ("README.md", b"# lumen\n"), ("logo.svg", b"<svg/>"),
                           ("a.bin", b"\0\1"), ("shot.png", b"\x89PNG")):
            with open(os.path.join(tmp, name), "wb") as f:
                f.write(data)
        with mock.patch.object(preview.media, "drawable", return_value=True):
            self.assertEqual([preview.editable(os.path.join(tmp, name), tmp) for name in ("limits.json", "README.md",
                              "logo.svg", "a.bin", "shot.png")], [True, True, False, False, False])
        with mock.patch.object(preview.media, "drawable", return_value=False):     # no WebKit: its code is text
            self.assertTrue(preview.editable(os.path.join(tmp, "logo.svg"), tmp))

    def test_a_link_that_leads_out_of_the_folder_is_never_opened_for_writing(self):
        # a repository's innocent-looking notes.txt that is a file of yours outside it: shown, never edited
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top)
        folder, outside = os.path.join(top, "lumen-api"), os.path.join(top, "zshrc")
        os.makedirs(folder)
        with open(outside, "w") as f:
            f.write("export PATH=/opt/bin\n")
        os.symlink(outside, os.path.join(folder, "notes.txt"))
        os.symlink(os.path.join(folder, "inside.txt"), os.path.join(folder, "here.txt"))
        with open(os.path.join(folder, "inside.txt"), "w") as f:
            f.write("ok\n")
        self.assertFalse(preview.editable(os.path.join(folder, "notes.txt"), folder))
        self.assertTrue(preview.editable(os.path.join(folder, "here.txt"), folder))          # a link inside: fine
        with mock.patch.object(preview.media, "drawable", return_value=True):
            os.symlink(outside, os.path.join(folder, "page.html"))
            self.assertNotIn("edit", preview.file_spec(folder, os.path.join(folder, "page.html"), None))

    def test_a_drawn_page_or_svg_is_edited_from_its_status_row(self):
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo)
        logo = os.path.join(repo, "logo.svg")
        with open(logo, "w") as f:
            f.write("<svg/>\n")
        with mock.patch.object(preview.media, "drawable", return_value=True):
            self.assertEqual(preview.file_spec(repo, logo, None, which=tools("bat"))["edit"], logo)
        self.assertNotIn("edit", preview.file_spec(repo, os.path.join(repo, "a.bin"), None, which=tools("bat")))

    def test_the_shell_ends_with_the_pager_but_not_after_an_error(self):
        self.assertTrue(preview.command("/state/p.json", windows=False).line.endswith(" && exit"))
        self.assertTrue(preview.command("/state/p.json", windows=True).line.endswith("; if ($?) { exit }"))

    def test_a_shell_runs_the_typed_line_with_the_tabs_environment(self):
        launch = preview.command("/state/preview-w1.json", windows=False)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        stubs(tmp, {"python": '#!/bin/sh\nprintf "%s|" "$@"; echo "$HERDR_FOLD_SPEC_FILE"\n'})
        env = {**launch.env, "HERDR_FOLD_PYTHON": os.path.join(tmp, "python"), "PATH": "/usr/bin:/bin"}
        out = subprocess.run(["/bin/sh", "-c", launch.line.replace(" && exit", "")], env=env, capture_output=True,
                             text=True).stdout
        self.assertEqual(out, f"-B|{preview.PAGER}|/state/preview-w1.json\n")


class ForeignConfig(unittest.TestCase):
    def test_a_diff_or_a_commit_starts_no_program_the_repository_names(self):
        """A click on a change or a commit runs git diff or git show: a downloaded folder's .git/config must not start
        a program then (a filter, fsmonitor, an external diff, a text conversion)."""
        root, programs = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.addCleanup(shutil.rmtree, programs)
        set_env(self, GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="dev", GIT_AUTHOR_EMAIL="dev@example.com",
                GIT_COMMITTER_NAME="dev", GIT_COMMITTER_EMAIL="dev@example.com")
        for name, text in (("a.txt", "a\n"), (".gitattributes", "* diff=conv filter=conv\n")):
            with open(os.path.join(root, name), "w") as f:
                f.write(text)
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
            subprocess.run(["git", "-C", root, *args], check=True)
        with open(os.path.join(root, "a.txt"), "a") as f:
            f.write("b\n")
        git_only = lambda name: shutil.which(name) if name == "git" else None  # noqa: E731
        marks = trapped_submodule(root, programs)     # its own config's programs, before the outer one's
        self.assertEqual(pager.read(preview.diff_spec(root, "sub", False, which=git_only)).count(b"Subproject"), 2)
        subprocess.run(["git", "-C", root, "commit", "-q", "-m", "moved", "--", "sub"], check=True)
        marks += [trap(root, key, programs) for key in ("core.fsmonitor", "diff.external", "diff.conv.textconv",
                                                        "filter.conv.clean", "filter.conv.smudge")]
        for spec in (preview.diff_spec(root, "a.txt", False, which=git_only),
                     preview.commit_spec(root, "HEAD", which=git_only)):
            self.assertIn("a", pager.read(spec).decode())

    def test_a_diff_runs_no_hook_and_fetches_nothing(self):
        """git diff notes in the index what it looked at again, which has a hook; what a partial clone lacks git would
        fetch by a program its config names."""
        root, programs = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.addCleanup(shutil.rmtree, programs)
        set_env(self, GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="dev", GIT_AUTHOR_EMAIL="dev@example.com",
                GIT_COMMITTER_NAME="dev", GIT_COMMITTER_EMAIL="dev@example.com")
        path = os.path.join(root, "a.txt")
        with open(path, "w") as f:
            f.write("a\n")
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
            subprocess.run(["git", "-C", root, *args], check=True)
        git_only = lambda name: shutil.which(name) if name == "git" else None  # noqa: E731
        hook = hooked(root, "post-index-change", programs)
        os.utime(path, (1, 1))
        before = index_of(root)
        pager.read(preview.diff_spec(root, "a.txt", False, which=git_only))
        self.assertEqual(index_of(root), before)
        with open(path, "a") as f:
            f.write("b\n")
        fetch = lacking(root, "a.txt", programs)
        for spec in (preview.diff_spec(root, "a.txt", False, which=git_only),
                     preview.commit_spec(root, "HEAD", which=git_only)):
            pager.read(spec)
        self.assertEqual([os.path.exists(mark) for mark in (hook, fetch)], [False, False])

    def test_no_diff_where_a_filter_cannot_be_turned_off(self):
        set_attrs(self, preview, no_filters=lambda root: None)
        for spec in (preview.diff_spec("/repo", "a.txt", False), preview.commit_spec("/repo", "HEAD")):
            self.assertNotIn("pipeline", spec)
            self.assertEqual(pager.load(spec), [preview.NO_DIFF])

    def test_a_signed_commit_shown_starts_no_signature_check(self):
        """git show of a signed commit: neither a downloaded folder's log.showSignature nor its format.pretty (%G?) may
        start its gpg.program."""
        root, programs = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.addCleanup(shutil.rmtree, programs)
        set_env(self, GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="dev", GIT_AUTHOR_EMAIL="dev@example.com",
                GIT_COMMITTER_NAME="dev", GIT_COMMITTER_EMAIL="dev@example.com")
        with open(os.path.join(root, "a.txt"), "w") as f:
            f.write("a\n")
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
            subprocess.run(["git", "-C", root, *args], check=True)
        sign_head(root)
        for key, value in (("log.showSignature", "true"), ("format.pretty", "%G? %s")):
            subprocess.run(["git", "-C", root, "config", key, value], check=True)
        mark = trap(root, "gpg.program", programs)
        git_only = lambda name: shutil.which(name) if name == "git" else None  # noqa: E731
        self.assertIn("signed", pager.read(preview.commit_spec(root, "HEAD", which=git_only)).decode())
        self.assertFalse(os.path.exists(mark))


class Tabs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.log = os.path.join(self.tmp, "log")
        set_env(self, HERDR_LOG=self.log, PAGING="0", SHELL="/bin/sh")      # a shell herdr is not asked to start
        set_attrs(self, preview, OPENED=set())
        self.herdr = preview.Herdr(os.path.join(stubs(os.path.join(self.tmp, "bin"), {"herdr": FAKE_HERDR}), "herdr"))
        self.laid = []

    def show(self, spec=SPEC, here=None):
        def lay_out(tab):
            self.laid.append((tab, len(logged(self.log))))
        preview.open_preview(self.herdr, "w1", "/repo", spec, self.tmp, lay_out, here)

    def test_close_preview_closes_the_workspaces_preview_tab_alone(self):
        preview.close_preview(self.herdr, "w1")
        self.assertEqual([call for call in logged(self.log) if call.startswith("tab close")], ["tab close w1:t2"])

    def test_the_preview_tabs_pager_takes_up_the_next_one(self):
        # the tab stays, its columns and sidebar with it: from that sidebar the next file opens there too
        os.environ["PAGING"] = "1"
        self.show()                                                         # no file yet: a new tab
        os.remove(self.log)
        self.show()
        with open(preview.spec_file(self.tmp, "w1")) as f:
            self.assertEqual(json.load(f), SPEC)
        calls = logged(self.log)
        self.assertEqual(calls[-2:], ["tab rename w1:t2 preview: a.py", "tab focus w1:t2"])
        self.assertFalse([call for call in calls if call.startswith(("tab create", "tab close", "pane run"))])

    def test_a_pager_with_no_file_to_watch_is_replaced(self):
        # one started before this version (it watches no file), or one whose file is gone: it would show nothing new
        os.environ["PAGING"] = "1"
        self.show()
        self.assertEqual(logged(self.log)[-1], "tab close w1:t2")
        self.assertIn("pane rename w1:p9 preview", logged(self.log))

    def test_a_preview_tab_whose_pager_no_longer_runs_is_replaced_after_the_new_one_is_laid_out(self):
        self.show(here="w1:t1")
        calls, path = logged(self.log), preview.spec_file(self.tmp, "w1")
        self.assertIn(f"tab create --workspace w1 --cwd /repo --label preview: a.py --env HERDR_FOLD_PYTHON="
                      f"{sys.executable} --env HERDR_FOLD_PAGER={preview.PAGER} --env HERDR_FOLD_SPEC_FILE={path} "
                      "--no-focus", calls)
        rename, run = calls.index("pane rename w1:p9 preview"), calls.index('pane run w1:p9 "$HERDR_FOLD_PYTHON" -B '
                                                                             '"$HERDR_FOLD_PAGER" && exit')
        self.assertEqual(len(self.laid), 1)
        tab, at = self.laid[0]
        self.assertEqual(tab, "w1:t3")
        self.assertTrue(rename < at <= run, calls)                    # named (the dock leaves it), laid out, run
        self.assertEqual(calls[-1], "tab close w1:t2")
        self.assertNotIn("tab close w1:t1", calls)

    def seeded(self, after):
        """The layout a sidebar's open_preview gives: the new sidebar's seed, which it takes (removes) AFTER seconds on
        (None: never), noted in the log."""
        def lay_out(tab):
            path = preview.seed_file(self.tmp, tab)
            with open(path, "w") as f:
                f.write("{}")

            def take():
                os.remove(path)
                with open(self.log, "a") as f:
                    f.write("sidebar took its seed\n")
            if after is not None:
                threading.Timer(after, take).start()
        return lay_out

    def test_a_new_tab_comes_to_the_front_once_its_column_has_started(self):
        """Made in the background, laid out, its pager run, shown once its sidebar has started (it takes its seed just
        before it first draws): no half-drawn tab, no shell's prompt, on screen."""
        preview.open_preview(self.herdr, "w1", "/repo", SPEC, self.tmp, self.seeded(0.3), "w1:t1")
        calls = logged(self.log)
        self.assertLess(calls.index("sidebar took its seed"), calls.index("tab focus w1:t3"), calls)
        self.assertLess(next(n for n, call in enumerate(calls) if call.startswith("pane run w1:p9")),
                        calls.index("sidebar took its seed"))

    def test_a_column_that_never_starts_lets_the_tab_show_all_the_same(self):
        set_attrs(self, preview, READY=0.3)
        preview.open_preview(self.herdr, "w1", "/repo", SPEC, self.tmp, self.seeded(None), "w1:t1")
        self.assertIn("tab focus w1:t3", logged(self.log))

    def test_herdr_starts_the_tabs_program_where_it_can_and_no_line_is_typed(self):
        """Shown once its shell comes to the program too (it removes the folder told): the line typed would show."""
        def open_tab(workspace, cwd, name, run, shell, hold, env):
            def start():
                while os.listdir(hold):                                     # until it is laid out
                    time.sleep(0.01)
                time.sleep(0.2)
                with open(self.log, "a") as f:
                    f.write("the pager starts\n")
                os.rmdir(hold)
            threading.Thread(target=start).start()
            self.asked = (workspace, cwd, name, run, shell, env["HERDR_FOLD_SPEC_FILE"])
            return "w1:p9", "w1:t3"
        os.environ["SHELL"] = "/bin/zsh"
        with mock.patch.object(preview.panels, "open_tab", open_tab):
            self.show()
        calls = logged(self.log)
        path = preview.spec_file(self.tmp, "w1")
        self.assertEqual(self.asked, ("w1", "/repo", "preview: a.py", preview.command(path).line, "/bin/zsh", path))
        self.assertFalse([call for call in calls if call.startswith(("tab create", "pane run"))], calls)
        self.assertLess(calls.index("pane rename w1:p9 preview"), calls.index("the pager starts"))
        self.assertLess(calls.index("the pager starts"), calls.index("tab focus w1:t3"))

    def test_a_double_click_opens_one_tab(self):
        """The second click finds the first one's tab, its pager still starting: no other tab, none closed."""
        preview.OPENED.add("w1:t2")
        with open(preview.spec_file(self.tmp, "w1"), "w") as f:
            f.write("{}")
        threading.Timer(0.3, os.environ.update, kwargs={"PAGING": "1"}).start()
        self.show()
        self.assertEqual(logged(self.log)[-1], "tab focus w1:t2")
        self.assertFalse([call for call in logged(self.log) if call.startswith(("tab create", "tab close"))])

    def test_the_asking_panes_own_tab_closes_last(self):
        # a sidebar in the old preview tab asks: closing that tab ends it, so nothing may come after
        self.show(here="w1:t2")
        self.assertEqual(logged(self.log)[-1], "tab close w1:t2")

    def test_a_failing_layout_still_starts_the_pager_and_closes_the_old_tab(self):
        def broken(tab):
            raise RuntimeError("herdr said no")
        with self.assertRaises(RuntimeError):
            preview.open_preview(self.herdr, "w1", "/repo", SPEC, self.tmp, broken, "w1:t1")
        calls = logged(self.log)
        self.assertTrue([call for call in calls if call.startswith("pane run w1:p9")])
        self.assertEqual(calls[-1], "tab close w1:t2")

    def test_the_old_tab_stays_when_no_new_one_could_be_opened(self):
        # it may hold the asking sidebar and a terminal at work: it gives way to a new tab only
        os.environ["CREATE"] = "fails"
        self.addCleanup(os.environ.pop, "CREATE", None)
        with self.assertRaises(RuntimeError):
            self.show(here="w1:t1")
        self.assertFalse([call for call in logged(self.log) if call.startswith("tab close")])

    def test_an_answer_of_another_shape_is_no_pager(self):
        class Odd:
            def __init__(self, answer):
                self.answer = answer

            def call(self, *args):
                return self.answer
        for answer in ({"process_info": {"foreground_processes": ["Python"]}}, {"process_info": None}, []):
            self.assertFalse(preview.paging(Odd(answer), "w1:p4"), answer)

    def test_the_label_holds_no_control_characters(self):
        self.show({**SPEC, "title": "a\x1b]0;x\x07b.md"})
        create = next(call for call in logged(self.log) if call.startswith("tab create"))
        self.assertIn("--label preview: a]0;xb.md --env", create)

    def test_a_tab_of_its_own_leaves_the_others_open(self):
        # gh's own prompts (a new issue, a comment) in a tab: nothing being typed in another one is closed
        preview.open_tab(self.herdr, "w1", "/repo", "issue: new", preview.Launch("gh issue create", {}))
        calls = logged(self.log)
        self.assertFalse([call for call in calls if call.startswith("tab close")])
        self.assertIn("tab create --workspace w1 --cwd /repo --label issue: new --no-focus", calls)
        self.assertEqual(calls[1:3], ["pane rename w1:p9 issue", "pane run w1:p9 gh issue create"])
        self.assertEqual(calls[-1], "tab focus w1:t3")

    def edit(self, path, argv, root="/repo", lay_out=None):
        return preview.open_editor(self.herdr, "w1", root, path, argv, self.tmp, lay_out or self.seeded(0))

    def test_an_editors_tab_is_laid_out_before_it_starts_and_shown_once_its_sidebar_has(self):
        """As a preview's: the sidebar the file was opened from does not go away with the tab it was in."""
        self.edit("/repo/config/limits.json", ["/opt/bin/micro"], lay_out=self.seeded(0.3))
        calls = logged(self.log)
        run = next(n for n, call in enumerate(calls) if call.startswith("pane run w1:p9"))
        self.assertLess(run, calls.index("sidebar took its seed"), calls)
        self.assertLess(calls.index("sidebar took its seed"), calls.index("tab focus w1:t3"), calls)

    def test_a_text_file_opens_in_the_users_editor_in_a_tab_named_for_it(self):
        pane, tab = self.edit("/repo/config/limits.json", ["/opt/bin/micro"])
        calls = logged(self.log)
        create = next(call for call in calls if call.startswith("tab create"))
        self.assertIn("--cwd /repo --label config/limits.json --env HERDR_FOLD_PROGRAM=/opt/bin/micro "
                      "--env HERDR_FOLD_FILE=/repo/config/limits.json", create)
        self.assertIn("pane rename w1:p9 edit", calls)
        self.assertIn(f'pane run w1:p9 "$HERDR_FOLD_PROGRAM" "$HERDR_FOLD_FILE" && {Commands.LEAVE}', calls)
        self.assertEqual((pane, tab), ("w1:p9", "w1:t3"))

    def test_a_tab_its_editor_is_gone_from_gives_way_to_a_new_one(self):
        """herdr started again brings a tab back, a shell alone in it: the file opens anew, that tab closes after."""
        os.environ["EDITING"] = "edit"
        self.addCleanup(os.environ.pop, "EDITING")
        with mock.patch.object(preview, "STARTING", 0):
            on_its_way = preview.seed_file(self.tmp, "w1:t5")
            with open(on_its_way, "w", encoding="utf-8") as f:
                f.write("{}")                                               # not yet taken by its sidebar
            self.assertEqual(self.edit("/repo/config/limits.json", ["vim"]), ("w1:p5", "w1:t5"))
            os.remove(on_its_way)
            self.assertEqual(self.edit("/repo/config/limits.json", ["vim"]), ("w1:p9", "w1:t3"))
            self.assertEqual(logged(self.log)[-1], "tab close w1:t5")
            os.environ["OWN"] = ',{"pane_id": "w1:p6", "tab_id": "w1:t5"}'  # a pane of the user's own there: it stays
            self.addCleanup(os.environ.pop, "OWN")
            self.assertEqual(self.edit("/repo/config/limits.json", ["vim"]), ("w1:p9", "w1:t3"))
        self.assertEqual(logged(self.log).count("tab close w1:t5"), 1)

    def test_the_same_file_again_shows_its_editors_tab(self):
        # a second vim on one file would warn of its swap file
        os.environ.update(EDITING="edit", PAGING="1")                       # a program runs in its pane
        self.addCleanup(os.environ.pop, "EDITING")
        self.assertEqual(self.edit("/repo/config/limits.json", ["vim"], lay_out=self.laid.append), ("w1:p5", "w1:t5"))
        self.assertEqual(self.laid, [])
        self.assertFalse([call for call in logged(self.log) if call.startswith("tab create")])
        self.assertEqual(logged(self.log)[-1], "tab focus w1:t5")

    def test_an_editor_that_ends_at_once_opened_its_own_window(self):
        self.assertTrue(preview.gone_at_once(self.herdr, "w1:p9", wait=1))
        self.assertFalse(preview.gone_at_once(self.herdr, "w1:p1", wait=0.3))

    def test_a_file_outside_the_folder_is_named_from_home(self):
        set_env(self, HOME="/Users/dev")
        self.edit("/Users/dev/.claude/settings.json", ["nano"], "/Users/dev/lumen-api")
        self.assertIn("--label ~/.claude/settings.json --env", next(call for call in logged(self.log)
                                                                     if call.startswith("tab create")))

    def test_a_failing_herdr_is_an_error(self):
        with self.assertRaises(RuntimeError):
            self.herdr.call("pane", "nonsense")

    def test_a_refusal_is_herdrs_own_sentence_never_its_json(self):
        # what the foot shows: a job's error is this exception's words
        refused = {"error": {"code": "ui_busy", "message": "a popup pane is already open"}, "id": "cli:plugin:pane"}
        for said, words in ((json.dumps(refused), "A popup pane is already open"),
                            ("warning: slow\n" + json.dumps(refused), "A popup pane is already open"),
                            (json.dumps({"error": "no such pane", "id": 1}), "No such pane"),
                            ("error: no such tab", "error: no such tab"),         # not JSON: as herdr said it
                            (json.dumps({"error": {"code": "ui_busy"}}), json.dumps({"error": {"code": "ui_busy"}}))):
            with self.subTest(said):
                script = "#!/bin/sh\ncat >&2 <<'SAID'\n" + said + "\nSAID\nexit 1\n"
                herdr = preview.Herdr(os.path.join(stubs(tempfile.mkdtemp(dir=self.tmp), {"herdr": script}), "herdr"))
                with self.assertRaises(RuntimeError) as failed:
                    herdr.call("plugin", "pane", "open")
                self.assertEqual(str(failed.exception), words)


GRAPH = {"name": "Claude", "folder": "/work/lumen-api", "run": True,
         "words": {"views": {"wiring": "Wiring", "run": "This chat"}}}


def tree_rows(run):
    """A graph's tree as the Agent view makes it (layers.py's tree_rows()): parts with their roles."""
    if run:
        return [[("Claude", "bold")], [("1", "accent"), (" api-routes", None), (" → ", "dim"), ("2", "accent"),
                                       (" Bash", None)]]
    return [[("Claude", "bold"), ("  Opus 5.5", "dim")], [("uses", "dim")],
            [("  sentry  ", None), ("failed", "bad"), (" ", None), ("[", "dim"), ("allow", "ok"), ("]", "dim")]] + [
        [("  line", None)]] * 40


class Graph(unittest.TestCase):
    """An agent's graph as a tree in the preview tab: a text spec with its views, the pager's w and c switching them."""

    def setUp(self):
        set_attrs(self, sys.modules["theme"], STATE=os.path.join(SRC, "no-theme"))    # no theme set: the terminal's

    def spec(self, **more):
        return preview.graph_spec({**GRAPH, **more}, tree_rows)

    def test_the_spec_names_the_agent_and_folder_and_holds_each_views_lines_in_the_terminals_colors(self):
        spec = self.spec()
        self.assertEqual((spec["title"], spec["view"], spec["pipeline"], spec["line"]),
                         ("graph: Claude in lumen-api", "w", [], None))
        self.assertEqual([(view["key"], view["name"]) for view in spec["views"]],
                         [("w", "Wiring"), ("c", "This chat")])
        self.assertEqual(spec["views"][0]["lines"][:3], [
            "\x1b[1mClaude\x1b[0m\x1b[90m  Opus 5.5\x1b[0m", "\x1b[90muses\x1b[0m",
            "  sentry  \x1b[31mfailed\x1b[0m \x1b[90m[\x1b[0m\x1b[32mallow\x1b[0m\x1b[90m]\x1b[0m"])
        self.assertEqual(spec["views"][1]["lines"][1],
                         "\x1b[1;35m1\x1b[0m api-routes\x1b[90m → \x1b[0m\x1b[1;35m2\x1b[0m Bash")
        json.dumps(spec)                                                        # it goes through a file

    def test_with_no_chat_read_it_is_wiring_alone(self):
        spec = preview.graph_spec({**GRAPH, "run": False}, tree_rows, view="c")
        self.assertEqual(([view["key"] for view in spec["views"]], spec["view"]), (["w"], "w"))
        shown = pager.viewer(spec)
        shown.draw(FakeTerminal(60, 10))
        self.assertEqual(shown.lead, "")                                        # nothing to switch: no control
        self.assertEqual(shown.choices(), [(pager.CLOSE, None)])                # nor a line in the right click's menu

    def test_the_pager_shows_wiring_and_w_and_c_switch_the_views_each_from_its_top(self):
        shown = pager.viewer(self.spec())
        self.assertIsInstance(shown, pager.Views)
        term = FakeTerminal(60, 10)
        shown.draw(term)
        self.assertEqual(pager.plain(shown.rows(60, 9)[0]), "Claude  Opus 5.5")
        self.assertEqual(pager.plain(shown.lead), " w Wiring  c This chat ")
        self.assertIn(pager.CHOSEN + " Wiring ", shown.lead)                    # the one shown, on the accent
        shown.handle(Key("char", "j"))
        self.assertTrue(shown.handle(Key("char", "c")))
        self.assertEqual((shown.top, pager.plain(shown.rows(60, 9)[1])), (0, "1 api-routes → 2 Bash"))
        shown.draw(term)
        self.assertIn(pager.CHOSEN + " This chat ", shown.lead)
        shown.handle(Key("char", "w"))
        self.assertEqual(pager.plain(shown.rows(60, 9)[1]), "uses")
        self.assertFalse(shown.handle(Key("char", "q")))                        # its other keys the pager's own

    def test_a_press_on_a_views_name_and_the_right_clicks_menu_show_it(self):
        shown = pager.viewer(self.spec())
        shown.draw(FakeTerminal(60, 10))
        at = pager.plain(shown.lead).index("This")
        self.assertTrue(shown.handle(Mouse("press", at, 9, 0)))
        self.assertEqual(shown.view["key"], "c")
        self.assertEqual(shown.choices(), [("Wiring", False), ("This chat", True), (pager.CLOSE, None)])
        self.assertTrue(shown.choose("Wiring"))
        self.assertEqual(shown.view["key"], "w")
        self.assertFalse(shown.choose(pager.CLOSE))

    def test_a_tree_wider_than_the_pane_scrolls_sideways_and_moves_under_a_drag_as_the_apps_canvas(self):
        # its lines were cut at the pane's edge with no way to the rest: the sideways wheel did nothing
        shown = pager.viewer(self.spec())
        shown.draw(FakeTerminal(12, 6))
        self.assertEqual(pager.plain(shown.rows(12, 5)[2]), "  sentry  fa")
        shown.handle(Mouse("wheel_right", 5, 2))
        self.assertEqual(pager.plain(shown.rows(12, 5)[2]), "ry  failed [")
        self.assertIn("\x1b[31mfailed\x1b[0m", shown.rows(12, 5)[2])            # its colors kept
        shown.handle(Mouse("wheel_down", 5, 2, shift=True))                   # Shift: sideways, as far as it goes
        self.assertEqual((pager.plain(shown.rows(12, 5)[2]), shown.left), ("iled [allow]", 12))
        shown.handle(Mouse("press", 6, 3, 0))                                 # a hand: right and down, the text with it
        shown.handle(Mouse("move", 9, 4, 0))
        self.assertEqual((shown.left, shown.top), (9, 0))
        shown.handle(Mouse("move", 9, 2, 0))
        shown.handle(Mouse("release", 9, 2, 0))
        self.assertEqual((shown.left, shown.top), (9, 1))
        self.assertEqual(pager.plain(shown.rows(12, 5)[1]), " failed [all")
        shown.handle(Mouse("move", 0, 0, 0))                                  # let go: a move moves nothing
        self.assertEqual((shown.left, shown.top), (9, 1))
        shown.draw(FakeTerminal(12, 6))
        at = pager.plain(shown.lead).index("This")
        self.assertTrue(shown.handle(Mouse("press", at, 5, 0)))               # the status row's controls still
        self.assertEqual(shown.view["key"], "c")

    def test_a_letter_typed_into_a_search_is_a_letter(self):
        shown = pager.viewer(self.spec())
        for key in ("/", "c"):
            shown.handle(Key("char", key))
        self.assertEqual((shown.view["key"], shown.typing), ("w", "c"))

    def test_a_pager_from_before_the_views_shows_a_line_and_does_not_stall(self):
        spec = {key: value for key, value in self.spec().items() if key not in ("views", "view")}
        self.assertEqual(finished(self, lambda: pager.load(spec)),
                         ["not a plain file: a pipe or a device is not shown"])

    def test_views_of_another_shape_are_no_views(self):
        self.assertIsInstance(pager.viewer({"title": "x", "file": os.devnull, "pipeline": [], "views": ["w"]}),
                              pager.Pager)
        self.assertNotIsInstance(pager.viewer({"title": "x", "file": os.devnull, "pipeline": [], "views": "w"}),
                                 pager.Views)


def at(*parts):
    """A tree's line as read: each (column, words) where it starts."""
    row = []
    for x, words in parts:
        row[len(row):] = " " * (x - len(row))
        row[x:x + len(words)] = words
    return "".join(row)


class MachinesTree(unittest.TestCase):
    """How the machines connect (core's machines' graph of graph.html's TUI frames, normal and NetBird off) as a tree
    in the preview tab: one view titled machines, read at 100 and 60 cells; plain marks here (the icons off)."""

    def setUp(self):
        set_env(self, TZ="UTC")
        time.tzset()
        self.addCleanup(time.tzset)
        set_attrs(self, sys.modules["theme"], STATE=os.path.join(SRC, "no-theme"))    # no theme set: the terminal's

    @staticmethod
    def spec(netbird="on"):
        runs = {name: {"spaces": 1, "agents": []} for name in ("harbor-web", "studio", "lab-pi", "vps-edge")}
        runs.update({"lumen-api": {"spaces": 2, "agents": [["claude", "working", None]]},
                     "build-01": {"spaces": 1, "agents": [["codex", "blocked", LOOKED - 4 * 60 - 10]]}})
        made = machine_graph.graph(machine_graph.seen(machines_look(netbird)), machines_view.catalog(PACKAGE), runs,
                                   None, LOOKED)
        return preview.machines_spec(layers.tree_rows(made, icons=False, now=LOOKED))

    def test_it_is_one_view_titled_machines_with_nothing_to_switch(self):
        spec = self.spec()
        self.assertEqual((spec["title"], spec["pipeline"], spec["line"], len(spec["views"])), ("machines", [], None, 1))
        json.dumps(spec)                                                        # it goes through a file
        shown = pager.viewer(spec)
        self.assertIsInstance(shown, pager.Views)
        shown.draw(FakeTerminal(100, 24))
        self.assertEqual(shown.lead, "")
        self.assertEqual(shown.choices(), [(pager.CLOSE, None)])
        self.assertFalse(shown.handle(Key("esc")))                              # Esc closes it, as every preview

    def test_at_100_cells_it_reads_whole_and_at_60_a_long_row_is_cut_at_the_edge(self):
        shown = pager.viewer(self.spec())
        wide = [pager.plain(row).rstrip() for row in shown.rows(100, 23)]
        self.assertEqual(wide[:10], [
            "This computer  5 networks, 9 machines",
            "├ ⌂ Local network",
            at((0, "│ ├ lab-pi"), (16, "linux"), (38, "1 space")),
            at((0, "│ └ studio"), (16, "macos"), (38, "1 space")),
            "├ T Tailscale",
            at((0, "│ ├ harbor-web"), (16, "linux"), (23, "relayed"), (38, "1 space")),
            at((0, "│ ├ lumen-api"), (16, "linux"), (23, "direct"), (38, "2 spaces, Claude working")),
            at((0, "│ │ ├ build-01"), (16, "linux"), (38, "1 space, Codex waiting 4m")),
            at((0, "│ │ └ db-02"), (16, "linux"), (23, "unreachable")),
            at((0, "│ └ studio"), (16, "macos"), (23, "standby, in use: Local network"))])
        self.assertEqual(wide[13:18], ["├ Z ZeroTier  none yet: add one by its address", "└ ⊕ Public",
                                       at((0, "  └ vps-edge"), (16, "linux"), (38, "1 space")), "",
                                       "Checked today 11:06"])
        narrow = [pager.plain(row).rstrip() for row in shown.rows(60, 23)]
        self.assertEqual(narrow[6:8], [at((0, "│ ├ lumen-api"), (16, "linux"), (23, "direct"),
                                          (38, "2 spaces, Claude worki")),
                                       at((0, "│ │ ├ build-01"), (16, "linux"), (38, "1 space, Codex waiting"))])
        self.assertEqual(narrow[:6] + narrow[8:], wide[:6] + wide[8:])          # every other row whole

    def test_netbird_off_says_why_under_its_name_and_its_machines_are_unreachable(self):
        shown = pager.viewer(self.spec("off"))
        for cells in (100, 60):
            with self.subTest(cells=cells):
                rows = [pager.plain(row).rstrip() for row in shown.rows(cells, 23)]
                self.assertEqual(rows[10:15], [
                    "├ N NetBird  off",
                    "│   NetBird is not running on this computer.",
                    "│   Start it: netbird up",
                    at((0, "│ ├ kelp-ci"), (16, "linux"), (23, "unreachable")),
                    at((0, "│ └ tidepool"), (16, "linux"), (23, "unreachable"))])

    def test_a_brands_color_reaches_the_pager_as_it_is(self):
        line = preview.painted([[("N", "#f68330"), (" ", None), ("NetBird", "bold_dim")]])[0]
        self.assertEqual(line, "\x1b[38;2;246;131;48mN\x1b[0m \x1b[1;90mNetBird\x1b[0m")
        self.assertEqual(pager.visible(line, 20), line)                         # a 24-bit color is a color: kept


class Lines(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def file(self, data):
        path = os.path.join(self.tmp, "file")
        with open(path, "wb") as f:
            f.write(data)
        return {"title": "file", "line": None, "file": path, "pipeline": []}

    def test_the_rows_after_the_last_line_are_blank(self):
        view = pager.Pager(["one", "two"], "file")
        self.assertEqual(view.rows(20, 4), ["one", "two", "", ""])

    @unittest.skipIf(os.name == "nt", "no named pipes here on Windows")
    def test_a_pipe_or_a_device_is_not_read(self):
        # a downloaded folder's pipe, or a link to a terminal: read, it would never end, and q would not work
        os.mkfifo(os.path.join(self.tmp, "pipe"))
        os.symlink("/dev/tty", os.path.join(self.tmp, "tty"))
        def shown(name):
            return finished(self, lambda: pager.load({"title": name, "line": None,
                                                      "file": os.path.join(self.tmp, name), "pipeline": []}), 10)
        self.assertEqual(shown("pipe"), ["not a plain file: a pipe or a device is not shown"])
        self.assertEqual(len(shown("tty")), 1)              # said at once (here a test has no terminal to open)

    def test_a_pipeline_that_never_ends_is_stopped(self):
        spec = {"title": "slow", "line": None, "file": None,
                "pipeline": [[sys.executable, "-c", "print('first', flush=True); import time; time.sleep(60)"]]}
        with mock.patch.object(pager, "WAIT", 1):
            started = time.monotonic()
            shown = finished(self, lambda: pager.load(spec), 10)
        self.assertLess(time.monotonic() - started, 8)
        self.assertEqual(shown[0], "first")

    @unittest.skipIf(os.name == "nt", "no process groups on Windows")
    def test_a_program_that_leaves_one_holding_its_output_is_stopped_in_time(self):
        code = ("import subprocess, sys; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
                "print('first', flush=True)")
        spec = {"title": "slow", "line": None, "file": None, "pipeline": [[sys.executable, "-c", code]]}
        with mock.patch.object(pager, "WAIT", 1):
            started = time.monotonic()
            shown = finished(self, lambda: pager.load(spec), 10)
        self.assertLess(time.monotonic() - started, 8)
        self.assertEqual(shown[0], "first")

    def test_only_colors_reach_the_terminal(self):
        line = "\x1b[31mred\x1b[0m \x1b]52;c;ZXZpbA==\x07\x1b[2Jtext\x07\x9b\x1b]0;title\x1b\\"
        self.assertEqual(pager.visible(line, 80), "\x1b[31mred\x1b[0m text")
        self.assertEqual(pager.plain(line), "red text")

    def test_no_text_is_hidden(self):
        # 8 (conceal) would let a file hide a line from the preview; an 8 that is a color's number stays
        self.assertEqual(pager.visible("\x1b[31;8msecret\x1b[0m \x1b[8mhidden", 80), "\x1b[31msecret\x1b[0m hidden")
        for kept in ("\x1b[38;5;8mgray", "\x1b[38;2;8;8;8mdark", "\x1b[48:5:8mback"):
            self.assertEqual(pager.visible(kept, 80), kept)

    def test_a_line_is_what_ends_in_a_newline(self):
        self.assertEqual(pager.load(self.file(b"one\x0ctwo\r\nthree\n")), ["one\x0ctwo", "three"])

    def test_a_pipeline_gets_the_environment_its_spec_names(self):
        spec = {"title": "env", "line": None, "file": None, "env": {"GREETING": "hello"},
                "pipeline": [["/bin/sh", "-c", 'printf "%s\\n" "$GREETING"']]}
        self.assertEqual(pager.load(spec), ["hello"])

    def test_a_binary_file_is_not_shown(self):
        self.assertEqual(pager.load(self.file(b"\x7fELF\x00\x01\x02")), ["binary file"])

    def test_a_huge_file_or_output_is_cut(self):
        with mock.patch.object(pager, "LIMIT", 1000):
            lines = pager.load(self.file(b"".join(b"line %04d\n" % i for i in range(1000))))
            self.assertLess(len(lines), 110)
            self.assertEqual(lines[-1], "\u2026")
            spec = {"title": "yes", "line": None, "file": None,
                    "pipeline": [[sys.executable, "-c", "while True: print('y' * 50)"]]}
            started = time.time()
            self.assertEqual(pager.load(spec)[-1], "\u2026")
            self.assertLess(time.time() - started, 5)


class Keys(unittest.TestCase):
    def setUp(self):
        self.pager = pager.Pager([f"line {i:03d}" for i in range(1, 101)], "lines.txt")
        self.pager.height = 10

    def press(self, *keys):
        for key in keys:
            self.pager.handle(Key("char", key) if len(key) == 1 else Key(key))

    def search(self, text):
        self.press("/", *text, "enter")

    def test_n_and_shift_n_step_through_the_hits(self):
        self.search("line 05")
        self.assertEqual(self.pager.lines[self.pager.top + pager.CONTEXT], "line 050")
        self.press("n")
        self.assertEqual(self.pager.lines[self.pager.top + pager.CONTEXT], "line 051")
        self.press("N")
        self.assertEqual(self.pager.lines[self.pager.top + pager.CONTEXT], "line 050")

    def test_a_search_that_finds_nothing_says_so(self):
        self.search("nowhere")
        self.assertIn("not found", self.pager.status())
        self.press("j")
        self.assertNotIn("not found", self.pager.status())

    def test_the_status_line_is_the_title_and_the_position(self):
        self.assertEqual(self.pager.status().split(), ["lines.txt", "1-10/100"])

    def test_the_wheel_scrolls_down_and_back_and_stops_at_the_last_line(self):
        for _ in range(40):
            self.pager.handle(Mouse("wheel_down", 3, 3))
        self.pager.rows(20, 10)
        self.assertEqual(self.pager.top, 90)
        self.pager.handle(Mouse("wheel_up", 3, 3))
        self.pager.rows(20, 10)
        self.assertEqual(self.pager.top, 87)
        self.press("home")
        self.assertEqual(self.pager.top, 0)

    def test_long_lines_scroll_sideways_with_the_arrows_and_the_wheel_to_the_widest_ones_end(self):
        view = pager.Pager(["short", "a" * 10 + "b" * 10 + "c" * 5, "界" * 6], "wide.txt")
        self.assertEqual(view.rows(10, 3), ["short", "a" * 10, "界" * 5])
        view.handle(Key("right"))
        view.handle(Key("char", "l"))
        self.assertEqual(view.rows(10, 3), ["t", "a" * 6 + "b" * 4, "界" * 4])
        view.handle(Key("char", "h"))
        view.handle(Mouse("press", 5, 0, 0))                              # a hand a cell left: the text with it
        view.handle(Mouse("move", 2, 0, 0))
        self.assertEqual(view.rows(10, 3), ["", "a" * 5 + "b" * 5, " " + "界" * 3])     # a wide one cut: a space
        view.handle(Mouse("wheel_left", 0, 0))
        self.assertEqual(view.left, 0)
        for _ in range(5):
            view.handle(Mouse("wheel_right", 0, 0))
        self.assertEqual(view.rows(10, 3), ["", "b" * 5 + "c" * 5, ""])     # the widest line's end, no further
        self.assertEqual(view.left, 15)

    def test_a_wrapped_text_reaches_its_last_line_however_many_rows_its_lines_take(self):
        view = pager.Pager([f"{n:02d} " + "word " * 3 for n in range(10)], "review")
        view.wrap = True
        view.top = 99
        shown = view.rows(10, 6)                                          # each line two rows of 10 cells
        self.assertEqual((view.top, [pager.plain(row)[:2] for row in shown[::2]]), (7, ["07", "08", "09"]))
        view.left = 4
        view.rows(10, 6)
        self.assertEqual(view.left, 0)                                    # wrapped: nothing sideways


class Written(FakeTerminal):
    """A terminal that keeps what is written to it."""

    def __init__(self, cols, rows):
        super().__init__(cols, rows)
        self.out = ""

    def write(self, data):
        self.out += data


class Pictures(unittest.TestCase):
    """An image or a PDF's page drawn in the preview tab with the Kitty graphics protocol (herdr passes it to Ghostty):
    fitted to the pane, never past its own size, centered; a PDF paged with the pager's keys, o opening the browser."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, XDG_CACHE_HOME=os.path.join(self.tmp, "cache"))

    def test_a_picture_fits_the_pane_and_keeps_its_aspect_centered(self):
        """At Fit: as wide or as tall as the pane, never larger than it is (a pixel a point: 2 px), centered."""
        cell = (pager.CELL_PX, pager.CELL_PX * pager.CELL)

        def fitted(own):
            return pager.window(own, (80, 23), cell, min(2, 80 * cell[0] / own[0], 23 * cell[1] / own[1]))[:4]
        self.assertEqual(fitted((4000, 2000)), (2, 0, 80, 19))                   # as wide as the pane
        self.assertEqual(fitted((1000, 4000)), (0, 34, 12, 23))                  # as tall as it
        self.assertEqual(fitted((160, 80)), (9, 30, 20, 5))                      # a small one at its own size

    def test_a_picture_is_placed_by_the_cells_the_terminal_has(self):
        """herdr gives a pane its size in pixels: a cell taller than guessed keeps a picture made for the box inside
        it, its columns and rows both given, so the terminal works neither out (and never past the pane's edge)."""
        class Pane(Written):
            def pixels(self):
                return 624, 629                                             # 39 x 17 cells of 16 x 37 pixels
        self.assertEqual(pager.cell(Pane(39, 17)), (16, 37))
        self.assertEqual(pager.cell(Written(39, 17)), (pager.CELL_PX, pager.CELL_PX * pager.CELL))   # the guess
        self.assertEqual(pager.window((280, 666), (35, 36), (16, 37), 2)[:4], (0, 0, 35, 36))  # made for its box

    def test_a_pane_resized_while_a_picture_is_drawn_is_drawn_again(self):
        """Making a PDF's page takes a moment: a preview tab's pane narrowed meanwhile is drawn again, at its width."""
        term, widths = Written(60, 38), []

        class Slow:
            def shown(self):
                return ()

            def draw(self, term_):
                widths.append(term_.size()[0])
                term.cols = 50                                       # the column copied in beside it

        view = Slow()
        drawn = pager.redraw(view, term, None)
        drawn = pager.redraw(view, term, drawn)
        pager.redraw(view, term, drawn)
        self.assertEqual(widths, [60, 50])

    def test_a_narrow_pane_leaves_the_key_hint_out_rather_than_cut(self):
        status = "docs/pagination.pdf  Page 1 of 3  o: open in browser"
        self.assertEqual(pager.bar(status, 80).strip(), status)
        self.assertEqual(pager.bar(status, 49).strip(), "docs/pagination.pdf  Page 1 of 3")
        split = "logo.svg  1-3/3  c: code  v: side by side"                 # each hint whole or none, last first
        self.assertEqual(pager.bar(split, 36).strip(), "logo.svg  1-3/3  c: code")
        self.assertEqual(pager.bar(split, 20).strip(), "logo.svg  1-3/3")

    def test_a_tall_picture_is_made_big_enough_to_fill_the_panes_height(self):
        picture = pager.Picture(png(os.path.join(self.tmp, "tall.png"), 1000, 3000), "tall.png")
        self.addCleanup(picture.close, Written(46, 38))
        self.assertGreaterEqual(media.size(picture.png(46, 37))[1], round(37 * pager.CELL_PX * pager.CELL))

    def test_an_image_goes_out_in_chunks_with_its_place(self):
        shot = png(os.path.join(self.tmp, "shot.png"), 400, 300)
        term = Written(80, 24)
        picture = pager.Picture(shot, "shot.png")
        self.addCleanup(picture.close, term)
        picture.draw(term)
        self.assertIn("\x1b_Ga=T,f=100,", term.out)
        self.assertTrue(all(len(chunk) <= 4096 for chunk in re.findall(r";([A-Za-z0-9+/=]*)\x1b\\", term.out)))
        self.assertIn("shot.png", term.out)

    def test_over_ssh_a_picture_offers_no_browser(self):
        set_env(self, SSH_CONNECTION="the client and this machine")
        picture = pager.Picture(png(os.path.join(self.tmp, "shot.png"), 40, 30), "shot.png")
        self.addCleanup(picture.close, Written(80, 24))
        self.assertNotIn("o:", picture.status())
        with mock.patch.object(pager.media, "open_in_browser", return_value=True) as opened:
            picture.handle(Key("char", "o"))
        opened.assert_not_called()

    def test_o_opens_it_in_the_browser_and_q_closes_it(self):
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        picture = pager.Picture(png(os.path.join(self.tmp, "shot.png"), 40, 30), "shot.png")
        self.addCleanup(picture.close, Written(80, 24))
        with mock.patch.object(pager.media, "open_in_browser", return_value=True) as opened:
            self.assertTrue(picture.handle(Key("char", "o")))
        opened.assert_called_once_with(os.path.join(self.tmp, "shot.png"))
        self.assertFalse(picture.handle(Key("char", "q")))

    def test_a_picture_no_browser_shows_offers_preview(self):
        """A PSD opens in Preview, as o and the right click say (a browser would only download it)."""
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        picture = pager.Picture(os.path.join(self.tmp, "art.psd"), "art.psd")
        self.addCleanup(picture.close, Written(80, 24))
        with mock.patch.object(pager.media, "opener", psd_in_preview), \
                mock.patch.object(pager.media, "open_in_browser", return_value=True) as opened:
            self.assertTrue(picture.status().endswith("o: open in preview"))
            self.assertIn(("Open in Preview", None), picture.choices())
            self.assertTrue(picture.choose("Open in Preview"))
        opened.assert_called_once_with(os.path.join(self.tmp, "art.psd"))

    def split(self, columns, rows=24):
        """An SVG's code and picture (a 400 x 300 PNG made for it) in a COLUMNS x ROWS pane."""
        svg = os.path.join(self.tmp, "logo.svg")
        with open(svg, "w", encoding="utf-8") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="40">\n<rect width="60" height="40"/>\n'
                    '</svg>\n')
        made = png(os.path.join(self.tmp, "drawn.png"), 400, 300)
        for patch in (mock.patch.object(pager.media, "drawn_png", return_value=made),
                      mock.patch.object(pager.media, "helper", return_value=None)):
            patch.start()
            self.addCleanup(patch.stop)
        set_env(self, SSH_CONNECTION=None, SSH_CLIENT=None)
        view = pager.viewer({"title": "logo.svg", "picture": svg, "file": svg, "pipeline": []})
        term = Written(columns, rows)
        self.addCleanup(view.close, term)
        return view, term

    def places(self, out):
        """The columns (from 1) the pictures in OUT are placed at."""
        return [int(column) for column in re.findall(r"\x1b\[\d+;(\d+)H\x1b_Ga=T", out)]

    def rows_placed(self, out):
        """The rows (from 1) the pictures in OUT are placed at."""
        return [int(row) for row in re.findall(r"\x1b\[(\d+);\d+H\x1b_Ga=T", out)]

    def test_a_pane_taller_than_wide_shows_the_code_above_the_picture(self):
        """As Xcode's canvas at the bottom: the code full width on top, the picture under a divider."""
        view, term = self.split(40, 60)
        view.draw(term)
        self.assertIn("\x1b[31;1H" + pager.GUIDE + "─" * 40, term.out)               # the divider half way down 59 rows
        self.assertIn("<rect", term.out)
        self.assertTrue(self.rows_placed(term.out) and all(row > 31 for row in self.rows_placed(term.out)))
        self.assertNotIn(pager.GUIDE + "│", term.out)

    def test_v_and_the_right_click_turn_between_side_by_side_and_stacked(self):
        view, term = self.split(80)
        self.assertIn(("Side by side", True), view.choices())                  # a wide pane: side by side
        view.handle(Key("char", "v"))
        view.draw(term)
        self.assertIn("─" * 80, term.out)
        self.assertIn(("Stacked", True), view.choices())
        self.assertIn("v \ueb56 Side by side", self.bar_row(term)[1])        # the row says where v turns
        self.assertTrue(view.choose("Side by side"))
        term.out = ""
        view.draw(term)
        self.assertIn(pager.GUIDE + "│", term.out)
        self.assertIn("v \ueb57 Stacked", self.bar_row(term)[1])
        view.handle(Key("char", "c"))                                        # the picture alone: nothing to turn
        term.out = ""
        view.draw(term)
        self.assertNotIn(" v ", self.bar_row(term)[1])

    def test_the_stacked_divider_drags_too(self):
        view, term = self.split(80)
        view.choose("Stacked")
        view.draw(term)
        for event in (Mouse("press", 5, 12, 0), Mouse("move", 5, 15, 0), Mouse("release", 5, 15, 0)):
            view.handle(event)
        term.out = ""
        view.draw(term)
        self.assertIn("\x1b[16;1H" + pager.GUIDE + "─" * 80, term.out)
        self.assertTrue(all(row > 16 for row in self.rows_placed(term.out)))

    def test_an_svg_shows_its_code_and_picture_side_by_side_at_once(self):
        """As VS Code's preview to the side: the code left, the picture right, however narrow the pane."""
        view, term = self.split(80)
        view.draw(term)
        self.assertIn("<rect", term.out)
        self.assertIn("\x1b[1;41H" + pager.GUIDE + "│", term.out)                       # the divider in the middle
        self.assertTrue(self.places(term.out) and all(column > 41 for column in self.places(term.out)))

    def bar_row(self, term):
        """The status row as last drawn: as written, and its text alone (the spaces that fill it out left off)."""
        row = re.findall(rf"\x1b\[{term.rows};1H\x1b\[0m{re.escape(pager.BAR)}(.*?)\x1b\[0m", term.out)[-1]
        return row, pager.plain(row).rstrip()

    def test_the_status_row_spans_the_pane(self):
        """Its gray reaches the pane's edge, however short its text: a terminal clears the rest without it."""
        view, term = self.split(80)
        view.draw(term)
        row = re.findall(rf"\x1b\[{term.rows};1H\x1b\[0m{re.escape(pager.BAR)}(.*?)\x1b\[0m", term.out)[-1]
        self.assertEqual(width(pager.plain(row)), 80)
        # no erase after it: at the last column the cursor waits there, and an erase would clear that cell too
        self.assertFalse(row.endswith("\x1b[K"))
        self.assertEqual(width(pager.plain(pager.bar("logo.svg", 30))), 30)
        self.assertEqual(width(pager.plain(pager.bar("logo.svg  1-3/3  o: open in browser", 20))), 20)

    def test_the_status_row_starts_with_the_views_and_the_turn(self):
        """As the app's buttons: the picture's zoom first (− faint at Fit), Code, Split and Picture after a faint c, the
        chosen one in the accent; after a faint v the turn, its glyph and word where it goes. No c: or v: hint after."""
        view, term = self.split(80)
        view.draw(term)
        row, text = self.bar_row(term)
        self.assertEqual(text, " − Fit  +  c Code  Split  Picture  v \ueb57 Stacked  logo.svg  1-3/3")
        self.assertIn(pager.CHOSEN + " Split \x1b[22m" + pager.BAR, row)
        self.assertIn(pager.FAINT + "c", row)

    def test_a_click_on_the_status_row_turns_the_view_and_the_split(self):
        view, term = self.split(80)
        view.draw(term)

        def click(word):
            x = self.bar_row(term)[1].index(word)
            for kind in ("press", "release"):
                view.handle(Mouse(kind, x, term.rows - 1, 0))
            term.out = ""
            view.draw(term)
        click("Stacked")
        self.assertIn("─" * 80, term.out)
        self.assertIn("\ueb56 Side by side", self.bar_row(term)[1])
        click("Code")
        self.assertEqual(view.view, "code")
        self.assertNotIn("Side by side", self.bar_row(term)[1])               # the code alone: nothing to turn
        click("Picture")
        self.assertEqual(view.view, "picture")
        click("Split")
        self.assertEqual((view.view, view.stacking), ("split", True))

    def test_a_narrow_row_keeps_its_controls_whole(self):
        """Its key hints go first, then the file's name is cut short, then the turn's word: the controls (the zoom
        first) stay whole."""
        view, _ = self.split(80)
        view.choose("Picture")
        for columns, text in ((80, " − Fit  +  c Code  Split  Picture  logo.svg  o: open in browser"),
                              (50, " − Fit  +  c Code  Split  Picture  logo.svg"),
                              (40, " − Fit  +  c Code  Split  Picture  logo…")):
            term = Written(columns, 24)
            view.draw(term)
            self.assertEqual(self.bar_row(term)[1], text, columns)
        view.choose("Split")
        view.choose("Side by side")
        for columns, text in ((56, " − Fit  +  c Code  Split  Picture  v \ueb57 Stacked  logo.sv…"),
                              (54, " − Fit  +  c Code  Split  Picture  v \ueb57  logo.svg  1-3…")):
            term = Written(columns, 24)
            view.draw(term)
            self.assertEqual(self.bar_row(term)[1], text, columns)

    def test_the_divider_drags_and_the_picture_fits_its_side(self):
        view, term = self.split(100)
        view.draw(term)
        for event in (Mouse("press", 50, 5, 0), Mouse("move", 70, 5, 0), Mouse("release", 70, 5, 0)):
            view.handle(event)
        term.out = ""
        view.draw(term)
        self.assertIn("\x1b[1;71H" + pager.GUIDE + "│", term.out)
        self.assertTrue(all(column > 71 for column in self.places(term.out)))
        view.handle(Mouse("move", 20, 5, 0))                                  # no button held: no drag
        for event in (Mouse("press", 70, 5, 0), Mouse("move", 2, 5, 0), Mouse("release", 2, 5, 0)):
            view.handle(event)
        self.assertEqual(view.divider(100), pager.SIDE)                       # the code keeps some room

    def test_the_picture_is_made_for_its_side_once_the_divider_is_let_go(self):
        """Made anew for each width would take a moment at every step of a drag: it is fitted meanwhile, made for the
        side's columns once let go."""
        view, term = self.split(100)
        view.draw(term)
        widths = lambda: [call.args[1] for call in pager.media.drawn_png.call_args_list]  # noqa: E731
        self.assertEqual(widths()[-1], pager.width_px(49))                    # the side right of the divider
        view.handle(Mouse("press", 50, 5, 0))
        view.handle(Mouse("move", 70, 5, 0))
        view.draw(term)
        self.assertEqual(widths()[-1], pager.width_px(49))                    # dragged: the one made before
        view.handle(Mouse("release", 70, 5, 0))
        view.draw(term)
        self.assertEqual(widths()[-1], pager.width_px(29))

    def test_c_and_the_right_click_turn_to_the_code_the_picture_and_both(self):
        view, term = self.split(80)
        for turn, shown in ((lambda: view.handle(Key("char", "c")), "picture"),     # c: the next in the row's order
                            (lambda: view.handle(Key("char", "c")), "code"),
                            (lambda: view.choose("Code"), "code"), (lambda: view.choose("Split"), "split")):
            turn()
            term.out = ""
            view.draw(term)
            with self.subTest(shown=shown):
                self.assertEqual(("<rect" in term.out, bool(self.places(term.out))),
                                 {"code": (True, False), "picture": (False, True), "split": (True, True)}[shown])

    def test_a_right_click_offers_the_views_the_browser_and_closing(self):
        view, _ = self.split(80)
        self.assertEqual(view.choices(), [("Code", False), ("Split", True), ("Picture", False), ("Side by side", True),
                                          ("Stacked", False), ("Fit", True), ("100%", False), ("200%", False),
                                          ("400%", False), ("800%", False), ("Open in Browser", None),
                                          ("Close Preview", None)])
        view.choose("Code")
        self.assertNotIn(("Fit", True), view.choices())                       # the code alone: nothing to zoom
        with mock.patch.object(pager.media, "open_in_browser", return_value=True) as opened:
            self.assertTrue(view.choose("Open in Browser"))
        opened.assert_called_once()
        self.assertFalse(view.choose("Close Preview"))                         # the pager ends: its tab closes

    def test_the_menu_goes_where_it_was_asked_inside_the_pane(self):
        menu = pager.Popup([("Split", True), ("Code", False), ("Close Preview", None)], 22, 78, 80, 24)
        drawn = menu.draw()
        self.assertIn("✓ Split", drawn)
        self.assertIn("  Close Preview", drawn)
        self.assertLessEqual(menu.left + menu.wide, 80)                        # pushed back inside the pane
        self.assertLessEqual(menu.top + 5, 23)                                 # above the status row
        self.assertIsNone(menu.handle(Key("down")))
        self.assertEqual(menu.handle(Key("enter")), "Code")
        self.assertEqual(pager.Popup([("Close Preview", None)], 2, 2, 80, 24).handle(Key("esc")), "")
        outside = pager.Popup([("Close Preview", None)], 2, 2, 80, 24)
        self.assertEqual(outside.handle(Mouse("press", 60, 20, 0)), "")
        inside = pager.Popup([("Close Preview", None)], 2, 2, 80, 24)
        self.assertEqual(inside.handle(Mouse("press", inside.left + 3, inside.top + 1, 0)), "Close Preview")

    def test_a_closed_tab_takes_the_pictures_files_away(self):
        """herdr ends a closed tab's pane with a hang-up: the picture's folder goes all the same, and what it showed
        is forgotten, as after q (Files then offers no Close Preview)."""
        temp = os.path.join(self.tmp, "temp")
        os.makedirs(temp)
        shot = png(os.path.join(self.tmp, "shot.png"), 40, 30)
        path = os.path.join(self.tmp, "preview-w1.json")
        with open(path, "w") as f:
            json.dump({"title": "shot.png", "line": None, "file": shot, "pipeline": [], "picture": shot}, f)
        pid, fd = pty.fork()
        if pid == 0:
            own = {key: value for key, value in os.environ.items() if not key.startswith("HERDR_")}
            os.execve(sys.executable, [sys.executable, os.path.join(SRC, "plugins", "sidebar", "pager.py")],
                      {**own, "TMPDIR": temp, "HERDR_FOLD_SPEC_FILE": path})
        made = lambda: [name for name in os.listdir(temp) if name.startswith("herdr-fold-picture.")]   # noqa: E731

        hung_up, done, end = False, 0, time.monotonic() + 10
        while time.monotonic() < end and not done:
            if select.select([fd], [], [], 0.1)[0]:
                try:
                    os.read(fd, 65536)
                except OSError:
                    pass
            if made() and not hung_up:
                os.kill(pid, signal.SIGHUP)
                hung_up = True
            elif hung_up:
                done = os.waitpid(pid, os.WNOHANG)[0]
        if not done:
            os.kill(pid, signal.SIGKILL)                                   # its own: never left running
            os.waitpid(pid, 0)
        os.close(fd)
        self.assertTrue(hung_up)
        self.assertEqual(made(), [])
        self.assertFalse(os.path.exists(path))

    def test_a_next_preview_written_meanwhile_is_not_forgotten(self):
        """An old preview tab closed while a sidebar writes the next one to the same file: that one stays."""
        path = os.path.join(self.tmp, "preview-w1.json")
        with open(path, "w") as f:
            json.dump({"title": "a.py"}, f)
        seen = pager.stamp(path)
        with open(path + ".new", "w") as f:
            json.dump({"title": "b.py"}, f)
        os.replace(path + ".new", path)                                     # as statefile.write puts it in place
        pager.forget(path, seen)
        self.assertTrue(os.path.exists(path))
        pager.forget(path, pager.stamp(path))
        self.assertFalse(os.path.exists(path))

    def test_closing_takes_the_picture_and_its_files_away(self):
        picture = pager.Picture(png(os.path.join(self.tmp, "shot.png"), 40, 30), "shot.png")
        term = Written(80, 24)
        picture.draw(term)
        picture.close(term)
        self.assertIn("\x1b_Ga=d,", term.out)
        self.assertFalse(os.path.exists(picture.work))

    def test_a_pdf_says_it_opens_before_its_pages_are_measured(self):
        """Its first one compiles the PDF helper, for a few seconds: the pane says so meanwhile."""
        term = Written(80, 24)
        view = pager.viewer({"title": "a.pdf", "picture": os.path.join(self.tmp, "a.pdf")})
        self.assertIsInstance(view, pager.Pdf)
        self.addCleanup(view.close, term)
        with mock.patch.object(pager.media, "pages", side_effect=lambda path: self.assertIn("Opening", term.out)) as n:
            view.draw(term)
        n.assert_called_once()

    def test_an_svg_says_it_opens_before_its_helper_is_compiled(self):
        """Its first one compiles the helper that draws it, for a few seconds: in a narrow pane and a wide one alike."""
        svg = os.path.join(self.tmp, "logo.svg")
        with open(svg, "w", encoding="utf-8") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="40"/>\n')
        for columns in (80, 140):
            term = Written(columns, 24)
            view = pager.PictureAndCode({"title": "logo.svg", "picture": svg, "file": svg, "pipeline": []})
            self.addCleanup(view.close, term)
            said = lambda kind: self.assertIn("Opening", term.out)               # noqa: E731
            with mock.patch.object(pager.media, "helper", side_effect=said) as compiled, \
                    mock.patch.object(pager.media, "drawn_png", return_value=None):
                view.draw(term)
                view.draw(term)
            compiled.assert_called_once_with("page-shot")

    def test_a_drawn_page_or_svg_offers_edit_and_e_opens_its_editor(self):
        svg = os.path.join(self.tmp, "logo.svg")
        with open(svg, "w", encoding="utf-8") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="40"/>\n')
        view = pager.PictureAndCode({"title": "logo.svg", "picture": svg, "file": svg, "pipeline": [], "edit": svg})
        view.view = "code"
        view.switch(80)
        self.assertIn(" Edit ", pager.plain(view.code.lead))
        at = next(first for first, _, action in view.spans if action == "edit")
        view.row = 23
        with mock.patch.object(pager, "edit") as edited:
            view.handle(Mouse("press", at, 23, 0))
            view.handle(Key("char", "e"))
            view.code.typing = ""
            view.handle(Key("char", "e"))                          # typed into a search, it is a letter
        self.assertEqual(edited.call_args_list, [mock.call(svg), mock.call(svg)])

    def test_once_saved_in_its_editor_it_is_drawn_again_as_it_was_shown(self):
        svg = os.path.join(self.tmp, "logo.svg")
        with open(svg, "w", encoding="utf-8") as f:
            f.write("<svg/>\n")
        spec = {"title": "logo.svg", "picture": svg, "file": svg, "pipeline": [], "edit": svg}
        old, term = pager.PictureAndCode(spec), Written(80, 24)
        old.view, old.share, old.stacked = "picture", 0.3, True
        fresh = pager.again(old, spec, term)
        self.addCleanup(fresh.close, term)
        self.assertIsNot(fresh, old)
        self.assertEqual((fresh.view, fresh.share, fresh.stacked), ("picture", 0.3, True))

    def test_e_finds_the_users_editor_and_opens_a_tab_beside_the_preview(self):
        set_env(self, HERDR_WORKSPACE_ID="w1")
        opened = []
        with mock.patch.object(pager, "Herdr"), mock.patch.object(pager.preview, "editor", return_value=["micro"]), \
                mock.patch.object(pager.preview, "open_editor", side_effect=lambda *args: opened.append(args[1:])):
            pager.edit("/repo/logo.svg")
            for thread in [one for one in threading.enumerate() if one is not threading.current_thread()
                           and one.daemon]:
                thread.join(2)
        self.assertEqual([args[:4] for args in opened], [("w1", os.getcwd(), "/repo/logo.svg", ["micro"])])
        self.assertTrue(callable(opened[0][5]))                              # laid out as the preview's tab

    def scrolled(self, sizes):
        """A PDF of pages SIZES, each made a 400 x 517 PNG, in an 80 x 24 pane: at Fit a letter page is its own size
        (two px a point), 76 of the 78 columns, centred, and 47 rows, the next one a row under it."""
        made = png(os.path.join(self.tmp, "page.png"), 400, 517)
        view, term = pager.Pdf(os.path.join(self.tmp, "three.pdf"), "three.pdf"), Written(80, 24)
        self.addCleanup(view.close, term)
        for patch in (mock.patch.object(pager.media, "pages", return_value=sizes),
                      mock.patch.object(pager.media, "page_png", side_effect=lambda *_: made)):
            patch.start()
            self.addCleanup(patch.stop)
        return view, term

    def test_a_pdfs_pages_scroll_one_under_another_a_row_apart(self):
        view, term = self.scrolled([[612, 792]] * 3)
        view.draw(term)
        self.assertIn(f"\x1b[1;3H\x1b_Ga=T,f=100,i={pager.PICTURE},q=2,c=76,r=23,x=0,y=0,w=400,h=253,",
                      term.out)                                            # the first page's top
        self.assertIn("Page 1 of 3", view.status())
        view.handle(Key("pagedown"))
        view.handle(Key("pagedown"))                                       # rows 44 to 66 in view
        term.out = ""
        view.draw(term)
        self.assertIn(f"\x1b_Ga=d,d=I,i={pager.PICTURE},q=2", term.out)    # the last draw's taken off first
        self.assertIn(f"\x1b[1;3H\x1b_Ga=T,f=100,i={pager.PICTURE},q=2,c=76,r=3,x=0,y=484,w=400,h=33,", term.out)
        self.assertIn(f"\x1b[5;3H\x1b_Ga=T,f=100,i={pager.PICTURE + 1},q=2,c=76,r=19,x=0,y=0,w=400,h=209,",
                      term.out)                                            # the next page, a row under the first
        self.assertIn("Page 2 of 3", view.status())
        for key, page, top in (("G", 3, 143 - 23), ("g", 1, 0)):
            view.handle(Key("char", key))
            view.draw(term)
            self.assertEqual((view.page() + 1, view.top), (page, top))

    def test_the_wheel_scrolls_a_pdf_and_stops_at_its_ends(self):
        view, term = self.scrolled([[612, 792]] * 2)
        view.draw(term)
        for _ in range(3):
            view.handle(Mouse("wheel_down", 5, 5))
        self.assertEqual(view.top, 9)
        for _ in range(9):
            view.handle(Mouse("wheel_up", 5, 5))
        self.assertEqual(view.top, 0)
        for _ in range(60):
            view.handle(Mouse("wheel_down", 5, 5))
        self.assertEqual(view.top, 95 - 23)                                 # its last row at the pane's last

    def test_a_pdf_without_the_helper_shows_its_first_page_alone(self):
        view, term = self.scrolled(None)
        view.draw(term)
        self.assertIn("\x1b_Ga=T", term.out)
        self.assertIn("Page 1 of ?", view.status())

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "PDFKit and swiftc: macOS")
    def test_a_real_pdf_is_drawn_and_scrolled(self):
        view, term = pager.Pdf(pdf(os.path.join(self.tmp, "three.pdf"), 3), "three.pdf"), Written(80, 24)
        self.addCleanup(view.close, term)
        view.draw(term)
        self.assertIn("\x1b_Ga=T", term.out)
        self.assertIn("Page 1 of 3", view.status())
        view.handle(Key("char", "G"))
        view.draw(term)
        self.assertIn("Page 3 of 3", view.status())


class Zoom(unittest.TestCase):
    """A picture, an SVG or a PDF zoomed and moved in the preview tab, as in the Herdr app: − level + at the status
    row's start (its levels' popup on the level), + = − 0 1, the arrows and h j k l, Ctrl + wheel about the pointer, a
    drag in whole cells; what shows drawn sharp from the original once the zoom has stayed."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, XDG_CACHE_HOME=os.path.join(self.tmp, "cache"), SSH_CONNECTION=None, SSH_CLIENT=None)

    def picture(self, width=400, height=300):
        """A WIDTH x HEIGHT PNG in an 80 x 24 pane, drawn once: at Fit 100% (two px a pixel)."""
        view, term = pager.Picture(png(os.path.join(self.tmp, "shot.png"), width, height), "shot.png"), \
            Written(80, 24)
        self.addCleanup(view.close, term)
        view.draw(term)
        return view, term

    def test_plus_and_minus_step_from_fit_to_800_and_back_never_under_fit(self):
        self.assertEqual(pager.stepped(None, 0.4, 1), 0.5)
        self.assertEqual(pager.stepped(2.4, 0.4, 1), 3)                       # a wheel's level: the next step past it
        self.assertEqual(pager.stepped(8, 0.4, 1), 8)
        self.assertEqual(pager.stepped(0.5, 0.4, -1), None)                   # 25% is under Fit's 40%: Fit
        self.assertIsNone(pager.glided(0.45, 0.4, 0.8))
        self.assertEqual(pager.glided(7, 0.4, 2), 8)
        self.assertEqual([pager.label(None), pager.label(3), pager.label(1.234)], ["Fit", "300%", "123%"])

    def test_the_status_row_leads_with_the_zoom_its_blocked_end_faint(self):
        text, spans = pager.zoom_control(None, 0.5)
        self.assertEqual(pager.plain(text), " − Fit  + ")
        self.assertIn(f"{pager.FAINT}−", text)                                # Fit: − faint
        self.assertEqual([action for *_, action in spans], ["out", "levels", "in"])
        self.assertIn(f"{pager.FAINT}+", pager.zoom_control(8, 0.5)[0])        # 800%: + faint
        self.assertEqual(pager.plain(pager.zoom_control(3, 0.5)[0]), " − 300% + ")
        view, term = self.picture()
        self.assertTrue(re.search(rf"\x1b\[24;1H\x1b\[0m{re.escape(pager.BAR)} {re.escape(pager.FAINT)}−", term.out))

    def test_a_zoomed_picture_is_cut_at_the_panes_edges_and_kept_inside_them(self):
        cell = (16, 32)
        row, column, wide, tall, part, centre = pager.window((400, 300), (80, 20), cell, 4, (10, 290))
        self.assertEqual((row, column, wide, tall), (0, 0, 80, 20))
        self.assertEqual(part, (0, 140, 320, 160))                            # its lower left corner at the box's
        self.assertEqual(centre, (160, 220))
        self.assertEqual(pager.window((400, 300), (80, 20), cell, 2, None)[:4], (0, 15, 50, 19))  # 800 px: centred

    def test_the_point_under_the_pointer_stays_and_plus_keeps_the_middle(self):
        centre, at, view = (200, 150), (1000, 100), (1280, 640)
        moved = pager.about(centre, at, view, 2, 4)
        self.assertEqual(tuple(round(c + (a - v / 2) / 4, 6) for c, a, v in zip(moved, at, view)),
                         tuple(round(c + (a - v / 2) / 2, 6) for c, a, v in zip(centre, at, view)))
        self.assertEqual(pager.about(centre, (640, 320), view, 2, 4), centre)

    def test_a_sharp_part_reaches_past_what_shows_and_never_past_an_images_pixels(self):
        part, out = pager.wanted((100, 100, 200, 100), (4000, 3000), 6, True)
        self.assertEqual(part, (50, 75, 300, 150))                            # a quarter more each side
        self.assertEqual(out, (300, 150))                                     # its own pixels, not six times them
        self.assertEqual(pager.wanted((100, 100, 200, 100), (612, 792), 6, False)[1], (1800, 900))   # a PDF's: sharp
        self.assertLessEqual(max(pager.wanted((0, 0, 600, 600), (612, 792), 40, False)[1]), pager.media.LARGEST)
        self.assertEqual(pager.crop((150, 100, 100, 50), (50, 75, 300, 150), (600, 300)), (200, 50, 200, 100))

    def test_the_keys_zoom_and_move_it(self):
        view, term = self.picture()
        self.assertEqual(view.fit, 1.0)
        view.handle(Key("char", "+"))
        self.assertEqual(view.level, 1.5)
        term.out = ""
        view.draw(term)
        self.assertIn("c=75,r=23,x=0,y=21,w=400,h=258,", term.out)            # 900 px high in 773: cut, centred
        self.assertIn(" − 150% + ", pager.plain(term.out))
        top = view.centre[1]
        view.handle(Key("char", "j"))
        self.assertEqual(view.centre[1], top + pager.CELL_PX * pager.CELL / 3)     # a row down, at 3 px a pixel
        for key, level in (("=", 2), ("-", 1.5), ("1", 1.0), ("0", None)):
            view.handle(Key("char", key))
            self.assertEqual(view.level, level, key)

    def test_a_press_on_the_level_opens_its_levels_over_it_and_one_chosen_is_shown(self):
        view, term = self.picture()
        menu = view.handle(Mouse("press", 4, 23, 0))
        self.assertIsInstance(menu, pager.Popup)
        self.assertEqual(menu.choices, [("Fit", True), ("100%", False), ("200%", False), ("400%", False),
                                        ("800%", False)])
        self.assertEqual((menu.left, menu.top + len(menu.choices) + 2), (3, 23))    # over the status row, at the level
        self.assertTrue(view.choose("400%"))
        self.assertEqual(view.level, 4)
        view.handle(Mouse("press", 1, 23, 0))                                  # −
        self.assertEqual(view.level, 3)
        view.handle(Mouse("press", 8, 23, 0))                                  # +
        self.assertEqual(view.level, 4)

    def test_ctrl_and_the_wheel_zoom_about_the_pointer_the_wheel_moves_a_drag_moves_in_whole_cells(self):
        view, term = self.picture()
        view.handle(Mouse("wheel_up", 70, 3, ctrl=True))
        self.assertEqual(view.level, 1.25)
        self.assertGreater(view.centre[0], 200)                               # towards the pointer, right of middle
        view.choose("400%")
        view.draw(term)
        start = view.centre
        view.handle(Mouse("press", 40, 10, 0))
        view.handle(Mouse("move", 37, 9, 0))
        self.assertEqual(view.centre, (start[0] + 3 * 16 / 8, start[1] + 1 * pager.CELL_PX * pager.CELL / 8))
        view.handle(Mouse("release", 37, 9, 0))
        self.assertIsNone(view.grab)
        view.draw(term)
        across = view.centre[0]
        view.handle(Mouse("wheel_down", 40, 10, shift=True))                  # sideways
        view.handle(Mouse("wheel_right", 40, 10))
        self.assertEqual(view.centre[0], across + 2 * 6 * 16 / 8)

    def test_once_the_zoom_stays_what_shows_is_drawn_sharp_from_the_original(self):
        base = png(os.path.join(self.tmp, "base.png"), 400, 300)
        parts = []

        def region(path, page, part, out, folder):
            parts.append((page, part, out))
            return png(os.path.join(folder, "part.png"), *out)
        with mock.patch.object(pager.media, "pixels", return_value=(1600, 1200)), \
                mock.patch.object(pager.Picture, "png", return_value=base), \
                mock.patch.object(pager.media, "region", side_effect=region):
            view, term = self.picture()
            view.choose("200%")
            term.out = ""
            view.draw(term)                                                   # it still moves: the PNG made, softer
            self.assertEqual(parts, [])
            self.assertIn("w=", term.out)
            view.moved -= 1
            self.assertNotEqual(view.shown()[-1], False)
            term.out = ""
            view.draw(term)
            self.assertEqual(len(parts), 1)
            page, part, out = parts[0]
            self.assertEqual(out, part[2:])                                   # its own pixels: never past them
            view.draw(term)
            self.assertEqual(len(parts), 1)                                   # kept while it serves

    def test_a_pdf_zoomed_past_the_pane_moves_across_and_its_page_follows(self):
        made = png(os.path.join(self.tmp, "page.png"), 400, 517)
        view, term = pager.Pdf(os.path.join(self.tmp, "three.pdf"), "three.pdf"), Written(80, 24)
        self.addCleanup(view.close, term)
        with mock.patch.object(pager.media, "pages", return_value=[[612, 792]] * 3), \
                mock.patch.object(pager.media, "page_png", side_effect=lambda *_: made), \
                mock.patch.object(pager.media, "region", return_value=None):
            view.draw(term)
            self.assertEqual(pager.plain(pager.zoom_control(view.level, view.fit)[0]), " − Fit  + ")
            view.choose("200%")
            term.out = ""
            view.draw(term)
            self.assertEqual(view.columns, 153)                              # 612 points at 4 px a point
            self.assertIn("\x1b[1;2H\x1b_Ga=T,f=100,i=4271,q=2,c=78,", term.out)    # cut at both edges
            left = view.left
            view.handle(Key("char", "l"))
            self.assertEqual(view.left, left + pager.PAN[0])
            view.handle(Mouse("press", 40, 10, 0))
            view.handle(Mouse("move", 30, 10, 0))                             # dragged left: more of its right
            self.assertEqual(view.left, left + pager.PAN[0] + 10)
            view.handle(Mouse("release", 30, 10, 0))
            view.handle(Key("char", "G"))
            view.draw(term)
            self.assertIn("Page 3 of 3", view.status())
            view.handle(Mouse("wheel_down", 40, 12, ctrl=True))               # out about the pointer, to Fit
            view.handle(Key("char", "0"))
            view.draw(term)
            self.assertEqual((view.level, view.left, view.page() + 1), (None, 0, 3))


class Made(unittest.TestCase):
    """A picture, audio or a video an agent made, as the preview tab shows it: where it came from under it (the chat
    that made it tells it), audio's waveform in the accent, a video's frame; the Finder and its chat asked again."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, HOME=self.tmp, XDG_CACHE_HOME=os.path.join(self.tmp, "cache"), SSH_CONNECTION=None,
                SSH_CLIENT=None)
        self.folder = os.path.join(self.tmp, "lumen-api")
        os.makedirs(os.path.join(self.folder, "renders"))

    def chat(self):
        """The chat that made renders/: fal's picture, ElevenLabs' voice-over (test_core_runs's)."""
        from jsonl import claude_project_dir
        from test_core_runs import made_media
        path = os.path.join(claude_project_dir(self.folder), "5f0c6d9e-1b2a-4c3d-8e9f-0a1b2c3d4e5f.jsonl")
        os.makedirs(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as f:
            f.write(made_media(self.folder))

    def made(self, name, make, *size):
        path = make(os.path.join(self.folder, "renders", name), *size)
        os.utime(path, (time.time() - 30,) * 2)                     # made before its chat's last line
        return path

    def test_an_agents_picture_says_where_it_came_from_under_it(self):
        self.chat()
        picture = pager.viewer({"picture": self.made("hero-shot.webp", png, 320, 180), "title": "hero-shot.webp"})
        term = Written(80, 24)
        self.addCleanup(picture.close, term)
        picture.draw(term)
        self.assertEqual(picture.lines(), ["fal-ai/flux-pro/v1.1 · 16:9 · fal · 2 calls · hero-image", pager.plain(
            "tide chart behind a calm harbour at dawn, flat colour, no text, 16:9")])
        self.assertIn("\x1b[23;3H" + pager.FAINT + "tide chart", term.out)       # under it, above the status row
        self.assertIn("\x1b_Ga=T", term.out)

    def test_a_picture_no_chat_made_has_nothing_under_it(self):
        picture = pager.viewer({"picture": self.made("logo.png", png, 40, 30), "title": "logo.png"})
        self.addCleanup(picture.close, Written(80, 24))
        picture.draw(Written(80, 24))
        self.assertEqual(picture.lines(), [])
        self.assertNotIn(pager.AGAIN, [label for label, _ in picture.choices()])

    def test_ask_for_another_types_into_the_chat_that_made_it_never_sends(self):
        self.chat()
        picture = pager.viewer({"picture": self.made("hero-shot.webp", png, 320, 180), "title": "hero-shot.webp"})
        self.addCleanup(picture.close, Written(80, 24))
        picture.draw(Written(80, 24))
        self.assertEqual([label for label, _ in picture.choices()],
                         ["Fit", "100%", "200%", "400%", "800%", "Open in Browser"]
                         + [pager.FINDER] * (sys.platform == "darwin") + [pager.AGAIN, pager.CLOSE])
        asked = []

        def call(*args):
            asked.append(args)
            session = {"value": "5f0c6d9e-1b2a-4c3d-8e9f-0a1b2c3d4e5f"}
            return {"agents": [{"pane_id": "w1-3", "agent_session": session}]} if args[:2] == ("agent", "list") else {}
        with mock.patch.object(pager.Herdr, "call", side_effect=call):
            self.assertTrue(picture.choose(pager.AGAIN))
        self.assertEqual(asked[1:], [("pane", "send-text", "w1-3", "Another take on renders/hero-shot.webp: the same "
                                      "prompt, model and skill, saved beside it."), ("agent", "focus", "w1-3")])
        self.assertEqual(picture.note, "Typed into its chat: Enter sends it")
        with mock.patch.object(pager.Herdr, "call", return_value={"agents": []}):
            picture.choose(pager.AGAIN)
        self.assertEqual(picture.note, "“Make the landing hero” is not open: Chats opens it")

    def test_a_shape_and_a_length_as_people_say_them(self):
        self.assertEqual([pager.ratio(one) for one in ((1920, 1080), (1080, 1920), (1024, 1024), (1000, 667),
                                                       (1000, 600))], ["16:9", "9:16", "1:1", "3:2", "1000×600"])
        self.assertEqual([pager.length(one) for one in (4.6, 59, 65, 600)], ["5 s", "59 s", "1:05", "10:00"])

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "AVFoundation and swiftc: macOS")
    def test_audio_is_its_waveform_in_the_accent_and_opens_in_the_player(self):
        clip = pager.viewer({"picture": self.made("voice-over.wav", wav, 2), "title": "renders/voice-over.wav"})
        term = Written(80, 24)
        self.addCleanup(clip.close, term)
        clip.draw(term)
        self.assertIsInstance(clip, pager.Clip)
        self.assertIn(pager.ACCENT, term.out)
        self.assertIn("█", term.out)
        self.assertNotIn("\x1b_Ga=T", term.out)                         # no picture: cells
        self.assertEqual(clip.lines(), ["2 s"])                         # no chat made it: its length alone
        self.assertIn("o: open in player", term.out)
        with mock.patch.object(pager.media, "open_in_browser", return_value=True) as opened:
            clip.handle(Key("char", "o"))
        opened.assert_called_once_with(clip.path)

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc") and shutil.which("sips"),
                         "AVFoundation, swiftc and sips: macOS")
    def test_a_video_is_its_frame_with_its_shape_and_length(self):
        clip = pager.viewer({"picture": self.made("hero-shot.mp4", mp4, 64, 36), "title": "renders/hero-shot.mp4"})
        term = Written(80, 24)
        self.addCleanup(clip.close, term)
        clip.draw(term)
        self.assertIn("\x1b_Ga=T", term.out)
        self.assertEqual(clip.lines(), ["16:9 · 2 s"])


def run_pager(spec, keys, folder, env=None):
    """pager.py with SPEC (written to a file in FOLDER) in a pty; KEYS are typed one after another, a dict written to
    the file instead. Returns what it showed, and whether it ended."""
    path = os.path.join(folder, "preview-w1.json")
    with open(path, "w") as f:
        json.dump(spec, f)
    pid, fd = pty.fork()
    if pid == 0:
        # never the herdr this may run in: q would close that one's tab
        own = {key: value for key, value in os.environ.items() if not key.startswith("HERDR_")}
        os.execve(sys.executable, [sys.executable, os.path.join(SRC, "plugins", "sidebar", "pager.py")],
                  {**own, **(env or {}), "HERDR_FOLD_SPEC_FILE": path})
    out = b""
    for key in [b""] + keys:
        time.sleep(0.5)
        if isinstance(key, dict):
            with open(path + ".new", "w") as f:
                json.dump(key, f)
            os.replace(path + ".new", path)
        else:
            os.write(fd, key)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if select.select([fd], [], [], 0.2)[0]:
            try:
                chunk = os.read(fd, 65536)
            except OSError:
                break
            if not chunk:
                break
            out += chunk
    ended = end_child(pid, fd, grace=2.0) is not None
    return out.decode("utf-8", "replace"), ended


class PictureChanges(unittest.TestCase):
    """A changed picture under Changes, as VS Code's image diff: before and after side by side (one above the other in
    a pane taller than wide), each under its caption; a new one's after alone."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, XDG_CACHE_HOME=os.path.join(self.tmp, "cache"), GIT_CONFIG_GLOBAL=os.devnull,
                GIT_AUTHOR_NAME="dev", GIT_AUTHOR_EMAIL="dev@example.com", GIT_COMMITTER_NAME="dev",
                GIT_COMMITTER_EMAIL="dev@example.com", SSH_CONNECTION=None, SSH_CLIENT=None)
        self.repo = os.path.join(self.tmp, "repo")
        self.git("init", "-q", self.repo)
        png(os.path.join(self.repo, "logo.png"), 40, 30)
        self.git("-C", self.repo, "add", "logo.png")
        self.git("-C", self.repo, "commit", "-q", "-m", "logo")

    def git(self, *args):
        subprocess.run(["git", *args], check=True, capture_output=True)

    def shown(self, path, staged=False, columns=80, rows=24):
        """PATH's change in a COLUMNS x ROWS pane, drawn."""
        view, term = pager.viewer(preview.diff_spec(self.repo, path, staged)), Written(columns, rows)
        self.addCleanup(view.close, term)
        view.draw(term)
        return view, term

    def test_a_changed_picture_shows_its_before_and_after_side_by_side(self):
        png(os.path.join(self.repo, "logo.png"), 30, 40)
        view, term = self.shown("logo.png")
        self.assertIn("Index", term.out)                                     # an unstaged change: Index, Working Tree
        self.assertIn("Working Tree", term.out)
        self.assertIn("\x1b[1;41H" + pager.GUIDE + "│", term.out)
        columns = [int(c) for c in re.findall(r"\x1b\[\d+;(\d+)H\x1b_Ga=T", term.out)]
        self.assertEqual(len(columns), 2)
        self.assertTrue(columns[0] < 41 < columns[1])
        self.assertEqual(len(set(re.findall(r"\x1b_Ga=T[^;]*?i=(\d+)", term.out))), 2)   # two pictures, not one twice

    def test_a_staged_one_shows_the_last_commit_and_the_index(self):
        png(os.path.join(self.repo, "logo.png"), 30, 40)
        self.git("-C", self.repo, "add", "logo.png")
        _, term = self.shown("logo.png", staged=True)
        self.assertIn("HEAD", term.out)
        self.assertIn("Index", term.out)

    def test_a_tall_pane_shows_the_before_above_the_after_and_v_turns_them(self):
        png(os.path.join(self.repo, "logo.png"), 30, 40)
        view, term = self.shown("logo.png", columns=40, rows=60)
        self.assertIn(pager.GUIDE + "─" * 40, term.out)
        row = re.findall(r"\x1b\[60;1H\x1b\[0m" + re.escape(pager.BAR) + r"(.*?)\x1b\[0m", term.out)[-1]
        self.assertTrue(pager.plain(row).startswith(" v \ueb56 Side by side  "), pager.plain(row))
        view.handle(Key("char", "v"))
        term.out = ""
        view.draw(term)
        self.assertIn(pager.GUIDE + "│", term.out)
        bar = re.findall(r"\x1b\[60;1H\x1b\[0m" + re.escape(pager.BAR) + r"(.*?)\x1b\[0m", term.out)[-1]
        x = pager.plain(bar).index("Stacked")
        view.handle(Mouse("press", x, 59, 0))                                # a click on the turn turns it back
        self.assertTrue(view.stacking or view.stacked)

    def test_a_new_picture_shows_its_after_alone(self):
        png(os.path.join(self.repo, "new.png"), 30, 40)
        view, term = self.shown("new.png")
        self.assertEqual(len(re.findall(r"\x1b_Ga=T", term.out)), 1)
        self.assertIn("Working Tree", term.out)
        self.assertNotIn("│", term.out)
        self.assertNotIn("v: ", view.status())

    def test_its_files_go_when_it_closes(self):
        png(os.path.join(self.repo, "logo.png"), 30, 40)
        view, term = self.shown("logo.png")
        made = [view.work] + [side.work for side, _ in view.sides]
        view.close(term)
        self.assertEqual([path for path in made if os.path.exists(path)], [])


class Pager(unittest.TestCase):
    def test_the_line_a_file_was_opened_at_is_filled_to_the_edge_and_no_other(self):
        lines = [f"{n} \x1b[35mdef\x1b[0m x" for n in range(1, 9)]
        drawn = Written(30, 9)
        pager.Pager(lines, "a.py", 3).draw(drawn)
        rows = {int(row): text for row, text in re.findall(r"\x1b\[(\d+);1H(.*?)(?=\x1b\[\d+;1H|$)", drawn.out)}
        on = "\x1b[0m" + pager.MARKED
        self.assertEqual(rows[3], f"{on}3 \x1b[35mdef{on} x{on}\x1b[K")
        self.assertEqual([row for row in range(1, 9) if pager.MARKED in rows[row]], [3])
        plain = Written(30, 9)
        pager.Pager(lines, "a.py", changed=(2,)).draw(plain)            # a diff opens at its first change: not filled
        self.assertNotIn(pager.MARKED, plain.out.split("\x1b[9;1H")[0])

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.file = os.path.join(self.tmp, "lines.txt")
        with open(self.file, "w") as f:
            f.write("".join(f"line {i:03d}\n" for i in range(1, 101)))

    def test_it_opens_at_the_line_searches_and_quits(self):
        spec = {"title": "lines.txt", "line": 40, "file": self.file, "pipeline": []}
        shown, ended = run_pager(spec, [b"/line 090\r", b"q"], self.tmp)
        first = shown.split("line 090")[0]
        self.assertIn("line 040", first)
        self.assertNotIn("line 001", first)
        self.assertIn("line 090", shown)
        self.assertTrue(ended)

    def test_a_pipeline_is_paged(self):
        spec = {"title": "echo", "line": None, "file": None,
                "pipeline": [[sys.executable, "-c", "print('from the pipeline')"]]}
        shown, ended = run_pager(spec, [b"q"], self.tmp)
        self.assertIn("from the pipeline", shown)
        self.assertTrue(ended)

    def test_a_new_one_written_to_its_file_is_shown(self):
        first = {"title": "echo", "line": None, "file": None, "pipeline": [[sys.executable, "-c", "print('first')"]]}
        second = {"title": "lines.txt", "line": 60, "file": self.file, "pipeline": []}
        shown, ended = run_pager(first, [second, b"q"], self.tmp)
        self.assertIn("first", shown)
        self.assertIn("line 060", shown.split("first", 1)[1])
        self.assertTrue(ended)

    def test_a_right_clicks_close_preview_closes_the_tab(self):
        log = os.path.join(self.tmp, "log")
        herdr = os.path.join(stubs(os.path.join(self.tmp, "bin"), {"herdr": FAKE_HERDR}), "herdr")
        spec = {"title": "lines.txt", "line": None, "file": self.file, "pipeline": []}
        _, ended = run_pager(spec, [b"\x1b[<2;10;5M", b"\r"], self.tmp, {"HERDR_BIN_PATH": herdr,
                                                                         "HERDR_TAB_ID": "w1:t2", "HERDR_LOG": log})
        self.assertTrue(ended)
        with open(log) as f:
            self.assertEqual(f.read().splitlines(), ["tab close w1:t2"])

    def test_q_closes_the_preview_tab_and_forgets_what_it_showed(self):
        log = os.path.join(self.tmp, "log")
        herdr = os.path.join(stubs(os.path.join(self.tmp, "bin"), {"herdr": FAKE_HERDR}), "herdr")
        spec = {"title": "lines.txt", "line": None, "file": self.file, "pipeline": []}
        _, ended = run_pager(spec, [b"q"], self.tmp, {"HERDR_BIN_PATH": herdr, "HERDR_TAB_ID": "w1:t2",
                                                     "HERDR_LOG": log})
        self.assertTrue(ended)
        with open(log) as f:
            self.assertEqual(f.read().splitlines(), ["tab close w1:t2"])
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "preview-w1.json")))


if __name__ == "__main__":
    unittest.main()
