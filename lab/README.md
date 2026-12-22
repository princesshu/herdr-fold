# The lab

herdr-fold's test lab: a Linux machine in a container on this Mac, reached over SSH as a remote machine is, for the
remote way of the TUI and the Herdr app without a machine of your own. It runs only when called, and nothing of it
stays running afterwards.

It needs Apple's container tool (`brew install container`, macOS 26 or later); the first start fetches its kernel and
the machine's Debian image.

```bash
python3 lab/lab.py up       # a new machine from its image (built when lab/linux changed), its SSH as `lab`
python3 lab/lab.py test     # the lab's tests (lab/tests) on a machine brought up for them, and down again
python3 lab/lab.py status   # whether it runs, its image, the room its folder takes
python3 lab/lab.py reset    # a clean machine again
python3 lab/lab.py down     # the machine stopped and gone; its image stays for the next start
python3 lab/lab.py drop     # everything of the lab's gone: the machine, its images, its folder
```

| File | What it is |
|---|---|
| `lab.py` | the command above, and the `Lab` the tests use: `ssh()` runs a command on the machine as `dev` |
| `linux/Containerfile` | the machine: SSH, Python and git, a user `dev`, and `claude`, a stand-in that answers one message |
| `linux/sshd.conf`, `linux/claude` | its SSH settings (only `dev`, only by the lab's key) and the stand-in for Claude Code |
| `tests/test_machine.py` | the machine answers over SSH with what a remote machine of herdr-fold's needs, a machine's key is read through it end to end, as `./machines.sh through` reads one, and herdr-fold's own Host for a machine behind it (the Include's file, ProxyJump) reaches that machine through it |
| `tests/test_whole_way.py` | the whole remote way: `install.sh` in a home of its own adds the machine to a demo herdr and the Herdr app's core; the mod's core commits and pushes on it, its message written in a core terminal; the TUI's sidebar draws there; on a GitHub runner the app's own window takes the mod through the star, Commit and Sync; `uninstall.sh` takes the TUI's part off, then the app's; in homes of their own, each part alone and an update from the last release (main) |
| `walk.py` | the Herdr app mod's way through a change on a machine (stage, the secret question, the written message, commit, sync), shared by the whole-way test and the runners |
| `ci/mac_machine.py` | on GitHub's macOS runner: a second user, `dev`, reached through an SSH server of its own, as the lab's machine |
| `ci/units.py` | `tests/` in two halves for the `installer` and `unit` jobs, side by side, a half shared by several runners (`K/N`); together they are `tests/` whole |
| `ci/machine_side.py`, `ci/claude.cmd` | on GitHub's Linux and Windows runners: a machine's side as `machines.sh` runs it there, and a Windows stand-in for Claude Code |

Everything it keeps is in `~/.local/share/herdr-fold-lab`, never in the repository or `~/.ssh`: the container
tool's data (started with that folder when it was not running), the lab's SSH key (named `herdr-fold-lab`), the
machine's key, and `ssh_config` with `bin/ssh` and `bin/scp`, which use only these settings (ahead of a caller's own
`-F`, herdr's, as options: they write nothing), never `~/.ssh`. The machine listens on `127.0.0.1` alone, at a port
of its own each time. A whole-way run makes its demo home in that folder too and removes it afterwards: its herdr
and the app's core keep their sockets there (`XDG_RUNTIME_DIR`), within the 104 bytes macOS allows a socket's
path. `tests/test_lab.py` checks the lab itself without a machine, in the usual test run.

## On GitHub's runners

`.github/workflows/lab.yml` runs the lab where this Mac cannot: a clean Mac, Linux on x86_64 and Windows, and the unit
tests on a clean Mac. It runs only when started by hand, on GitHub's own runners, with a token that only reads and no
secrets, and only the parts a change touches, by their names (Run workflow under Actions takes them too; all of them by
default):

```bash
gh workflow run lab.yml --ref main -f parts="linux windows"
```

| Job | What it does |
|---|---|
| `mac` | (`install.sh`'s or `uninstall.sh`'s steps, the whole way to a machine) the Herdr app from its installer, `./install.sh` as a person runs it (Homebrew installs what is missing), then `ci/mac_machine.py` and `python3 lab/lab.py test`: the whole way to the runner itself as `dev`, the app's window included; when it fails, a picture of the window, kept a day |
| `installer` | (`install.sh`, `uninstall.sh`, `lib/`, a prepare script) the installer's own unit tests (`test_install*`, `test_uninstall*`, `test_machines_prepare*`), the slow half, on three runners at once, a third each (`ci/units.py installer 1/3`, `2/3`, `3/3`), beside `unit` |
| `unit` | (any other code, where it did not run on the maintainer's Mac) every other unit test in `tests/` (`ci/units.py rest`), as on the maintainer's Mac: with the Herdr app from its installer for its check of the mod, PowerShell (the runner's) for the Windows scripts, the whole history for the privacy test |
| `linux`, `windows` | (`remote/`, `machines.sh`, the mod's core on a machine) `ci/machine_side.py`: the payload `machines.sh` sends, its prepare script, the mod's core through a commit and a push, and the prepare script taking it off |

`ci/mac_machine.py` and `ci/machine_side.py` stop at once anywhere else: they add a user, start a server as root or
change the home they run in.
