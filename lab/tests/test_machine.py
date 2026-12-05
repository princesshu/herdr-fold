"""The lab's machine itself: it answers over SSH with what a remote machine of herdr-fold's needs. Run by
python3 lab/lab.py test, on the lab's machine (a container, or a runner's own: lab/ci)."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [LAB, os.path.join(os.path.dirname(LAB), "core")]
import lab  # noqa: E402
import machine_updates  # noqa: E402
import machines  # noqa: E402


class Machine(unittest.TestCase):
    def test_it_answers_over_ssh_with_python_git_and_the_stand_in_claude(self):
        # the stand-in where Claude Code's installer puts it, or on the PATH (the container's /usr/local/bin)
        out = lab.Lab().ssh('PATH="$HOME/.local/bin:$PATH"; python3 --version && git --version && claude -p x '
                            "</dev/null")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("Python 3", out.stdout)
        self.assertIn("feat: change the lab files", out.stdout)

    def test_its_restart_and_updates_are_read_over_ssh_never_as_root(self):
        # machine_updates.py's look as networks.py runs it after a login: its script on the input, the network asked
        command, script = machine_updates.probe("linux", True)
        done = subprocess.run([os.path.join(lab.Lab().bin, "ssh"), "lab", command], input=script, capture_output=True,
                              text=True, timeout=600)
        found = machine_updates.read(done.stdout)
        self.assertIsNotNone(found, done.stdout[-2000:] + done.stderr[-2000:])
        self.assertIn(found["system"], machine_updates.SYSTEMS)

    def test_its_ssh_server_tells_its_version_and_a_post_quantum_key_exchange(self):
        done = subprocess.run([os.path.join(lab.Lab().bin, "ssh"), "-v", "lab", "exit"], capture_output=True,
                              text=True, stdin=subprocess.DEVNULL, timeout=120)
        seen = machine_updates.login_seen(done.stderr) or {}
        self.assertTrue(seen.get("software") and machine_updates.post_quantum(seen.get("kex")), done.stderr[-2000:])

    def test_a_key_is_read_end_to_end_through_it(self):
        # ./machines.sh through reads a machine's key through the machine in front of it before trusting it: here the
        # one behind is the lab machine's own SSH server, at the address and port SSH names on the machine itself
        machine = lab.Lab()
        where = machine.ssh("echo $SSH_CONNECTION").stdout.split()
        self.assertEqual(len(where), 4, where)
        with open(os.path.join(machine.home, "known_hosts")) as f:
            own = " ".join(f.read().split()[1:3])
        home = tempfile.mkdtemp(prefix="through-", dir=machine.home)
        self.addCleanup(shutil.rmtree, home)
        done = subprocess.run(["bash", "-c", '. ./machines.sh; through_key behind lab dev "$1" "$2"', "machines.sh",
                               where[2], where[3]], cwd=os.path.dirname(LAB), capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=120,
                              env={"HOME": home, "PATH": f"{machine.bin}:/usr/bin:/bin"})
        self.assertEqual(done.stdout.strip(), own, done.stderr)

    def test_herdr_folds_own_host_reaches_a_machine_behind_another_through_it(self):
        # a machine behind another as herdr-fold writes it (core/machines.py ssh_file, the Include's): its own Host,
        # herdr-fold.behind, at the address the lab machine knows itself by, ProxyJump lab; its key trusted under that
        # one name, as ./machines.sh through leaves it
        machine = lab.Lab()
        where = machine.ssh("echo $SSH_CONNECTION").stdout.split()
        self.assertEqual(len(where), 4, where)
        with open(os.path.join(machine.home, "known_hosts")) as f:
            own = " ".join(f.read().split()[1:3])
        home = tempfile.mkdtemp(prefix="behind-", dir=machine.home)
        self.addCleanup(shutil.rmtree, home)
        listed = [{"name": "lab", "target": "lab", "routes": []},
                  {"name": "behind", "target": "herdr-fold.behind",
                   "routes": [{"address": where[2], "port": int(where[3]), "user": "dev", "through": "lab"}]}]
        paths = {name: os.path.join(home, name) for name in ("herdr-fold", "known_hosts", "config")}
        with open(paths["herdr-fold"], "w") as f:
            f.write(machines.ssh_file(listed))
        with open(paths["known_hosts"], "w") as f:
            f.write(f"herdr-fold.behind {own}\n")
        with open(paths["config"], "w") as f:             # as a person's ~/.ssh/config with the Include, the lab's Host
            f.write(f'Include "{paths["herdr-fold"]}"\nInclude "{os.path.join(machine.home, "ssh_config")}"\n'
                    f'Host herdr-fold.behind\n  IdentityFile "{os.path.join(machine.home, "key")}"\n'
                    f'  IdentitiesOnly yes\n  UserKnownHostsFile "{paths["known_hosts"]}"\n'
                    "  StrictHostKeyChecking yes\n  BatchMode yes\n  ConnectTimeout 10\n")
        done = subprocess.run(["/usr/bin/ssh", "-F", paths["config"], "herdr-fold.behind", "echo behind $USER"],
                              capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120,
                              env={"HOME": home, "PATH": "/usr/bin:/bin"})
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "behind dev"), done.stderr)
        self.assertIn("ProxyJump lab", machines.ssh_file(listed))


if __name__ == "__main__":
    unittest.main()
