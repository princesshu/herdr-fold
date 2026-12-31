# Security

## Reporting a vulnerability

Report it privately to the maintainer, [princesshu](https://github.com/princesshu): on this repository's **Security**
tab, click **Report a vulnerability**. Please do not open a public issue for it.

## Supported versions

The latest state of the `main` branch.

## What the installer changes

The installer replaces settings files, adds a block to `~/.zshrc`, sets Claude Code's and Codex's status lines, and
links herdr plugins; it saves your own files first. The full list:
[What changes on your Mac](docs/installation.md#what-changes-on-your-mac). Installed from herdr's marketplace, the
plugin runs one check on herdr's start and on each pane's focus (`lib/offer_install.sh`: whether this version was
offered, by a mark file) and opens the installer in a herdr tab, with the same questions; nothing else runs before you
answer.

## The network

herdr-fold's own code asks two things of the network, each once a day at most and with the request alone (no id, no
cookie, nothing about you, your sessions or your models): api.github.com for its latest release (at once on Check now),
and raw.githubusercontent.com for LiteLLM's public table of model prices (`core/prices.py`, for Usage's costs: asked
only when costs are read, kept in `~/.local/state/herdr-fold/prices.json`; without an answer the last one, else the
table that came with herdr-fold, is used). Check for updates automatically in herdr-fold's Settings, under About (More's
Settings… in the TUI sidebar, the sidebar's Settings in the Herdr app), or `HERDR_FOLD_NO_UPDATE_CHECK=1` turns both
off: [A newer version](docs/installation.md#a-newer-version). Everything else goes where you ask: git to the
repository's remote, gh to GitHub, the AI tool to its own service.

Usage's token counts are read from Claude's and Codex's own session files on this machine and kept by the hour in
`~/.local/state/herdr-fold/usage-index.json`, readable by you alone: numbers, each session's id and folder, the
models' names; no message's text, and nothing of it leaves the machine. A monthly budget you set for an agent on an
API key is kept in `usage.json` there, with the budget notices you dismissed. The CSV is made from the same numbers,
with each conversation's title; a title that would start a formula in a spreadsheet is written after an apostrophe.
The Herdr app's Export CSV writes it only where macOS's own save panel says, on your press, and over a file there
only as that panel asks; the Budget… fields take an amount and nothing else, handed to herdr-fold's own code as one
argument.

## Remote machines

herdr-fold reaches remote machines over SSH with keys. A machine is its ED25519 host key: the machine list keeps each
one's fingerprint, and a machine offered again under another address that shows a listed key is that machine, a route
of it, never a second one.

The connection is the system OpenSSH's, with its own defaults: herdr-fold never narrows its key exchange, so a session
takes the post-quantum one, against traffic recorded now to be decrypted later, wherever the machine's sshd offers it:
`mlkem768x25519-sha256` (OpenSSH 10's default) or `sntrup761x25519-sha512` (OpenSSH 9.0 and later). A machine with an
older OpenSSH, or one set to classical key exchange alone, does not, and OpenSSH 10.1 and later warns of it as it
connects. The status check's own login (`ssh -v`) tells which key exchange the machine agreed: where it is a classical
one, the machine's properties in both clients say so (`OpenSSH 8.4 · classical key exchange`), read from that login's
words alone, never another connection, the version and the exchange's name each checked against a strict pattern. The
keys, ED25519 like the one the installer makes, are not post-quantum (OpenSSH has no such key yet): a key
is at risk only from a quantum computer at hand during a login, never afterwards.

What each source of a machine proves, and how its key comes to be trusted:

| Source | What it proves | Its host key |
|---|---|---|
| `~/.ssh/config` | your own Host | ssh trusts it on the first connection (`accept-new`) and checks it against that key from then on |
| Tailscale | its coordination server signed the machine into your network | trusted on the first connection, as above; where Tailscale has a record of the key, it tells a machine already on the list, and a machine that shows another key is refused before anything of it is added, its key never trusted; a route to a listed machine only when it shows that machine's own key now (offline or silent: none) |
| NetBird | its management server signed the machine into your network | trusted on the first connection, as above; NetBird keeps no record of the key, so a route to a listed machine only when it shows that machine's own key now (silent: none), never on NetBird's word alone |
| by address | nothing: whatever answers there | its fingerprint is shown and asked about first (the default is no): compare it with the machine's own before you answer; only that key is trusted, and a machine that shows none is not added |
| Bonjour | nothing: any machine on the network this Mac is on can announce any name | none is looked for without a question of its own; its fingerprint is shown and asked about first (the default is no), as by address; a route to a listed machine only when it shows that machine's own key now (silent: none), never by the name it announces |
| another machine's list | nothing: what a machine on the list says it sees | its fingerprint, read end to end through that machine, is shown and asked about first (the default is no), whatever network the machine is on, never trusted on the first connection; only that key is trusted, under the machine's own Host name, never beside another key trusted there; one that shows a listed machine's key is that machine, never a second one |

A machine with several routes, or one behind another, has a Host of herdr-fold's own (`~/.config/herdr-fold/ssh_config`,
which one Include line at the top of `~/.ssh/config` brings in, on a yes): every route looks its key up under that
Host's name, so a route that answers with another key is refused on every route, and that name's entry in
`~/.ssh/known_hosts` is made only from the key already trusted there. Nothing a network says reaches that file or a
command unchecked: a host name, an address, a user and a port each against a strict pattern, never as an option, and a
network's own command is read for a few seconds at most, then stopped with all it started (`netbird status` 5, `dns-sd`
3, then 2 to look each machine up; `tailscale status` 5 where a machine's state is read, while importing from Tailscale
waits for Tailscale's own answer). Nothing is scanned: the local network is only listened to, and the name a machine
announces there (often its owner's) is shown in its question, cleaned of control characters, and never written to a
file. herdr-fold's Hosts forward no agent, and its own ssh forwards nothing (`ClearAllForwardings`, `ForwardAgent no`):
a machine never gets to use this Mac's key. A machine reached through another one (`ProxyJump`) keeps this Mac's key on
this Mac: the machine in between sees that a connection goes to an address and port, when, and how much passes; never
what passes (the connection is end to end, checked against the key of the machine behind it), this Mac's key or its
agent. A jump host taken off the list but kept for the machines behind it keeps its pinned key: it is written to
`~/.ssh/known_hosts` at the address they now jump by, and where its key is not trusted here or that address holds
another key, it is not kept.

The status check (`./machines.sh`, the Herdr app's Refresh, the TUI's `r`) logs in to each machine with herdr-fold's own
ssh options and never writes `~/.ssh/known_hosts`: a machine with a key on the list is checked against that key alone,
before the login where `~/.ssh/known_hosts` holds it, and one that shows another, or none to check, counts as away (it
says so, and to take it off the list and add it again once you have checked the new key on it); one with none on the
list (one added in the app's own Settings → Machines) against the keys `~/.ssh/known_hosts` trusts, and a key that file
does not hold yet is taken for that one login alone. Refresh looks at eight machines at a time. Besides that login, the
Herdr app (Spaces, the status bar, the Machines tab) and the TUI's Machines view only read: this Mac's network clients
(5 seconds each at most), the list and, in the TUI, herdr's own list of what runs on its machines, once a minute while
they show a machine, never a login but one: a machine herdr is connected to whose updates were looked at over half a day
ago gets a login of its own for them, made as the status check's; what they read is checked again before it is shown,
and their buttons run `./machines.sh` in a terminal tab, where its questions are asked.

A login of the status check (and Check now, and that one) also looks at the machine's restart and system updates, over
a second ssh on the same host key options: a fixed script of herdr-fold's own, `sh` reading it as its input on Linux and
macOS (`/run/reboot-required`, apt-check, `apt list --upgradable`, `dnf needs-restarting` and `check-update` from the
system's cache, `softwareupdate -l` on Check now alone), PowerShell with `-EncodedCommand` on Windows (three registry
keys, the Windows Update Agent's own search). It never runs as root and changes nothing there: no `sudo`, no
`apt update`, nothing installed; dnf's `--refresh` on Check now fills only that user's own cache. Its answer is read for
45 seconds (90 with the network) and 1 MB at most, then stopped; every value in it is checked against a strict pattern
(a package's name, an update's title, a count, a registry mark of three) before it is kept or shown, and none of it
reaches a command. Update… runs `./machines.sh update <name>` in a terminal tab: the command it runs on the machine is
one of herdr-fold's own three (`sudo apt update && sudo apt upgrade`, `sudo dnf upgrade`,
`sudo softwareupdate --install --all`), chosen by the system word the last look kept, never words of the machine's;
sudo asks for its password there, in that terminal. What a look found is kept on this Mac, its owner's alone
(`~/.local/state/herdr-fold/machine-checks.json`).

A Windows machine that joins the Herdr app gets the app's core (herdr-core) from this Mac, never from the network: the
core's own copy goes by scp, which a Windows SSH server with PowerShell as its shell closes. `./machines.sh` reads the
version of this Mac's core (`hc --version`, digits and dots alone), and where the machine has none, or an older one,
this Mac downloads that version's manifest from herdr's release server, `https://releases.herdr.dev/core/<version>/
manifest.json` (where herdr's own Windows install script looks), and the Windows build it names, refused unless it is
on that server and the manifest gives its SHA-256 (64 hex digits); the download is refused, and not kept, unless its
SHA-256 is that one (`lib/herdr_app.py`, `windows_core`). Once checked it is kept in `~/.cache/herdr-fold/herdr-core/
<version>/`, its sum beside it, and checked again before each use, so several machines take one download; that version
alone is kept, a failed download leaves nothing, and the uninstaller takes the folder off with the app's part. It goes
to the machine in plain commands over herdr-fold's own ssh, as the package does, and is unpacked into
`%USERPROFILE%\AppData\Local\Programs\herdr-core` (an older core there swapped by its own `update --from`, its
terminals running on); what went over is gone again from the machine, failed or not. The Windows machine itself
downloads nothing and runs no downloaded script for it. Where any of this fails, one line says so and the core's own
copy is still tried. `HERDR_RELEASES_URL`, the core's own name for its
release server, points both at another.

To list what it sees (`./machines.sh through`), a machine on the list runs herdr-fold's `remote/look-around.py`, sent
over its own SSH as Python's input: it only reads its Tailscale and NetBird status, what announces SSH next to it and
its `~/.ssh/config`, each command stopped after 5 seconds, and scans nothing. Its answer is read here for 40 seconds and
1 MB at most, then stopped; every machine in it is checked as a network's word, 200 at most, and reaches a command only
as one argument. This Mac's public key goes on a machine behind another only on a yes for that machine (the default is
no): the machine in between logs in with its own key and adds that one line, its ssh checking that the machine shows
the key trusted here and forwarding nothing; never this Mac's private key, and never where that machine's Host for it
logs in with a certificate or a security key.

## A folder you open

The sidebar treats the folder it shows as a stranger's, a download or a clone:

- git runs without the repository's own fsmonitor, signature check, external diff or text conversion, with nothing to
  read and no terminal to open, and stops after a time limit;
- the search reads plain files inside the folder only: never a link, a pipe or a device, nor a path a repository's
  own list names outside it; a program it runs stops after 60 s;
- the preview never shows a pipe or a device, and stops a program after 30 s; it draws an SVG or a page with nothing
  asked of the network and none of its scripts run (an SVG as an image, from its own bytes), so a file cannot learn
  who opened it;
- gh asks GitHub about its issues only once you show them; from then on it asks for their number, by Issues' icon,
  every 30 seconds, and for the list once that number changed;
- the Agent view reads the folder's agent files (`CLAUDE.md`, `.claude/`, `.mcp.json`) as text and starts none of its
  servers: Retry asks Claude to check one (`claude mcp get`, the name one argument, never through a shell), which
  Claude does only for a server it approved; the Herdr app's Agent panel reads the same, its Retry is the same check,
  and it runs nothing else of the folder's;
- a connector (an agent's MCP server) is changed only by the agent's own command, on your press, each one argv, the
  server's name one argument, never through a shell: Connect runs `claude mcp login <name>` or `codex mcp login
  <name>` in a terminal (the Herdr app: one with no pane, ended by Cancel or after ten minutes; the sidebar: a herdr
  tab), which opens your browser, and herdr-fold reads its output only for the address to open again (https, or http
  to this machine; opened, never kept); Sign out runs `mcp logout <name>` (a claude.ai connector's and a Codex
  server's; for a Claude server added by its address herdr-fold only names Claude's command); Add runs `claude mcp add
  --transport http --scope local|user <name> <url>` or `codex mcp add <name> --url <url>` once the name is letters,
  digits, `-` and `_` and the address https (or http to this machine) with no user or password in it; Turn off and Turn
  on give Claude its own `/mcp disable <name>` or `/mcp enable <name>` in a conversation of that folder (sent by the app
  to an idle Claude, typed but not sent by the sidebar). herdr-fold writes none of Claude's or Codex's files itself, and
  no token is read, kept or printed: the sign-in is between the agent, your browser and the service. The add form's
  offered services (fal, ElevenLabs, FLUX, Runway, Figma) only fill its fields with their makers' documented hosted
  address; nothing is added before your press, and herdr-fold never calls a service itself;
- a media connector's calls today are counted from today's Claude and Codex session files on this machine (the tool's
  name alone, nothing kept); where a picture, audio or a video came from is read from the chat that made it (its
  tool calls' model, prompt and the skill in use, shown, never kept or sent), and a clip's frame and waveform are made
  on this Mac by AVFoundation (a Swift helper compiled into the cache, as the PDF one is). Open in Player names its
  app (QuickTime Player on a Mac, as the browser and Preview are named), never what the file's type says, and hands it
  only a clip's real file: a regular file of an audio or video kind whose first bytes are a clip's, so a script, an
  app or a link to one named like a clip is refused. Ask for another sends that chat one fixed request (the app) or
  types it there unsent (the sidebar), on your press;
- a chat's + menu in the Herdr app: Upload from computer… opens macOS's own file chooser (`osascript`, a fixed script,
  the chat's folder its one argument) and keeps the paths you picked only until the message is sent, as `@path` in its
  words (herdr-fold reads none of the files); Add context… lists the folder's file names (`core/search.py`, as a search
  walks them, and git's status), never their content; a connector's switch gives Claude its own `/mcp disable <name>` or
  `/mcp enable <name>` in that chat, and Connect on a sign-in's step in the timeline is the Agent panel's Connect
  (`claude mcp login <name>`, then `claude mcp get <name>`); a server's name from a session file reaches a command only
  as one argument, checked first, and is drawn as text;
- the agents' list asks each installed agent whether it is signed in: `claude auth status --json` (kept of its answer:
  signed in or not, the way, the plan's id as a word; never the e-mail or the organization) and `codex login status`
  (its exit code, and whether its words start as an API key's do: what follows that start may hold a masked key and is
  neither looked at nor kept) and `opencode auth list --format json --standalone` (whether it names any provider; its
  names and secrets never kept). Copilot CLI has no such command, and its token (the keychain, else its own
  `config.json`) is never read, so it is never said to be signed in or out. Sign in, on your press, runs the agent's own
  login (`claude auth login`, `codex login`, `opencode auth login`, `copilot login`, `gemini`: fixed words, one argument
  each) in a terminal tab; herdr-fold reads nothing of it and keeps no token. An agent's install line is only shown and
  copied, never run;
- an issue handed to the agent goes as its number only, as anyone can write an issue;
- an image in an agent's answer is drawn in the app's chat only from a file on this Mac; one on a web page stays a link,
  so an answer cannot send anything to its host by being read, and a link opens nothing until you click it;
- a link clicked opens a page in the browser and a file in the preview or an editor, never with the app its type names
  (a folder's, in the app, as the app itself opens one).

A repository's filters and hooks still run when you stage, show a diff, commit or sync, as with git in a terminal:
open only folders whose `.git` you trust. The details:
[What it reads and writes](src/plugins/sidebar/README.md#what-it-reads-and-writes).

## A chat you delete

herdr-fold's file operations refuse everything under `~/.claude`, `~/.codex` and herdr's state, and it writes the
agents' files in two cases only. A form's Save in the Agent panel changes one key of a settings file, from a fixed
list of keys, in the layer you choose, never your organization's:
[The agent's harness](docs/harness.md#what-each-edit-writes). The other is Delete… in Chats, for a closed chat of
the list, once you answer its question. Its own file is then moved to the system's Trash, never unlinked (on a Mac
the Finder's Put Back restores it):

- Claude's: `~/.claude/projects/<folder>/<id>.jsonl` (another account's in its own `CLAUDE_CONFIG_DIR`'s `projects`,
  the folder Usage knows it by), and the folder `<id>` beside it, where its subagents' files are;
- Codex's: `~/.codex/sessions/<year>/<month>/<day>/rollout-…<id>.jsonl`, whose first line names that id.

The file is checked by its real place first (`core/fileops.py`, `trash_chat`): the id is one (letters, digits, `.`,
`_`, `-`), and nothing of another name or depth, no link in the file's place, no folder linked out of the agent's
own, and no other folder is moved. A chat herdr sees an agent in is refused, asked again as the file is about to go.
The archive mark and the name herdr-fold kept for it are dropped; nothing else of the agents' changes (their history,
settings and Codex's `session_index.jsonl` stay as they are), and herdr-fold's token and commit indexes only stop
finding the file.

## The clipboard

While Settings' Ask before pasting into another space is on (it is at first), herdr-fold reads the clipboard to paste it
and to show the question its first lines ([Pasting](docs/usage.md#pasting)): at Cmd + V, again as you answer, and in the
Herdr app's own text fields after a change no single key makes. The text goes from the clipboard to the pane or the
field in memory, in the TUI through herdr's own socket: the paste puts it in no file, no log and no command's
arguments. Kept are only the space you last wrote in, with its pane (`written.json` in the TUI sidebar's state folder,
the app's own shared values), and the locked folders (`~/.local/state/herdr-fold/locks.json`). In the TUI a paste loses
its control characters, so no text can end the paste itself and have its next line run. A lock is against a slip, not a
guard: typing, Cmd + Shift + V and any program still write there. Off, herdr-fold reads the clipboard at no paste.

## Your AI tools' usage limits

The status lines keep the 5-hour and weekly limits Claude tells them, with their reset times, in
`~/.local/state/herdr-fold/limits/`, readable by you alone: nothing of the session, its folder or its model. The usage
limits are also read from Claude's own cache in `~/.claude.json` (the percentages and reset times, never its account)
and from Codex's newest chat; neither tool's files are written.

## What not to post in an issue

A workflow (`tools/issue_guard.py`) closes an issue and hides a comment that holds such data, and asks the author to
edit it out; a key or token posted anyway is public until revoked, so revoke it. Remove these from logs and output
before you paste them anywhere:

- SSH keys, tokens and passwords;
- your name and e-mail address (the installer shows git's commit author), folder paths and project names;
- `~/.config/herdr-fold/machines.txt` and `ssh_config` there, and other machine names and addresses;
- herdr's logs;
- the text of your Claude or Codex chats.
