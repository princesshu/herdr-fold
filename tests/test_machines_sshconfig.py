"""Tests for machines.sh's list (~/.config/herdr-fold/machines.txt): ~/.ssh/config read as ssh reads it, its hosts
only when said yes to, one by one, each one not asked about named with why; herdr's machines taken over with no list
yet; status names each machine's other routes; `prepare` restores right columns."""
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest

from support import (FAKE_NETBIRD, FAKE_TAILSCALE, PACKAGE, SSH_G, catalog_text, copy_package, run_in_terminal,
                     set_env, stubs)
SSH_CONFIG = """Host *
  AddKeysToAgent yes

Host alpha beta
  HostName 192.0.2.10
  User root

Host github.com
  HostName github.com
  User git

Host gamma
  HostName gamma.example

Include conf.d/*
"""
FAKE_SSH = """#!/bin/sh
""" + SSH_G + """case "$*" in
  *gamma*) exit 255 ;;
  *"uname -s"*) case "$*" in *delta*) echo Darwin ;; *) echo Linux ;; esac ;;
esac
exit 0
"""


def list_path(home):
    return os.path.join(home, ".config", "herdr-fold", "machines.txt")


def add_to_list(home, line):
    os.makedirs(os.path.dirname(list_path(home)), exist_ok=True)
    with open(list_path(home), "a") as f:
        f.write(line)


def listed(home):
    with open(list_path(home)) as f:
        rows = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    return sorted(tuple(c.strip() for c in row.split("|")) for row in rows)


AT = "@"                        # a user before a host: put together here, never an e-mail's look
NO_TAILNET = """#!/bin/sh
echo '{"Peer": {}}'
"""


