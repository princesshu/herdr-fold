"""Tests for the small pane scripts: pane-env.sh, cmd_keys.py (the Cmd keys an editor takes, else their own work)
and sidebar.sh / sidebar.ps1, with fakes in a temporary HOME.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from support import PWSH, stubs

HERDR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")


class PaneEnv(unittest.TestCase):
    def source(self, times, **env):
        home = tempfile.mkdtemp()
        script = os.path.join(HERDR_DIR, "pane-env.sh")
        body = "; ".join([f". {script}"] * times) + '; echo "$CLAUDE_CODE_NO_FLICKER"; echo "$PATH"'
        body += '; echo "$CLAUDE_CODE_SCROLL_SPEED"'
        out = subprocess.run(["/bin/sh", "-c", body], env={"HOME": home, "PATH": "/usr/bin:/bin", **env},
                             capture_output=True, text=True).stdout.split("\n")
        shutil.rmtree(home)
        return home, *out[:3]

    def test_claude_starts_fullscreen(self):
        self.assertEqual(self.source(1)[1], "1")

    def test_claudes_wheel_moves_as_many_lines_as_a_terminals_unless_the_user_set_it(self):
        self.assertEqual(self.source(1)[3], "3")                 # herdr's own mouse_scroll_lines
        self.assertEqual(self.source(1, CLAUDE_CODE_SCROLL_SPEED="5")[3], "5")

    def test_herdr_pbcopy_comes_first_once(self):
        home, _, path, _ = self.source(2)
        self.assertEqual(path, f"{home}/.config/herdr-fold/bin:/usr/bin:/bin")


# an agent's screen as herdr writes it: a rule round its text field, or Codex's ground; Claude's selected text, Codex's
GREY, SHADE = "\x1b[0m\x1b[38;2;136;136;136m", "\x1b[0m\x1b[48;2;45;45;54m"
RULE = f"{GREY}{'─' * 40}\x1b[0m\r"
GROUND, INVERSE = "\x1b[0m\x1b[48;2;25;76;127m", "\x1b[0m\x1b[7m"


class CmdKeys(unittest.TestCase):
    """cmd_keys.py KEY, as herdr runs it for a Cmd key: in an editor in front, its own key or nothing; elsewhere what
    the key did there. Panes: Claude (p1), a shell (p2), the sidebar (p3), Codex (p4), micro (p5), GNU nano (p6), vim
    (p7), macOS's nano, which is pico (p8)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.log = os.path.join(self.tmp, "calls")
        self.agents = os.path.join(self.tmp, "agents")
        self.report("idle")
        running = {pane: {"result": {"process_info": {"foreground_processes": [process]}}} for pane, process in (
            ("w1:p5", {"name": "/opt/homebrew/bin/micro"}), ("w1:p6", {"name": "nano", "argv0": "nano"}),
            ("w1:p7", {"name": "vim"}), ("w1:p8", {"name": "pico", "argv0": "nano"}))}    # /usr/bin/nano on a Mac
        labels = {"w1:p3": {"result": {"pane": {"pane_id": "w1:p3", "label": "sidebar"}}}}
        tab = {"result": {"tab": {"tab_id": "w1:t2", "number": 2}}}
        self.stub = os.path.join(self.tmp, "herdr")
        with open(self.stub, "w") as f:
            f.write(f"#!/bin/sh\necho \"$*\" >> {self.log}\n"
                    f"[ \"$1 $2\" = \"agent list\" ] && cat {self.agents}\n"
                    f"[ \"$*\" = \"pane read $3 --source visible --ansi\" ] && cat {self.tmp}/$3 2>/dev/null\n"
                    f"cd {self.tmp} && [ \"$1 $2\" = \"pane send-text\" ] && [ -f $3.after ] && mv $3.after $3\n"
                    f"[ \"$1 $2\" = \"tab get\" ] && echo '{json.dumps(tab)}'\n"
                    + "".join(f"[ \"$1 $2 $4\" = \"pane process-info {pane}\" ] && echo '{json.dumps(answer)}'\n"
                              for pane, answer in running.items())
                    + "".join(f"[ \"$1 $2 $3\" = \"pane get {pane}\" ] && echo '{json.dumps(answer)}'\n"
                              for pane, answer in labels.items()) + "exit 0\n")
        os.chmod(self.stub, 0o755)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def report(self, status):
        """Claude in p1 and Codex in p4, both STATUS, as herdr lists them."""
        with open(self.agents, "w") as f:
            json.dump({"result": {"agents": [{"pane_id": pane, "agent": agent, "agent_status": status}
                                             for pane, agent in (("w1:p1", "claude"), ("w1:p4", "codex"))]}}, f)

    def shows(self, pane, *rows):
        """ROWS on PANE's screen, as herdr writes them with their styles."""
        with open(os.path.join(self.tmp, pane), "w", encoding="utf-8") as f:
            f.write("\n".join(rows))

    def press(self, key, pane):
        """What the router did for KEY in PANE: herdr's calls that change something."""
        if os.path.exists(self.log):
            os.remove(self.log)                       # this call's alone
        subprocess.run(["/usr/bin/python3", os.path.join(HERDR_DIR, "cmd_keys.py"), key], timeout=10, check=True,
                       env={"HERDR_BIN_PATH": self.stub, "HERDR_ACTIVE_PANE_ID": pane, "HERDR_ACTIVE_TAB_ID": "w1:t2",
                            "PATH": "/usr/bin:/bin"})
        with open(self.log) as f:
            return [line.strip() for line in f
                    if not line.startswith(("agent list", "pane process-info", "pane get", "pane read", "tab get"))]

    def pressed(self, pane, keys):
        return {key: self.press(key, pane) for key in keys}

    def test_micro_gets_its_own_key_for_each(self):
        own = {"a": "ctrl+a", "c": "ctrl+c", "x": "ctrl+x", "z": "ctrl+z", "shift+z": "ctrl+y", "s": "ctrl+s",
               "f": "ctrl+f", "w": "ctrl+q"}
        self.assertEqual(self.pressed("w1:p5", own), {key: [f"pane send-keys w1:p5 {to}"] for key, to in own.items()})

    def test_gnu_nano_its_undo_redo_save_find_and_exit_nothing_else(self):
        own = {"z": ["alt+u"], "shift+z": ["alt+e"], "s": ["ctrl+s"], "f": ["ctrl+w"], "w": ["ctrl+x"],
               "a": [], "c": [], "x": []}
        self.assertEqual(self.pressed("w1:p6", own),
                         {key: [f"pane send-keys w1:p6 {sent}" for sent in keys] for key, keys in own.items()})

    def test_macs_nano_is_pico_with_only_what_pico_has(self):
        own = {"s": ["ctrl+o"], "f": ["ctrl+w"], "w": ["ctrl+x"], "a": [], "c": [], "x": [], "z": [], "shift+z": []}
        self.assertEqual(self.pressed("w1:p8", own),
                         {key: [f"pane send-keys w1:p8 {sent}" for sent in keys] for key, keys in own.items()})

    def test_vim_gets_none_and_its_tab_stays(self):
        # vim's keys depend on its mode; Cmd + W never closes the tab under an editor
        keys = ("a", "c", "x", "z", "shift+z", "s", "f", "w")
        self.assertEqual(self.pressed("w1:p7", keys), dict.fromkeys(keys, []))

    def test_cmd_f_opens_the_search_in_a_claude_pane_only(self):
        self.assertEqual(self.press("f", "w1:p1"), ["pane send-keys w1:p1 ctrl+o", "pane send-text w1:p1 /"])
        self.assertEqual(self.press("f", "w1:p2"), [])
        self.assertEqual(self.press("f", "w1:p4"), [])

    def test_cmd_a_selects_the_sidebar_fields_text_and_nothing_else(self):
        self.assertEqual(self.press("a", "w1:p3"), ["pane send-keys w1:p3 f8"])
        self.assertEqual(self.press("a", "w1:p2"), [])

    def test_cmd_x_deletes_what_is_selected_in_claudes_field_as_backspace_there_does(self):
        # selected it stands on a ground of its own, the cursor inverse; the rule over it bare, with the chat's title,
        # a long one from its start, or with how many rows are out of view
        for over in (RULE, f"{GREY}{'─' * 20} Paging ─\x1b[0m\r", f"{GREY} Fix the empty page past the… ─\x1b[0m\r",
                     f"{GREY}───\x1b[0m ↑ 13 more {GREY}{'─' * 20}\x1b[0m\r"):
            self.shows("w1:p1", "⏺ Done.\r", over, "  row 13\r", f"  row {GROUND}14   \x1b[0m\r",
                       f"{GROUND}  row\x1b[0m 15\r", RULE, "  Opus\r")
            self.assertEqual(self.press("x", "w1:p1"), ["pane send-keys w1:p1 backspace"], over)

    def test_cmd_x_deletes_what_is_selected_in_codexs_field(self):
        # inverse, in a field on a ground of its own, or between rules where Codex does not know the terminal's
        for over, ground in ((f"{SHADE}{' ' * 40}\x1b[0m\r", SHADE), (RULE, "\x1b[0m")):
            self.shows("w1:p4", "› an earlier prompt\r", "• Done.\r", over, f"{ground}\x1b[1m›{ground} one\x1b[0m\r",
                       f"{ground}  second {INVERSE}row\x1b[0m\r", over, "  gpt\r")
            self.assertEqual(self.press("x", "w1:p4"), ["pane send-keys w1:p4 backspace"], over)

    def test_cmd_x_first_takes_a_selection_let_go_past_claudes_field_back_into_it(self):
        # past the field Claude's Backspace takes one letter alone: the mouse's way again, no farther than the field
        inside = [f"❯\xa0\u4f60 {GROUND}beta      \x1b[0m\r", f"{GROUND}  gamma   \x1b[0m\r"]
        self.shows("w1:p1", "\r", RULE, *inside, f"{GROUND}──────\x1b[0m──────\r", "  Opus\r")
        self.shows("w1:p1.after", "\r", RULE, *inside, RULE, "  Opus\r")
        self.assertEqual(self.press("x", "w1:p1"), [
            "pane send-text w1:p1 \x1b[<0;6;3M\x1b[<32;10;4M\x1b[<0;10;4m", "pane send-keys w1:p1 backspace"])

    def test_cmd_x_leaves_the_sign_before_a_whole_row_out_of_what_is_copied(self):
        self.shows("w1:p1", RULE, f"{GROUND}❯\xa0alpha\x1b[0m\r", RULE)
        self.shows("w1:p1.after", RULE, f"❯\xa0{GROUND}alpha\x1b[0m\r", RULE)
        self.assertEqual(self.press("x", "w1:p1"), [
            "pane send-text w1:p1 \x1b[<0;3;2M\x1b[<32;7;2M\x1b[<0;7;2m", "pane send-keys w1:p1 backspace"])

    def test_cmd_x_deletes_nothing_that_could_not_be_taken_back(self):
        self.shows("w1:p1", "\r", RULE, f"❯\xa0{GROUND}beta\x1b[0m\r", f"{GROUND}──\x1b[0m──────\r", "  Opus\r")
        self.assertNotIn("pane send-keys w1:p1 backspace", self.press("x", "w1:p1"))

    def test_cmd_x_deletes_nothing_when_nothing_is_selected_in_the_field(self):
        # a Backspace would take the last letter typed: selected in an answer, down into the field from one, or only
        # the cursor or the field's sign; nor while the agent asks, its field away
        field = f"❯\xa0alpha{INVERSE} \x1b[0m\r"
        self.shows("w1:p2", RULE, f"{GROUND}a shell's{INVERSE}\x1b[0m\r", RULE)
        self.shows("w1:p4", "› asked\r", f"{INVERSE}Done\x1b[0m.\r", RULE, "› alpha\r", RULE)
        for rows in ((f"⏺ {GROUND}Done\x1b[0m.\r", RULE, field, RULE, f"  {GROUND}Opus\x1b[0m\r"),
                     (f"⏺ {GROUND}Done.\x1b[0m\r", f"{GROUND}{'─' * 9}\x1b[0m\r", f"{GROUND}❯\xa0al\x1b[0mpha\r", RULE),
                     (RULE, f"{GROUND}❯\x1b[0m\xa0alpha\r", RULE)):
            self.shows("w1:p1", *rows)
            for pane in ("w1:p1", "w1:p2", "w1:p4"):
                self.assertEqual(self.press("x", pane), [f"pane send-keys {pane} super+x"])
        self.report("blocked")
        self.shows("w1:p1", RULE, f"❯\xa0{GROUND}beta\x1b[0m\r", RULE)
        self.assertEqual(self.press("x", "w1:p1"), ["pane send-keys w1:p1 super+x"])

    def test_elsewhere_copy_cut_and_save_go_on_to_the_pane_undo_does_nothing(self):
        # as herdr passed Cmd + C (nothing selected), Cmd + X and Cmd + S on; Cmd + Z was Ghostty's undo alone
        for pane in ("w1:p1", "w1:p2", "w1:p3"):
            self.assertEqual(self.pressed(pane, ("c", "x", "s", "z", "shift+z")),
                             {"c": [f"pane send-keys {pane} super+c"], "x": [f"pane send-keys {pane} super+x"],
                              "s": [f"pane send-keys {pane} super+s"], "z": [], "shift+z": []})

    def test_cmd_w_closes_the_tab_outside_an_editor(self):
        self.assertEqual(self.press("w", "w1:p2"), ["tab close w1:t2"])


