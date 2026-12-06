"""Tests for core/machine_updates.py: a machine's restart and updates as its look reads them (apt, dnf, softwareupdate,
Windows'), every value checked; what this Mac keeps and when a login looks again; the SSH key exchange ssh -v tells.
The look's script run here against stand-ins; invented machines and packages."""
import base64
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from support import PACKAGE, set_env, stubs

AT = "@"                        # an algorithm's vendor after its name: put together here, never an e-mail's look

sys.path.insert(0, os.path.join(PACKAGE, "core"))
import machine_updates  # noqa: E402

NOW = 1_795_000_000             # a look's time, UTC
APT_LIST = ["Listing...",
            "openssl/noble-updates,noble-security 3.0.13-0ubuntu3.4 amd64 [upgradable from: 3.0.13-0ubuntu3.1]",
            "libssl3t64/noble-security 3.0.13-0ubuntu3.4 amd64 [upgradable from: 3.0.13-0ubuntu3.1]",
            "curl/noble-updates 8.5.0-2ubuntu10.5 amd64 [upgradable from: 8.5.0-2ubuntu10.4]",
            "bad name/noble-updates 1 amd64 [upgradable from: 0]"]
DNF_LIST = ["", "openssl.x86_64                       1:3.1.4-3.fc41                       updates",
            "curl.x86_64                          8.9.1-2.fc41                         updates",
            "python3-a-very-long-package-name-indeed.noarch",
            "                                     2.1-1.fc41                           updates",
            "Obsoleting Packages", "grub2-tools.x86_64                1:2.12-1.fc41    updates"]
RESTARTING = ["Core libraries or services have been updated since boot-up:", "  * kernel-core", "  * systemd", "",
              "Reboot is required to fully utilize these updates.",
              "More information: https://access.redhat.com/solutions/27943"]
SOFTWAREUPDATE = ["Software Update Tool", "", "Finding available software",
                  "Software Update found the following new or updated software:",
                  "* Label: macOS Sequoia 15.7.2-24G325",
                  "\tTitle: macOS Sequoia 15.7.2, Version: 15.7.2, Size: 1734560KiB, Recommended: YES, "
                  "Action: restart, ",
                  "* Label: Safari26.1-26.1", "\tTitle: Safari, Version: 26.1, Size: 210432KiB, Recommended: YES, ",
                  "* Label: Background Security Improvement (a)-24G325a",
                  "\tTitle: Background Security Improvement (a), Version: 24G325a, Size: 52133KiB, Recommended: YES, "]


def look(system, **sections):
    """A look's output: its system's line, then each SECTIONS' mark and lines (listed: its updates were listed)."""
    lines = [f"@@ system {system}"]
    for mark, said in sections.items():
        lines += [] if mark == "listed" else [f"@@ {mark.replace('_', '-')}", *said]
    return "\n".join(lines + ["@@ listed"] * bool(sections.get("listed"))) + "\n"