class SshConfigMachines(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.pkg = os.path.join(self.tmp, "pkg")
        copy_package(self.pkg)
        os.makedirs(os.path.join(self.home, ".ssh", "conf.d"))
        with open(os.path.join(self.home, ".ssh", "config"), "w") as f:
            f.write(SSH_CONFIG)
        with open(os.path.join(self.home, ".ssh", "conf.d", "extra"), "w") as f:
            f.write("Host delta\n  HostName delta.example\n  User dev\n")
        add_to_list(self.home, "beta             | beta | linux\n")
        stubs(os.path.join(self.tmp, "stubs"), {"ssh": FAKE_SSH, "tailscale": NO_TAILNET})
        self.env = {"HOME": self.home, "PATH": f"{self.tmp}/stubs:/usr/bin:/bin", "HERDR_FOLD_YES": "1", "TERM": "dumb"}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_offers_reachable_hosts_from_the_ssh_config(self):
        env = {k: v for k, v in self.env.items() if k != "HERDR_FOLD_YES"}
        ask = catalog_text("machines.sshconfig_ask", "", "").split()[0]          # "Import"
        shown, _ = run_in_terminal(["/bin/bash", os.path.join(self.pkg, "machines.sh"), "sshconfig"], env,
                                   lambda line: "y" if ask in line else "", timeout=60)
        self.assertEqual(listed(self.home), [("alpha", "alpha", "linux"), ("beta", "beta", "linux"),
                                           ("delta", "delta", "macos")])
        self.assertIn("gamma", shown)                # unreachable: reported, then skipped
        self.assertIn("2 new machine(s) on the list, 1 already there: beta", shown)   # alpha, delta; beta

    def test_herdr_folds_own_hosts_are_not_offered_as_imports(self):
        # its own ssh file, included at the top: each Host there is a route of a machine on the list, never a new one
        with open(os.path.join(self.home, ".ssh", "config")) as f:
            theirs = f.read()
        with open(os.path.join(self.home, ".ssh", "config"), "w") as f:
            f.write("Include ~/.config/herdr-fold/ssh_config\n\n" + theirs)
        with open(os.path.join(self.home, ".config", "herdr-fold", "ssh_config"), "w") as f:
            f.write("Host herdr-fold.studio\n  HostName 192.0.2.20\n  User dev\n")
        with open(os.path.join(self.home, ".ssh", "conf.d", "copied"), "w") as f:        # a copy of one, kept by hand
            f.write("Host herdr-fold.lab-pi\n  HostName 192.0.2.40\n  User pi\n")
        env = {k: v for k, v in self.env.items() if k != "HERDR_FOLD_YES"}
        ask = catalog_text("machines.sshconfig_ask", "", "").split()[0]          # "Import"
        shown, _ = run_in_terminal(["/bin/bash", os.path.join(self.pkg, "machines.sh"), "sshconfig"], env,
                                   lambda line: "y" if ask in line else "", timeout=60)
        self.assertIn("Import alpha", shown)
        self.assertNotIn("Import herdr-fold.", shown)              # named after the summary, with why
        self.assertIn("      " + catalog_text("machines.sshconfig_own", "herdr-fold.studio, herdr-fold.lab-pi") + "\n",
                      shown)
        self.assertEqual([row[0] for row in listed(self.home)], ["alpha", "beta", "delta"])

    def test_a_host_is_imported_only_when_said_yes_to(self):
        done = subprocess.run(["bash", os.path.join(self.pkg, "machines.sh"), "sshconfig"], env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(listed(self.home), [("beta", "beta", "linux")])          # the one imported earlier stays


SSH_ANSWERS = "#!/bin/sh\nexit 0\n"         # every machine answers


class TailscaleAfterSshConfig(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pkg = os.path.join(self.tmp, "pkg")
        copy_package(self.pkg)
        add_to_list(self.tmp, "mac-mini         | mac-mini | macos\n")          # from ~/.ssh/config, by its alias
        stubs(os.path.join(self.tmp, "stubs"), {"tailscale": FAKE_TAILSCALE, "ssh": SSH_ANSWERS,
                                                "ssh-keyscan": "#!/bin/sh\nexit 0\n"})    # no answer to a key scan
        self.env = {"HOME": self.tmp, "PATH": f"{self.tmp}/stubs:/usr/bin:/bin", "HERDR_FOLD_YES": "1", "TERM": "dumb"}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_machine_from_the_ssh_config_is_not_offered_again(self):
        done = subprocess.run(["bash", os.path.join(self.pkg, "machines.sh"), "tailscale"], env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        # mac-mini is kept once (an imported one's default answer is yes), server is not taken (a new one's is no)
        self.assertEqual(listed(self.tmp), [("mac-mini", "mac-mini", "macos")])
        self.assertIn("0 new machine(s) on the list, 1 already there: mac-mini", done.stdout)


TAILNET_CONFIG = """Host office
  HostName office.example

Host srv
  HostName server.tail0000.ts.net

Host srvip
  HostName 100.115.92.6
"""


class SshConfigLeavesTailnetMachinesToTheTailscaleStep(unittest.TestCase):
    """The ~/.ssh/config step offers its machines that are not on the Tailscale network — by name, DNS name or address
    those are asked in the Tailscale step, after its own question."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.pkg = os.path.join(self.tmp, "pkg")
        copy_package(self.pkg)
        os.makedirs(os.path.join(self.home, ".ssh"))
        with open(os.path.join(self.home, ".ssh", "config"), "w") as f:
            f.write(TAILNET_CONFIG)
        stubs(os.path.join(self.tmp, "stubs"), {"ssh": FAKE_SSH, "tailscale": FAKE_TAILSCALE})
        self.env = {"HOME": self.home, "PATH": f"{self.tmp}/stubs:/usr/bin:/bin", "HERDR_FOLD_YES": "1", "TERM": "dumb"}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_only_the_machines_off_the_tailnet_are_offered(self):
        env = {k: v for k, v in self.env.items() if k != "HERDR_FOLD_YES"}
        ask = catalog_text("machines.sshconfig_ask", "", "").split()[0]          # "Import"
        shown, _ = run_in_terminal(["/bin/bash", os.path.join(self.pkg, "machines.sh"), "sshconfig"], env,
                                   lambda line: "y" if ask in line else "", timeout=60)
        self.assertEqual(listed(self.home), [("office", "office", "linux")])
        self.assertIn("1 new machine(s) on the list, 0 already there\n", shown)    # none already there: no names

    def test_netbird_machines_are_left_to_the_netbird_step(self):
        # by its NetBird name or address, as the Tailscale step's; asked in NetBird's own step
        with open(os.path.join(self.home, ".ssh", "config"), "w") as f:
            f.write("Host office\n  HostName office.example\n\nHost pool\n  HostName tidepool.netbird.cloud\n\n"
                    "Host kelp\n  HostName 100.115.93.11\n")
        stubs(os.path.join(self.tmp, "stubs"), {"netbird": FAKE_NETBIRD})
        env = {k: v for k, v in self.env.items() if k != "HERDR_FOLD_YES"}
        shown, _ = run_in_terminal(["/bin/bash", os.path.join(self.pkg, "machines.sh"), "sshconfig"], env,
                                   lambda line: "y" if "Import" in line else "", timeout=60)
        self.assertNotIn("Import pool", shown)
        self.assertNotIn("Import kelp", shown)
        self.assertEqual(listed(self.home), [("office", "office", "linux")])


LOOK_SPEC = importlib.util.spec_from_file_location("look_around", os.path.join(PACKAGE, "remote", "look-around.py"))
LOOK = importlib.util.module_from_spec(LOOK_SPEC)              # the reader of an ssh config, the Mac's and a machine's
LOOK_SPEC.loader.exec_module(LOOK)
REAL_SSH = "/usr/bin/ssh"                                      # OpenSSH itself (SSH_G's)


class ConfigReading(unittest.TestCase):
    """The Host lines of an ssh config as OpenSSH reads them: a byte order mark passed over and told, quotes, Key=Value,
    tabs, CRLF, keywords in any case, # a comment only where a word starts, Includes (relative, ~, patterns, quoted,
    within a Host block), a Host line of several names, a Match block."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        set_env(self, HOME=self.home)                              # ~ and a relative Include: this home's

    def write(self, rel, data):
        path = os.path.join(self.home, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode())
        return path

    def read(self, data):
        """(each Host line's names, {name: its first values}, the files with a BOM) of DATA as ~/.ssh/config."""
        boms = []
        lines, found = LOOK.config_hosts(self.write(".ssh/config", data), boms)
        return [names for names, _, _ in lines], found, boms

    def test_a_bom_is_passed_over_and_told(self):
        names, found, boms = self.read(b"\xef\xbb\xbfHost first\n  HostName 192.0.2.1\nHost second\n")
        self.assertEqual((names, found["first"]), ([["first"], ["second"]], {"hostname": "192.0.2.1"}))
        self.assertEqual(boms, [os.path.join(self.home, ".ssh", "config")])

    def test_quotes_equals_tabs_crlf_and_any_case(self):
        names, found, _ = self.read('Host "quoted" other\r\n  HostName "203.0.113.5"\r\nhost=eq1\r\n'
                                    'HOST = eq2\tsecond\r\n\tUser\t"deploy"\r\nHost \'single one\' "a b"\r\n')
        self.assertEqual(names, [["quoted", "other"], ["eq1"], ["eq2", "second"], ["single one", "a b"]])
        self.assertEqual((found["quoted"], found["second"]), ({"hostname": "203.0.113.5"}, {"user": "deploy"}))

    def test_a_hash_is_a_comment_only_where_a_word_starts(self):
        names, found, _ = self.read("Host hash#tag # a note\n  HostName 192.0.2.9#x\n# Host gone\n  #Host gone-too\n"
                                    "Host after\n")
        self.assertEqual((names, found["hash#tag"]), ([["hash#tag"], ["after"]], {"hostname": "192.0.2.9#x"}))

    def test_a_line_with_an_open_quote_is_passed_over(self):
        self.assertEqual(self.read('Host broken "open\nHost fine\n')[0], [["fine"]])      # as ssh refuses it

    def test_includes_relative_tilde_patterns_quoted_and_within_a_host(self):
        for rel, text in ((".ssh/conf.d/b", "Host bee\n"), (".ssh/conf.d/a", "Host ay\n"),
                          ("elsewhere/one", "Host tilde\n"), (".ssh/my hosts/two", "Host spaced\n"),
                          (".ssh/late", "Host late-one\n")):
            self.write(rel, text)
        names, _, _ = self.read('Include conf.d/*\nInclude ~/elsewhere/one "my hosts/two"\nHost office\n'
                                "  Include late\nHost after\n")
        self.assertEqual(names, [["ay"], ["bee"], ["tilde"], ["spaced"], ["office"], ["late-one"], ["after"]])

    def test_a_match_block_ends_the_host_block_before_it(self):
        names, found, _ = self.read("Host alpha beta\n  User first\nMatch originalhost alpha\n  User matched\n"
                                    "  HostName 192.0.2.99\nHost gamma\n")
        self.assertEqual(names, [["alpha", "beta"], ["gamma"]])
        self.assertEqual((found["alpha"], found["beta"], found["gamma"]), ({"user": "first"}, {"user": "first"}, {}))

    @unittest.skipUnless(os.path.isfile(REAL_SSH), "no OpenSSH here")
    def test_openssh_applies_the_host_line_of_each_name_read(self):
        # OpenSSH itself, the file alone (-F; the Include absolute): -G connects nowhere, -v names each Host line it
        # applies; the earlier reader cut "hash#tag" at its # (a Host ssh applies to no "hash")
        extra = self.write("extra/hosts", "Host spaced\n  HostName 192.0.2.8\n")
        config = self.write(".ssh/config", f'Include "{os.path.dirname(extra)}/h*"\r\n'
                                           'Host "quoted" hash#tag # a note\r\n  HostName 192.0.2.9\r\n'
                                           "Host=eq1\r\n  HostName = 198.51.100.7\r\n")
        lines, found = LOOK.config_hosts(config)
        self.assertEqual(sorted(found), ["eq1", "hash#tag", "quoted", "spaced"])

        def ssh_g(name):
            return subprocess.run([REAL_SSH, "-F", config, "-v", "-G", "--", name], capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL, timeout=20)
        for names, file, number in lines:
            for name in names:
                done = ssh_g(name)
                self.assertIn(f"{file} line {number}: Applying options for ", done.stderr, name)
                self.assertIn(f"\nhostname {found[name]['hostname']}\n", "\n" + done.stdout, name)
        self.assertNotIn("Applying options for ", ssh_g("hash").stderr)


QUIET_KEYSCAN = "#!/bin/sh\nexit 0\n"           # no machine answers a key scan


@unittest.skipUnless(os.path.isfile(REAL_SSH), "no OpenSSH here")
class SshConfigAsSshReadsIt(unittest.TestCase):
    """./machines.sh sshconfig: each Host where ssh -G (OpenSSH itself, SSH_G) says ssh takes it; every Host not asked
    about named after the summary, with why; a file or Host ssh refuses said so, in its own words."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(self.home, ".ssh"))
        self.pkg = copy_package(os.path.join(self.tmp, "pkg"))
        self.stubs = stubs(os.path.join(self.tmp, "stubs"), {"ssh": FAKE_SSH, "tailscale": NO_TAILNET, "netbird": None,
                                                              "ssh-keyscan": QUIET_KEYSCAN})

    def config(self, data):
        with open(os.path.join(self.home, ".ssh", "config"), "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode())

    def ask(self):
        """./machines.sh sshconfig, no to each question: (its questions, what it showed)."""
        prompts = []

        def answer(line):
            prompts.append(line.strip())
            return ""
        shown, _ = run_in_terminal(["/bin/bash", os.path.join(self.pkg, "machines.sh"), "sshconfig"],
                                   {"HOME": self.home, "PATH": f"{self.stubs}:/usr/bin:/bin", "TERM": "dumb"}, answer,
                                   timeout=60)
        return prompts, shown

    def test_each_host_is_offered_where_ssh_takes_it(self):
        # quoted values, Key=Value, a %h token, a Match block, a Host * for the rest, in a CRLF file: as OpenSSH
        # resolves each (the earlier reader showed the quotes and %h, and no user from Match or Host *)
        self.config("\r\n".join(['Host q1', '  HostName "203.0.113.5"', '  User "deploy"',
                                 'Host=eq1', '  HostName = 198.51.100.7', '  User=deploy',
                                 'Host web', '  HostName %h.example.com',
                                 'Match originalhost m1', '  User matched', 'Host m1 m2', '  HostName 198.51.100.9',
                                 'Host hash#tag # a comment', '  HostName 192.0.2.9',
                                 'Host *', '  User fallback', '']))
        prompts, shown = self.ask()
        self.assertEqual(prompts, [f"Import {name} ({user}{AT}{host})? [y/N]" for name, user, host in (
            ("q1", "deploy", "203.0.113.5"), ("eq1", "deploy", "198.51.100.7"), ("web", "fallback", "web.example.com"),
            ("m1", "matched", "198.51.100.9"), ("m2", "fallback", "198.51.100.9"),
            ("hash#tag", "fallback", "192.0.2.9"))])
        self.assertIn("      " + catalog_text("machines.sshconfig_pattern", "*") + "\n", shown)

    def test_a_bom_is_said_and_its_hosts_not_offered(self):
        # ssh refuses a file that starts with one, and every connection with it (the earlier reader lost the first
        # Host silently and offered the others)
        self.config(b"\xef\xbb\xbfHost first\n  HostName 192.0.2.1\nHost second\n  HostName 192.0.2.2\n")
        prompts, shown = self.ask()
        self.assertEqual(prompts, [])
        self.assertIn("[-] " + catalog_text("machines.ssh_config_none", "2") + "\n"
                      "  [!] " + catalog_text("machines.sshconfig_bom", "~/.ssh/config") + "\n"
                      "      " + catalog_text("machines.sshconfig_bom_do") + "\n"
                      "  [!] " + catalog_text("machines.sshconfig_refused", "first, second") + "\n"
                      "      " + catalog_text("machines.sshconfig_ssh_says", ""), shown)
        self.assertIn("line 1: Bad configuration option", shown)

    def test_each_host_not_asked_about_says_why(self):
        # on a network (asked at its question), at a listed machine's other route, a pattern, a git host (by name or
        # by where it leads), herdr-fold's own, one whose Host line ssh skips (an Include within another Host block);
        # the Includes absolute, as SSH_G's OpenSSH reads them
        own = os.path.join(self.home, ".config", "herdr-fold", "ssh_config")
        late = os.path.join(self.home, "late")
        add_to_list(self.home, f"studio | herdr-fold.studio | macos | SHA256:FakeFingerprintForTests | "
                               f"local dev{AT}studio.local, 192.0.2.20\n")
        with open(own, "w") as f:
            f.write("Host herdr-fold.studio\n  HostName studio.local\n")
        with open(late, "w") as f:
            f.write("Host late-one\n  HostName 192.0.2.50\n")
        self.config(f"Include {own}\n\nHost github.com\n  User git\nHost work-git\n  HostName gitlab.com\n"
                    "Host srv\n  HostName server.tail0000.ts.net\nHost pool\n  HostName tidepool.netbird.cloud\n"
                    "Host st\n  HostName 192.0.2.20\n"
                    f"Host office\n  HostName office.example\n  Include {late}\n\nHost *\n  ServerAliveInterval 30\n")
        stubs(self.stubs, {"tailscale": FAKE_TAILSCALE, "netbird": FAKE_NETBIRD})
        prompts, shown = self.ask()
        self.assertEqual(prompts, ["Import office (office.example)? [y/N]"])
        under = "".join("      " + line + "\n" for line in (
            catalog_text("machines.sshconfig_on_network", "Tailscale", "srv"),
            catalog_text("machines.sshconfig_on_network", "NetBird", "pool"),
            catalog_text("machines.sshconfig_known", "studio", "st"),
            catalog_text("machines.sshconfig_pattern", "*"),
            catalog_text("machines.sshconfig_git", "github.com, work-git"),
            catalog_text("machines.sshconfig_own", "herdr-fold.studio")))
        self.assertIn(catalog_text("machines.added_count", "0", "1", ": studio") + "\n" + under
                      + "  [!] " + catalog_text("machines.sshconfig_unapplied", "late-one") + "\n"
                      + "      " + catalog_text("machines.sshconfig_unapplied_do") + "\n", shown)

    def test_a_file_without_a_machine_says_how_many_host_lines_and_why(self):
        self.config("Host *\n  ServerAliveInterval 30\n\nHost github.com\n  User git\n")
        prompts, shown = self.ask()
        self.assertEqual(prompts, [])
        self.assertIn("[-] " + catalog_text("machines.ssh_config_none", "2") + "\n"
                      "      " + catalog_text("machines.sshconfig_pattern", "*") + "\n"
                      "      " + catalog_text("machines.sshconfig_git", "github.com") + "\n", shown)
        self.config("# nothing yet\n")
        self.assertIn("[-] " + catalog_text("machines.ssh_config_no_host") + "\n", self.ask()[1])


# herdr with two connected machines; ssh: `uname -s` answers Linux on lin and fails on win (as on Windows)
HERDR_TWO_MACHINES = """#!/bin/sh
case "$*" in
  "machine list --json")
    echo '[{"id": "m1", "label": "lin", "target": "root@lin"}, {"id": "m2", "label": "win", "target": "dev@win"}]' ;;
esac
exit 0
"""
FAKE_SSH_OS = """#!/bin/sh
case "$*" in
  *"uname -s"*) case "$*" in *root@lin*) echo Linux ;; *) exit 1 ;; esac ;;
