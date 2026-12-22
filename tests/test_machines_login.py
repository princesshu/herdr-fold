"""./machines.sh login: the machines that do not take this Mac's key (another Mac in the old one's place, a key whose
passphrase the keychain does not know) take it again, by their own password once, and herdr connects to them again."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from support import catalog_text, copy_package, host_key, run_in_terminal, stubs

AT = "@"
STUDIO, HARBOR, OTHER = map(host_key, ("FakeHostKeyOfStudio", "FakeHostKeyOfHarbor", "FakeHostKeyOfSomeone"))
LISTED = (f"studio | root{AT}192.0.2.10 | linux | {STUDIO[1]}\n"
          f"harbor-web | root{AT}192.0.2.11 | linux | {HARBOR[1]}\n")
# a machine shows its key of ~/keys (no login asked, ~/shown's where that has one), refused where ssh knows another;
# one in ~/refusing (its address, then what it lets in) refuses until its address is in ~/taken, where the fake
# ssh-copy-id puts it (not a machine in ~/stubborn), or while the key is locked and ~/agent does not hold it
SSH = r"""#!/bin/bash
alias= known= none= strict= given=
while [ $# -gt 0 ]; do
  case "$1" in
    -G) given=1; shift ;;
    -o) case "$2" in
          HostKeyAlias=*) alias=${alias:-${2#*=}} ;;
          UserKnownHostsFile=*) known=${known:-${2#*=}}; known=${known%% *} ;;
          StrictHostKeyChecking=*) strict=${strict:-${2#*=}} ;;
          PreferredAuthentications=none) none=1 ;;
        esac; shift 2 ;;
    -p|-l) shift 2 ;; --) shift; break ;; -*) shift ;; *) break ;;
  esac
done
target=$1 at=${1#*@}
[ -z "$given" ] || { printf 'hostname %s\nport 22\n' "$at"; exit 0; }
if grep -qxF "$at" "$HOME/off" 2>/dev/null; then
  echo "ssh: connect to host $at port 22: Operation timed out" >&2; exit 255
fi
key=$(sed -n "s/^$at //p" "$HOME/keys")
[ -z "$none" ] || [ ! -f "$HOME/shown" ] || key=$(sed -n "s/^$at //p" "$HOME/shown")
if [ -n "$known" ] && [ "$strict" = yes ]; then
  grep -qxF "$alias $key" "$known" || { echo "Host key verification failed." >&2; exit 255; }
elif [ -n "$known" ]; then printf '%s %s\n' "${alias:-$at}" "$key" >> "$known"
fi
[ -z "$none" ] || { echo "$target: Permission denied (publickey,password)." >&2; exit 255; }
if grep -q "^$at " "$HOME/refusing" 2>/dev/null && ! grep -qxF "$at" "$HOME/taken" 2>/dev/null; then
  echo "$target: Permission denied ($(sed -n "s/^$at //p" "$HOME/refusing"))." >&2; exit 255
fi
if [ -f "$HOME/locked" ] && [ ! -f "$HOME/agent" ]; then
  echo "$target: Permission denied (publickey,password)." >&2; exit 255
fi
exit 0
"""
COPY_ID = r"""#!/bin/bash
echo "ssh-copy-id $*" >> "$HOME/calls"
at=${!#}; at=${at#*@}
grep -qxF "$at" "$HOME/stubborn" 2>/dev/null || echo "$at" >> "$HOME/taken"
"""
SSH_ADD = r"""#!/bin/bash
echo "ssh-add $*" >> "$HOME/calls"
case $1 in
  -L) cat "$HOME/agent" 2>/dev/null ;;
  --apple-load-keychain) [ ! -f "$HOME/keychain" ] || cat "$HOME/.ssh/id_ed25519.pub" > "$HOME/agent" ;;
  --apple-use-keychain) cat "$2.pub" > "$HOME/agent" ;;