class WhatALookSays(unittest.TestCase):
    def test_debian_and_ubuntu_restart_and_updates_apt_check_counting_them(self):
        found = machine_updates.read(look("apt", reboot_required=["linux-image-6.8.0-51-generic", "libc6"],
                                          counts=["23;5"], list=APT_LIST, listed=True))
        self.assertEqual(found, {"system": "apt", "restart": True, "because": ["linux-image-6.8.0-51-generic", "libc6"],
                                 "count": 23, "security": 5, "packages": ["libssl3t64", "openssl", "curl"],
                                 "checked": None, "tried": None})
        # Debian has no apt-check: its list counts them, a -security suite's the security ones; no file, no restart
        found = machine_updates.read(look("apt", list=APT_LIST, listed=True))
        self.assertEqual([found[key] for key in ("restart", "because", "count", "security")], [False, [], 3, 2])

    def test_fedora_needs_restarting_and_check_update_its_security_list_apart(self):
        found = machine_updates.read(look("dnf", needs_restarting=RESTARTING, list=DNF_LIST,
                                          security=["openssl.x86_64   1:3.1.4-3.fc41   updates"], listed=True))
        self.assertEqual(found, {"system": "dnf", "restart": True, "because": ["kernel-core", "systemd"], "count": 3,
                                 "security": 1, "checked": None, "tried": None,
                                 "packages": ["openssl", "curl", "python3-a-very-long-package-name-indeed"]})
        calm = machine_updates.read(look("dnf", needs_restarting=["Reboot should not be necessary."], list=[],
                                         security=[], listed=True))
        self.assertEqual([calm[key] for key in ("restart", "count", "security")], [False, 0, 0])
        # its lists unread (no cache, dnf failed): the restart alone; needs-restarting missing: not told
        found = machine_updates.read(look("dnf", needs_restarting=RESTARTING, list=["Error: no cache"]))
        self.assertEqual([found[key] for key in ("restart", "count", "packages")], [True, None, []])
        self.assertIsNone(machine_updates.read(look("dnf", needs_restarting=["No such command: needs-restarting."])))

    def test_macos_softwareupdate_its_restart_one_and_security_ones(self):
        found = machine_updates.read(look("softwareupdate", list=SOFTWAREUPDATE, listed=True))
        self.assertEqual(found, {"system": "softwareupdate", "restart": True, "because": ["macOS Sequoia 15.7.2"],
                                 "count": 3, "security": 1, "checked": None, "tried": None,
                                 "packages": ["Background Security Improvement (a) 24G325a", "macOS Sequoia 15.7.2",
                                              "Safari 26.1"]})
        none = machine_updates.read(look("softwareupdate", list=["No new software available."], listed=True))
        self.assertEqual([none[key] for key in ("restart", "count")], [False, 0])
        # without the network it reads nothing: told nothing
        self.assertIsNone(machine_updates.read(look("softwareupdate")))

    def test_windows_registry_marks_and_its_update_agents_titles(self):
        said = ("@@ system windows\r\n@@ pending update\r\n@@ pending renames\r\n@@ list\r\n"
                "1 2026-11 Cumulative Update for Windows 11 Version 24H2 for x64-based Systems (KB5070000)\r\n"
                "0 Windows Malicious Software Removal Tool x64 - v5.136 (KB890830)\r\n"
                "0 \x1b]52;c;aGk=\x07 sneaky\r\n@@ listed\r\n")
        found = machine_updates.read(said)
        self.assertEqual(found["because"], ["update", "renames"])
        self.assertEqual((found["restart"], found["count"], found["security"]), (True, 2, 1))
        self.assertEqual(found["packages"][0], "2026-11 Cumulative Update for Windows 11 Version 24H2 for x64-based "
                                               "Systems (KB5070000)")
        calm = machine_updates.read("@@ system windows\n@@ list\n@@ listed\n")
        self.assertEqual([calm[key] for key in ("restart", "count")], [False, 0])

    def test_what_tells_nothing_or_is_not_its_shape_is_none(self):
        for said in ("", "@@ system none\n", "@@ system arch\n@@ list\nfoo\n@@ listed\n", None, "motd\nhello\n"):
            self.assertIsNone(machine_updates.read(said), said)
        found = machine_updates.read(look("apt", reboot_required=["$(touch x)", "libc6"], counts=["999999999;1"],
                                          list=APT_LIST, listed=True))
        self.assertEqual((found["because"], found["count"]), (["libc6"], 3))        # apt-check's of no shape


