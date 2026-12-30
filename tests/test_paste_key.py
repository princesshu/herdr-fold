"""Tests for paste_key.py: Ghostty's Cmd+V herdr's key and Cmd+Shift+V its own paste, in a file of their own while it
asks, both configs have the key and no machine is saved; the signal only to a Ghostty that takes it. The package's own
configs in a home of the test's."""
import contextlib
import io
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from support import PACKAGE, set_attrs, set_env

import fold_spaces
import herdr_config
import locks
import paste
import paste_key


def package(name):
    with open(os.path.join(PACKAGE, "config", name, "config" + ".toml" * (name == "herdr")), encoding="utf-8") as f:
        return f.read()


class Keys(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home)
        set_env(self, HOME=self.home)
        for name in ("ghostty", "herdr"):
            self.write(name, package(name))
        self.told = []
        set_attrs(self, paste_key, reload=lambda: self.told.append(self.there()) or True)

    def write(self, name, text):
        path = os.path.join(self.home, ".config", name, "config" + ".toml" * (name == "herdr"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def there(self):
        return os.path.exists(os.path.expanduser(paste.KEYS))

    @unittest.skipUnless(sys.platform == "darwin", "Ghostty's keys are the Mac's")
    def test_wanted_while_it_asks_no_machine_is_saved_and_both_configs_have_the_key(self):
        self.assertTrue(paste_key.wanted([]))
        self.assertFalse(paste_key.wanted([{"label": "vps-edge"}]))
        locks.ask(False)
        self.assertFalse(paste_key.wanted([]))
        locks.ask(True)
        self.write("herdr", herdr_config.add(package("herdr"), "[keys]\nprefix = \"ctrl+b\"\n")[0])
        self.assertTrue(paste_key.wanted([]))                       # added to a config of theirs
        for name, theirs in (("herdr", package("herdr").replace('"prefix+alt+v"', '"prefix+v"')),
                             ("herdr", re.sub(r"^", "# ", package("herdr"), flags=re.M)),
                             ("ghostty", "theme = mine\n")):
            with self.subTest(name + theirs[:20]):
                self.write(name, theirs)
                self.assertFalse(paste_key.wanted([]))
                self.write(name, package(name))

    def test_the_file_comes_and_goes_and_ghostty_reads_it_only_once_it_changed(self):
        for on in (False, True, True, False, False):
            self.assertFalse(paste_key.settle(on))
            self.assertEqual(self.there(), on)
        self.assertEqual(self.told, [True, False])
        set_attrs(self, paste_key, reload=lambda: False)
        self.assertTrue(paste_key.settle(True))                     # one runs that cannot be told
        with open(os.path.expanduser(paste.KEYS), encoding="utf-8") as f:
            self.assertEqual(f.read().splitlines()[1:], ["keybind = super+v=text:\\x02\\x1bv",
                                                         "keybind = super+shift+v=paste_from_clipboard"])

    def test_a_machine_saved_or_herdr_fold_off_gives_ghostty_its_paste_back(self):
        said = []
        set_attrs(self, paste_key, wanted=lambda machines: not machines, settle=said.append)
        set_attrs(self, fold_spaces, changed=lambda *_: False, machines=lambda: self.saved)
        for self.saved, how in (([], "settle"), ([{"label": "vps-edge"}], "settle"), ([], "off")):
            fold_spaces.main([how])
        self.assertEqual(said, [True, False, False])

    def test_the_settler_says_when_a_ghostty_has_yet_to_read_its_config_again(self):
        set_attrs(self, paste_key, settle=lambda on: self.late)
        set_attrs(self, fold_spaces, changed=lambda *_: False, machines=lambda: [])
        for self.late, how, said in ((True, "settle", "late\n"), (False, "settle", ""), (True, "off", "")):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                fold_spaces.main([how])
            self.assertEqual(out.getvalue(), said)


@unittest.skipUnless(sys.platform == "darwin", "macOS keeps what a process does with a signal so")
class Reload(unittest.TestCase):
    def child(self, code):
        """A process that ran CODE and waits."""
        child = subprocess.Popen([sys.executable, "-c", f"import signal; {code}; print(flush=True); signal.pause()"],
                                 stdout=subprocess.PIPE)
        self.addCleanup(lambda: (child.kill(), child.wait(), child.stdout.close()))
        child.stdout.readline()
        return child.pid

    def test_only_a_process_that_takes_the_signal_handles_it(self):
        for code, takes in (("pass", False), ("signal.signal(signal.SIGUSR2, lambda *_: None)", True),
                            ("signal.signal(signal.SIGUSR2, signal.SIG_IGN)", True),
                            ("signal.signal(signal.SIGUSR1, lambda *_: None)", False)):
            with self.subTest(code):
                self.assertEqual(paste_key.handles(self.child(code), signal.SIGUSR2), takes)

    def test_an_older_ghostty_is_left_alone_and_none_is_told_of_another_homes_config(self):
        listed = "  11 /Applications/Ghostty.app/Contents/MacOS/ghostty\n  12 /opt/ghostty\n 13 /bin/zsh\n"
        with mock.patch.object(paste_key.subprocess, "run", return_value=mock.Mock(stdout=listed)), \
                mock.patch.object(paste_key.os, "kill") as told:
            for new, all_told in (((11, 12), True), ((12,), False)):
                with mock.patch.object(paste_key, "handles", lambda pid, _number: pid in new):
                    self.assertEqual(paste_key.reload(), all_told)
                self.assertEqual([call.args[0] for call in told.call_args_list], list(new))
                told.reset_mock()
            set_env(self, HOME=tempfile.gettempdir())
            self.assertTrue(paste_key.reload())
            told.assert_not_called()


if __name__ == "__main__":
    unittest.main()