esac
"""
HERDR = r"""#!/bin/sh
echo "herdr $*" >> "$HOME/calls"
[ "$*" = "machine list --json" ] && cat "$HOME/herdr.json"
exit 0
"""


class Login(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(self.home, ".ssh"))
        os.makedirs(os.path.join(self.home, ".config", "herdr-fold"))
        self.write(".config/herdr-fold/machines.txt", LISTED)
        self.write("keys", f"192.0.2.10 {STUDIO[0]}\n192.0.2.11 {HARBOR[0]}\n")
        self.write("herdr.json", json.dumps([{"label": "studio", "id": "m1", "target": f"root{AT}192.0.2.10"},
                                             {"label": "harbor-web", "id": "m2", "target": f"root{AT}192.0.2.11"}]))
        self.pkg = copy_package(os.path.join(self.tmp, "pkg"))
        fakes = stubs(os.path.join(self.tmp, "stubs"), {
            "ssh": SSH, "ssh-copy-id": COPY_ID, "herdr": HERDR, "tailscale": "#!/bin/sh\nexit 1\n",
            "netbird": "#!/bin/sh\nexit 1\n", "ssh-add": SSH_ADD})
        self.env = {"HOME": self.home, "PATH": f"{fakes}:/usr/bin:/bin:/usr/sbin:/sbin", "TERM": "dumb",
                    "HERDR_FOLD_SSH_ADD": os.path.join(fakes, "ssh-add"), "PYTHONDONTWRITEBYTECODE": "1"}

    def write(self, rel, text):
        with open(os.path.join(self.home, rel), "w") as f:
            f.write(text)

    def key(self, passphrase=""):
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-C", "", "-N", passphrase, "-f",
                        os.path.join(self.home, ".ssh", "id_ed25519")], check=True, capture_output=True)

    def calls(self, name):
        try:
            with open(os.path.join(self.home, "calls")) as f:
                return [line for line in f.read().splitlines() if line.startswith(name)]
        except FileNotFoundError:
            return []

    def login(self, *names, answers=None):
        shown, ended = run_in_terminal(["/bin/bash", os.path.join(self.pkg, "machines.sh"), "login", *names], self.env,
                                       (answers or (lambda line: "")), timeout=60)
        self.assertTrue(ended, shown)
        return " ".join(shown.split())                      # a long line is broken where the terminal ends

    def says(self, key, *args):
        return " ".join(catalog_text(key, *args).split())

    def test_a_new_macs_key_goes_onto_each_machine_that_refuses_it_and_herdr_connects_again(self):
        self.key()
        self.write("refusing", "192.0.2.10 publickey,password\n")
        shown = self.login()
        self.assertIn(self.says("machines.why_login", "studio"), shown)
        self.assertIn(self.says("machines.login_put", "studio"), shown)
        self.assertIn(self.says("machines.login_in", "studio"), shown)
        copied, = self.calls("ssh-copy-id")                                           # harbor-web takes it already
        self.assertTrue(copied.startswith(f"ssh-copy-id -i {self.home}/.ssh/id_ed25519.pub -o "), copied)
        self.assertTrue(copied.endswith(f" -- root{AT}192.0.2.10"), copied)
        self.assertEqual(self.calls("herdr machine reconnect"), ["herdr machine reconnect m1"])

    def test_no_leaves_a_machine_as_it_is(self):
        self.key()
        self.write("refusing", "192.0.2.10 publickey,password\n")
        self.login("studio", answers=lambda line: "n")
        self.assertEqual((self.calls("ssh-copy-id"), self.calls("herdr machine reconnect")), ([], []))

    def test_a_key_with_a_passphrase_the_keychain_does_not_know_is_asked_for_once_and_nothing_is_put_anywhere(self):
        # the keys came over with the Mac, the keychain's word for them did not
        self.key("a passphrase")
        self.write("locked", "")
        shown = self.login()
        self.assertIn(self.says("machines.login_passphrase", "~/.ssh/id_ed25519"), shown)
        self.assertIn(self.says("machines.login_keep"), shown)
        self.assertEqual(self.calls("ssh-add --apple-use-keychain"),
                         [f"ssh-add --apple-use-keychain {self.home}/.ssh/id_ed25519"])
        self.assertEqual(self.calls("ssh-copy-id"), [])
        self.assertEqual(len(self.calls("herdr machine reconnect")), 2)

    def test_a_passphrase_the_keychain_knows_is_not_asked_for(self):
        self.key("a passphrase")
        for name in ("locked", "keychain"):
            self.write(name, "")
        shown = self.login("studio")
        self.assertIn(self.says("machines.login_in", "studio"), shown)
        self.assertEqual(self.calls("ssh-add --apple-use-keychain"), [])

    def test_a_mac_without_a_key_makes_one_that_names_nobody(self):
        self.write("refusing", "192.0.2.10 publickey,password\n192.0.2.11 publickey,password\n")
        self.assertIn(self.says("install.ssh_key_ask"), self.login())
        with open(os.path.join(self.home, ".ssh", "id_ed25519.pub")) as f:
            self.assertEqual(f.read().split()[2:], ["herdr-fold"])       # no name of the account's or this Mac's
        self.assertEqual(len(self.calls("ssh-copy-id")), 2)

    def test_a_machine_that_lets_keys_alone_in_gets_the_line_to_add(self):
        self.key()
        self.write("refusing", "192.0.2.10 publickey\n")
        shown = self.login()
        self.assertIn(self.says("machines.login_keys_only", "studio", "studio"), shown)
        with open(os.path.join(self.home, ".ssh", "id_ed25519.pub")) as f:
            self.assertIn(f.read().split()[1], shown.replace(" ", ""))
        self.assertEqual(self.calls("ssh-copy-id"), [])

    def test_the_password_goes_only_to_the_machine_the_list_knows_and_forwards_nothing(self):
        self.key()
        self.write("refusing", "192.0.2.10 publickey,password\n")
        self.login("studio")
        copied, = self.calls("ssh-copy-id")
        for option in ("StrictHostKeyChecking=yes", "HostKeyAlias=herdr-fold.studio", "GlobalKnownHostsFile=/dev/null",
                       "ForwardAgent=no", "ClearAllForwardings=yes"):
            self.assertIn(f"-o {option} ", copied)
        with open(os.path.join(self.home, ".ssh", "known_hosts")) as f:        # where herdr's own strict ssh looks
            self.assertEqual(f.read(), f"192.0.2.10 {STUDIO[0]}\n")

    def test_another_machine_answering_in_its_place_gets_no_password_and_no_trust(self):
        self.key()
        self.write("refusing", "192.0.2.10 publickey,password\n")
        self.write("shown", f"192.0.2.10 {OTHER[0]}\n")
        shown = self.login("studio")
        self.assertIn(self.says("machines.why_host_key", "studio"), shown)
        self.assertNotIn(self.says("machines.login_put", "studio"), shown)
        self.assertEqual((self.calls("ssh-copy-id"), self.calls("herdr machine reconnect")), ([], []))
        self.assertFalse(os.path.exists(os.path.join(self.home, ".ssh", "known_hosts")))

    def test_a_machine_listed_without_its_key_is_asked_about_by_its_fingerprint_enter_alone_a_no(self):
        self.key()
        self.write(".config/herdr-fold/machines.txt", f"studio | root{AT}192.0.2.10 | linux\n")
        self.write("refusing", "192.0.2.10 publickey,password\n")
        shown = self.login()
        self.assertIn(self.says("machines.hostkey_ask", "studio"), shown)
        self.assertIn(STUDIO[1], shown.replace(" ", ""))
        self.assertEqual(self.calls("ssh-copy-id"), [])
        self.login(answers=lambda line: "y")
        self.assertEqual(len(self.calls("ssh-copy-id")), 1)

    def test_a_windows_machine_is_told_where_the_line_goes(self):
        self.key()
        self.write(".config/herdr-fold/machines.txt", LISTED.replace("192.0.2.10 | linux", "192.0.2.10 | windows"))
        self.write("refusing", "192.0.2.10 publickey,password\n")
        self.assertIn(self.says("machines.login_windows", "studio"), self.login("studio"))
        self.assertEqual(self.calls("ssh-copy-id"), [])

    def test_a_wrong_password_is_said_and_herdr_left_alone(self):
        self.key()
        self.write("refusing", "192.0.2.10 publickey,password\n")
        self.write("stubborn", "192.0.2.10\n")
        self.assertIn(self.says("machines.login_not_put", "studio"), self.login("studio"))
        self.assertEqual(self.calls("herdr machine reconnect"), [])

    def test_one_away_for_another_reason_says_so_and_all_in_says_that(self):
        self.key()
        self.write("off", "192.0.2.10\n")
        shown = self.login()
        self.assertIn(self.says("machines.why_no_answer", "studio"), shown)
        self.assertIn(self.says("machines.login_all"), shown)
        self.assertIn(self.says("machines.not_listed", "kelp-ci"), self.login("kelp-ci"))


if __name__ == "__main__":
    unittest.main()