class TheLook(unittest.TestCase):
    """The look's own script, run here as the machine's sh runs it, its commands stood in for."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def run_look(self, programs, network=0, root=None):
        folder = stubs(os.path.join(self.tmp, "bin"), programs)
        command, script = machine_updates.probe("linux", bool(network))
        self.assertEqual(command, f"exec sh -s -- {network}")
        done = subprocess.run(["/bin/sh", "-s", "--", str(network), root or self.tmp], input=script,
                              capture_output=True, text=True, timeout=20, env={"PATH": f"{folder}:/usr/bin:/bin"})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_on_ubuntu_it_reads_the_reboot_file_apt_check_and_the_cached_list(self):
        os.makedirs(os.path.join(self.tmp, "run"))
        with open(os.path.join(self.tmp, "run", "reboot-required"), "w") as f:
            f.write("*** System restart required ***\n")
        with open(os.path.join(self.tmp, "run", "reboot-required.pkgs"), "w") as f:
            f.write("linux-image-6.8.0-51-generic\n")
        stubs(os.path.join(self.tmp, "usr", "lib", "update-notifier"), {"apt-check": "#!/bin/sh\necho '3;2' >&2\n"})
        apt = "#!/bin/sh\n[ \"$*\" = 'list --upgradable' ] || exit 9\ncat <<'END'\n" + "\n".join(APT_LIST) + "\nEND\n"
        said = self.run_look({"uname": "#!/bin/sh\necho Linux\n", "apt-get": "#!/bin/sh\nexit 0\n", "apt": apt})
        found = machine_updates.read(said)
        self.assertEqual((found["restart"], found["because"], found["count"], found["security"]),
                         (True, ["linux-image-6.8.0-51-generic"], 3, 2))

    def test_on_fedora_dnf_from_its_cache_and_with_the_network_on_check_now(self):
        log = os.path.join(self.tmp, "dnf.log")
        dnf = (f"#!/bin/sh\necho \"$*\" >> '{log}'\ncase \"$*\" in\n"
               "*needs-restarting*) echo 'Reboot should not be necessary.'; exit 0 ;;\n"
               "*--security*) exit 0 ;;\n"
               "*check-update*) echo 'curl.x86_64   8.9.1-2.fc41   updates'; exit 100 ;;\nesac\nexit 1\n")
        programs = {"uname": "#!/bin/sh\necho Linux\n", "dnf": dnf}
        found = machine_updates.read(self.run_look(programs))
        self.assertEqual((found["system"], found["restart"], found["count"], found["security"]), ("dnf", False, 1, 0))
        self.run_look(programs, network=1)
        with open(log) as f:
            self.assertEqual(f.read().splitlines(), [
                "-q -C needs-restarting -r", "-q -C check-update", "-q -C check-update --security",
                "-q -C needs-restarting -r", "-q --refresh check-update", "-q -C check-update --security"])

    def test_on_macos_only_check_now_asks_softwareupdate(self):
        update = "#!/bin/sh\n[ \"$1\" = -l ] || exit 9\ncat <<'END'\n" + "\n".join(SOFTWAREUPDATE) + "\nEND\n"
        programs = {"uname": "#!/bin/sh\necho Darwin\n", "softwareupdate": update}
        self.assertIsNone(machine_updates.read(self.run_look(programs)))
        self.assertEqual(machine_updates.read(self.run_look(programs, network=1))["count"], 3)

    def test_another_system_says_none(self):
        said = self.run_look({"uname": "#!/bin/sh\necho Linux\n"})
        self.assertEqual(said, "@@ system none\n")

    def test_on_windows_powershell_reads_the_registry_and_the_update_agent_never_installing(self):
        for network, word in ((False, "$false"), (True, "$true")):
            command, script = machine_updates.probe("windows", network)
            self.assertIsNone(script)
            words = command.split()
            self.assertEqual(words[:6], ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                         "-EncodedCommand"])
            said = base64.b64decode(words[6]).decode("utf-16-le")
            self.assertIn(f"$searcher.Online = {word}", said)
            self.assertIn("CreateUpdateSearcher", said)
            for verb in ("UpdateInstaller", "UpdateDownloader", ".Install(", "Set-Item", "Remove-Item", "New-Item"):
                self.assertNotIn(verb, said)


class WhatIsKept(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, HOME=self.tmp)

    def test_a_look_is_kept_with_its_time_and_one_that_failed_keeps_the_last(self):
        found = machine_updates.read(look("apt", counts=["2;0"], list=APT_LIST[:3], listed=True))
        machine_updates.keep_look("lumen-api", found, NOW)
        machine_updates.keep_ssh("lumen-api", {"software": "OpenSSH_9.6p1", "kex": "mlkem768x25519-sha256"})
        kept = machine_updates.kept()["lumen-api"]
        self.assertEqual((kept["updates"]["count"], kept["updates"]["checked"], kept["updates"]["tried"]),
                         (2, NOW, NOW))
        self.assertEqual(kept["ssh"], {"software": "OpenSSH_9.6p1", "kex": "mlkem768x25519-sha256"})
        machine_updates.keep_look("lumen-api", None, NOW + 60)
        kept = machine_updates.kept()["lumen-api"]["updates"]
        self.assertEqual((kept["count"], kept["checked"], kept["tried"]), (2, NOW, NOW + 60))
        machine_updates.keep_look("harbor-web", None, NOW)          # never looked at: tried alone
        self.assertEqual(machine_updates.kept()["harbor-web"]["updates"]["tried"], NOW)
        with open(machine_updates.kept_path()) as f:
            self.assertNotIn(self.tmp, f.read())
        self.assertEqual(oct(os.stat(machine_updates.kept_path()).st_mode & 0o777), "0o600")

    def test_a_login_looks_again_half_a_day_on_never_on_macos_alone(self):
        due = machine_updates.due
        self.assertTrue(due(None, NOW, "linux"))
        self.assertFalse(due({"checked": NOW - 3600, "tried": None}, NOW, "linux"))
        self.assertTrue(due({"checked": NOW - machine_updates.HALF_DAY, "tried": None}, NOW, "windows"))
        self.assertFalse(due({"checked": NOW - 2 * machine_updates.HALF_DAY, "tried": NOW - 60}, NOW, ""))
        self.assertFalse(due(None, NOW, "macos"))                   # softwareupdate asks the network: Check now's

    def test_what_is_kept_is_checked_again_as_it_is_read(self):
        os.makedirs(os.path.dirname(machine_updates.kept_path()))
        with open(machine_updates.kept_path(), "w") as f:
            f.write('{"lumen-api": {"updates": {"system": "apt", "count": 5, "security": 7, "packages": ["ok", "a;b"]},'
                    ' "ssh": {"software": "x y", "kex": "curve25519-sha256"}}, "odd": [1]}')
        kept = machine_updates.kept()
        self.assertEqual(list(kept), ["lumen-api"])
        self.assertEqual((kept["lumen-api"]["updates"]["security"], kept["lumen-api"]["updates"]["packages"]),
                         (None, ["ok"]))
        self.assertEqual(kept["lumen-api"]["ssh"], {"software": None, "kex": "curve25519-sha256"})

    def test_machines_sh_update_asks_it_for_the_command_of_the_systems_last_look(self):
        machine_updates.keep_look("lumen-api", {"system": "apt", "restart": False, "because": [], "count": 1,
                                                "security": 0, "packages": ["curl"]}, NOW)
        machine_updates.keep_look("win-box", {"system": "windows", "restart": False, "because": [], "count": 1,
                                              "security": 0, "packages": ["KB1"]}, NOW)
        for name, code, said in (("lumen-api", 0, "sudo apt update && sudo apt upgrade\n"), ("win-box", 1, ""),
                                 ("nowhere", 1, "")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(machine_updates.main(["machine_updates.py", "command", name]), code)
            self.assertEqual(out.getvalue(), said)


class SaidOnce(unittest.TestCase):
    """A machine's state turned worse, said once whichever client looks: a restart now required, else security updates
    where none waited; told kept in the store beside its updates."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        set_env(self, HOME=self.tmp)

    @staticmethod
    def kept(name, restart=False, count=0, security=0):
        machine_updates.keep_look(name, {"system": "apt", "restart": restart, "because": [], "count": count,
                                         "security": security, "packages": []}, NOW)

    def test_a_restart_now_required_is_said_once_and_again_after_it_was_done(self):
        tell = machine_updates.tell
        self.kept("lumen-api", restart=True)                       # first seen needing one: said
        self.assertEqual(tell(["lumen-api"]), [{"machine": "lumen-api", "title": "lumen-api needs a restart",
                                                "tone": "bad"}])
        self.assertEqual(tell(["lumen-api"]), [])                  # the same state: never again, by either client
        self.kept("lumen-api", restart=None)                       # a look that told nothing of it: as said
        self.assertEqual(tell(["lumen-api"]), [])
        self.kept("lumen-api")                                     # restarted: better, nothing said
        self.assertEqual(tell(["lumen-api"]), [])
        self.kept("lumen-api", restart=True)                       # required anew: said anew
        self.assertEqual([one["title"] for one in tell(["lumen-api"])], ["lumen-api needs a restart"])

    def test_security_updates_where_none_waited_are_said_a_plain_update_or_more_of_them_never(self):
        tell = machine_updates.tell
        self.kept("harbor-web", count=4)                           # plain updates: nothing
        self.assertEqual(tell(["harbor-web"]), [])
        self.kept("harbor-web", count=9, security=5)
        self.assertEqual(tell(["harbor-web"]), [{"machine": "harbor-web", "title": "harbor-web: 5 security updates",
                                                 "tone": "warn"}])
        self.kept("harbor-web", count=12, security=8)              # more of them: the same state
        self.assertEqual(tell(["harbor-web"]), [])
        self.kept("harbor-web", count=3)
        self.assertEqual(tell(["harbor-web"]), [])
        self.kept("harbor-web", count=3, security=1)
        self.assertEqual([one["title"] for one in tell(["harbor-web"])], ["harbor-web: 1 security update"])

    def test_both_at_once_say_the_restart_alone_and_a_machine_off_the_names_or_unseen_nothing(self):
        self.kept("lumen-api", restart=True, count=9, security=5)
        self.kept("db-02", restart=True)
        machine_updates.keep_look("vps-edge", None, NOW)           # tried, never seen
        self.assertEqual(machine_updates.tell(["lumen-api", "vps-edge", "nowhere"]), [
            {"machine": "lumen-api", "title": "lumen-api needs a restart", "tone": "bad"}])
        self.kept("lumen-api", count=9, security=5)                # restarted, the security ones told with it
        self.assertEqual(machine_updates.tell(["lumen-api"]), [])
        self.assertEqual(len(machine_updates.tell(["db-02"])), 1)  # left out before: told when named
        self.assertEqual(machine_updates.kept()["lumen-api"]["updates"]["security"], 5)      # its look kept as it was

    def test_nothing_to_tell_leaves_the_store_unwritten_and_one_that_cannot_be_kept_is_not_said(self):
        self.kept("lumen-api", count=2)
        with mock.patch.object(machine_updates.statefile, "update", side_effect=AssertionError("written")):
            self.assertEqual(machine_updates.tell(["lumen-api"]), [])
        self.kept("lumen-api", restart=True)
        with mock.patch.object(machine_updates.statefile, "update", side_effect=OSError("read-only")):
            self.assertEqual(machine_updates.tell(["lumen-api"]), [])
        self.assertEqual(len(machine_updates.tell(["lumen-api"])), 1)

    def test_what_was_told_is_checked_as_it_is_read(self):
        os.makedirs(os.path.dirname(machine_updates.kept_path()))
        with open(machine_updates.kept_path(), "w") as f:
            f.write('{"lumen-api": {"updates": {"system": "apt", "restart": true, "count": 0}, "told": "yes"}}')
        self.assertEqual(len(machine_updates.tell(["lumen-api"])), 1)
        self.assertEqual(machine_updates.told_state({"restart": 1, "security": True}),
                         {"restart": False, "security": True})


