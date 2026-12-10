# Contributing

herdr-fold is made and maintained by [princesshu](https://github.com/princesshu).

## Issues

A security issue goes in a private report, not in an issue: see [Security](SECURITY.md).

If an issue or comment holds private data (a key or token, an e-mail address, an IP or MAC address, a home folder
path with your name), a robot (`.github/workflows/issue-guard.yml`) answers within a minute: it names the kinds and
where, never the data, labels the issue `private-data` and closes it, or hides the comment. Edit the data out (or open
a new issue without it) and the issue opens again by itself; revoke a key or token, as it was public for a moment. The
old text stays in the edit history until the maintainer removes it.

## Running the tests

```bash
/usr/bin/python3 -m unittest discover -s tests
```

The whole run takes over an hour on a Mac, most of it the installer's own tests (`test_install*`, `test_uninstall*`,
`test_machines_prepare*`). The rest alone, for a change that does not reach the installer:

```bash
/usr/bin/python3 lab/ci/units.py rest         # every test but the installer's; `installer` for those alone
```

The Windows scripts' tests need PowerShell 7: put `pwsh` on your `PATH`, or point `PWSH` at it; without it, they are
skipped. The tests run in temporary folders with stand-ins for herdr, Homebrew, SSH and the clipboard; they never touch
your own settings.

The remote way on a real machine runs in the lab, only when called: `python3 lab/lab.py test` brings up a Linux
machine in a container (Apple's container tool), runs `lab/tests` on it over SSH and takes it down
([the lab's README](lab/README.md)). A clean Mac, Linux on x86_64 and Windows, and the unit tests on a clean Mac,
are in its workflow on GitHub's runners, started by hand before `main` moves or a release: `gh workflow run lab`.
There the installer's tests run on three runners at once, beside the rest.

## Writing code

- Bash 3.2 (the one macOS ships), PowerShell 5.1 with a UTF-8 BOM (without one it reads a script as ANSI), Python
  3.9 with the standard library only.
- Every text a script prints goes through a key of `src/lang/en.txt`: `t key` in the shell scripts, `t("key")` in
  Python, `T 'key'` in PowerShell. A test checks that every key exists and none is unused.
- A new file the installer puts on a machine goes in `files.txt` (and `remote/files.txt` for remote machines) with its
  part (`tui`, or `both` when the Herdr app uses it too), and in the table of
  [How it is built](docs/architecture.md#whats-in-the-package).
- A new question, switch or key goes in the docs too: the docs tests check them against the code.
- Comments say what the code cannot: the why, a gotcha. None repeats the code, and no comment or docstring runs
  longer than three lines (a test checks); a longer explanation goes in `docs/`.
- A new part of the Herdr app mod, or a new state of one, goes into its styleguide in the same change
  (`app/mods/herdr-fold/styleguide.js`, drawn by the view's own code), and its picture in
  [Styleguide](docs/styleguide.md) is made again.
- A picture of a whole window, for the README or the docs, shows it in its macOS frame: rounded corners, the three
  dots top left in their neutral gray (the window not the active one). A styleguide part stays a cut-out specimen.
- A change to a theme, to the sidebar's colors or icons, to the loading sheep or to the logo (`tools/logo.swift`):
  run `/usr/bin/python3 tools/preview_colors.py`, so the theme preview and the logo show it (a test fails until then).

## Keeping up

`/usr/bin/python3 tools/check_updates.py` says whether what herdr-fold builds on moved on, and what to do: a newer
starship than the one pinned for remote machines, a newer herdr than the one last tried, a new major version of Claude
Code or Codex. GitHub runs it every Monday and mails a failed run to whoever last changed its schedule; a fork does
not run it. In a public repository GitHub turns the schedule off after 60 days without activity: the Actions tab turns
it back on.

## The font

herdr-fold Mono (`app/mods/herdr-fold/fonts/`, [Installation](docs/installation.md#the-font)) is built by
`tools/fonts.py` and committed: nothing on a user's Mac builds it. To build it again, after a change to the script or
for a new Nerd Fonts release (its version and its files' SHA-256 at the top of the script):

```bash
python3 -m pip install --user fonttools   # the script's one tool outside the standard library, for it alone
python3 tools/fonts.py                    # the release downloaded once into ~/.cache/herdr-fold/fonts
python3 tools/fonts.py --check            # whether the committed fonts are what it builds
```

`--source` reads the release's `JetBrainsMono.tar.xz`, or a folder with its `JetBrainsMonoNerdFont-*.ttf` files,
instead. fontTools 4.61.1 built the committed fonts; another version may write other bytes, which `--check` tells.

## Privacy

The privacy test checks every file and every commit for e-mail addresses, IP addresses, Tailscale names, home folder
paths, secrets and AI attribution. It also reads your own tailnet's names and addresses, and a private word list kept
outside the repository: `~/.config/herdr-fold/private-words.txt`, one name, machine or project per line.

- Run `git config core.hooksPath .githooks` once: then the privacy test runs before every commit and reads its
  message too, and a commit with something personal in it stops.
- Use placeholders in examples: `example.com`, `alpha.example`, `192.0.2.10`, `100.115.92.5`, `tail0000`, `dev`.
- `./tools/sync.sh` copies this Mac's settings into the package, leaves out a package file you edited and did not
  commit yet, and checks the files for private data; take out what it names before you commit.

## Commits

- US English, [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/): `feat:`, `fix:`, `docs:` and so
  on, an imperative subject of at most 72 characters.
- Use your GitHub noreply address as the author (GitHub → Settings → Emails), so your own address stays private.