esac
exit 0
"""


class MachineList(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.pkg = os.path.join(self.tmp, "pkg")
        os.makedirs(self.home)
        copy_package(self.pkg)
        stubs(os.path.join(self.tmp, "stubs"), {"herdr": HERDR_TWO_MACHINES, "ssh": FAKE_SSH_OS})
        self.env = {"HOME": self.home, "PATH": f"{self.tmp}/stubs:/usr/bin:/bin", "HERDR_FOLD_YES": "1", "TERM": "dumb"}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def status(self):
        return subprocess.run(["bash", os.path.join(self.pkg, "machines.sh"), "status"], env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    def test_the_package_has_no_machine_list(self):
        self.assertFalse(os.path.exists(os.path.join(PACKAGE, "machines.txt")))

    def test_machines_connected_in_herdr_are_taken_over(self):
        self.status()
        self.assertEqual(listed(self.home), [("lin", "root@lin", "linux"), ("win", "dev@win", "windows")])

    def test_status_names_a_machines_other_routes(self):
        # under its heading, each route but the one in use: one machine, not a row per network
        add_to_list(self.home, "studio | herdr-fold.studio | macos | SHA256:FakeFingerprintForTests | local dev"
                    + AT + "studio.local, tailscale dev" + AT + "studio.tail0000.ts.net, 192.0.2.20:2222\n")
        out = self.status().stdout
        heading = "== studio (Local network, macos)\n"                   # the network of the route in use
        also = ["      " + catalog_text("machines.also_on", catalog_text("machines.network_tailscale"),
                                         "studio.tail0000.ts.net") + "\n",
                "      " + catalog_text("machines.also_at", "192.0.2.20:2222") + "\n"]
        self.assertIn(heading + "".join(also), out)

    def test_an_existing_list_is_left_as_it_is(self):
        # a machine taken off the list (step 8: "no" to an imported one) must not come back from herdr
        add_to_list(self.home, "lin | root@lin | linux\n")
        self.status()
        self.assertEqual(listed(self.home), [("lin", "root@lin", "linux")])


class PrepareRestoresTheColumns(unittest.TestCase):
    """After the update, restore_panes.py runs for each connected machine: workspaces left without the right column
    (sidebar + terminal) get it, and an old sidebar still running there gets herdr-fold's."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.pkg = os.path.join(self.tmp, "pkg")
        copy_package(self.pkg)
        add_to_list(self.home, "lin | root@lin | linux\n")
        self.log = os.path.join(self.tmp, "restore-calls")
        with open(os.path.join(self.home, ".config", "herdr-fold", "restore_panes.py"), "w") as f:
            f.write(f"import sys\nopen({self.log!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n")
        herdr = HERDR_TWO_MACHINES.replace(', {"id": "m2", "label": "win", "target": "dev@win"}', "")
        stubs(os.path.join(self.tmp, "stubs"), {"herdr": herdr, "ssh": FAKE_SSH_OS})
        self.env = {"HOME": self.home, "PATH": f"{self.tmp}/stubs:/usr/bin:/bin", "HERDR_FOLD_YES": "1", "TERM": "dumb"}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_connected_machine_gets_its_columns_back(self):
        subprocess.run(["bash", os.path.join(self.pkg, "machines.sh"), "prepare"], env=self.env,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        with open(self.log) as f:
            self.assertEqual(f.read(), "--machine lin\n")


if __name__ == "__main__":
    unittest.main()
