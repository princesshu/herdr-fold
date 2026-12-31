# The sidebar

The sidebar at the top of the right column is herdr-fold's own herdr plugin, `herdr-fold.sidebar`
(`src/plugins/sidebar/`): Files, Search, Changes (git), for a repository on GitHub Issues, the Chats list and the
agent's setup (Agent) in one pane, on macOS, Linux and Windows. Its keys, what it reads and writes on the machine, and
how to use it without herdr-fold are in [its README](../src/plugins/sidebar/README.md). This page is what herdr-fold
does with it.

![The four views: Files with its git marks, Search narrowed to the folder chosen in Files, Changes with the repository
on top, a message, the issue it fixes and the Graph, Issues by priority](../assets/screenshots/tui-sidebar.webp)

![A commit's diff in the preview tab, its message and each file's lines numbered, the tab laid out as the one it
was opened from](../assets/screenshots/tui-preview.webp)

![A PDF's pages one under another in the preview tab, where its first page meets its second, and the sidebar's
Files with the PDF chosen in its folder](../assets/screenshots/tui-pdf.webp)

![An HTML page's code above and the page under it, drawn for its width, in the preview tab, Split chosen; the
sidebar's Files with the page chosen](../assets/screenshots/tui-split.webp)

## How it gets there

- The installer copies it to `~/.config/herdr-fold/plugins/sidebar` and links it (`herdr plugin link`): it lays out
  every new empty tab, goes with an agent's pane moved into a new tab or space, comes back in every tab when herdr
  starts, puts an empty terminal in the place of an agent whose pane closes or whose shell ends, and brings its
  actions (the views, the dock folded or opened, Chats: find, Restore panels) and the one-time tip when a pane is
  closed by hand; the link is recorded in `~/.local/state/herdr-fold/plugins.txt`.
- `machines.sh` copies it to each remote machine and links it there too.
- On its own, without the rest of herdr-fold: `herdr plugin install princesshu/herdr-fold/src/plugins/sidebar`, then
  `herdr plugin action invoke restore-panels --plugin herdr-fold.sidebar` (`restore-panels-windows` on Windows) lays
  out the tab you are in ([its README](../src/plugins/sidebar/README.md#install)).
- A herdr-sidebar you installed yourself stays; the installer names it, since the two do the same.
- The `Brewfile` brings `bat` and `git-delta`, which color the previews; without them a file shows plain and a diff in
  git's colors. It brings `ripgrep` for Search too; without it Search runs git grep, or its own search outside a
  repository. And it brings `micro`, the editor a text file opens in where `$VISUAL` and `$EDITOR` name none.
- The Issues view uses `gh`, which the installer brings and signs in to GitHub. On a remote machine it shows once gh is
  installed and signed in there; the Mac's sign-in never goes to the machine.

## How it starts

It runs in a plain herdr pane named `sidebar`, with the system Python: the space builder and `restore_panes.py`
start it through `src/sidebar.sh` (`src/sidebar.ps1` on Windows), the plugin itself in a new tab and when herdr starts.
In your home folder it opens `~/Documents` instead. In a space whose folder is no repository itself (your home
folder, a folder of projects), Changes shows the repository of the folder or file chosen in Files, however deep, else
the one the Spaces row names (the only one two folders down), its name in the repository row above the message: its
changes, commit and sync, its branch's pull request (the row under it, a new one's form in the message's place), Files'
marks and the Issues view, with its Pull requests, follow it.
Quitting it (`q`) leaves a shell; `python3 ~/.config/herdr-fold/restore_panes.py` starts it there again. After an update
it starts its new version by itself, where it was, and so it does on its folder's new place when the folder is renamed
or moved, also when a link is left at the old name. Where it cannot find the folder, Files and Changes say `This folder
was renamed or deleted`.

Its views are buttons in one row at the top, a cell in from each side as the views' fields, a cell between two, as the
first version's tabs: each its name in the very middle, as much air left of it as right (9 cells for a name of an odd
length, 10 for an even one), its icon over the name's middle, a blank row above and below: Files, Search, Changes,
Issues, Agent, then Chats and More. The chosen one, in the accent, fills the rest of the pane, and each folder keeps
which one it is. A chosen row's highlight stands a cell in from each side, its content a cell inside it; », fields,
buttons, headers, menus and the line at the foot keep to its edges. Words stand two cells before an icon or a glyph
button after them on their row (a row's hover buttons, a field's ×), cut sooner where the row is narrow, never the
button. Changes shows its count beside its icon in the accent, as the app does, as short as its room needs (`1k`, `12k`;
a dot where none fits, as on the rail), and so does Issues the repository's open ones, whatever its filters: from the
first time you show them in the folder, asked of GitHub again every 30 seconds and with the list, which follows it at
once when it changed. Chats shows a dot in the waiting color while a chat waits on you, each number in the button's tip,
and Agent a dot while its setup has a problem, red for a server that failed over yellow for one to sign in to, the
problems in its tip; nothing moves when a mark comes or goes. The button under the mouse stands whole on the hover
background a list's row has under it, half a row of it above and below; so does a rail's icon, its five cells, and a
menu's line from frame to frame, its text a cell in. Chats, under the AI sparkle, opens the Chats list over the sidebar,
under its button, on the views' own background, with the keys; its lit button, Esc, a click outside it or another pane
closes it, and a press on another of the dock's buttons (a view's, ») closes it and does its own at once, as a flyout
switches; the chosen chat's task list stands under its row ([Chats](usage.md#chats)). More, the row's last button, opens
the pane's own menu under it (over the list while it is open, Show archived first there).

The column keeps one width everywhere, in cells: it first opens as wide as the names need (80 cells inside herdr's
frame, and a cell more, so herdr's rounding never hides them; let go a hair short of them, up to three cells, it
snaps up to them as a panel to an edge); drag it wider or narrower in one tab, and every other tab's column, in
every space and window, gets that
width at once, and keeps it after herdr restarts; a new column opens at it too. It leaves the agent 30 % of the tab at
least, a drag wider coming back to that; a window resized keeps the width, narrower only while the window leaves the
agent less, as wide again once it has the room. Narrower than the names need (80 cells,
69 without Issues), the row shows its icons alone, each on the middle of five cells, a dot or not, the dot on the last
one, its name in its tip; a tab's column is never narrower than that row (49 cells, 43 without Issues): dragged
narrower and let go there, the dock folds to its rail as » folds it, « opening it again at the width it had. In a
window too narrow for it, the row is cut at its right end, and the keys still show every view.

The » at the right end of the row's icons' line, on an icon alone's five cells a cell after More, lit under the mouse as
a button of the row, or Cmd + Option + B from anywhere (the same key opens it again), folds the dock to its rail, in
every tab as the width is, kept after herdr restarts: the row's icons alone, one under another, each on the middle of
five cells, its name in its tip (centred under it), Changes', Agent's and Chats' dots on the last cell, each with its
own half rows, three rows apart; the column takes 5 cells inside herdr's frame (a tenth of the tab where that is more,
and odd), the icons on its middle. The terminal moves under the agent, down to its fewest rows (herdr's least share, a
tenth of the tab's); Terminal, the rail's icon after Chats (or 6), raises it as tall as it was in the right column and
lowers it again (a bare shell drawing its prompt again from the top, Ctrl+L), lit while raised (its tip
`Terminal · shown`, as the app's; `No terminal in this tab` where there is none); the dock opened again puts it back at
that height, and the choice stays for the next fold, a new tab's terminal or one brought back taking it too. A press on
an icon opens the dock in every tab, as « does, on that view (Chats on its list), the keys its own, as VS Code's
activity bar; so do Cmd + Shift + G and the other views' keys. « at the top, on five cells over the icons, opens the
dock again at the width it had; so does dragging the rail's edge more than 3 cells wider, a smaller nudge going back to
the rail.

## The Agent view

Agent, the row's fifth button, shows what the agent in the tab starts with in the folder, changes a part of it from a
form, and leads to the Usage view (`U`; Open Usage on one of an agent's accounts opens it on that account, a
window's figure on its row, clicked or → and Enter, on that window: each account's chats by their share of it, a
chat unfolding with Enter to the files it read), the Runs
view (`r`: what the agents ran in the background) and the agent's
graph as a tree in the preview tab (`g`). All of it, for both clients: [The agent's harness](harness.md). A rule's
and a skill's row names the other agents that read its file before its tag (`OpenCode Copilot`, narrow `Codex +2`),
and its properties' `Read by` turns one on or off ([Who reads a rule or a
skill](harness.md#who-reads-a-rule-or-a-skill)). A known service's connector has its letter or glyph after its name,
and a media service's says what it makes and its calls today; More's `Add fal…`, `Add ElevenLabs…` and the like fill
the add form ([Media
services](harness.md#media-services)). What such a service made shows in the preview tab with where it came from
([Pictures, audio and video an agent made](usage.md#pictures-audio-and-video-an-agent-made)).

![The Usage view over lumen-api's tab on the 5h limit, every agent: Claude on Max at 64% of its 5 hours, Fable's week
at 24%, since 21:48 and resetting at 02:48, its three chats by their share of the window, the API docs chat chosen and
unfolded to the files it read and wrote (docs/api.md first) and Other; Codex on an API key telling no limit
windows](../assets/screenshots/tui-usage.webp)

![The preview tab's graph on This chat: Claude's path numbered (Read · Edit · Write, then Bash), its cost and tokens,
and each tool's calls; the sidebar's Agent view beside it](../assets/screenshots/tui-graph.webp)

It reads the setup again every 30 s while shown and every 5 minutes behind another view, for its dot (not at all
while More leaves it off the row).

## The Machines view

On this Mac, More's Machines… (over Settings…, where herdr-fold's installer put the sidebar) opens the Machines view
over the tab, as the Usage view opens: the machines on herdr-fold's list under their networks' heads, however few (the
Herdr app's Spaces groups them from five: [Spaces](app.md#spaces)), and the chosen one's properties under them. The
networks stand in the order of a machine's routes (the local network, Tailscale, NetBird, ZeroTier, WireGuard, another
tunnel, Cloudflare, public), each head with its mark (a brand's letter in its color, else a Nerd Font glyph or, with
Plain marks, a plain one), its name, its state while it is not on (`off` and `not installed` dim, the name dimmed too;
`signed out`, `expired`, `needs approval`, `no management server` in yellow) and its machines' count (none while it has
none of its own). A machine behind another stands under it after `└`; one on two routes is one row, under the route in
use. A machine's row has its dot (green, dim while away), its name, its system in one column for all, and at its right
the way to it as its network tells (`direct`, `relayed`, NetBird's own time), `waiting 4m` in yellow while an agent
there waits on you (blocked, done and not seen yet, or marked unread: [Waiting for you](#waiting-for-you)'s one rule;
the longest wait, as that machine's AI Sessions tells it; `waiting` alone where it tells none), or `unreachable`; before
it, `restart` in red while the machine waits for one, else how many system updates wait (`4 updates`, dim). A network
with none of its machines added yet: Tailscale and NetBird offer theirs (`+ Add 4 machines…`: a click, or ↓ onto it and
Enter, asks about each in a terminal tab, then sets up the ones you took); ZeroTier and WireGuard, which name none, say
one is added by its address. With no machine on the list it says so at its top (`No machine on the list yet.`, and
`Ctrl+B, Shift+M adds one` where no network offers any), and nothing is chosen that would start those questions: Enter
does nothing until you move onto a row.

The chosen machine's properties: its name with `connected`, `not connected` (herdr keeps no such machine) or
`unreachable`, then, label left and value right, why it is away and what to do, in the sentences `./machines.sh` says
([When a machine is away](remote-machines.md#when-a-machine-is-away)); its address and user, or its routes, the one in
use first; its network, the way to it behind another (`This computer › Tailscale › lumen-api › build-01`), its host key
cut short, its SSH server's `OpenSSH 8.4 · classical key exchange` in yellow where it agrees no post-quantum one, when
it was last seen, `Restart Required` (red) and why (`new kernel 6.8.0-51`), its updates
(`23 · 5 security · checked today 9:14`, the security ones yellow) with their names folded under them (a click unfolds
them), and what runs there as herdr's own list tells (its spaces, an agent working or waiting, for how long) ([A
machine's restart and updates](remote-machines.md#a-machines-restart-and-updates)). Its buttons run `./machines.sh` in a
terminal tab on this Mac, so the questions and a fingerprint stay in a terminal: Update… while updates wait (`update`:
their own command on the machine, sudo asking there), Status, Check now (its updates looked at again, asking the
network; `Checking…` meanwhile), and under ⋯ Set up again (`add`), Remove (asked first:
`Take build-01 off the list, and herdr-fold off it?`) and, on a Linux or macOS machine, Look around from here
(`through`); an unreachable one has Check again and Copy command (its sentence's command) in their place, first Log in
again… (`login`) where it does not take this Mac's key. ↑ ↓ choose, ←
→ a button, Enter presses it, `r` Refresh, `s` Status, `u` Update, `g` the graph; the wheel, Page Up and Page Down
scroll, Home and End go to its top and foot, and a look leaves the list where it was scrolled; Esc, `q`, its × or a
click outside closes it. Its foot says `g Graph`, `r Refresh`, `s Status`, `u Update` and `Esc`, each a click away too
(one it cannot do yet dim). It looks when it opens and once a minute while open, never in the background, with no login
and nothing scanned: `core/networks.py`'s look, the app's, and herdr's own list of its machines (a machine herdr is
connected to whose updates were looked at over half a day ago gets a login of its own for them, unshown). `r` is the
app's Refresh: a login to each machine (`Checking…` meanwhile), and the look it gives stays till asked again. Where a
look finds a machine's state turned worse, herdr's own notification says it, once across this view and the app
(`lumen-api needs a restart`, or `lumen-api: 5 security updates` where none waited), its body the way to it: `Its
properties: More › Machines…` ([A machine's restart and updates](remote-machines.md#a-machines-restart-and-updates)).

`g` shows how the machines connect, as a tree in the preview tab (as the Agent view's `g` shows the agent's graph), and
the view closes; More's Machines graph, under Machines…, opens the same tree without the view (`Loading machines…` on
the sidebar's last row while it looks): `This computer` with its counts, then each network with its mark, its state and,
while it is not on, its sentence and what to do under its name; its machines with their system, the way to them and what
runs there in columns, one behind another under its jump host, an away one `unreachable` in red (dim with its network
off), and a machine's second route dim under that network (`standby, in use: Local network`; behind a jump host
`standby, in use: through lumen-api`); at its foot, when the networks were looked at (`Checked today 9:14`). It is drawn
from the same graph as the Herdr app's Machines tab, the last look's (More's line looks afresh), and the preview's keys
are its own (`q` or Esc closes it).

## Waiting for you

Cmd + Shift + A, or More's Waiting for you… (on every machine), opens herdr's popup, framed as Settings, with every
agent that waits on you, on this computer and on the machines herdr keeps: one blocked (it asks you something or asks
for a permission), one done and not seen yet, or one marked unread with Cmd + Shift + U. The blocked come first, then
the done and the unread, each the one waiting longest first. An agent takes two rows, as in herdr's Agents panel: its
state's mark (yellow blocked, teal done), its chat's name (the agent's name where the chat has none yet), the agent's
name in a column of its own and `waiting 1h` in yellow; under it why it waits (`Blocked`, `Done`, `Unread`), its space
and its machine (`This computer`), muted. This computer's agents come from herdr's own list with AI Sessions' token
(`waiting_since`), each machine's from that machine's herdr in the same way, asked when it opens; a machine's rows come
with its answer, and one that does not answer has none. While open it looks again every 5 seconds here and every
minute on the machines; a row goes as soon as its agent waits no more, and the keys move to the next.

The first row is lit; ↑ ↓ choose, Enter or a click goes to the agent (its space, its tab, its pane: `herdr agent focus`,
on its machine for a remote one), which makes a done one seen, and the popup closes. Its foot says `Enter Go to agent`
and `Esc`, each a click away too; with none waiting it says `No agents waiting for you` and Enter is dim. Esc, `q`, its
× or a click outside closes it.

## Keys

Cmd + Shift + G (Changes), Cmd + Shift + I (Issues), Cmd + Shift + R (Chats), Cmd + Shift + E, Cmd + Shift + O and Cmd +
Option + B (the rail) reach it from anywhere: [Keys](keybindings.md#panes-and-tabs); Cmd + Shift + A opens [Waiting for
you](#waiting-for-you). Cmd + Shift + L opens a file the focused pane's agent links to or its output names at that line,
a text file in your editor and a picture in the preview ([Opening a file the agent
named](usage.md#opening-a-file-the-agent-named)). There an image, an SVG's picture and a PDF zoom as in the Herdr app: −
level + at the status row's start, `+` `-` `0` `1`, Ctrl + wheel, a drag ([its keys](keybindings.md#panes-and-tabs)).

More at the row's end (or a right click on the row) lists the shown view's own lines first (the Agent view's Open Usage,
Open Runs, Show graph, Add a connector (Connectors' +) and Refresh; the open Chats list's Show archived), then the views
and Chats, each with a ✓ while on the row, as Adobe's Window menu: one unchecked leaves the row and the rail in every
tab (Chats its list too), and a check or its key brings it back (Cmd + Shift + R Chats, with its list open); one view
always stays, Chats never counting as it. Below them it closes or shows back the tab's terminal and offers Restore
panels while a pane is closed. Last, herdr-fold's own windows: Waiting for you… (on every machine) opens [Waiting for
you](#waiting-for-you); on this Mac, Machines… opens [the Machines view](#the-machines-view), Machines graph its tree in
the preview tab; and Settings… herdr-fold's own Settings in herdr's popup, as the Herdr app's: its sections in a list at
the left, General, Notifications and About (↑ ↓ or a click), the chosen one beside it, in a window of one size; it opens
where it was last (at About while a newer version is out). General has Icons, Nerd Font or Plain marks (← → or a click):
the one lit is in use, within a second in every tab's sidebar (on Windows, which has no Settings, `i` in Files);
under it Ask before pasting into another space, a box, the Herdr app's too ([Pasting](usage.md#pasting)).
Notifications has "An agent waits on you", a box as every yes or no (Space, Enter or a click): herdr's own note at the
bottom right, once per agent (`[ui.toast] delivery` in `~/.config/herdr/config.toml`, `herdr` or `off`, which herdr then
reads again). About has herdr-fold's version and license, its author's name a link to their GitHub page, Up to date and
when it looked or a newer version and how to get it, Check now, Check for updates automatically (Space), What's new
(this version's part of the CHANGELOG in the preview tab; `Release notes ↗` in its place while a newer one is out) and
Third-party notices (Tab and ← → choose, Enter presses). Its close button, Esc or a click outside closes it. While a
newer version is out, More has a dot, in the accent, and Settings opens at About. The keys inside the sidebar are in its
README.

## Colors and icons

The theme setter (`src/themes/apply.py`) writes the theme's colors to
`~/.local/state/herdr/plugins/herdr-fold.sidebar/colors.json`, and a running sidebar takes them at once. Without that
file it uses the terminal's 16 colors. A file's icon in Files, Changes and Search wears its type's color, the theme's
nearest the one its icon has in the app (Python blue, JSON yellow, a shell script green); a plain one (a text, a lock)
is faint. The icons are made for herdr-fold Mono, whose Nerd Font icons are full size; with a Nerd Font's `… Mono`
variant they look small or off-center: set Ghostty's font back, then press Cmd + Shift + ,.
