"""Tests for tools/build.py: the shared data layer lives once, in core/, and each piece that installs on its own (the
TUI sidebar, Spaces, the Herdr app mod) carries a copy of what it needs; a copy differing from core/ fails here."""
import ast
import functools
import importlib.util
import json
import os
import re
import subprocess
import sys
import sysconfig
import tempfile
import unittest

from support import PACKAGE

sys.path.insert(0, os.path.join(PACKAGE, "tools"))
import build  # noqa: E402

CORE = os.path.join(PACKAGE, "core")


@functools.lru_cache(maxsize=None)
def built():
    """build.outputs() once for the whole run (seconds each, as the helpers grew): every test reads the same files."""
    return build.outputs()
HELPER_LARGEST = 120 * 1024     # bytes of a helper's source: Linux's MAX_ARG_STRLEN (128 KiB) with room to grow
HELPER_ROOM = 8 * 1024          # bytes each helper keeps free of that: the next lines its modules gain fit
WINDOWS_LINE = 32767            # characters of one command line on Windows (CreateProcess), the job's prepare with it
LINE_ROOM = 4 * 1024            # characters that line keeps free: a release's growth of the commit message helper fits


class Copies(unittest.TestCase):
    def test_every_copy_is_what_the_core_makes_now(self):
        for rel, content in built().items():
            with self.subTest(rel), open(os.path.join(PACKAGE, rel), encoding="utf-8") as f:
                self.assertEqual(f.read(), content, "out of date: /usr/bin/python3 tools/build.py")

    def test_a_copy_names_its_source_first(self):
        for rel, content in built().items():
            if rel.endswith(".json"):
                continue                                # no comment in JSON: the app's theme, made from the TUI's
            with self.subTest(rel):
                self.assertIn("Generated from core/", content.split("\n", 2)[0 if rel.endswith(".py") else 1])

    def test_the_tui_sidebar_gets_each_core_module_but_the_ones_only_the_mod_runs(self):
        # job.py starts the Herdr app mod's background jobs, machines.py and networks.py are machines.sh's: the sidebar
        # carries no copy it would never run
        sidebar = os.path.join("src", "plugins", "sidebar")
        elsewhere = build.MOD_ONLY | build.SCRIPTS_ONLY
        for name in sorted(os.listdir(CORE)):
            if name.endswith(".py"):
                self.assertEqual(os.path.join(sidebar, name) in built(), name not in elsewhere, name)
        in_helpers = {name for sources in build.HELPERS.values() for name in sources.values()}
        self.assertLessEqual(build.MOD_ONLY, in_helpers)
        self.assertIn(os.path.join(sidebar, "agent_setup.py"), built())     # the TUI's Agent view reads it

    def test_the_mod_gets_each_brand_with_its_logos_path(self):
        # icons.js's BRANDS: core/connectors.py's, a logo by the path the app loads it (tools/icons.py fetched it)
        connectors = build.module("connectors")
        made = built()[build.ICONS]
        brands = json.loads(re.search(r"^export const BRANDS = (\{.*?^\});$", made, re.M | re.S).group(1))
        self.assertEqual(sorted(brands), sorted(connectors.BRANDS))
        self.assertEqual(brands["linear"], {"name": "Linear", "logo": "mods/herdr-fold/icons/logos/linear-icon.svg",
                                            "mono": True})
        self.assertEqual(brands["google-drive"]["mono"], False)
        self.assertEqual([key for key, one in brands.items() if not one["logo"]], ["meshy"])     # its letter
        for key, one in brands.items():
            with self.subTest(key):
                self.assertTrue(not one["logo"] or os.path.isfile(os.path.join(PACKAGE, "app", one["logo"])))

    def test_the_mod_gets_each_networks_mark_by_the_paths_it_loads(self):
        # icons.js's NETWORKS: core/icons.py's, in its order, a logo and a plain icon by their paths; the TUI's glyph
        # stays the TUI's
        table = build.module("icons").NETWORKS
        made = built()[build.ICONS]
        networks = json.loads(re.search(r"^export const NETWORKS = (\{.*?^\});$", made, re.M | re.S).group(1))
        self.assertEqual(list(networks), list(table))
        self.assertEqual(networks["tailscale"], {"logo": "mods/herdr-fold/icons/logos/tailscale.svg", "mono": True,
                                                 "icon": None, "letter": "T", "color": None})
        self.assertEqual(networks["local"]["icon"], "mods/herdr-fold/icons/lucide/network.svg")
        self.assertEqual(networks["wireguard"], {"logo": "mods/herdr-fold/icons/logos/wireguard.svg", "mono": True,
                                                 "icon": None, "letter": "W", "color": None})
        for key, one in networks.items():
            with self.subTest(key):
                for path in (one["logo"], one["icon"]):
                    self.assertTrue(not path or os.path.isfile(os.path.join(PACKAGE, "app", path)))

    def test_the_mod_runs_the_connectors_commands(self):
        helper = os.path.join("app", "mods", "herdr-fold", "helper.js")
        self.assertEqual(build.HELPERS[helper]["CONNECTORS"], "connectors.py")
        self.assertIn("connectors", build.imports("agent_setup.py"))                # a server's brand is core's

    def test_the_mod_asks_the_networks_and_says_their_sentences(self):
        # core/networks.py on this Mac (Spaces' networks, the status bar's mark), and the catalog's words for what it
        # answers: why a machine is away, what to do, each network's name (src/lang/en.txt's, as machines.sh says them)
        helper = os.path.join("app", "mods", "herdr-fold", "helper.js")
        self.assertEqual(build.HELPERS[helper]["NETWORKS"], "networks.py")
        catalog = {}
        with open(os.path.join(PACKAGE, "src", "lang", "en.txt"), encoding="utf-8") as f:
            key = None
            for line in f.read().split("\n"):
                if key:
                    catalog[key] += line.lstrip()
                else:
                    key, sep, text = line.partition(" = ")
                    if not sep or key.startswith("#"):
                        key = None
                        continue
                    catalog[key] = text
                if catalog[key].endswith("\\"):
                    catalog[key] = catalog[key][:-1]
                else:
                    key = None
        words = build.machine_words()
        self.assertEqual(words, {key: text for key, text in catalog.items() if key.startswith((
            "machines.why_", "machines.network_", "machines.state_", "machines.to_add", "machines.empty"))})
        self.assertEqual(words["machines.why_netbird_off"], "NetBird is not running on this computer.")
        self.assertEqual((words["machines.state_signed_out"], words["machines.to_add"], words["machines.empty"]),
                         ("signed out", "Add %s machines…", "No machine on the list yet."))   # both clients'
        made = built()[helper]
        self.assertIn("export const MACHINE_WORDS = {\n", made)
        for key in words:
            self.assertIn(f"  {json.dumps(key)}:", made)
        self.assertTrue(all(len(row) <= 120 for row in made.split("\n")))

    def test_ai_sessions_gets_core_words_and_what_it_imports(self):
        # a Space row's wait in core/words.py's words, as the Machines graph's in both clients
        folder = os.path.join("src", "plugins", "sessions-view")
        made = sorted(os.path.basename(rel) for rel in built() if os.path.dirname(rel) == folder)
        self.assertEqual(made, sorted(["words.py"] + [module + ".py" for module in build.imports("words.py")]))

    def test_spaces_gets_core_git_and_what_it_imports(self):
        # its Spaces row's repository inside a folder is core/git.py's, as the Herdr app mod's Spaces list's is
        folder = os.path.join("src", "plugins", "spaces")
        made = sorted(os.path.basename(rel) for rel in built() if os.path.dirname(rel) == folder)
        self.assertEqual(made, sorted(["git.py"] + [module + ".py" for module in build.imports("git.py")]))


