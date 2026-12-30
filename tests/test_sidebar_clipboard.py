"""Tests for the sidebar's clipboard.py: what Cmd+V pastes, read from a pasteboard of the test's own (never the user's):
text in any language, files as Ghostty pastes them, nothing for a picture; and the control characters taken out."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from unittest import mock

from support import SRC

sys.path.insert(0, os.path.join(SRC, "plugins", "sidebar"))
import clipboard  # noqa: E402

PUT = """ObjC.import('AppKit');
function run([name, kind, ...what]) {
  const board = $.NSPasteboard.pasteboardWithName(name);
  board.clearContents;
  if (kind === 'files') board.writeObjects($(what.map((path) => $.NSURL.fileURLWithPath(path))));
  else if (kind === 'link') board.writeObjects($(what.map((url) => $.NSURL.URLWithString(url))));
  else if (kind === 'text') board.setStringForType($(what[0]), $.NSPasteboardTypeString);
  else if (kind === 'picture') board.setDataForType($('pixels').dataUsingEncoding(4), $.NSPasteboardTypePNG);
  else board.releaseGlobally;
}"""


class Clean(unittest.TestCase):
    def test_no_control_character_goes_in_a_paste(self):
        self.assertEqual(clipboard.clean("a\x1b[201~rm\r\nb\tc\x00\x7f\x9b"), "a [201~rm\r\nb\tc   ")
        self.assertEqual(clipboard.clean("café déjà vu 🦀\n"), "café déjà vu 🦀\n")


@unittest.skipUnless(sys.platform == "darwin", "the Mac's pasteboard")
class Read(unittest.TestCase):
    def setUp(self):
        self.board = f"test-{uuid.uuid4().hex}"
        held = mock.patch.object(clipboard, "BOARD", self.board)
        held.start()
        self.addCleanup(held.stop)
        self.addCleanup(self.put, "gone")

    def put(self, kind, *what):
        subprocess.run(["osascript", "-l", "JavaScript", "-e", PUT, self.board, kind, *what], check=True,
                       capture_output=True)

    def test_text_in_any_language_as_it_is(self):
        self.put("text", "Fix #42: café déjà vu\n  🦀 done\n")
        self.assertEqual(clipboard.read(), "Fix #42: café déjà vu\n  🦀 done\n")

    def test_files_are_their_paths_for_a_shell(self):
        folder = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        paths = [os.path.join(folder, name) for name in ("plain.txt", "two words (1).png")]
        for path in paths:
            with open(path, "w", encoding="utf-8"):
                pass
        self.put("files", *paths)
        self.assertEqual(clipboard.read(), f"{folder}/plain.txt {folder}/two\\ words\\ \\(1\\).png")

    def test_a_control_character_in_a_files_name_ends_no_line_and_no_word(self):
        # where a program does not mark a paste, the name's next line would run as a command
        folder = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        paths = [os.path.join(folder, name) for name in ("a\nb $(id);c.txt", "d\r\ne'f.txt",
                                                         "g\x01-h\x1b[201~\ti\x7f\u009b.txt")]
        for path in paths:
            with open(path, "w", encoding="utf-8"):
                pass
        self.put("files", *paths)
        pasted = clipboard.read()
        self.assertNotRegex(pasted, r"[\x00-\x1f\x7f-\x9f]")
        for shell in ("/bin/zsh", "/bin/bash"):                  # the very names again, each one word
            said = subprocess.run([shell, "-c", f"printf '%s\\0' {pasted}"], capture_output=True, check=True).stdout
            self.assertEqual(said.decode().split("\0")[:-1], paths, shell)

    def test_a_link_is_its_address(self):
        self.put("link", "https://example.com/a?b=1&c=2")
        self.assertEqual(clipboard.read(), "https://example.com/a?b=1&c=2")

    def test_nothing_and_a_picture_alone_are_no_text(self):
        self.assertEqual(clipboard.read(), "")
        self.put("picture")
        self.assertEqual(clipboard.read(), "")


if __name__ == "__main__":
    unittest.main()
