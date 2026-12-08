"""Tests for src/parts.py: which of herdr-fold's parts are installed (the TUI, the Herdr app), read from the installer's
records, so nothing records it twice; and where the Herdr app keeps its home."""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from support import PACKAGE, SRC, set_env

sys.path.insert(0, SRC)
import parts  # noqa: E402


class Installed(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.state)

    def record(self, name, *lines):
        with open(os.path.join(self.state, name), "w") as f:
            f.write("".join(f"{line}\n" for line in lines))

    def test_nothing_installed_is_no_part(self):
        self.assertEqual(parts.installed(self.state), set())
        self.assertEqual(parts.installed(os.path.join(self.state, "gone")), set())

    def test_the_tui_is_on_the_record(self):
        self.record("installed.txt", ".config/ghostty/config", ".config/herdr-fold/statusline.py")
        self.assertEqual(parts.installed(self.state), {"tui"})

    def test_a_tui_record_missing_a_file_still_reads_as_the_tui(self):
        self.record("installed.txt", ".config/herdr-fold/plugins/sidebar/sidebar.py")
        self.assertEqual(parts.installed(self.state), {"tui"})
        os.remove(os.path.join(self.state, "installed.txt"))
        self.record("plugins.txt", "herdr-fold.sidebar")
        self.assertEqual(parts.installed(self.state), {"tui"})

    def test_the_app_is_on_the_record(self):
        self.record("plugins.txt", "herdr-fold.app")
        self.assertEqual(parts.installed(self.state), {"app"})
        self.record("plugins.txt", "declined:herdr-fold.app")
        self.assertEqual(parts.installed(self.state), set())

    def test_shared_files_alone_are_no_part(self):
        self.record("installed.txt", ".config/herdr-fold/statusline.py", ".config/herdr-fold/themes/apply.py")
        self.assertEqual(parts.installed(self.state), set())

    def test_the_command_line_prints_them_the_tui_first(self):
        self.record("installed.txt", ".config/ghostty/config")
        self.record("plugins.txt", "herdr-fold.sidebar", "herdr-fold.app")
        out = subprocess.run([sys.executable, "-B", parts.__file__, self.state], capture_output=True, text=True)
        self.assertEqual((out.returncode, out.stdout), (0, "tui\napp\n"))

    def test_the_page_address_carries_its_marks(self):
        """--preview MARKS: the parts page beside the package's scripts, MARKS after its # (the installed parts, the
        app found on this Mac); none, none."""
        page = pathlib.Path(SRC, "install", "parts.html").as_uri()
        for marks, address in ((["tui", "found"], page + "#tui,found"), ([], page)):
            out = subprocess.run([sys.executable, "-B", parts.__file__, "--preview", *marks], capture_output=True,
                                 text=True)
            self.assertEqual((out.returncode, out.stdout.strip()), (0, address))


class Page(unittest.TestCase):
    """src/install/parts.html, the page the installer's first question opens from the package it runs."""

    def test_the_page_loads_nothing_from_outside(self):
        with open(os.path.join(SRC, "install", "parts.html"), encoding="utf-8") as f:
            self.assertNotRegex(f.read(), r"https?:|//[\w.-]+\.\w")

    def test_each_part_shows_its_picture_and_the_package_ships_it(self):
        """A picture a card names, in the package where the page is: a file git has, as herdr's marketplace, a clone
        and a zip of the repository bring only those."""
        page = os.path.join(SRC, "install", "parts.html")
        with open(page, encoding="utf-8") as f:
            cards = re.findall(r'<section class="card">(.*?)</section>', f.read(), re.S)
        pictures = [re.findall(r'<img src="([^"]+)"', card) for card in cards]
        self.assertEqual([len(found) for found in pictures], [1, 1])          # the TUI's and the Herdr app's
        shipped = subprocess.run(["git", "ls-files", "-z"], cwd=PACKAGE, capture_output=True, text=True,
                                 check=True).stdout.split("\0")
        for [rel] in pictures:
            path = os.path.normpath(os.path.join(os.path.dirname(page), rel))
            self.assertTrue(path.startswith(PACKAGE + os.sep) and os.path.isfile(path), rel)
            self.assertIn(os.path.relpath(path, PACKAGE), shipped, rel)


class AppHome(unittest.TestCase):
    def test_the_app_home_is_herdr_app_home_or_its_own(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        set_env(self, HERDR_APP_HOME=os.path.join(home, "app"))
        self.assertEqual(parts.app_home(), os.path.join(home, "app"))
        set_env(self, HERDR_APP_HOME=None, HOME=home)
        self.assertEqual(parts.app_home(), os.path.join(home, ".config", "herdr-app"))


if __name__ == "__main__":
    unittest.main()