class Literal(unittest.TestCase):
    def test_a_long_line_is_cut_between_words_and_joined_back_whole(self):
        line = ("    commit, sync, push (whether each worked, else what to do). The arguments each takes: COMMANDS "
                "and the usage line, then a few more words to make it long enough for two cuts at least.")
        made = build.literal(line)
        pieces = [json.loads(piece) for piece in re.findall(r'"(?:[^"\\]|\\.)*"', made)]
        self.assertEqual("".join(pieces[:-1]), line)                     # the last is join()'s own "\\n"
        self.assertTrue(all(piece.endswith(" ") for piece in pieces[:-2]), pieces)
        self.assertTrue(all(len(row) <= 120 for row in made.split("\n")))


def undocumented(tree):
    """TREE without its docstrings, a body that was one alone a pass: what slim() leaves of a module."""
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body \
                and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                and isinstance(body[0].value.value, str):
            node.body = body[1:] or [ast.Pass()]
    return tree


class Runnable(unittest.TestCase):
    def test_a_module_that_imports_another_runs_alone_as_the_mod_runs_it(self):
        # one source given to Python's -c on the space's machine: the core modules it imports defined there first.
        # Chats' commands apart from chats.py, which Runs' helper carries: neither has to make room for the other
        self.assertEqual(build.HELPERS[os.path.join("app", "mods", "herdr-fold", "helper.js")]["CHATS"], "chats_cli.py")
        self.assertNotIn("chats_cli", build.imports("runs.py"))
        with tempfile.TemporaryDirectory() as home:
            done = subprocess.run(["/usr/bin/python3", "-I", "-c", build.runnable("chats_cli.py"), "list", "[]",
                                   "{}"], env={"HOME": home, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True,
                                  timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), {"chats": [], "archived": []})

    def test_the_networks_helper_runs_alone_as_the_app_runs_it(self):
        # networks.py with machines.py made first, no file of its own beside it (Python's -c has no __file__)
        with tempfile.TemporaryDirectory() as home:
            done = subprocess.run(["/usr/bin/python3", "-I", "-c", build.runnable("networks.py"), "machines",
                                   os.path.join(home, "machines.txt"), "", "", "", ""],
                                  env={"HOME": home, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True,
                                  timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        found = json.loads(done.stdout)
        self.assertEqual(found["machines"], [])
        self.assertEqual(found["networks"]["wireguard"], {"installed": False, "state": None, "why": None,
                                                          "offered": []})

    def test_the_machine_graph_helper_runs_alone_as_the_app_runs_it(self):
        # machine_graph.py with icons.py made first: the networks' look and the catalog's words given, the graph back
        helper = os.path.join("app", "mods", "herdr-fold", "helper.js")
        self.assertEqual(build.HELPERS[helper]["MACHINE_GRAPH"], "machine_graph.py")
        look = {"checked": 0, "machines": [{"name": "vps-edge", "os": "linux", "network": "public", "routes": [
            {"network": "public", "address": "203.0.113.40"}]}], "networks": {}}
        with tempfile.TemporaryDirectory() as home:
            done = subprocess.run(["/usr/bin/python3", "-I", "-c", build.runnable("machine_graph.py"),
                                   json.dumps(look), json.dumps(build.machine_words())],
                                  env={"HOME": home, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True,
                                  timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        made = json.loads(done.stdout)
        self.assertEqual([one["id"] for one in made["nodes"]], ["mac", "network:public", "machine:vps-edge"])
        self.assertEqual(made["nodes"][1]["title"], "Public")
        # no networks.py: the look is given; words.py for counted and this computer's name (its windows' table, small),
        # machine_updates.py for what a machine's updates are checked against (statefile.py and words.py with it)
        self.assertEqual(build.imports("machine_graph.py"), ["icons", "statefile", "model_windows", "words",
                                                             "machine_updates"])

    def test_what_an_imported_module_imports_is_made_first_too(self):
        # chat.py imports plan.py, which imports chat_index.py, and chats.py, which import statefile.py, jsonl.py,
        # usage.py, fileops.py and words.py (with its model_windows.py): each made once, before what imports it
        with tempfile.TemporaryDirectory() as home:
            session = "5f0c6d9e-1b2a-4c3d-8e9f-0a1b2c3d4e5f"
            done = subprocess.run(["/usr/bin/python3", "-I", "-c", build.runnable("chat.py"), "steps", session, "0",
                                   session], env={"HOME": home, "PATH": "/usr/bin:/bin"}, capture_output=True,
                                  text=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["steps"], [])
        made = re.findall(r"^_sys\.modules\['(\w+)'\] =", build.runnable("chat.py"), re.M)
        self.assertEqual(sorted(made), ["chat_index", "chats", "fileops", "jsonl", "model_windows", "plan", "statefile",
                                        "usage", "words"])
        self.assertGreater(made.index("chats"), max(made.index(name) for name in ("chat_index", "fileops", "jsonl",
                                                                                  "statefile", "usage", "words")))
        self.assertGreater(made.index("plan"), made.index("chat_index"))

    def test_a_made_module_keeps_its_lines(self):
        # each line of a module made first stays a line: helper.js reads as core/ does, and the privacy scan sees what
        # it sees there (a decorator after an escaped new line looked like an e-mail address)
        self.assertIn("'@contextlib.contextmanager',", build.runnable("chat.py").split("\n"))

    def test_a_module_that_imports_none_is_its_source_slimmed_in_place(self):
        # its comments and docstrings blank lines: each statement on the line it has in core/, as a traceback says it
        source, made = build.core("statefile.py"), build.runnable("statefile.py")
        self.assertEqual(made, build.slim(source, keep=True))
        self.assertEqual([(type(n).__name__, n.lineno) for n in ast.walk(ast.parse(made)) if isinstance(n, ast.stmt)],
                         [(type(n).__name__, n.lineno) for n in ast.walk(undocumented(ast.parse(source)))
                          if isinstance(n, ast.stmt) and hasattr(n, "lineno")])
        self.assertFalse([line for line in made.split("\n") if line.lstrip().startswith("#")])

    def test_a_made_module_leaves_its_blank_and_comment_lines_out(self):
        # a helper is one argument of 120 KiB at most: what Python never runs of a module made first stays in core/;
        # a string's own lines stay; a comment after code goes, its code staying
        source = 'A = 1\n\n# alone\nB = """a\n\n# kept\n"""  # after\nC = [\n    # inside\n\n    2]  # "#"\nD = "#"\n'
        self.assertEqual(build.slim(source), 'A = 1\nB = """a\n\n# kept\n"""\nC = [\n 2]\nD = "#"')
        for name in sorted(os.listdir(CORE)):
            if name.endswith(".py"):
                with self.subTest(name):
                    slim = build.slim(build.core(name))
                    self.assertEqual(ast.dump(ast.parse(slim)), ast.dump(undocumented(ast.parse(build.core(name)))))
                    self.assertFalse([line for line in slim.split("\n") if line.lstrip().startswith("# ")])
        made = build.runnable("graph.py")
        self.assertTrue(made.endswith(build.slim(build.core("graph.py"), keep=True)), "the module itself in place")
        self.assertIn('"""', build.core("graph.py").split("\n")[0])
        self.assertNotIn(repr(build.core("agent_setup.py").split("\n")[0]), made)    # a made one's docstrings out
        alone = next(line for line in build.core("agent_setup.py").split("\n") if line.startswith("# "))
        self.assertNotIn(f"{alone!r},\n", made[:-len(build.core("graph.py"))])
        self.assertIn(alone, build.core("agent_setup.py"))

    def test_a_made_module_leaves_its_docstrings_out(self):
        # what Python never runs either: a body that was a docstring alone keeps a pass; another string stays
        source = ('"""The module."""\nimport os\n\n\ndef f():\n    """What f does,\n    on two lines."""\n'
                  '    return 1\n\n\nclass C:\n    """Only this."""\n\n\ndef g():\n    x = """not a docstring"""\n'
                  '    return x\n')
        self.assertEqual(build.slim(source), 'import os\ndef f():\n return 1\nclass C:\n pass\ndef g():\n'
                                             ' x = """not a docstring"""\n return x')

    def test_a_made_module_is_indented_one_space_a_level(self):
        # a helper's bytes: a line that goes on another's, in brackets or after a backslash, one space; a string's own
        # lines as written; a module not indented by fours stays as it is
        source = ('def f(x):\n    if x:\n        y = [1,\n             2]\n        z = 1 + \\\n            2\n'
                  '        return """a\n    b"""\n    return y\n')
        self.assertEqual(build.slim(source), 'def f(x):\n if x:\n  y = [1,\n 2]\n  z = 1 + \\\n 2\n'
                                             '  return """a\n    b"""\n return y')
        odd = 'def f():\n  return 1\n'
        self.assertEqual(build.slim(odd), odd.rstrip())

    def test_a_background_jobs_prepare_fits_one_command_line_on_windows(self):
        # the mod's star writes through job.py on any machine: prepare carries job.py and the commit message helper in
        # one command line, quoted as Windows quotes it (lab/walk.py runs it so), LINE_ROOM of it kept free
        argv = ["C:\\Program Files\\herdr-core\\bin\\hc.exe", "exec", "--on", "build-01", "--cwd",
                "D:\\a\\herdr-fold\\herdr-fold\\work\\lumen-api", "C:\\Python312\\python.exe", "-X", "utf8",
                "-I", "-c", build.runnable("job.py"), "prepare", build.runnable("commit_message.py")]
        self.assertLess(len(subprocess.list2cmdline(argv)), WINDOWS_LINE - LINE_ROOM)

    def test_the_graphs_helper_has_room_to_grow(self):
        # agent_setup.py is most of it, and grows with the Agent panel: a few KiB at least stay free
        self.assertLess(len(build.runnable("graph.py").encode("utf-8")), HELPER_LARGEST - 2 * 1024)

    def test_no_helper_carries_what_it_never_runs(self):
        # the agents on this machine and a server's check are agent_state.py's: the graph's helper leaves them out,
        # and every helper keeps HELPER_ROOM free for what its modules gain next
        self.assertNotIn("agent_state", build.imports("graph.py"))
        self.assertIn("agent_setup", build.imports("agent_state.py"))
        for sources in build.HELPERS.values():
            self.assertIn("agent_state.py", sources.values())
            for const, name in sources.items():
                with self.subTest(const):
                    self.assertLess(len(build.runnable(name).encode("utf-8")), HELPER_LARGEST - HELPER_ROOM)

    def test_every_helper_fits_in_one_argument_on_linux(self):
        # the mod runs each as one argument of python3 -c (its exec has no stdin); Linux takes 128 KiB at most there
        for sources in build.HELPERS.values():
            for const, name in sources.items():
                with self.subTest(const):
                    self.assertLess(len(build.runnable(name).encode("utf-8")), HELPER_LARGEST)


class AppTheme(unittest.TestCase):
    """The Herdr app's herdr-fold layout wears the TUI's own colors: its theme made from the package's (themes.js)."""

    def setUp(self):
        sys.path.insert(0, os.path.join(PACKAGE, "src", "themes"))
        import apply
        self.apply, self.themes = apply, apply.load_themes()
        self.default = apply.current_id(os.path.join(PACKAGE, "config", "ghostty", "config"))

    def made(self, name):
        return json.loads(built()[os.path.join("app", "themes", name)])

    def test_every_tui_theme_is_one_of_the_apps_in_its_colors(self):
        for tui in self.themes:
            with self.subTest(tui["id"]):
                made, colors, frame = self.made(f"herdr-fold-{tui['id']}.json"), tui["colors"], tui["colors"]["herdr"]
                self.assertEqual((made["background"], made["foreground"], made["cursor"], made["ansi"]),
                                 (colors["background"], colors["foreground"], colors["cursor"], colors["palette"]))
                self.assertEqual(made["colors"]["accent"], frame["accent"])
                selected = made["colors"]["selected"]               # the TUI's active row, its words read 4.5:1
                self.assertGreaterEqual(self.apply.contrast(frame["text"], selected), 4.5, tui["id"])
                if self.apply.contrast(frame["text"], frame["active_row_bg"]) >= 4.5:
                    self.assertEqual(selected, frame["active_row_bg"])
        themes = {rel for rel in built() if rel.startswith(os.path.join("app", "themes", ""))}
        self.assertEqual(len(themes), len(self.themes) + 1)        # each theme, and the layout's own

    def test_an_agents_state_wears_the_tuis_color(self):
        # as the TUI marks it: the state's role (theme.py's STATE_ROLE), the accent the theme's own, another role its
        # palette color; waiting on you yellow, working the accent
        theme = build.module("theme")
        for tui in self.themes:
            with self.subTest(tui["id"]):
                made, palette = self.made(f"herdr-fold-{tui['id']}.json")["colors"], tui["colors"]["palette"]
                for state, role in theme.STATE_ROLE.items():
                    code = int(theme.PALETTE_FG[role])                  # 31-37, or 90-97 the bright ones
                    want = made["accent"] if role == "accent" else palette[code - 30 if code < 90 else code - 82]
                    self.assertEqual(made[state], want, state)
                self.assertEqual((made["blocked"], made["working"]), (palette[3], made["accent"]))

    def test_a_control_shows_its_fill_its_edge_and_the_mouse_over_it(self):
        # Herdr draws a button as its fill (raised) in a frame (border), lighter under the mouse (hover), on a panel
        for tui in self.themes:
            with self.subTest(tui["id"]):
                made = self.made(f"herdr-fold-{tui['id']}.json")["colors"]
                panel, edge, fill, hover = (self.apply.luminance(made[k])
                                            for k in ("surface", "border", "raised", "hover"))
                self.assertTrue(panel < edge < fill < hover, made)
                self.assertGreaterEqual(self.apply.contrast(made["raised"], made["surface"]), build.RAISED)
                # a level's step at least: a smaller one only where the text on it would read under 4.5 (Solarized)
                self.assertGreaterEqual(self.apply.contrast(made["hover"], made["raised"]), build.MIN_STEP)

    def test_a_fields_frame_shows_and_stays_quieter_than_the_words(self):
        for tui in self.themes:
            with self.subTest(tui["id"]):
                made = self.made(f"herdr-fold-{tui['id']}.json")["colors"]
                self.assertGreaterEqual(self.apply.contrast(made["input"], made["surface"]), 1.5)
                self.assertLess(self.apply.luminance(made["input"]), self.apply.luminance(made["muted"]))

    def every_app_theme(self):
        """Each app theme the build makes ({file name: its colors}), the layout's own among them."""
        return {os.path.basename(rel): json.loads(content)["colors"] for rel, content in built().items()
                if rel.startswith(os.path.join("app", "themes", ""))}

    def test_each_theme_names_its_three_levels_in_its_palettes_words(self):
        self.assertEqual(sorted(build.LEVELS), sorted(theme["id"] for theme in self.themes))
        for name, given in build.LEVELS.items():
            with self.subTest(name):
                self.assertEqual(len(given["names"].split(" / ")), 3)
                self.assertTrue(given["source"].startswith("https://"))
                self.assertRegex(given["surface"], r"^#[0-9a-f]{6}$")             # the cards always the palette's
                for level in ("canvas", "chrome"):
                    self.assertRegex(given[level] or "#000000", r"^#[0-9a-f]{6}$")
        made = {theme["id"]: self.made(f"herdr-fold-{theme['id']}.json")["colors"] for theme in self.themes}
        for name, given in build.LEVELS.items():         # the lightest lifts the popovers where it parts from the cards
            if self.apply.contrast(given["surface"], made[name]["surface"]) >= build.MIN_STEP:
                self.assertEqual(made[name]["popover"], given["surface"], name)

    def test_every_app_theme_draws_as_the_tui_its_popovers_lifted(self):
        # the cards (surface) on the terminals' background, the window and the side (canvas, chrome) in herdr's sidebar
        # color, as the TUI draws its panes and its frame; a popover a step lighter than the cards, so it floats
        themes = self.every_app_theme()
        self.assertEqual(len(themes), 13)
        tui = {theme["id"]: theme for theme in self.themes}
        for name, colors in themes.items():
            theme = tui.get(name.removeprefix("herdr-fold-").removesuffix(".json")) or tui["catppuccin"]
            custom = theme["herdr"].get("custom", {})
            side = (custom.get("sidebar_bg") or theme["colors"]["herdr"].get("sidebar_bg")
                    or theme["colors"]["background"])
            with self.subTest(name):
                self.assertEqual((colors["surface"], colors["canvas"], colors["chrome"]),
                                 (theme["colors"]["background"], side, side))
                self.assertGreater(self.apply.luminance(colors["popover"]), self.apply.luminance(colors["surface"]))
                self.assertGreaterEqual(self.apply.contrast(colors["popover"], colors["surface"]), build.MIN_STEP)

    def test_small_text_reads_on_every_level_and_control_in_every_theme(self):
        # WCAG AA for text of 11 to 13: the body and the captions on each level and on a control (a chip's words),
        # the body under the mouse, a count's number on the accent, Commit's words on its fill
        for name, colors in self.every_app_theme().items():
            with self.subTest(name):
                read = lambda ink, ground: self.assertGreaterEqual(                          # noqa: E731
                    self.apply.contrast(colors[ink], colors[ground]), build.READ, (ink, ground))
                for ground in ("canvas", "chrome", "surface", "raised", "hover"):
                    read("foreground", ground)
                for ground in ("canvas", "chrome", "surface", "raised"):
                    read("muted", ground)
                for ground in ("canvas", "chrome", "surface"):
                    self.assertGreaterEqual(self.apply.contrast(colors["dim"], colors[ground]), self.apply.GUIDE)
                read("accent_foreground", "accent")
                read("solid_foreground", "solid")

    def test_the_layout_wears_the_tuis_default_catppuccin(self):
        self.assertEqual(self.default, "catppuccin")
        self.assertEqual(self.made("herdr-fold.json"), self.made("herdr-fold-catppuccin.json"))
        with open(os.path.join(PACKAGE, "app", "layouts", "herdr-fold.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["theme"], "herdr-fold")


class Core(unittest.TestCase):
    def test_the_core_uses_the_standard_library_and_itself_only(self):
        # it runs inside the TUI sidebar, the Herdr app's mods and on remote machines: nothing else is there
        own = {name[:-3] for name in os.listdir(CORE) if name.endswith(".py")}
        for name in sorted(own):
            with open(os.path.join(CORE, name + ".py"), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            imported = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                        for alias in node.names}
            imported |= {node.module.split(".")[0] for node in ast.walk(tree)
                         if isinstance(node, ast.ImportFrom) and node.module}
            with self.subTest(name):
                self.assertEqual(sorted(m for m in imported - own if not standard(m)), [])


WINDOWS_ONLY = {"msvcrt", "winreg"}          # Python's own on Windows, so find_spec finds them only there


def standard(module):
    """Whether MODULE comes with Python itself (built in, or from its own library folder), here or on Windows."""
    if module in WINDOWS_ONLY:
        return True
    spec = importlib.util.find_spec(module)
    return bool(spec) and (spec.origin in ("built-in", "frozen")
                           or (spec.origin or "").startswith(sysconfig.get_paths()["stdlib"]))


if __name__ == "__main__":
    unittest.main()