class TheSSHServer(unittest.TestCase):
    def test_ssh_v_tells_its_version_and_the_key_exchange_agreed(self):
        said = ("OpenSSH_10.0p2, LibreSSL 3.3.6\r\ndebug1: Reading configuration data /etc/ssh/ssh_config\r\n"
                "debug1: Remote protocol version 2.0, remote software version OpenSSH_8.4p1 Raspbian-5+deb11u3\r\n"
                "debug1: kex: algorithm: curve25519-sha256\r\ndebug1: kex: host key algorithm: ssh-ed25519\r\n")
        self.assertEqual(machine_updates.login_seen(said), {"software": "OpenSSH_8.4p1", "kex": "curve25519-sha256"})
        self.assertIsNone(machine_updates.login_seen("ssh: Could not resolve hostname x\n"))
        self.assertEqual(machine_updates.login_seen("debug1: kex: algorithm: x;rm -rf\n"), None)

    def test_which_key_exchanges_are_post_quantum(self):
        for kex in ("mlkem768x25519-sha256", f"sntrup761x25519-sha512{AT}openssh.com", "sntrup761x25519-sha512",
                    "mlkem768nistp256-sha256"):
            self.assertTrue(machine_updates.post_quantum(kex), kex)
        for kex in ("curve25519-sha256", "ecdh-sha2-nistp256", "diffie-hellman-group14-sha256", None):
            self.assertFalse(machine_updates.post_quantum(kex), kex)


if __name__ == "__main__":
    unittest.main()