FAKE_SIDEBAR = "import sys\nprint('FOLDER=' + sys.argv[1])\nprint('CACHE=' + str(sys.dont_write_bytecode))\n"


class Launcher:
    """A sidebar launcher starts the plugin's sidebar.py in the folder it is given (the pane's by default), without
    leaving Python caches next to the plugin."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        plugin = os.path.join(self.home, ".config", "herdr-fold", "plugins", "sidebar")
        os.makedirs(plugin)
        with open(os.path.join(plugin, "sidebar.py"), "w") as f:
            f.write(FAKE_SIDEBAR)
        self.folder = os.path.join(self.tmp, "project")
        os.makedirs(self.folder)

    def test_starts_the_sidebar_in_the_folder_it_is_given(self):
        out = self.launch(self.folder)
        self.assertIn("FOLDER=" + self.folder, out)
        self.assertIn("CACHE=True", out)

    def test_defaults_to_the_panes_folder(self):
        self.assertIn("FOLDER=" + os.path.realpath(self.folder), self.launch(None, cwd=self.folder))


class SidebarLauncher(Launcher, unittest.TestCase):
    def launch(self, folder, cwd=None, script=None, path="/usr/bin:/bin"):
        argv = ["/bin/bash", script or os.path.join(HERDR_DIR, "sidebar.sh")] + ([folder] if folder else [])
        done = subprocess.run(argv, env={"HOME": self.home, "PATH": path}, cwd=cwd or self.tmp,
                              capture_output=True, text=True, timeout=30)
        return done.stdout + done.stderr

    def without_the_system_python(self):
        """The launcher as on a machine without /usr/bin/python3 (a Linux without it, say): a copy that looks for it
        at a path that does not exist."""
        with open(os.path.join(HERDR_DIR, "sidebar.sh")) as f:
            source = f.read()
        self.assertIn("py=/usr/bin/python3", source)
        script = os.path.join(self.tmp, "sidebar.sh")
        with open(script, "w") as f:
            f.write(source.replace("py=/usr/bin/python3", f"py={self.tmp}/none/python3"))
        return script

    def test_a_python3_on_the_path_stands_in_for_the_system_one(self):
        bin_dir = stubs(os.path.join(self.tmp, "bin"), {"python3": '#!/bin/sh\nexec /usr/bin/python3 "$@"\n'})
        out = self.launch(self.folder, script=self.without_the_system_python(), path=f"{bin_dir}:/bin")
        self.assertIn("FOLDER=" + self.folder, out)

    def test_says_what_is_missing_without_python3(self):
        out = self.launch(self.folder, script=self.without_the_system_python(), path="/bin")
        self.assertIn("The sidebar needs Python 3.9 or newer (python3).", out)
        self.assertNotIn("FOLDER=", out)


@unittest.skipUnless(PWSH, "no PowerShell (pwsh) on this machine")
class WindowsSidebarLauncher(Launcher, unittest.TestCase):
    def setUp(self):
        super().setUp()
        # the launcher sits in ~/.config/herdr-fold, next to plugins/: it finds the plugin from its own folder
        for name in ("sidebar.ps1", "python.ps1"):                         # as the machine gets them
            shutil.copy(os.path.join(HERDR_DIR, name), os.path.join(self.home, ".config", "herdr-fold"))
        self.bin = stubs(os.path.join(self.tmp, "bin"), {"python": '#!/bin/sh\nexec /usr/bin/python3 "$@"\n'})

    def launch(self, folder, cwd=None, path=None, local_app_data=None):
        script = os.path.join(self.home, ".config", "herdr-fold", "sidebar.ps1")
        argv = [PWSH, "-NoProfile", "-File", script] + ([folder] if folder else [])
        env = {"HOME": self.home, "PATH": path or f"{self.bin}:/usr/bin:/bin",
               **({"LOCALAPPDATA": local_app_data} if local_app_data else {})}
        done = subprocess.run(argv, env=env, cwd=cwd or self.tmp, capture_output=True, text=True, timeout=60)
        return done.stdout + done.stderr

    def test_the_store_alias_is_passed_over_for_the_real_python(self):
        # Windows' "python" in WindowsApps only offers the Store; a python.org install for the user is the real one
        store = stubs(os.path.join(self.tmp, "WindowsApps"), {"python": "#!/bin/sh\necho STORE\n"})
        local = os.path.join(self.tmp, "AppData", "Local")
        stubs(os.path.join(local, "Programs", "Python", "Python312"),
              {"python.exe": '#!/bin/sh\nexec /usr/bin/python3 "$@"\n'})
        out = self.launch(self.folder, path=f"{store}:/bin", local_app_data=local)
        self.assertIn("FOLDER=" + self.folder, out)
        self.assertNotIn("STORE", out)

    def test_says_what_is_missing_without_python(self):
        self.assertIn("The sidebar needs Python 3.9 or newer", self.launch(self.folder, path="/bin"))


@unittest.skipUnless(PWSH, "no PowerShell (pwsh) on this machine")
class WindowsPython(unittest.TestCase):
    """python.ps1: the real Python's path on a Windows machine, which its sidebar, prepare script and the Herdr app mod
    take; the Store's alias in WindowsApps is passed over."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.local = os.path.join(self.tmp, "AppData", "Local")

    def find(self, path):
        done = subprocess.run([PWSH, "-NoProfile", "-File", os.path.join(HERDR_DIR, "python.ps1")], capture_output=True,
                              text=True, timeout=60, env={"PATH": path, "LOCALAPPDATA": self.local, "HOME": self.tmp})
        return done.returncode, done.stdout.strip()

    def test_the_python_on_the_path_unless_it_is_the_stores_alias(self):
        real = stubs(os.path.join(self.tmp, "Python"), {"python": "#!/bin/sh\n"})
        self.assertEqual(self.find(f"{real}:/bin"), (0, os.path.join(real, "python")))
        store = stubs(os.path.join(self.tmp, "WindowsApps"), {"python": "#!/bin/sh\n"})
        installed = stubs(os.path.join(self.local, "Programs", "Python", "Python312"), {"python.exe": "#!/bin/sh\n"})
        self.assertEqual(self.find(f"{store}:/bin"), (0, os.path.join(installed, "python.exe")))

    def test_nothing_without_a_python(self):
        self.assertEqual(self.find("/bin"), (1, ""))


if __name__ == "__main__":
    unittest.main()
