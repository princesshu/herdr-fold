# Installation

herdr-fold comes for herdr's TUI, in Ghostty, and for herdr's desktop app, the Herdr app, as a mod: the same views,
the same theme and the same remote machines in both. One installer sets up either or both, and asks first which
([below](#the-tui-the-herdr-app-or-both)).

A program already on your Mac stays, whoever installed it (Ghostty from its website, ripgrep from cargo): Homebrew
gets no second copy and takes over no app. The installer names what is missing and asks before Homebrew installs it.
Nothing already there is upgraded: Ghostty updates itself, and Homebrew and the rest are yours to upgrade when you
choose (`brew upgrade`, `herdr update`). When nothing is missing, Homebrew does not run. The one exception is a herdr
older than 0.9.5, which herdr-fold needs: Homebrew's is upgraded after the same question, and one from herdr's own
installer is named with `herdr update`. During its run Homebrew cleans up nothing (old versions of your other
programs, its downloads) and its analytics count nothing; your own Homebrew settings stay as they are.

## The TUI, the Herdr app, or both

The first question picks the parts, its page in the browser showing each: `1` the TUI, `2` the Herdr app, `3` both.
The default is what is installed already, else both where the Herdr app is on this Mac, else the TUI;
`HERDR_FOLD_PARTS` answers it without the question. An install from before this question (older than 0.3.0) never
answered it: its update asks it too, also with its earlier choices kept, the Herdr app added to the default where it
is on this Mac. Each step then sets up only what the chosen parts need:

| | The TUI | The Herdr app |
|---|---|---|
| Programs | Ghostty, herdr, starship, bat, git-delta, micro | the Herdr app, from its own installer where it is missing |
| Font | herdr-fold Mono into `~/Library/Fonts` ([below](#the-font)) | none: the mod brings herdr-fold Mono, its terminals' font as the TUI's |
| Settings | Ghostty's, herdr's and starship's; a `~/.zshrc` block for herdr's panes | herdr-fold's mod, layout, themes and keys in the app |
| herdr | herdr-fold's plugins, herdr's hooks into Claude Code and Codex | none: no `herdr` runs for it |
| Remote machines | connected in herdr, with the TUI's files there | added to the app's core |

Both need gh, ripgrep, the Claude Code and Codex status line and GitHub's sign-in, and a remote machine gets git,
Python 3 and the status line for either. The two share one theme, and run side by side on one Mac; an agent belongs
to the one it was started in (herdr's own: the app and the TUI keep their agents apart).

To add the other part later, run `./install.sh` again and answer no to the update question: the first question then
starts from what is installed, and `3` adds the other. Choosing fewer parts than are installed keeps them all:
`./uninstall.sh` takes a part off ([Uninstall](uninstall.md)).

## Requirements

- A Mac with Apple silicon and macOS 15 or later: what Homebrew supports. Homebrew no longer supports Intel Macs: the
  install may get through there, but it is not supported or tested.
- Homebrew. If it is missing, the installer offers to install it.
- A coding agent, signed in: Claude Code, Codex, OpenCode or GitHub Copilot CLI (with a Copilot plan). The installer
  installs none of them; it tells you when Claude Code or Codex is missing. The Herdr app's chat draws Claude; the
  others run in a terminal tab.
- For the TUI, herdr 0.9.5 or newer. The installer installs it with Homebrew (`Brewfile`), unless a herdr from
  elsewhere (herdr's own installer, in `~/.local/bin`) is there: that one stays, without a second from Homebrew.
  Homebrew has it ready-built only for the newest macOS; on an older one it builds it first (with rust and zig, which it
  brings), which takes several minutes.
- For the Herdr app, the app itself. Where it is missing, the installer offers its own installer.

## From herdr's marketplace

With herdr already on your Mac, the whole environment is one herdr plugin, Full Setup (for the Herdr app alone,
without herdr, get the folder below):

```bash
herdr plugin install princesshu/herdr-fold
```

herdr shows what the plugin runs and asks first. Then, at the next pane you focus, the installer opens in a herdr tab
of its own, without taking the focus, and a herdr notification says
`herdr-fold's installer is ready, in a tab of its own`; there it asks the questions below, and nothing changes before
you answer. It keeps the package in `~/.local/share/herdr-fold`, as herdr's own copy moves with each version. The tab
opens once for each version; open it again any time:

```bash
herdr plugin pane open --plugin herdr-fold --entrypoint install
```

`herdr plugin update herdr-fold` brings a newer version, and the installer opens once more to put it in place, with
one question: Enter keeps your earlier choices. The sidebar and AI Sessions install alone from there too, without
the rest: their READMEs say how.

## Get the folder

```bash
git clone https://github.com/princesshu/herdr-fold.git
```

Or copy the `herdr-fold` folder to the Mac (for example with AirDrop). The folder can live anywhere; the installer
records where it is. After moving it, run `./install.sh` once in the new place.

## Start the installer

Double-click `install.command` in the folder: the installer opens in the Terminal app. Or, in Terminal:

```bash
cd herdr-fold
./install.sh
```

On macOS 15 and later, a file you downloaded or got with AirDrop may not open on a double-click, and right-click →
Open no longer helps. Go to System Settings → Privacy & Security and click **Open Anyway**. A folder you got with
`git clone` does not have this problem.

Terminal, a herdr pane or the marketplace's herdr tab are all the same to it. If Ghostty is open while it runs, it
tells you at the end to reopen it: the new settings, the theme and its icon take effect then. If something goes wrong,
see [Troubleshooting](troubleshooting.md).

## The questions

The installer starts on Enter (any other key cancels it, before anything changed); where herdr-fold is installed
already, it asks the update question below instead. Then it asks only where a decision is needed. Enter always gives
the default: the capital letter in `[Y/n]` (yes) or `[y/N]` (no). Each line it prints starts with a mark: `[✓]` done
(dim: already there), `[!]` needs attention, `[✗]` stopped, `[-]` skipped, `[+]` a copy was kept, where the line says,
`[…]` at work (its dots turn beside the time a step has taken; past 8 seconds sheep walk across the terminal, jumping
fences, in the theme's colors).

| Step | Question | When | Default |
|---|---|---|---|
| Start | `Update with your earlier choices? No: the entire install process again, step by step` | herdr-fold is installed here already, instead of Enter to start | yes: the theme, settings, status line, plugins, GitHub and machines stay as chosen, and only something new is asked about (a program Homebrew is to install, the parts for an install from before 0.3.0) |
| Start | `Install for`: `1` the TUI, `2` the Herdr app, `3` both | a first install, no to the update question, or an update of an install from before 0.3.0, which never answered it; its page opens in your browser | what is installed (for an install from before 0.3.0, with the Herdr app where it is on this Mac and never said no to), else both where the Herdr app is on this Mac, else the TUI |
| 1 Prerequisites | `Install it now?` | Homebrew is missing | yes (asks for your Mac password) |
| 1 Prerequisites | `Install it now, with its own installer from releases.herdr.dev?` | the Herdr app is chosen and not on this Mac, in a terminal (without one, or after a no, the installer names `curl -fsSL https://releases.herdr.dev/app/install.sh \| sh` for later and goes on with the rest) | yes: the app in `~/Applications`, its `herdr-app` in `~/.local/bin` |
| 2 Apps | `Go ahead with Homebrew?` | a program is missing, or Homebrew's herdr is older than 0.9.5; the lines above it name which. No: nothing is installed, and the installer stops with the `brew` commands to run | yes |
| 3 Theme | `Theme` | always: a number from the preview that opens in your browser, or a name ([Themes](themes.md)) | the current theme |
| 4 Settings | `Keep your herdr settings and add herdr-fold's? No: herdr-fold's replace them, yours are kept` | `~/.config/herdr/config.toml` is your own | yes |
| 4 Settings | `Remove them?` | an earlier version left files this one no longer uses; listed above it, several in one folder by the folder; one you changed is kept first, in `~/.local/state/herdr-fold/changed-<date>`. No: they stay, and the next install asks again | yes |
| 5 Status line | `What should the status line show next to the model?`: one checkbox list, a group for Claude Code and one for Codex, its title off for your own status line | always (↑ ↓ move, Space toggles, one Enter for both) | everything on |
| 5 Status line | `Trust them, so the status line shows there too? (Claude then also runs their own .claude settings and hooks)` | some of your Claude panes are in git repositories Claude does not trust yet (never a folder outside one, your home folder or a folder above it) | no |
| 6 Plugins | `Show your chats in herdr's Agents list?` | herdr was set up before | yes, or your last answer |
| 6 Plugins | `Let a new space ask for its folder, and herdr-fold's agents start again after a restart?` | herdr was set up before | yes, or your last answer |
| 6 Plugins | `Set up herdr-fold in the Herdr app too?` | an update of the TUI alone, the Herdr app on this Mac and never asked about | yes: its mod, layout and keys in the app, and the remote machines there too ([The Herdr app](app.md)) |
| 7 GitHub | `Sign in to GitHub now?` | the Mac is not signed in to GitHub | yes |
| 7 GitHub | `Let git push through your GitHub sign-in?` | signed in, but git does not use it yet | yes |
| 7 GitHub | `Commit author name`, `Commit author email` | git has no author yet | signed in to GitHub: your login and its noreply address (`ID+login@users.noreply.github.com`), so a commit shows no real address; else none |

Step 8 connects remote machines, for the parts set up (with the Herdr app chosen and not installed, none is, and
the step is skipped). It starts with a line: `Any network works: a machine is added by its address or name. Tailscale's,
NetBird's and this local network's machines are also offered by name.` ([Networks](remote-machines.md#networks)). Every
question there is optional:

| Question | When | Default |
|---|---|---|
| `Import machines from ~/.ssh/config?` | `~/.ssh/config` exists | no |
| `Import alpha (root@alpha.example)?` | for each machine in it, but one on your Tailscale or NetBird network by its name or address: that one is asked about only after a yes to that network's question (or with `./machines.sh tailscale`, `./machines.sh netbird`) | no |
| `Import alpha (root@alpha.example)? — already imported` | for a machine imported earlier: no takes it off the list | yes |
| `Import machines from your Tailscale network?` | Tailscale is installed | no |
| `Import mac-mini (macos, mac-mini.tail0000.ts.net)?` | for each Linux, macOS or Windows machine there that is not on the list, tagged servers and machines shared in from another tailnet too; never a Mullvad exit node, the node of someone one of your machines is shared with or an expired node (a line after the questions counts those); for one `~/.ssh/config` names, the address that file connects to | no |
| `Import mac-mini (macos, mac-mini.tail0000.ts.net)? — already imported` | for a machine imported earlier, from Tailscale, NetBird or the local network | yes |
| `user` | the user to log in with over SSH, for a machine on your Tailscale or NetBird network that `~/.ssh/config` does not name (by its name or address), and for one on the local network; one it names goes on under that name, with that file's user and key | `root` on Linux and for a NetBird machine, your Mac's user name elsewhere |
| `Import machines from your NetBird network?` | NetBird is installed; signed out, its sign-in expired or not connected, a line says so and none of its machines is offered | no |
| `Import tidepool (tidepool.netbird.cloud)?` | for each machine there that is not on the list, by its NetBird name; for one `~/.ssh/config` names, the address that file connects to. NetBird tells no system: after a yes (and the `user`) the machine is reached and its system read, and one that answers no SSH, such as a phone, is not added | no |
| `Look for machines on this local network?` | always: the machines announcing SSH (Bonjour) on the network this Mac is on now, a café's too; a yes first says so, and that any of them can claim any name. Nothing is scanned: they are listened to for 3 seconds, each looked up for 2 | no |
| `Import lab-pi (lab-pi.local)?` | for each machine announcing SSH there that is not on the list, by its `.local` name, with the name it announces where that says more (`Dev's MacBook Pro`); never this Mac; one announcing another port than 22 is named, with how to add it. After a yes and the `user`, its fingerprint question, as for a machine added by hand | no |
| `Add a machine by hand?` | always | no |
| `user`, `IP address or host name` | for a machine you add by hand | `root`, none |
| `Add another machine?` | after each one | no |
| `Trust this ED25519 key of alpha (compare it with the machine's own)?` | a machine you add by hand or from the local network that `~/.ssh/known_hosts` does not know yet: its ED25519 key's fingerprint is shown first; one that shows none is not added | no |
| `Add this route?` | a machine offered (from `~/.ssh/config`, Tailscale, NetBird, the local network or by hand) shows the host key of one on the list: the line before it names which (`studio.tail0000.ts.net is studio, already on the list: also reachable on Tailscale.`); yes makes it a route of that machine, never a second one ([One machine, several routes](remote-machines.md#one-machine-several-routes)); after a no to the Include line below, not asked: a line names `./machines.sh include` | yes |
| `Add one line at the top of ~/.ssh/config to include them (Include ~/.config/herdr-fold/ssh_config)?` | after the first yes to a route, never asked before; no keeps each machine to one route, and only `./machines.sh include` asks again | yes |
| `Create an SSH key for this Mac?` | before the first machine, when the Mac has no SSH key | yes |
| `Press Enter once it is on every machine` | after it shows the new public key, to put on each machine | Enter |

Type `y` only once the fingerprint matches the machine's own
([how to read it](remote-machines.md#what-the-installer-does-on-a-machine)); Enter alone is no, and the machine is not
added.

What the installer sets up on a machine: [Remote machines](remote-machines.md). herdr asks two questions of its own
when it connects a machine: whether it may install itself there (answer yes), and
whether it may stop an older herdr running there (answer no, the default).

Outside the installer, `./machines.sh through lumen-api` asks about the machines a machine on the list sees
([A machine behind another](remote-machines.md#a-machine-behind-another)), and `./machines.sh remove` about the ones
that go through the machine it removes:

| Question | When | Default |
|---|---|---|
| `Import build-01 (198.51.100.30, from lumen-api's ~/.ssh/config) through lumen-api?` | for each machine lumen-api sees that this Mac does not reach itself and that is not on the list, by where it saw it: also `Import db-02 (db-02.local, next to lumen-api) through lumen-api?`, `Import ci-runner (ci-runner.tail0000.ts.net, lumen-api's Tailscale) through lumen-api?`, `Import tidepool (tidepool.netbird.cloud, lumen-api's NetBird) through lumen-api?`; then the `user` (its Host's there, else `root`) | no |
| `Trust this ED25519 key of build-01, read through lumen-api (compare it with the machine's own)?` | always, after its fingerprint, read end to end through lumen-api; Enter alone is no, and the machine is not added | no |
| `Put this computer's public key on build-01, through lumen-api's own login?` | the machine does not take this Mac's key; never where lumen-api's Host for it logs in with a certificate or a security key. Yes: lumen-api logs in with its own key and adds this Mac's public key there | no |
| `Put this computer's public key on studio? It asks for your password there once.` | `./machines.sh login`, for each machine that does not take this Mac's key and lets a password in | yes |
| `Take build-01 off too? It goes through lumen-api.`, `Take build-01 and db-02 off too? They go through lumen-api.` | removing a machine others go through. Yes: they come off first; no: it stays their jump host by its address | no |

## What changes on your Mac

For either part:

- `~/.config/herdr-fold/`: the package's scripts, themes and texts, its license, its changelog (About's What's new) and
  the notices of what it builds on, this Mac's settings (`statusline.json`, `machines.txt`, and `ssh_config`,
  herdr-fold's own Hosts, once a machine has several routes or is reached through another) and `setup-folder`, where the
  `herdr-fold` folder is (for Add a machine, the Machines view and the app's Machines tab); with the TUI, its plugins
  too.
- Claude Code's `statusLine` in `~/.claude/settings.json`, and Codex's `[tui] status_line` in its `config.toml` (its
  `CODEX_HOME`, else `~/.codex`).
- `~/.cache/herdr-fold/`: the preview's helpers, compiled the first time a PDF, an SVG, a page, a video or an audio
  file is shown, and in `herdr-core/` the Herdr app's core's Windows build for a Windows machine, once checked
  ([Remote machines](remote-machines.md#what-the-installer-does-on-a-machine)): only the version in use.
- `~/.local/share/herdr-fold`: only when installed from herdr's marketplace, the package itself: herdr keeps its
  copy in a folder per version, so Ctrl+B, Shift+M, the next update and the uninstaller run from this one.

For the TUI:

- `~/.config/ghostty/config`, `~/.config/starship.toml`: replaced. Your own versions are kept. Ghostty starts herdr
  from Homebrew's folders, or from `~/.local/bin`, where herdr's own installer puts it: a herdr that
  did not come from Homebrew stays the one, without a second from Homebrew. One elsewhere gets a link to make in
  `~/.local/bin` (mise's through its shim, which outlives `mise upgrade`); with a Homebrew herdr there too, the
  installer says which one Ghostty starts.
- `~/.config/herdr/config.toml`: replaced, or, if you answer yes to the question above, herdr-fold's are added to yours
  between `# >>> herdr-fold >>>` and `# <<< herdr-fold <<<` marks.
- `~/.zshrc`: one marked block that loads the herdr pane environment, only inside herdr panes.
- `~/Library/Fonts/`: herdr-fold Mono's four files and its license, `herdr-fold-Mono-OFL.txt` ([below](#the-font)).
- herdr plugins (the sidebar, AI Sessions, Spaces) and the herdr integrations for Claude and Codex; a
  herdr-sidebar of your own stays, and is named ([The sidebar](sidebar.md)), as is a plugin of yours that also sets
  herdr's Agents list or acts on every new tab. One of the three you installed alone from herdr's marketplace gives
  its place to the installer's copy, and the uninstaller names the command that brings it back.
- The theme's colors for the sidebar, in `~/.local/state/herdr/plugins/herdr-fold.sidebar/colors.json`.
- In `~/.local/state/herdr/plugins/herdr-fold.spaces/`: the spaces named after their folder (`spaces.json`),
  so a renamed folder renames its space, and the space in front with the one before it (`focus.json`), so Esc
  in the folder picker goes back there.
- `~/.config/ghostty/herdr-fold-paste`: Cmd + V as the paste that asks first in another space and Cmd + Shift + V as
  Ghostty's own ([Pasting](usage.md#pasting)); there while Settings has it ask and no remote machine is saved.
- `~/.config/ghostty/herdr-fold-icon`: which app icon Ghostty shows (the theme's), a PNG written into
  `~/.local/state/herdr-fold/ghostty-icon/`.

For the Herdr app, in its home (`~/.config/herdr-app`, or `HERDR_APP_HOME`): herdr-fold's mod (`mods/herdr-fold`), its
layout (`layouts/herdr-fold.json`), its themes (`themes/herdr-fold*.json`: the layout's own and the TUI's twelve), its
keys (the `layout:herdr-fold` section of `keys.json`; the app's own Cmd + V moves from `terminal` to `global`, and back
with the uninstaller), and the preview tab's pictures of images and PDFs (`herdr-fold-pictures/`, a day at most). Your
own mods, layouts, themes and keys stay. An update takes off what an earlier version put there and this one no longer
brings: a theme, a key, and, with the app closed, a setting the mod no longer keeps.

The first install shows herdr-fold's layout: in a running app at once, else at the app's next start, when the app's
own welcome stays shut too (its Choose your panels is about the app's own layout's two panels; every panel stays on,
and the palette's Welcome opens it). The app writes its own keys at its first start, and a `keys.json` there before
would be taken for yours, without them: an app never started opens behind the installer once, as after an update,
and herdr-fold's keys join its own; where it does not open, they join them at the next `./install.sh`. A `keys.json`
an earlier installer made that way, with none of the app's own keys in it (no Cmd + Q, no Cmd + W), is set aside in
`~/.local/state/herdr-fold/` and the app writes its own the same way; herdr-fold's keys and any of yours from it join
them, and the file goes, or, with keys of yours in it, is kept in `changed-<date>/`. A `keys.json` with the app's own
keys is never set aside.

Only when you say yes, or when something is missing:

- a new SSH key, `~/.ssh/id_ed25519` and `~/.ssh/id_ed25519.pub`, and a `Host *` block in `~/.ssh/config` that uses it
  for every host (with the macOS Keychain);
- `~/.ssh/known_hosts`: the key of each machine you trust, and of one with several routes under its Host's name,
  `herdr-fold.<name>`, from the key already trusted, or of one behind another machine, read end to end through it; and
  the key of a jump host taken off the list but kept for the machines behind it, at the address they jump by;
- `~/.ssh/config`: one `Include ~/.config/herdr-fold/ssh_config` line at its top, with a comment line naming
  herdr-fold, for a machine's other routes or one reached through another (`./uninstall.sh` takes them off);
- `~/.zprofile`: Homebrew's `brew shellenv` line, when the installer installs Homebrew;
- git's global commit author (`user.name`, `user.email`), only if none is set, and git's GitHub sign-in through `gh`;
- `~/.claude.json`: the projects you let Claude trust, so the status line shows there.

What is yours is saved first, in `~/.local/state/herdr-fold/`:

- `original/`: your own files, as they were before the first install, your herdr settings too when herdr-fold's part
  is added to them. Replaced files come back when you uninstall; the copy of your herdr settings stays.
- `changed-<date>/`: installed files you edited, kept when a newer install replaces them. Never deleted.

No copy of herdr-fold's own files is kept: the package has them.

It never touches your chats (Claude's, Codex's, OpenCode's and Copilot's sessions and their names) or herdr's own data.

## The font

herdr-fold Mono is the one monospace font of both parts: Ghostty's, and in the Herdr app its layout's terminals and
the code its views draw (a chat's Markdown keeps the app's JetBrains Mono, which has its letters). It is JetBrains
Mono with Nerd Fonts' icons at full size (JetBrainsMono Nerd Font, whose drawing it keeps), renamed, as its license
asks of a changed font, with three changes:

- Its line is 10% taller, the room split evenly above and below the text: a row of the TUI and of the app is as tall,
  where Ghostty's `adjust-cell-height` did it before for the TUI alone.
- The symbols Claude Code, Codex, herdr and starship print that the font lacked are drawn from its own glyphs, so no
  other font fills them in smaller or off the line: ⏺ (Claude's bullet, the font's ●), ⎿ (its └), the spinner's
  ✢ ✳ ✻ ✽ and ◐ ◓ ◑ ◒, ⏵ ⏸ ⏹ of the modes and tasks, the task list's ✔ ◼ ◻, /context's ⛁ ⛀ ⛶ ⛝, starship's ⇡ ⇣ ⇕,
  ↻ ↵ ↳ ↯ ⇆, Codex's ☑ ⓘ and math signs (⁻ ₊ …), and more. Emoji, other scripts and herdr-fold's own plain marks
  (✦ ⌕ ⎇ …) stay with the system's fonts.
- herdr's ▾ ▸ before a machine in its Spaces list are drawn as the sidebar's chevrons, so every fold on the screen
  looks alike; any other program's ▾ ▸ in these terminals shows them too.

The TUI's installer puts it in `~/Library/Fonts`, where Ghostty finds it by name; the uninstaller takes it off again.
A JetBrainsMono Nerd Font an earlier version installed with Homebrew stays: `brew uninstall --cask
font-jetbrains-mono-nerd-font` takes it off. The Herdr app loads the mod's own copy, so the app alone needs no
install. Its license, the SIL Open Font License 1.1, is beside each copy.

## Run it again

Run `./install.sh` again any time, for example after getting a newer `herdr-fold` folder, to add a machine or to add the
other part ([above](#the-tui-the-herdr-app-or-both)). What is done is skipped, what changed is updated, and what an
earlier version left behind is listed and removed once you say yes (one you changed is saved first); an earlier
release's plugin, Workspaces or Tab Layout, comes off herdr, and the chat column of 0.3.0 and before (a pane named
`conversations` before the right column) closes in every tab, here and on the connected machines, the chats it
archived staying archived. Your parts, theme, status line choices and machine list
stay.

What runs takes the new version at once. In a running herdr every sidebar starts it in place, on the folder it
shows. A running Herdr app closes for the update and opens again behind the installer, so it loads the new mod and
keeps nothing an earlier version left in it; your terminals keep running.

### A newer version

The sidebar and the Herdr app look for a newer herdr-fold once a day: they ask api.github.com for its latest release,
with the request alone (no id, no cookie), and keep the answer in `~/.local/state/herdr-fold/update.json`. While a newer
one is out, the sidebar has a dot on More (its Settings… then opens at About), and the app's status bar says `herdr-fold
0.5.0 is out` (a press opens herdr-fold's Settings at About): About names the version installed and the newer one, how
to update (`herdr plugin update herdr-fold` where herdr's marketplace installed it, and the installer opens in a herdr
tab; else `git pull` in a checkout, or the newer folder in a zip's place, then `./install.sh`) and its release notes;
Check now there looks at once, and says Couldn't check, with the time of the last look that answered, when GitHub does
not. After an update, one notice says it (a herdr notification; the app's toast opens What's new when clicked). About's
Check for updates automatically turns the daily look off and on again; `HERDR_FOLD_NO_UPDATE_CHECK=1`, where the sidebar
or the app starts, keeps it off; Check now still looks. The installer's last line names the version too. A machine the
installer never ran on (a remote one) does not ask.

The same switch and the same variable hold the other daily request: the model prices Usage's costs are counted with
(LiteLLM's public table from raw.githubusercontent.com, the request alone, kept in
`~/.local/state/herdr-fold/prices.json`). Off, or with no answer, the last table fetched is used, else the one that
came with herdr-fold.

## Switches

| Variable | Effect |
|---|---|
| `HERDR_FOLD_YES=1` | no questions: every answer is the default |
| `HERDR_FOLD_PARTS=tui`, `app` or `both` | the parts to install, without the first question, or on an update the app's |
| `HERDR_FOLD_NO_BREW=1` | skip the Homebrew installs |
| `HERDR_FOLD_NO_MACHINES=1` | skip the remote machines step |
| `HERDR_FOLD_CONFIG=add` or `replace` | the answer for your own herdr settings, without the question |
| `HERDR_FOLD_VERBOSE=1` | show every item instead of one summary line per step |
| `HERDR_FOLD_LANG=<code>` | the language of the installer's texts (see [Translating](translating.md)) |
| `HERDR_FOLD_NO_UPDATE_CHECK=1` | for the sidebar and the Herdr app: no daily look for a newer version, nor for the model prices ([above](#a-newer-version)) |

In the herdr tab the marketplace opens, the installer always asks: `HERDR_FOLD_YES` and `HERDR_FOLD_CONFIG` left in
herdr's environment are dropped there.

The commit message writer (Cmd + Shift + C and the sidebar's ✦) has a switch of its own, `HERDR_COMMIT_AI`: see
[Commit and push](usage.md#commit-and-push).

## GitHub sign-in

The sidebar's Sync and Cmd + Shift + C push with plain git, through your GitHub sign-in. The installer signs you in
with GitHub's command-line tool: your browser opens, and you approve with the one-time code shown. The access is kept
in the Mac's Keychain. Later, by hand:

```bash
gh auth login --web
gh auth setup-git
```
