"""Tests for lib/herdr_app.py, which sets up herdr-fold in the Herdr app for install.sh: the mod, the layout and the
keys go into the app's home and come off again, and nothing of the person's own is changed."""
import functools
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from unittest import mock

from support import PACKAGE, set_env

sys.path.insert(0, os.path.join(PACKAGE, "lib"))
import herdr_app  # noqa: E402

MOD = os.path.join(PACKAGE, "app", "mods", "herdr-fold")


def read(path):
    with open(path, "rb") as f:
        return f.read()


def keys(home):
    with open(os.path.join(home, "keys.json"), encoding="utf-8") as f:
        return json.load(f)


def shared(home):
    with open(os.path.join(home, "shared.json"), encoding="utf-8") as f:
        return json.load(f)


# the app's own keys as its first start writes them: an invented one, and the paste that gives way to herdr-fold's
OWN = {"global": {"cmd-t": "tab.new"}, "terminal": {"cmd-v": "terminal.paste"}}
WITH_PASTE = {"cmd-t": "tab.new", "cmd-v": "terminal.paste"}       # its global section with herdr-fold in


class Install(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        self.home, self.state = os.path.join(tmp, "app"), os.path.join(tmp, "state")
        os.makedirs(self.home)
        self.started()

    def write(self, rel, text):
        path = os.path.join(self.home, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def started(self):
        """The app as its first start leaves it: its own keys.json."""
        self.write("keys.json", json.dumps(OWN))

    def test_install_puts_the_mod_the_layout_and_the_keys(self):
        self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state), 0)
        for root, _dirs, files in os.walk(MOD):
            for rel in (os.path.relpath(os.path.join(root, name), MOD) for name in files):
                self.assertEqual(read(os.path.join(self.home, "mods", "herdr-fold", rel)), read(os.path.join(MOD, rel)))
        themes = os.path.join(PACKAGE, "app", "themes")
        for rel in [("layouts", "herdr-fold.json")] + [("themes", name) for name in os.listdir(themes)]:
            self.assertEqual(read(os.path.join(self.home, *rel)), read(os.path.join(PACKAGE, "app", *rel)))
        with open(os.path.join(PACKAGE, "app", "keys.json"), encoding="utf-8") as f:
            self.assertEqual(keys(self.home), {**json.load(f), "global": WITH_PASTE})

    def test_an_app_never_started_gets_no_keys_file_its_first_start_would_take_for_the_persons(self):
        os.remove(os.path.join(self.home, "keys.json"))
        self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state), 5)
        self.assertFalse(os.path.exists(os.path.join(self.home, "keys.json")))
        self.assertFalse(os.path.exists(os.path.join(self.state, "app-keys.json")))
        self.assertTrue(os.path.isfile(os.path.join(self.home, "mods", "herdr-fold", "main.js")))

    def test_its_keys_join_the_apps_own_once_its_first_start_wrote_them(self):
        os.remove(os.path.join(self.home, "keys.json"))
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(herdr_app.first_keys(PACKAGE, self.home, self.state, seconds=0), 5)
        self.write("keys.json", "{")                                            # its first start, writing
        timer = threading.Timer(0.3, self.started)
        timer.start()
        self.addCleanup(timer.cancel)
        self.assertEqual(herdr_app.first_keys(PACKAGE, self.home, self.state, seconds=5), 0)
        self.assertEqual(keys(self.home)["global"], WITH_PASTE)
        self.assertEqual(keys(self.home)["layout:herdr-fold"]["cmd-shift-g"], "herdr-fold.changes")

    def broken(self, own=None):
        """keys.json as an earlier installer made it before the app's first start: herdr-fold's sections alone (its
        terminal key among them), and OWN, the person's own sections."""
        old = {"layout:herdr-fold": {"cmd-shift-g": "herdr-fold.changes"},
               "terminal": {"shift-enter": "send:\u001b\r"}, **(own or {})}
        self.write("keys.json", json.dumps(old))
        return old

    def first_start(self):
        """The app's first start, after the file went aside: its own keys."""
        self.write("keys.json", json.dumps({"global": {"cmd-q": "app.quit"}, "terminal": {"cmd-c": "terminal.copy"}}))

    def test_a_keys_file_without_the_apps_own_keys_goes_aside_and_the_app_writes_its_own(self):
        self.broken()
        self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state), 5)
        self.assertEqual([name for name in os.listdir(self.home) if name.startswith("keys.json")], [])
        self.first_start()
        kept, changed = [], os.path.join(self.state, "changed-20261208-120000")
        self.assertEqual(herdr_app.first_keys(PACKAGE, self.home, self.state, changed, kept.append, seconds=0), 0)
        installed = keys(self.home)
        self.assertEqual(installed["global"], {"cmd-q": "app.quit", "cmd-v": "terminal.paste"})
        self.assertEqual(installed["terminal"], {"cmd-c": "terminal.copy", "cmd-shift-v": "terminal.paste",
                                                 "shift-enter": "send:\u001b\r"})
        self.assertEqual(installed["layout:herdr-fold"], herdr_app.package_keys(PACKAGE)["layout:herdr-fold"])
        # nothing of the person's was in it: nothing kept, nothing left
        self.assertEqual((kept, os.path.exists(changed)), ([], False))
        self.assertEqual(sorted(os.listdir(self.state)), ["app-keys.json", "app-themes.json"])
        self.assertEqual([name for name in os.listdir(self.home) if name.startswith("keys.json")], ["keys.json"])
        self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state), 0)          # set aside once only

    def test_the_persons_own_keys_in_it_come_back_and_the_file_is_kept_as_a_changed_one(self):
        old = self.broken({"layout:mine": {"cmd-j": "space.next"}})
        herdr_app.install(PACKAGE, self.home, self.state)
        self.first_start()
        kept, changed = [], os.path.join(self.state, "changed-20261208-120000")
        herdr_app.first_keys(PACKAGE, self.home, self.state, changed, kept.append, seconds=0)
        self.assertEqual(keys(self.home)["layout:mine"], {"cmd-j": "space.next"})
        self.assertEqual(kept, [os.path.join(changed, "keys.json")])        # the app's home outside this test's home
        self.assertEqual(json.loads(read(kept[0])), old)
        self.assertNotIn("app-keys-aside.json", os.listdir(self.state))

    def test_uninstall_leaves_no_file_set_aside(self):
        self.broken({"layout:mine": {"cmd-j": "space.next"}})
        herdr_app.install(PACKAGE, self.home, self.state)                   # the app never opened since
        kept, changed = [], os.path.join(self.state, "changed-20261208-120000")
        herdr_app.uninstall(PACKAGE, self.home, self.state, changed=changed, say=kept.append)
        self.assertEqual(kept, [os.path.join(changed, "keys.json")])
        self.assertNotIn("app-keys-aside.json", os.listdir(self.state))

    def test_a_keys_file_with_the_apps_own_keys_is_never_set_aside(self):
        for theirs in ({"global": {"cmd-q": "app.quit"}}, {"terminal": {"ctrl-x": "send:\u0018"}}):
            self.write("keys.json", json.dumps({**theirs, "layout:herdr-fold": {"cmd-shift-g": "herdr-fold.changes"}}))
            self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state), 0)
            for section, bound in theirs.items():
                self.assertEqual({key: keys(self.home)[section][key] for key in bound}, bound)
        self.assertNotIn("app-keys-aside.json", os.listdir(self.state))

    def layout_theme(self):
        with open(os.path.join(self.home, "layouts", "herdr-fold.json"), encoding="utf-8") as f:
            return json.load(f)["theme"]

    def test_the_layout_takes_the_theme_chosen(self):
        self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state, theme="nord"), 0)
        self.assertEqual(self.layout_theme(), "herdr-fold-nord")
        herdr_app.install(PACKAGE, self.home, self.state, theme="9")                 # by its number, as asked
        self.assertEqual(self.layout_theme(), "herdr-fold-dracula")

    def test_an_update_keeps_the_theme_in_the_layout(self):
        herdr_app.install(PACKAGE, self.home, self.state, theme="nord")
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(self.layout_theme(), "herdr-fold-nord")

    def test_an_earlier_copy_is_replaced_whole(self):
        self.write("mods/herdr-fold/mod.json", '{ "place": "none", "title": "herdr-fold" }\n')
        self.write("mods/herdr-fold/old.js", "// an earlier version's\n")
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(sorted(os.listdir(os.path.join(self.home, "mods", "herdr-fold"))), sorted(os.listdir(MOD)))

    def test_a_folder_of_that_name_not_herdr_folds_stays(self):
        self.write("mods/herdr-fold/main.js", "// someone's own\n")
        out = subprocess.run([sys.executable, "-I", herdr_app.__file__, "install", PACKAGE], capture_output=True,
                             env={"HERDR_APP_HOME": self.home, "HOME": self.home, "PATH": "/usr/bin:/bin"})
        self.assertEqual(out.returncode, 4)
        self.assertEqual(os.listdir(os.path.join(self.home, "mods", "herdr-fold")), ["main.js"])
        self.assertFalse(os.path.exists(os.path.join(self.home, "layouts", "herdr-fold.json")))

    def test_the_persons_other_keys_stay(self):
        self.write("keys.json", json.dumps({**OWN, "layout:herdr-fold": {"cmd-k": "x.y"}}))
        herdr_app.install(PACKAGE, self.home, self.state)
        installed = keys(self.home)
        self.assertEqual(installed["global"], WITH_PASTE)
        self.assertEqual(installed["layout:herdr-fold"]["cmd-k"], "x.y")
        self.assertEqual(installed["layout:herdr-fold"]["cmd-shift-g"], "herdr-fold.changes")
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(keys(self.home), {**OWN, "layout:herdr-fold": {"cmd-k": "x.y"}})

    def test_an_emptied_section_goes(self):
        herdr_app.install(PACKAGE, self.home, self.state)
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(keys(self.home), OWN)

    def test_unreadable_keys_are_left_alone(self):
        self.write("keys.json", "{")
        self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state), 3)
        self.assertEqual(read(os.path.join(self.home, "keys.json")), b"{")
        self.assertTrue(os.path.isfile(os.path.join(self.home, "mods", "herdr-fold", "main.js")))
        self.assertTrue(os.path.isfile(os.path.join(self.home, "layouts", "herdr-fold.json")))

    def test_uninstall_takes_off_what_install_put(self):
        self.write("mods/other/main.js", "// another mod\n")
        self.write("layouts/mine.json", "{}\n")
        self.write("themes/mine.json", "{}\n")
        herdr_app.install(PACKAGE, self.home, self.state)
        self.write("herdr-fold-pictures/0123456789ab.png", "a picture the preview tab drew")
        self.write("data/herdr-fold/store.json", "{}\n")                    # the app's data of each mod it ran
        self.write("data/other/store.json", "{}\n")
        self.write("layouts/.state/herdr-fold.json", "{}\n")                # the app's state of each layout shown
        self.write("layouts/.state/mine.json", "{}\n")
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(sorted(os.listdir(os.path.join(self.home, "mods"))), ["other"])
        self.assertFalse(os.path.exists(os.path.join(self.home, "herdr-fold-pictures")))
        self.assertEqual(os.listdir(os.path.join(self.home, "data")), ["other"])
        self.assertEqual(os.listdir(os.path.join(self.home, "layouts", ".state")), ["mine.json"])
        self.assertEqual(sorted(os.listdir(os.path.join(self.home, "layouts"))), [".state", "mine.json"])
        self.assertEqual(os.listdir(os.path.join(self.home, "themes")), ["mine.json"])

    def test_uninstall_takes_the_apps_storage_of_the_mod_off(self):
        set_env(self, HOME=self.home)
        herdr_app.install(PACKAGE, self.home, self.state)
        mod = herdr_app.storage(os.path.join(self.home, "mods", "herdr-fold"))
        other = os.path.join(os.path.dirname(mod), "other-0123456789abcdef")
        for made in (mod, other):
            os.makedirs(made)
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(os.listdir(os.path.dirname(mod)), ["other-0123456789abcdef"])

    def test_the_storage_is_named_by_the_real_path(self):
        # test_app.py checks the name against the folder the app itself makes
        set_env(self, HOME=self.home)
        linked = os.path.join(self.home, "linked")
        os.symlink(self.home, linked)
        named = herdr_app.storage(os.path.join(self.home, "mod"))
        self.assertEqual(herdr_app.storage(os.path.join(linked, "mod")), named)
        self.assertEqual(os.path.dirname(named),
                         os.path.join(self.home, "Library", "Application Support", "gpui-shell", "apps"))
        self.assertRegex(os.path.basename(named), r"^mod-[0-9a-f]{16}$")

    def test_the_apps_own_shared_values_stay_as_they_are(self):
        text = json.dumps({"workspace.panels": []})
        self.write("shared.json", text)
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(read(os.path.join(self.home, "shared.json")), text.encode())

    def test_a_theme_an_earlier_version_brought_goes(self):
        self.write("themes/herdr-fold-gone.json", "{}\n")
        self.write("themes/mine.json", "{}\n")
        os.makedirs(self.state)
        with open(os.path.join(self.state, "app-themes.json"), "w", encoding="utf-8") as f:
            json.dump(["themes/herdr-fold-gone.json"], f)                    # as that version recorded it
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(sorted(os.listdir(os.path.join(self.home, "themes"))),
                         sorted(os.listdir(os.path.join(PACKAGE, "app", "themes")) + ["mine.json"]))
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(os.listdir(os.path.join(self.home, "themes")), ["mine.json"])

    def test_a_persons_own_theme_named_like_herdr_folds_stays(self):
        self.write("themes/herdr-fold-nord-mine.json", "{}\n")                # a copy made to change it
        herdr_app.install(PACKAGE, self.home, self.state)
        herdr_app.install(PACKAGE, self.home, self.state)                     # an update
        self.assertTrue(os.path.isfile(os.path.join(self.home, "themes", "herdr-fold-nord-mine.json")))
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(os.listdir(os.path.join(self.home, "themes")), ["herdr-fold-nord-mine.json"])

    def test_install_records_the_keys_it_put(self):
        herdr_app.install(PACKAGE, self.home, self.state)
        with open(os.path.join(self.state, "app-keys.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), herdr_app.package_keys(PACKAGE))
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertFalse(os.path.exists(os.path.join(self.state, "app-keys.json")))

    def test_a_key_an_earlier_version_put_goes_one_rebound_since_stays(self):
        earlier = {"layout:herdr-fold": {"cmd-shift-x": "herdr-fold.gone", "cmd-shift-y": "herdr-fold.gone-too"},
                   "global": {"cmd-shift-z": "herdr-fold.moved"}}
        os.makedirs(self.state)
        with open(os.path.join(self.state, "app-keys.json"), "w", encoding="utf-8") as f:
            json.dump(earlier, f)
        self.write("keys.json", json.dumps({**earlier, "terminal": {"cmd-c": "terminal.copy"}, "layout:herdr-fold": {
            "cmd-shift-x": "herdr-fold.gone", "cmd-shift-y": "x.mine", "cmd-k": "herdr-fold.issues"}}))
        herdr_app.install(PACKAGE, self.home, self.state)
        installed = keys(self.home)
        self.assertEqual(installed["global"], {"cmd-v": "terminal.paste"})
        self.assertNotIn("cmd-shift-x", installed["layout:herdr-fold"])
        self.assertEqual(installed["layout:herdr-fold"]["cmd-shift-y"], "x.mine")
        self.assertEqual(installed["layout:herdr-fold"]["cmd-k"], "herdr-fold.issues")

    def test_the_apps_own_paste_key_gives_way_while_herdr_fold_is_in_and_comes_back(self):
        own = {"global": {"cmd-q": "app.quit"}, "terminal": {"cmd-c": "terminal.copy", "cmd-v": "terminal.paste"}}
        self.write("keys.json", json.dumps(own))
        for _ in range(2):                                                     # an install, then an update
            herdr_app.install(PACKAGE, self.home, self.state)
            installed = keys(self.home)
            self.assertNotIn("cmd-v", installed["terminal"])                   # it would win over the layout's
            self.assertEqual((installed["global"]["cmd-v"], installed["layout:herdr-fold"]["cmd-v"],
                              installed["terminal"]["cmd-shift-v"]),
                             ("terminal.paste", "herdr-fold.paste", "terminal.paste"))
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(keys(self.home), own)

    def test_a_paste_key_of_the_persons_own_stays_theirs(self):
        own = {"terminal": {"cmd-c": "terminal.copy", "cmd-v": "mine.paste"}}
        self.write("keys.json", json.dumps(own))
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(keys(self.home)["terminal"]["cmd-v"], "mine.paste")
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(keys(self.home), own)

    def test_uninstall_takes_an_earlier_versions_keys_off(self):
        herdr_app.install(PACKAGE, self.home, self.state)
        earlier = {"layout:herdr-fold": {"cmd-shift-x": "herdr-fold.gone"}}
        with open(os.path.join(self.state, "app-keys.json"), "w", encoding="utf-8") as f:
            json.dump(earlier, f)
        self.write("keys.json", json.dumps(herdr_app.merge_keys(keys(self.home), earlier)))
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(keys(self.home), OWN)

    def test_shared_values_the_mod_no_longer_names_go(self):
        self.write("shared.json", json.dumps({"herdr-fold.graph_folded": True, "herdr-fold.view": "changes",
                                              "herdr-fold.panel-width": 420, "sidebar.width": 268}))
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(shared(self.home), {"herdr-fold.panel-width": 420, "sidebar.width": 268,
                                             **herdr_app.WELCOMED, **herdr_app.SHOWN})

    def test_a_first_install_shows_the_layout_at_the_apps_next_start_and_its_welcome_is_seen(self):
        # the app's welcome's Choose your panels offers its own layout's Files and Changes, which herdr-fold's lacks
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(shared(self.home), {"frame.welcomed": "skipped", "layout": "herdr-fold"})

    def test_an_update_keeps_the_layout_shown_and_what_the_welcome_was_told(self):
        herdr_app.install(PACKAGE, self.home, self.state)
        chosen = {"frame.welcomed": "finished", "workspace.panels": ["files"], "layout": "main"}
        self.write("shared.json", json.dumps(chosen))
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(shared(self.home), chosen)

    def test_uninstall_leaves_the_app_its_own_layout(self):
        herdr_app.install(PACKAGE, self.home, self.state)
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(shared(self.home), {"frame.welcomed": "skipped"})

    def test_uninstall_takes_herdr_folds_shared_values_off(self):
        self.write("shared.json", json.dumps({"herdr-fold.view": "changes", "herdr-fold.waits": {},
                                              "frame.welcomed": True}))
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(shared(self.home), {"frame.welcomed": True})

    def test_a_running_apps_shared_values_are_left_to_it(self):
        """A running app holds them and writes them all back on its next change: a file written meanwhile is lost."""
        text = json.dumps({"herdr-fold.graph_folded": True, "herdr-fold.view": "changes"})
        self.write("shared.json", text)
        herdr_app.install(PACKAGE, self.home, self.state, app_running=True)
        herdr_app.uninstall(PACKAGE, self.home, self.state, app_running=True)
        self.assertEqual(read(os.path.join(self.home, "shared.json")), text.encode())

    def old_state(self):
        """The app's state of the layout as the one panel stack left it: Changes chosen in it, the panel dragged."""
        state = {"nodes": {"fold-panel-body": {"active": "changes"}, "fold-panel": {"size": {"px": 420}},
                           "fold-terminals": {"active": "fold-terminal-t1"}}, "file": {"id": "root"}}
        self.write("layouts/.state/herdr-fold.json", json.dumps(state))
        return state

    def test_an_update_prunes_the_apps_state_of_the_layout(self):
        self.old_state()
        herdr_app.install(PACKAGE, self.home, self.state)
        with open(os.path.join(self.home, "layouts", ".state", "herdr-fold.json"), encoding="utf-8") as f:
            self.assertEqual(sorted(json.load(f)["nodes"]), ["fold-panel", "fold-terminals"])

    def test_a_running_apps_state_of_the_layout_is_left_to_it(self):
        text = json.dumps(self.old_state())
        herdr_app.install(PACKAGE, self.home, self.state, app_running=True)
        self.assertEqual(read(os.path.join(self.home, "layouts", ".state", "herdr-fold.json")), text.encode())

    def test_a_folder_named_like_a_theme_is_left_alone(self):
        os.makedirs(os.path.join(self.home, "themes", "herdr-fold-mine.json"))
        self.assertEqual(herdr_app.install(PACKAGE, self.home, self.state), 0)
        herdr_app.uninstall(PACKAGE, self.home, self.state)
        self.assertEqual(os.listdir(os.path.join(self.home, "themes")), ["herdr-fold-mine.json"])

    def test_the_record_is_its_owners_only(self):
        herdr_app.install(PACKAGE, self.home, self.state)
        self.assertEqual(os.stat(self.state).st_mode & 0o777, 0o700)

    def test_the_app_home_follows_herdr_app_home(self):
        set_env(self, HERDR_APP_HOME=self.home)
        self.assertEqual(herdr_app.app_home(), self.home)
        out = subprocess.run([sys.executable, "-I", herdr_app.__file__, "install", PACKAGE], capture_output=True,
                             env={"HERDR_APP_HOME": self.home, "HOME": self.home, "PATH": "/usr/bin:/bin"})
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.home, "mods", "herdr-fold", "main.js")))


def with_tab_terminals(home, *addresses):
    """The layout in HOME with terminals in its fold-terminals stack, as the mod puts the tabs' there."""
    path = os.path.join(home, "layouts", "herdr-fold.json")
    with open(path, encoding="utf-8") as f:
        layout = json.load(f)
    stack, = [n for n in herdr_app.nodes(layout) if n.get("id") == "fold-terminals"]
    stack["children"] += [{"id": f"fold-terminal-tb{i}", "type": "block", "content": {"terminal": address}}
                          for i, address in enumerate(addresses)]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(layout, f)


class State(unittest.TestCase):
    def test_the_layout_state_loses_the_nodes_the_layout_has_no_more(self):
        """The old layout's state (its one panel stack on Search, Changes' block): the stack gone, so the new groups'
        stacks, which it never had, open on their own tabs; what is still there keeps its clicks."""
        with open(os.path.join(PACKAGE, "app", "layouts", "herdr-fold.json"), encoding="utf-8") as f:
            layout = json.load(f)
        old = {"nodes": {"fold-panel-body": {"active": "search"}, "changes": {"hidden": False},
                         "fold-panel": {"size": {"px": 420}}, "gone": {"hidden": True}}, "file": {"id": "root"}}
        pruned = herdr_app.prune_state(old, layout)
        self.assertEqual(pruned, {"nodes": {"changes": {"hidden": False}, "fold-panel": {"size": {"px": 420}}},
                                  "file": {"id": "root"}})
        self.assertFalse({"fold-project-body", "fold-work-body"} & set(pruned["nodes"]))
        self.assertEqual(herdr_app.prune_state(["not", "a", "state"], layout), ["not", "a", "state"])

    def test_an_update_brings_the_agent_view_to_a_dock_kept_as_it_was(self):
        """An install from before the Agent panel: its layout file is replaced, so Agent is in the dock's stack after
        Issues, shown (the app's state has nothing of it), while the view chosen, one hidden in More's menu and the
        width dragged stay."""
        with open(os.path.join(PACKAGE, "app", "layouts", "herdr-fold.json"), encoding="utf-8") as f:
            layout = json.load(f)
        stack, = [n for n in herdr_app.nodes(layout) if isinstance(n, dict) and n.get("id") == "fold-views"]
        ids = [child["id"] for child in stack["children"]]
        self.assertEqual(ids[ids.index("issues") + 1], "agent")
        self.assertNotIn("hidden", stack["children"][ids.index("agent")])
        old = {"nodes": {"fold-views": {"active": "changes"}, "search": {"hidden": True},
                         "fold-panel": {"size": {"px": 420}}}, "file": {"id": "root"}}
        self.assertEqual(herdr_app.prune_state(old, layout), old)

    def test_the_left_chats_block_goes_and_spaces_opens_as_the_layout_says(self):
        """An install from before the Chats moved to the dock's ✦: its Chats block and the column it shared with
        Spaces gone, Spaces under an id of its own, so neither a size dragged between the two nor Spaces hidden while
        the sidebar was folded stays; the sidebar's width is kept."""
        with open(os.path.join(PACKAGE, "app", "layouts", "herdr-fold.json"), encoding="utf-8") as f:
            layout = json.load(f)
        old = {"nodes": {"sidebar": {"size": {"px": 300}}, "sidebar-lists": {"size": {"weight": 1}},
                         "spaces": {"size": {"px": 180}, "hidden": True}, "chats": {"size": {"px": 420}}},
               "file": {"id": "root"}}
        self.assertEqual(herdr_app.prune_state(old, layout)["nodes"], {"sidebar": {"size": {"px": 300}}})

    def test_an_older_docks_groups_go_the_panels_width_stays(self):
        """The two groups (Files and Search, Changes and Issues) and their stacks' tabs are gone from the layout: what
        the app kept of them goes; the right panel's width, dragged or folded to its rail, stays."""
        with open(os.path.join(PACKAGE, "app", "layouts", "herdr-fold.json"), encoding="utf-8") as f:
            layout = json.load(f)
        old = {"nodes": {"fold-project": {"size": {"px": 34}}, "fold-project-body": {"hidden": True},
                         "fold-work": {"size": {"px": 300}}, "fold-work-body": {"active": "issues"},
                         "fold-dock": {"hidden": False}, "fold-panel": {"size": {"px": 76}}}}
        self.assertEqual(herdr_app.prune_state(old, layout)["nodes"], {"fold-panel": {"size": {"px": 76}}})

    def test_the_rows_own_block_goes_now_that_the_row_tops_the_views_card(self):
        """The row was a block of its own above the views' card, hidden while the dock was a rail; it is the views'
        stack's header now, on their card: what the app kept of that block goes, so it never stays hidden over an open
        dock; the views' stack and the panel's width stay."""
        with open(os.path.join(PACKAGE, "app", "layouts", "herdr-fold.json"), encoding="utf-8") as f:
            layout = json.load(f)
        old = {"nodes": {"fold-dock-head": {"hidden": True}, "fold-views": {"hidden": True, "active": "changes"},
                         "fold-panel": {"size": {"px": 76}}}}
        self.assertEqual(herdr_app.prune_state(old, layout)["nodes"],
                         {"fold-views": {"hidden": True, "active": "changes"}, "fold-panel": {"size": {"px": 76}}})
    def test_the_tabs_terminals_the_layout_names_end(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        herdr_app.install(PACKAGE, home, os.path.join(home, "state"))
        self.assertEqual(herdr_app.tab_terminals(home), [])
        with_tab_terminals(home, "t2", "lab/t5")
        self.assertEqual(herdr_app.tab_terminals(home), ["t2", "lab/t5"])
        hc, log = os.path.join(home, "herdr-core"), os.path.join(home, "killed")
        with open(hc, "w") as f:
            f.write(f'#!/bin/sh\necho "$*" >> {log}\n')
        os.chmod(hc, 0o755)
        herdr_app.end_terminals(hc, home)
        self.assertEqual(read(log), b"kill -- t2\nkill -- lab/t5\n")

    def test_no_layout_no_terminals(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        self.assertEqual(herdr_app.tab_terminals(home), [])


class Running(unittest.TestCase):
    def test_an_app_that_does_not_answer_is_taken_for_running_and_not_closed(self):
        """It may still hold herdr-fold's values and write them back: they are left to it."""
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        app = os.path.join(tmp, "herdr-app")
        with open(app, "w") as f:
            f.write("#!/bin/sh\nexec sleep 5\n")
        os.chmod(app, 0o755)
        with mock.patch.object(herdr_app, "ANSWER", 0.2), mock.patch.object(herdr_app, "CLOSING", 1):
            self.assertTrue(herdr_app.running(app))
            self.assertFalse(herdr_app.close(app))


class Found(unittest.TestCase):
    def test_the_app_is_found_by_its_command_line(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        binary = os.path.join(home, ".local", "bin", "herdr-app")
        os.makedirs(os.path.dirname(binary))
        env = {"HOME": home, "PATH": "/usr/bin:/bin"}
        out = subprocess.run([sys.executable, "-I", herdr_app.__file__, "cli"], capture_output=True, text=True, env=env)
        self.assertEqual((out.returncode, out.stdout), (1, ""))
        with open(binary, "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(binary, 0o755)
        out = subprocess.run([sys.executable, "-I", herdr_app.__file__, "cli"], capture_output=True, text=True, env=env)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, binary))


class Releases(http.server.SimpleHTTPRequestHandler):
    """herdr's release server as a folder; what was asked of it in .asked (the server's)."""

    def do_GET(self):
        self.server.asked.append(self.path)
        super().do_GET()

    def log_message(self, *args):
        pass


class WindowsCore(unittest.TestCase):
    """windows_core: the Mac downloads herdr-core's Windows build from herdr's release server (an invented one here),
    checks it against the release's manifest and keeps it per version; a Windows machine gets it from there."""

    def setUp(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        self.root, self.cache = os.path.join(tmp, "releases"), os.path.join(tmp, "cache")
        os.makedirs(os.path.join(self.root, "core", "0.1.23"))
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                                      functools.partial(Releases, directory=self.root))
        self.server.asked = []
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.releases = f"http://127.0.0.1:{self.server.server_port}"
        archive = os.path.join(self.root, "core", "0.1.23", "herdr-core-windows-x86_64.zip")
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("herdr-core.exe", "an invented build")
        with open(archive, "rb") as f:
            self.sum = hashlib.sha256(f.read()).hexdigest()
        self.manifest()

    def manifest(self, **target):
        """The version's manifest, its Windows target as the release's (url, sha256) but for TARGET."""
        url = f"{self.releases}/core/0.1.23/herdr-core-windows-x86_64.zip"
        found = {"url": url, "sha256": self.sum, **target}
        with open(os.path.join(self.root, "core", "0.1.23", "manifest.json"), "w") as f:
            json.dump({"version": "0.1.23", "targets": {"windows-x86_64": found}}, f)

    def core(self):
        return herdr_app.windows_core(self.releases, "0.1.23", self.cache)

    def test_it_is_downloaded_checked_and_kept_for_the_next_machine(self):
        path = self.core()
        self.assertTrue(zipfile.is_zipfile(path))
        self.assertEqual(self.core(), path)
        self.assertEqual(self.server.asked, ["/core/0.1.23/manifest.json",
                                             "/core/0.1.23/herdr-core-windows-x86_64.zip"])

    def test_one_that_does_not_match_its_sum_is_refused_and_not_kept(self):
        self.manifest(sha256="0" * 64)
        with self.assertRaisesRegex(RuntimeError, "does not match"):
            self.core()
        self.assertFalse(os.path.exists(os.path.join(self.cache, "0.1.23")))

    def test_only_the_version_in_use_is_kept(self):
        os.makedirs(os.path.join(self.cache, "0.1.22"))
        self.core()
        self.assertEqual(os.listdir(self.cache), ["0.1.23"])

    def test_one_with_no_sum_is_refused_unfetched(self):
        self.manifest(sha256=None)
        with self.assertRaisesRegex(RuntimeError, "no SHA-256"):
            self.core()
        self.assertEqual(self.server.asked, ["/core/0.1.23/manifest.json"])

    def test_one_elsewhere_is_refused_unfetched(self):
        self.manifest(url="https://elsewhere.example/herdr-core-windows-x86_64.zip")
        with self.assertRaisesRegex(RuntimeError, "not on"):
            self.core()

    def test_no_release_says_why(self):
        with self.assertRaisesRegex(RuntimeError, "no manifest"):
            herdr_app.windows_core(self.releases, "9.9.9", self.cache)

    def test_a_copy_damaged_since_is_downloaded_again(self):
        path = self.core()
        with open(path, "ab") as f:
            f.write(b"damaged")
        self.assertEqual(herdr_app.sum_of(self.core()), self.sum)
        self.assertEqual(len(self.server.asked), 4)

    def test_the_command_line_prints_its_path_or_says_why(self):
        run = [sys.executable, "-I", herdr_app.__file__, "windows-core", self.releases, "0.1.23"]
        out = subprocess.run(run, capture_output=True, text=True, env={"HOME": self.cache, "PATH": "/usr/bin:/bin"})
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue(out.stdout.strip().startswith(os.path.join(self.cache, ".cache", "herdr-fold", "herdr-core")))
        out = subprocess.run(run[:-1] + ["0.1.24"], capture_output=True, text=True, env={"HOME": self.cache})
        self.assertEqual(out.returncode, 1)
        self.assertIn("no manifest", out.stderr)


if __name__ == "__main__":
    unittest.main()
