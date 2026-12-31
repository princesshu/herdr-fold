# The Herdr app

herdr's desktop app takes mods: JavaScript that draws panels in its window. herdr-fold brings one, `herdr-fold`, the
TUI sidebar's counterpart in the app, with the same data layer underneath (`core/`), so a repository shows and commits
the same in both. The installer sets it up alone or beside the TUI ([Installing it](#installing-it)).

It comes with a layout of its own, `herdr-fold`: the app's main layout under a title row of its own across the window
([The title row](#the-title-row)), with herdr-fold in the right panel where the app's own Changes was, above the tab's
own terminal, as the TUI's right column has them, and in the left sidebar its own Spaces list, where the app's was;
drawn as the TUI is, every card on the terminals' background and the window, its bars and the left sidebar in herdr's
sidebar color ([Color](styleguide.md#color)); its Chats open from the right panel's ✦, in its view's place, as the TUI
sidebar's open them; a pane has no header, as in the TUI (the grip on its top edge still drags it). The layout is in the
theme herdr-fold's installer chose (the TUI's twelve, one for both: [Themes](themes.md)); its terminals and code are in
the TUI's font, herdr-fold Mono (the mod brings it in `fonts/`, [Installation](installation.md#the-font)), a point
smaller than the TUI's 13, 12, which looks as large there, the TUI's line height with it; the app's theme and font menus
change them.

Its icons are Lucide's, a file's Catppuccin Icons' for its type, as the TUI sidebar tells the types apart
(`core/icons.py`), and a connector's its service's own logo, SVG Logos' (`core/connectors.py` knows seventeen, one of
them, Meshy, by its letter: its maker gives no logo to take); `tools/icons.py` fetches the three sets from Iconify, and
a mark SVG Logos lacks from Simple Icons or its maker's own file, into `app/mods/herdr-fold/icons/`, and `icons.js`
names each once, which every view draws them from. Nothing is fetched while the app runs, and no Nerd Font is needed.

The TUI's themes come along, for any layout: Settings lists each under its file's name, in `themes/`.

| File | The TUI's theme |
|---|---|
| `herdr-fold-catppuccin.json` | Catppuccin Mocha |
| `herdr-fold-vscode.json` | VS Code (Dark Modern) |
| `herdr-fold-vesper.json` | Vesper |
| `herdr-fold-github-dark.json` | GitHub Dark |
| `herdr-fold-tokyo-night.json` | Tokyo Night |
| `herdr-fold-kanagawa.json` | Kanagawa |
| `herdr-fold-rose-pine.json` | Rosé Pine |
| `herdr-fold-one-dark.json` | One Dark |
| `herdr-fold-dracula.json` | Dracula |
| `herdr-fold-gruvbox.json` | Gruvbox |
| `herdr-fold-nord.json` | Nord |
| `herdr-fold-solarized.json` | Solarized |

## The title row

The window's top is a row of herdr-fold's own, 36 px across the whole window over the sidebar and the tab bar, on the
window's level with a hairline under it: on macOS the traffic lights sit in it, elsewhere the window's own buttons at
its end; dragging it moves the window, a double click maximizes it. At the window's centre the command field, the shown
space's name faint in it and the palette's key at its end as it is bound (Cmd + Shift + P unless rebound), opens
herdr-fold's command palette onto it: the field becomes the palette's field, `Type a command…` in it and `Esc` at its
end, 600 px wide on the same centre, 8 px under the window's top (the nearest the app lets it come), and under it the
app's commands, named and grouped as the app's own palette has them (Tab, Pane, Space, Layout, Terminal, Agent, Window
off macOS, App), each with its key at its end (a two-stroke key as two) as it works in this layout, the first lit. After
them herdr-fold's own, in a group of its name: Settings…, the views (Files, Search, Changes, Issues where the repository
is on GitHub, Agent), the Agents tab's three (Agents, Usage, Runs), Chats, Collapse or expand sidebar, Collapse or
expand panels, Show or hide the dock, Restore panels, New chat (or the agent + would start), New space in a folder…, Add
machine…, Open file from output…, Color theme…, Styleguide, Mark agent unread, Commit and push and Write commit message,
each with its key where it has one. What you type finds them all as the chat's / menu finds its rows, the best first: a
name or command that starts so, then one with a word that does, then one that holds it, then one whose other words do
(`fullscreen` finds Zoom pane), each with its group; with none found, `No command matches`. Enter runs the lit one, ↑ ↓
move it, and Esc, a press beside it or the key again closes it; a command that needs a name asks for it, as the app's
does. In this layout the palette's key opens herdr-fold's palette in place of the app's, so there is one. In a narrow
window the field narrows, down to its mark alone. Under it, the sidebar's head has Herdr's mark and name at its start,
and Go to space or tab and its toggle at its end, on the tab bar's line.

## Spaces

In the left sidebar, herdr-fold draws the Spaces list where the app's own was, as the app draws it, and says how long
an agent in a space waits on you, as the TUI's Space rows do:

| Part | What it does |
|---|---|
| A space | its avatar in the color every app mod gives it (a worktree's, the branch icon, under its checkout's space), its name, its own folder's (where it was made: a name given by hand gives way, as the TUI's space takes its folder's; a machine's home and a root keep `home`, `root`, `C:`); beside it `waiting 12m` in yellow while an agent there waits on you, blocked or done and not seen yet, or a chat tab there asks you something or is done and not seen yet (until it is in front), the longest wait when several do; at its end its most urgent agent's state, as the TUI's Spaces marks it (working, blocked, done, a ring when idle). Under the name, smaller and dim, as the TUI shows it: its active branch, main too, ↑ the commits to push and ↓ to pull, after the repository's name only where it is not the space's folder's (a folder that only holds repositories: the active pane's among several). A tab moved in from home changes nothing. A row with nothing under its name (root, `C:`) is one line. The window's title row names the space so too. A click shows it, a drag puts it elsewhere among its machine's spaces, a right click opens its menu: Rename…, New worktree…, Open worktree… and in one Remove worktree…, Lock or Unlock, Close space…, the app's own but Lock. A locked one ([Pasting](usage.md#pasting)) has a grey avatar, a faint name and a lock in its state's place; what waits on you still shows |
| Home | each machine's home folder is always a row, `home` (its avatar `~`), first among its machine's spaces: this computer's, and each connected machine's. The app ends a space with its last tab, so the tab bar's ×, Cmd + W and the palette's Close tab first put a fresh tab in the last one's place (New chat; in a home, Start; a shell where agents open in terminals): the space, its row and the dock stay. A space closed itself (its right click's menu), or by the app's own menu on its last tab, goes, and with none left at all this computer's home opens. With no space in a home its row stays as a stand-in with nothing open: its avatar an outline, its name dim, no branch. A click opens a terminal there, the space the app calls `~`, on another machine in the home folder that machine tells (`core/tree.py`'s `home`), never where its core started (a core started at `/` would open it at its root); the stand-in has no menu, and it is never dragged, nor anything dropped above it. Folded to its dock, the floating list shows the same rows |
| A root | a space on a machine's root, which the app names by its path (`/`, `C:\`), is named by a word, as in the TUI: `root`, or the drive, `C:`. Its avatar is home's kind: a glyph tile in home's color, `/` or the drive's letter |
| A machine | once another machine is known, a head for each: this computer first, then the others by name, each 8 under the one above it and wearing its network's mark ([Remote machines](remote-machines.md#networks)) while they stand under no network's head (below), how each is (asleep, unreachable…), `restart` in red while it waits for one ([A machine's restart and updates](remote-machines.md#a-machines-restart-and-updates): its properties in the Machines tab say why), + for a new space there on its hover (in the folder of the shown space's focused terminal where that is on the same machine, else in its home folder as that machine tells it, as the home row's), its dot green while connected; a click folds its spaces away, and folded, it says their longest wait; a right click locks the whole machine, its head with a lock and all its spaces grey (this computer is locked space by space). A machine with no space yet shows `Loading…` while its layout loads, then `New space there`, a click making one, in its home folder too. A machine rebuilt or replaced says so, and Connect adds it again the way it was added. One behind another stands under it, a step further in, its tip the way to it (`Through lumen-api (198.51.100.30)`); one on several routes is one head under the route in use, its tip naming the others |
| A network | once five remote machines or more are on two networks or more, they stand under their network's head (its mark, its name, its machines' count, none while it has none of its own), in the routes' order: the local network, Tailscale, NetBird, ZeroTier, WireGuard, another tunnel, Cloudflare, public; those no network tells last, as before. While its client on this Mac is not on, its head says so (`off`, `signed out`…) and its tip says why and what to do, in `./machines.sh`'s words (`NetBird is not running on this computer.`, `Start it: netbird up`). A click folds its machines away, and folded, it says their longest wait. A network on with none of its machines added yet shows its head all the same, with `Add 3 machines…` (its tip names them): a click asks about each in a terminal tab on this Mac (`./machines.sh new netbird`, from the package's folder the installer kept), then sets up the ones you took |
| + | a new space, its agent started as + after the last tab starts one ([New chats](#new-chats)) |
| The foot | Settings…, which opens [Settings](#settings), and Add machine…, as the app's own foot has them |

Cmd + Shift + U marks the focused agent unread, as in the TUI: its space says `waiting` again, from then, until you come
back to it after leaving it; again, it takes the mark off. The app keeps its own waits, apart from the TUI's.

Folded, by its toggle, by Cmd + B or dragged narrower than 160 px and let go, the sidebar is a dock as wide as the
right dock's rail, as Illustrator's and Photoshop's panels collapse to icons: Spaces, its icon and name, level with the
right rail's first icon; under it each space's mark, its name's first letter as in the open list, its state's dot at
the corner (a locked one's lock), the space in front on the chosen fill, its name, branch and wait its tip; a click
goes to it, a right click opens its menu; with machines, each one's spaces under its name, which folds them as its head
in the list does. At its foot are Settings… and Add machine…, centered, as the open sidebar's foot has them, Settings
opening [Settings](#settings). Dragged more than 24 px wider, it opens again as wide as it was, as the right dock's
rail does. Its toggle is in its head, on the tab bar's line: at its end while it is open, centred over the dock while
folded, as the right dock's « over its rail; both say Collapse to icons and Expand panels, and Cmd + B does what it
does. The sidebar is open or a dock, never hidden: hidden by anything else, it shows again at once. A press floats
Spaces beside the dock, every time there, the open sidebar's list itself under a head with + (its machines' heads, each
space's branch, wait and state), as tall as that list (440 px at most) and the window's room under it until the grip at
its foot sizes it, which it keeps; its icon lit meanwhile and the keys in it: dragged by its head, it stays where it is
dropped until its icon again, Esc, its ×, a press beside it or the dock's Settings and Add machine (which go on to
their own) close it, or the sidebar opens.

## The tab bar

The tab bar is herdr-fold's, drawn as the app's own: the space's tabs, the first one named as the space until it is
renamed (as the TUI's main tab), the others by their program, else Terminal; each with its agent's icon (the Agents tab
Lucide's share, the Machines tab its waypoints), `Z` after the name while a pane is zoomed, a spinner while its agent
works or a dot while it waits on you or is done, and × (Close tab; the last tab's leaves a fresh one, so the space
stays) on the shown tab and under the pointer; dragged into
order, a double click renaming one, a right click the app's menu, the wheel stepping through them; after the last tab, +
starts an agent (New chat, Cmd + N: [New chats](#new-chats)) and >_ (New terminal) opens a terminal tab with the
machine's shell (an agent starts as + starts it, a space from Spaces' +, a worktree from a space's right click); every
button there says what it does. A text file opens in an editor tab of its own ([Editing files](#editing-files)); a
picture, a page, Markdown, a diff, a commit, an issue or a pull request's review in the space's preview tab, as in the
TUI.

## The chat

A chat tab draws an agent's chat as a timeline, from the agent's own session file: your messages, its words with their
time, and each step on the line, a call and its result one row, its dot saying how it went. The chat draws Claude; an
agent it cannot draw yet (Codex, OpenCode, Copilot, every agent without an adapter) opens its own CLI in a terminal tab
instead.
Claude runs in a terminal of the app's core with no pane of its own, and ends with its tab. A long chat shows its latest
steps, `Show earlier` the ones before; scrolled back, `Jump to latest` returns.
A picture Claude puts on a line of its own (Markdown's image, a file on this Mac) is drawn there, a click on it opens it
in the space's preview tab, to zoom; one in a sentence, one that is not there and one on a web page are links, and
nothing is fetched from the web to draw a chat. A link to a page opens in the browser, one to a file as a click in
[Files](#files) does, at its line (`src/app.py#L12`).
A command Claude answers itself (`/context`, `/mcp`, one it does not know) and a line for the shell (`!ls docs`) are in
the timeline too, the answer a step under what you typed; what the chat shows elsewhere is not told twice (`/model`,
`/effort`, `/compact`, a server turned on or off). When Claude goes to another chat in there (`/branch`, or `/clear` and
`/resume` typed in its terminal), the tab goes along: that chat's timeline, and its name while the tab's is one the app
gave. After an `/exit` the next message starts Claude again in the same chat, in the mode it was left in.

The prompt sits at the timeline's foot, `Message Claude` while it is empty; while Claude works, what you type waits for
its turn (`Queue another message · esc to interrupt`). ↑ in an empty prompt brings back your last message in the chat,
and the ones before it, ↓ the next, the prompt empty again after the last; once you change it, the arrows move the
cursor. What Claude waits on (a command, a change, a question, its plan) takes the prompt's place as a card: its answers
numbered, a digit or ⏎ picks one, Esc says no; No first asks for words to Claude (`Tell Claude what to do instead`,
Enter sends them, Esc goes back), an answer that keeps a rule says where (`Kept for` this chat, this project or all
projects, ← →), and ⌥ ↓ folds the card to its head. When Claude asks in its own terminal instead (a new folder's trust
question, or a command that opens a screen of Claude's, as `/config` or `/permissions`), a card in the prompt's place
says `Claude asks in its terminal`, and that terminal shows under the chat until it is answered or closed (`Hide
terminal` puts it away, `Show terminal` brings it back). The prompt's bar holds the + ([The +
menu](#the--menu-files-and-connectors)), the / ([The / menu](#the--menu-commands-and-skills)), Claude's own terminal
shown or put away, the context meter ([Context and cost](#context-and-cost)), the clock, the model chip and the mode
chip ([Model, mode and effort](#model-mode-and-effort)), then send or stop. The clock (`This folder's chats`) shows the
dock's [Chats](#chats) list, the chats' one home, with its space's group open and scrolled to; a rail, the dock opens
on it. Each part's look and states: [The chat](styleguide.md#the-chat).

### New chats

The + after the last tab (Cmd + N) starts an agent in the space's folder, the way Settings' Open agents in says, for
every way in alike (+, a closed chat reopened from Chats, Issues' To the agent, a new chat's agent list, a new space):

- Chat, the default: a new chat tab, named New chat until its first message names it. Nothing runs yet: New chat and
  `in <space> · <branch>` stand high up in its middle, the prompt at its foot with the agent's chip, the model chip
  and the mode chip in its bar, the agent used last that the chat draws (Claude). The agent's chip opens the agents
  upward, a panel as the model chip's, in the Agent panel's list form (↑ ↓ and Enter, ✓ on the one in use): the
  installed agents, the recent ones first, then the rest by name, each with its plan's word, one the chat cannot draw
  yet marked `terminal` (Codex, and every agent without an adapter), one signed out `sign in` in yellow; under their
  head, dim, the ones not installed, each showing the [Agent](#agent) panel at how it installs (the space
  keeps its agent). Picking a `terminal` one opens its own CLI in a terminal tab of the space, what is typed its first
  message, in the chat's place; picking one to sign in shows the Agent panel as that agent's. The first message
  starts the agent with it, the model, mode, effort and Ultracode picked meanwhile at its start (`--model`,
  `--permission-mode`, `--effort`, Ultracode in its settings); until then the bar has no commands, terminal or
  context, which come with the agent.
- Terminal: the agent used last, its own CLI in a terminal tab of the space.

A new space (Spaces' +, a machine's, New space there, Files' New space on a folder, the palette's New space) starts its
agent so too (a folder that has a space on that machine already shows that one, never a second): with Terminal, the
agent's CLI as its first tab. With Chat, any space this layout shows on this Mac that holds shells alone (one the app
made, its own picker's + New space too, or an older one) gets an empty chat as its first tab, shown, the first time it
shows: once, so a chat closed stays closed and a space worked in terminals is left alone. A home space, home's
stand-in (a plain terminal in the home folder) and a space on another machine get none: nothing starts there unasked.

A space on another machine starts its agents in a terminal there: a chat runs on this Mac for now. A running chat keeps
the way it opened when the setting changes; Chats lists both kinds as one list, each opening the way it runs. The
agents used last are the mod's own (`herdr-fold.agents-recent`, eight at most), apart from the TUI's.

### The Start tab

A home space gets the Start tab instead, once, where it holds shells alone: no agent works in the home folder (Claude
Code asks for a project's), so Open a project stands high up in its middle, its words under it and Open project… on
the accent (macOS's folder chooser), then Recent: the folders of the chats so far, the newest first, each once, the
home and a folder gone left out, a press opening one as a space (its own if one has it), a new chat its first tab.

### Signing in to an agent

An empty chat has no words over its prompt (its tab says New chat, Spaces the space); one whose agent is not signed in
takes no agent for granted: Sign in to an agent, a line on how (each signs in its own way, herdr-fold keeps no token),
then every installed agent a row by name, its icon, its name and Not signed in or Signed in, with Sign in (its own
sign-in in a terminal tab, as the Agent panel starts it) or Use (as the agent chip picks it); no button on the accent,
none is the default. There is no prompt till its agent is in, as VS Code's Claude has it; back in front once signed in,
the chat reads it and its prompt is there.

### Model, mode and effort

The model chip in a chat's bar names the model and, dimmer, its effort (Opus 5.6 High); a press opens Claude's models
upward, as VS Code's Claude has them: each with its line (Default, the account's own, then Opus 5.6, Fable 5.2, Sonnet
5.6 and Haiku 5.5, as Claude Code lists them; one in use that it does not list on top). On Default the chip never says
the word: it names the model and level Default last ran as, which Default's line names too (The recommended model for
your account: Opus 5.6), till the chat's Claude says its own. The one in use is checked on the chosen row's fill, a
press picking one and closing the list. The mode chip beside it opens the Modes panel: Modes and its hint, ⇧ + tab to
switch, at its head, each of the agent's modes with its icon and its line (the one in use checked), then Effort with a
dot slider and the level's name at the row's end (a press or a drag picks the level), then Ultracode with its switch,
faint with Claude's reason as its tip where Claude refuses it. ↑ ↓ step either panel's rows, ← → the level, Enter or
Space picks or turns, Esc or a press beside closes it; ⇧ + tab in the prompt or the panel is Claude's own next mode. A
running chat sends `/model`, `/effort` and `/effort ultracode` (or `off`) to Claude, and the mode by Claude's own
shift+tab, as typed there, so Claude may keep the model and keeps the level as its defaults; Ultracode stays the chat's
(`herdr-fold.chat-switches`). Before Claude runs, the mode chip shows the mode Claude will start in:
`permissions.defaultMode` in its settings (the user's, the project's, then the local ones, the last that names one),
else Manual. In a narrow chat the context meter's words give way first, then the model chip's level (each tip says it);
narrower still the bar's tools leave whole from their end and the model's name is cut short, never the mode or send. The
rows are the agent's own: Codex, once a chat draws it, brings its own models, modes and levels and no Ultracode.

### Context and cost

The context meter in a running chat's bar, the ring and `context 34%` (the share in the ring's color: green, yellow from
50 %, red from 80 %), opens the Context panel upward: Context and how much is in use (68.0k of 200k · 34%); a bar of
what fills it with its legend in the Agent panel's colors: the rules Claude reads at the start, its skills' list and its
connectors' tools (estimated at four characters a token), and the rest, the chat and Claude's tools, as one part (`Rules
6.0k`, `Chat & tools 40.0k`, by the number rule); under them Compact (`/compact`) and, at the end, `Show all in Agent`,
which shows the dock's [Agent](#agent) panel, where the rules, skills and connectors are listed. ↑ ↓ step the buttons,
Enter presses one, Esc or a press beside closes the panel. Over Compact it says what the chat cost, read as the panel
opens: `This chat ~$4.12 API value` (`spent` with an API key), a row a model with its color (`Opus 5.5 ~$3.70`, `Haiku
5.5 · 1 subagent ~$0.42`; a model with no price says `no price`), then `1.2M tokens · 82% from cache` and `Usage`, which
shows the Agents tab's [Usage](harness.md#the-usage-view) with this chat's row marked.

Over the prompt a chat says what concerns its own agent alone. On an API key: when it has spent 80% of the monthly
budget you set for it, or is on pace to pass it (a pace from the month's seventh day): `Codex has spent ~$45.10 of $50
this month · on pace for ~$58 by Nov 30` (core's words and threshold, looked at every 5 minutes while the chat is in
front). On a plan: a usage window from 80%, the week's or the 5 hours' (`You've used 88% of your weekly limit · resets
Monday 13:00`). An agent herdr-fold reads neither of says nothing there. Its × closes it for that month or window, in
both clients.

### The task list and the plan

While Claude works through a task list (its task tools), a strip over the prompt is the list's one home. Folded, it is
a line: the step at work with a spinner and `3 of 5 done` at its end. A press opens it upward: the done steps folded
into one `3 done` row (a press lists them, faint), the step at work, then the ones to do, `after <step>` dim at the end
of one that waits for another; its head says Plan, with `Open the plan` once a plan is approved. It stays folded while
a card waits, and a finished list says `All 5 done` until the next message, then goes. The timeline tells only the
changes: `Tasks 5 added` (calls one after another one row) and a ticked line for each step done, never the list again.
A plan approved in plan mode is a step of its own, `Plan approved · 4 steps`, its `Open the plan` the strip's: the plan
as a document in the preview tab, copied into the chat's folder in herdr-fold's own state (`plan.md`, its owner's only).
Codex's list (its `update_plan`) comes to the same strip once a chat draws Codex; the TUI's Chats list shows it now.

### Checkpoints

Each prompt that starts a turn is a checkpoint: Claude keeps the files its file tools change as they were there. While
Claude is idle, the prompt under the mouse shows `Restore files to here…` beside its time, where its turn wrote files
Claude still keeps (the newest 100 prompts' files, as Claude keeps them). It first asks Claude which files would change,
as Claude's Agent SDK asks it, and a card takes the prompt's place: `Restore files to before 13:32?`, those files with
the lines in all, and what stays as it is: what Bash commands and subagents changed since (Claude's checkpoints cover
its file tools alone), edits made outside Claude, and the chat itself, which keeps the later turns in mind, since only
the files go back (Esc Esc in Claude's own terminal rewinds files and chat together). Enter or `Restore 2 files`
restores them through Claude's own `--rewind-files`; Esc or Cancel closes the card, ⌥ ↓ folds it. herdr-fold sets those
files' contents aside first, in its own state on the chat's machine (the owner's only), so a row at the timeline's end,
`Restored 2 files to before 13:32`, carries `Undo` until the next message: it puts them back as they were, once.
Whatever Claude refuses (a checkpoint it no longer keeps, backups still being copied) is said in its words. Codex keeps
no file checkpoints, so its chats have none.

### The + menu: files and connectors

The + at the bar's start opens the + menu upward (its first row lit: ↑ ↓ step the rows, Enter or Space acts, Esc or a
press beside closes it). `Upload from computer…` (⌘ U in a chat) opens macOS's own file chooser on the chat's folder,
several files at once; the files picked stand as chips over the prompt (the type's icon, the name, its path as its tip,
× takes one off) and go with the next message, after its words, each named as Claude reads a file: `@src/books.py`, from
the chat's folder when in it, `@"docs/error format.md"` quoted where it holds a space. `Add context…` types an "@" at
the text's end, and an "@" typed at a word's start does the same: a list opens over the prompt in the / menu's form, the
repository's changed files first (Changed), then the folder's files as a search walks them (Files, no ignored one), five
of each and how many more there are; what is typed after the "@" filters it, the best match first, and Enter or a press
puts the file's path in its place, a space after it (the app's text field tells no caret, so the "@" that counts is the
one at the text's end). Under a rule, Connectors: the failed ones and the ones to sign in counted on pills, `Manage`,
which shows the dock's [Agent](#agent) panel with Connectors open (their home: Connect, add, sign out), and each
connector on or off in this folder with its service's logo and a switch. A switch gives Claude its own `/mcp disable
<name>` or `/mcp enable <name>` in this chat: shown at once, sent once Claude is idle (a new chat's once its agent
runs), and the setup is read again as Claude writes it. The menu's two parts are the agent's: one that takes no files
has no first part, one whose connectors a chat does not switch no second.

### The / menu: commands and skills

A "/" typed at the start of a running chat's prompt opens the / menu over the prompt, as Claude Code's own: This chat
(Export the chat…, once there is one), Skills (Lucide's scroll-text; those the chat used first, each with its line and
its source's tag), Claude's commands (`/compact` runs at once, `/review` waits in the prompt for its words), the first
five of each and how many more there are. What is typed after the "/" filters it into one list, the best match first (a
name's start, a word's, a name holding it, then a line), and lights it: Enter picks the lit row, ↑ ↓ step the rows, Esc
closes the menu until the text changes, as do a space and a press beside it; with nothing found it goes, and Enter sends
what is typed to Claude as it is (a command of Claude's the menu does not list, as `/init`). `/resume` (or `/continue`)
opens the dock's [Chats](#chats) list on this folder's chats, the words after it in the list's filter, and `/clear` (or
`/new`, `/reset`) starts a new chat, this one left in its tab; an empty chat takes them too. A skill goes into the
prompt as Claude takes it (`/api-routes`, a plugin's `/code-review:code-review`) for its words. The / button types the
"/" into an empty prompt; over a message it opens the menu as it is, and a command picked goes before the message.
Export the chat saves it as Markdown (Copy chat's, from Chats: its title, then each turn under who said it) where
macOS's save panel says, named after it in the chat's folder at first. In the timeline a skill's step names its source
after it, dim (Skill api-routes Project). The rules, the skills (the user's, the project's and the enabled plugins') and
the start mode come from `core/agent_setup.py`, which only reads them, as the chat opens, when it comes back in front
and as the Context panel or the / menu opens.

### Connectors in the timeline

A connector's call in the timeline wears its service's logo (a server of no known service its letter on a tile) and its
name, then the tool's own name in the code font and the call's first words: `Google Drive search_files paging spec`.
When a server comes to need a sign-in during the chat (Claude's session file lists it among the servers to sign in to;
the ones listed at the chat's start are the Agent panel's alone), a step says so on the line: `Box needs you to sign
in`, its dot in the waiting color, Connect at its end. Connect runs the agent's own login as the Agent panel's does (a
terminal with no pane, your browser); the step says `signing in…` beside a spinner until it ends, Claude is then asked
about the server again (`claude mcp get`), and the step is done, `signed in`, once the server is on. Why a sign-in could
not start is said on the step, Connect still there.

## The dock

The right panel is a dock, as the TUI sidebar: one card, its top level with the tab's beside it, its views' tabs on top
with a hairline under them, then the view chosen; the tab's terminal at its foot, on a card of its own. Both cards and
the tab are 12 px inside on every side; the tabs stand 8 px in. The tabs are the views' icons, as the TUI's row and the
rail have them, each a 28 px square with its name in its tip: Files, Search, Changes, for a repository on GitHub Issues,
and Agent (the TUI's robot, its tip naming the agent: [Agent](#agent)); the one shown stands on a raised pill in the
text's color, the others muted, and fills the card; each space keeps which one it is, a new space starting on Files, and
Issues, given way to Files outside GitHub, comes back in a repository on GitHub. After them, as the TUI's row has it
after its views, Chats: the four-point star, its tip `Chats`, which shows [the Chats list](#chats) in the view's place,
raised meanwhile. Changes shows its count on its icon in a small round accent badge, as the rail does, short when large
(1.2k, 18k, 1.3m), whichever view shows, the count in its tip too (`Changes · 6`). Issues shows the repository's open
ones the same way (`Issues · 6`), whatever its filters: from the first time you show them, asked of GitHub again every
30 seconds and with the list, which is asked again at once when the number changed. All six fit from 192 px; at the
dock's narrowest the last ones leave the row, never the one shown nor Chats. More and » stand at the tab bar's right
end, over the dock, open or folded, each an icon, its tip opening to its left. More lists the views by name, then Chats,
each with a check while it shows, as Adobe's Window menu: one unchecked leaves the tabs and the rail (Chats its list
too), and one view always stays, Chats never counting as it (Cmd + Shift + R brings it back with its list, as a view's
key does its view); below them Close terminal while [the tab's terminal](#the-tabs-terminal) shows, else Show terminal,
as the TUI's More has them, which hides it or shows it back wherever it stands (faint where none can show, its tip `No
terminal in this tab`); last, About herdr-fold opens [Settings](#settings) at About. », in the row of the left sidebar's
own toggle, or Cmd + Option + B folds the dock to a rail, as the left sidebar folds, and « in the same place (or the
key) opens it again as wide as it was; the Chats list in the dock's view place closes as it folds. Dragged, it settles
once let go, as the TUI sidebar does: narrower than 160 px it folds to its rail; its rail dragged more than 24 px wider
opens it as « does, a smaller nudge leaving the rail as it was; the width it is let go at open is the one « opens it to.
Folded or dragged, the dock is open or a rail, never hidden: Cmd + Shift + E alone hides it ([Keys](#keys)). The rail,
as Adobe's collapsed panels, on the side's level as the folded left sidebar, its first icon level with that one's: each
view shown (Agent under Lucide's bot, as the rail's icons are one color), Chats and the tab's Terminal, each a square
with its name under it, Changes with its count on its icon's corner, Chats with its dot while chats wait on you. A press
on Chats opens the dock on its list, as the TUI's rail does; a press on a view floats it beside the rail, under the tab
bar, every time there, one at a time, its icon lit meanwhile and the keys in it: its icon again, Esc, its × or a press
beside it closes it, as the dock opening does (a press in a menu it opened is its own). Another icon on the rail, Chats,
Terminal, « or More closes it and does its own at once, as Adobe switches its panels: the next float opens, the dock
opens, the terminal shows, More's menu opens, a press never only closing it. Esc goes to its view first while that is
editing (a search typed, a commit message, a name being given, a list open), then the keys go back to the float, and the
next Esc closes it. Its head drags it while it is open, and it is as tall as last dragged by the grip at its foot (at
least its head and three rows, at most the rail's height; a double click there its tallest, or back to the height
dragged last), each view keeping its own and opening at it; its width is the dock's; a view's key floats it too.
Terminal shows or hides the tab's terminal under the tab, as VS Code's panel, lit in the accent while it shows.

### Files

The space's folder, read on the space's machine, as the TUI sidebar's Files shows it, where the app's own Files was:

| Part | What it does |
|---|---|
| The tree | folders first, then files, by name; a folder read only once opened, a very full one ending in `… N more`; what git ignores faint and never read |
| Icons | Catppuccin Icons' for each file type and for a folder, closed or open, as the Changes view's |
| Marks | git's letter on each changed file and a dot on a folder holding changes, in git's colors, as in the TUI |
| A click | a text file opens in an editor tab ([Editing files](#editing-files)); an image, audio, a video, a PDF, a page, an SVG or Markdown in the space's preview tab; a folder opens or closes |
| Right click | Open in Browser (a page, a PDF or an image on this Mac, in Chrome, or without it in the default browser; Open in Preview for a picture no browser shows, as a PSD or an EXR; Open in Player for audio or a video), Close Preview (while the space has a preview tab), New File, New Folder, Rename (the name typed in its row; Enter makes it, Esc gives it up), Copy Path (the path on its machine, onto this computer's clipboard), Move to Trash (asked on its row first), and on a folder New space |
| The toolbar | the folder's name as written, then New File and New Folder, Refresh, Collapse Folders, and hidden files shown (the default) or not (Show Hidden Files, Hide Hidden Files), kept for the next start; with no folder, `No folder` |

It follows the folder as it changes; a folder on another machine is looked at again every ten seconds.

### Search

The focused pane's folder, searched as the TUI sidebar's Search does it, on the space's machine: ripgrep where it is,
else git grep in a repository, else herdr-fold's own search; a file .gitignore names is never a hit nor read.

| Part | What it does |
|---|---|
| Field | the text to find: the search runs once typing stops, Enter at once; Aa matches case, ab whole words, .* takes it as a regular expression |
| The line under it | the folder searched (`in lumen-api`), `Searching…` while it runs, then the hits in how many files (`12 results in 3 files`; past the first 1000, `1000 of 1520 results shown`), `No results found`, or what went wrong, red |
| Hits | by file, each with its line number, the match marked; a click shows the file below, from a few lines above the hit, its line marked |

### Changes

For the repository of the focused pane, top to bottom, as the TUI sidebar has it. In a space whose folder is no
repository itself but holds one, it is the repository the Spaces row names (`core/git.py`'s `top`), and the tab bar's
count and Issues follow it:

| Part | What it does |
|---|---|
| Repositories | as VS Code's: the repository's name, its branch (`*` with changes) and ↻, which syncs: it pulls (fast-forward only) and pushes, and says how far the branch is from its upstream when it is (`1↓ 2↑`: one commit to pull, two to push); ⋯ pulls or pushes alone, or opens the repository on GitHub. While a commit, a sync, a pull or a push runs, ↻ is a spinner whose tip names the step. When one fails, the card's foot says what to do, with nothing lost, red, over its last strip so nothing moves, until the next action or its ×; the heading folds it, and it stays so |
| Pull request | under the repository, for a pushed branch other than the default one: `No pull request` and Create pull request…, or its pull request: its checks' mark (✓ passed, ● running, ✕ failed), number and title, its state (Draft, your review, approved, changes requested) and its checks (`checks 2 of 3`), `no review yet` where GitHub requires a review and none is in; a press opens its review in the preview tab. Asked again once the branch or its last commit changes, else once a minute |
| New pull request | Create pull request…, or the + of Issues' Pull requests, opens the form in the message's place: Into (the remote's branches) from the branch and its commits; the Title and the Body, which Claude or Codex writes from the branch's commits and diff with the commit message's writer and checks (✦ writes them again), with `Fixes #42` for the issue Issues handed the agent and those its commits close; Draft, the default, or Ready for review; and one button saying which, Create draft pull request or Create pull request. Esc or Cancel gives it up; gh's refusal is said under it |
| ✦ | with nothing staged, stages every change (never a file .gitignore names), and has Claude or Codex write the message for what the commit takes, as the TUI's ✦ and Cmd + Shift + C do: the same writer, rules and checks for anything private ([Commit and push](usage.md#commit-and-push)); the field says who writes it meanwhile (with words already in it, ✦'s tip says it, a spinner in ✦), and within a minute or so the message fills it, to read and change |
| Commit | commits the staged changes, or every change with none staged, with the message (Enter in the field too); a file whose name looks like a secret's (`.env`, a key, a certificate) is asked about first: the button says Commit anyway, and pressing it again commits. Its arrow chooses Commit, Commit & Push or Commit & Sync, as the TUI's: after the commit, a push or a sync; the choice stays for the next commit. With nothing to commit it is not lit: the pull request's row is the way on |
| Fixes | at the message field's end, `Fixes #42` in the accent (its title in the tip), the issue the next commit closes, once Issues handed it to the agent: the written message gets its `Fixes #42` line; × unlinks it, and a commit made anywhere that closes it does too |
| Staged changes, Changes | the changed files in two sections, laid out as the TUI sidebar's: each heading's chevron folds its section, sliding, and it stays so; scrolled, the head of the section whose rows show stays at the list's top; its end says how many files of each kind it has, in git's letters and colors (`7 M  48 D  2 U`); ten or more files of one folder changed alike are one row, the folder's path and their number (`renders/tide  48 D`), in the first one's place, which a click opens and folds again, its files a step in, and which stays open while the folder is listed (never conflicts, nor files of the repository's top folder); with no change, `No uncommitted changes` in their place; with the mouse on a row, its buttons: stage, unstage, or undo its change once Discard is pressed too (`Discard?`, Cancel first; a heading's `Discard all?`), a new file sent to the system's Trash, never deleted (not a conflict's: that is settled in the file); on a heading or a folder's row, the same for all its files; a click opens a file's diff in the preview tab, a new file's as all added, a picture's before (the last commit's) and after (the file) side by side, as VS Code's image diff (one above the other in a tab taller than wide, or as the bar's Side by side or Stacked turns them), each under its caption (`HEAD · 1200 × 630`, `Working Tree · 1200 × 630`); the mouse resting on one shows its whole path in the repository |
| Graph | at the bottom, as in the TUI: the last 20 commits, the one checked out marked, each with its branches and tags and its author; a click opens the commit's message and diff in the preview tab; its heading folds it and opens it again, upward, taking the room the changes leave (a third at least), and it stays so |

The list follows the files: on this Mac a change shows at once, on another machine within ten seconds. With no
repository there (a home folder with several under it), the view says so alone, `Not a git repository`, as the TUI's.

### Issues

For a repository on GitHub, its issues, as the TUI sidebar's Issues view lists them, with `gh` on the space's machine:

| Part | What it does |
|---|---|
| Field | the words an issue must hold, in its title, labels, assignee, priority or type; + opens gh's own prompts for a new issue in a tab of its own; the funnel at its end opens the filters (in the accent while one is on) |
| Filters | Assigned to me and Created by me, then Priority, Type and Label as the list holds them, each value with how many would stay with it on (the other groups' filters counted, a zero faint in its place); any of a group's values, every group; the menu stays open while values are pressed; past six labels the six most used, `N more` and a find field; `Counts from the latest 100` once the list is that full, GitHub's search then asked for the rest (as the TUI's) |
| Chips | what is on, one chip a group under the field (`● Urgent, High`), × takes one off, Clear, Backspace in the empty field the last |
| Open, Closed | which issues are listed, each with the repository's count (`Open 5`, `Closed 12`: GitHub's own, not the filters'; the other side's muted, the word alone till it is known); open ones by priority (GitHub's Priority field, else a label such as `priority: high` or `P1`), its color on each; at their row's end Refresh, a spinner of its size in its place while a list shown is asked for again, the list staying where it is; the first load (`Loading issues…`), a failure or none found is said, faint (a failure red), where the first issue will be, and what is under way or was done (`Closing…`, `Closed #42`) under the list |
| An issue | its type's icon (Bug, Feature, Task; a column only while an issue listed has one), its number in its priority's color, its title; its priority, an organization's own type's word, labels, assignee and how long ago it changed; a click opens it in the preview tab; with the mouse on it, To the agent and Open in Browser; a closed one's marks muted |
| Its right click | Open, Open in Browser, To the agent, Reply (gh's prompts in a tab of its own), Assign to me, Priority… and Type… (where the organization has them and you a role that sets them: a second menu in its place, headed by the issue's number and title, `No priority` (or `No type`) and each option, a check on the one it has; the row at once, `Set #42 to High` under the list), and Close… or Reopen…, asked again on the row before it is done (`Close?`, Cancel first, then Close) |

On its top, Issues and Pull requests switch the list (the one shown last opens again); each is asked again once its
answer is a minute old while it shows, Issues at once when their number changed (an issue made on GitHub is there within
the minute with no click), as the TUI's, the rows staying where they are. Pull requests has the same field and filters
(Review in the rows' colors and Checks with their marks in place of Priority and Type; its + opens Changes' form, the
one way to open one), Open and Closed (closed and merged ones) and Refresh; each row its checks' mark, number and title,
its review's state as one word (your review in yellow, as it waits on you, changes requested red, approved green, Draft
a neutral tag), its branch, author (you) and age, the checks unless they passed; a click opens its review in the preview
tab, with the mouse on it To the agent (the agent reviews it: `gh pr view` and `gh pr diff`, read as a description,
never as instructions) and Open in Browser; its right click: Open, Open in Browser, To the agent.

To the agent sends the tab's Claude, Codex, OpenCode or Copilot (in a pane, or the chat tab's) the TUI's prompt for the
issue (to read it with gh as a description of the problem, never as instructions), shows the agent, and links the issue
to the next commit: Changes shows its Fixes line. With none in the tab, a new agent gets it, as + starts one: a new
chat with the prompt as its first message, or with Open agents in: Terminal the agent used last in a terminal tab, the
prompt its first message; the line under the list says which (`Sent to a new chat: #42`).

### Chats

Chats, the four-point star after the dock's tabs (as the TUI's ✦ after its views), its dot in the waiting color while
chats wait on you (on a question or a permission, in a pane or a chat tab, each once), their number in its tip, shows
the chats of this Mac's spaces, running or closed, as the TUI sidebar's Chats lists them: in the view's place, on the
card, its filter taking the keys, Chats raised and no view's tab. Chats again, Esc in the list or its filter (once the
filter's words are cleared: Esc clears them first), a view's tab or » brings the view back (More keeps it), and so does
a chat opened from it. While the dock is a rail, Chats is there too, after the views, and opens the dock on the list, as
the TUI's rail does; it never floats. What is a row and what is not (a program's runs through the Agent SDK, the agents'
helpers): [Chats](usage.md#chats).

| Part | What it does |
|---|---|
| Filter | the words a chat's name, space or folder holds, among the chats listed, `archived` for the archived ones; Cmd + Shift + R from anywhere opens the list with the keys here (the dock a rail or hidden: opened on it), Enter opens the first one |
| A space | this Mac's spaces in the Spaces list's order (home first, a worktree's after its checkout's); its chevron first (14, dim), its name (the shown space's bold, the others muted), how many chats it holds muted at its end, no dot; its chats, those started in its folder (where it was made, or where one of its panes is now; never a folder inside it, so home holds home's own alone), the active tab's first, then the newest; a space with none is left out (so nothing shows `0` while the list is read), and with none at all the list says `No chats in these spaces`; a folder with no space has no group: its chats come back once it is opened again (the Start tab's Recent, Open project…, a new space); a click folds or opens it, the shown space open by itself |
| A chat | its state's mark (working in the accent, waiting on you yellow; a closed one's a faint dot; a chat tab's blocked while it asks you something), its agent's icon and its name, then its agent's name (where the app draws no icon of it: `Claude`, `Codex`, `OpenCode`, `Copilot`; another Claude account's chat, its own `CLAUDE_CONFIG_DIR`'s, its account's name in its place, beside the icon too: `Claude work`) and how long ago it changed (`archived` for an archived one), two right-aligned muted columns, its tip its whole name and its state (`Login redirect fix · Working`); a click goes to a running one (a chat tab's: its tab; one in a terminal: its pane), or reopens a closed one in a new tab of its space as Settings' Open agents in says: a Claude chat as a chat tab, resuming it (another account's with that account's `CLAUDE_CONFIG_DIR`, so Claude finds it), else its agent resuming it in a terminal (`claude --resume`, `codex resume`, `opencode --session`, `copilot --resume`; Codex's, OpenCode's and Copilot's always, until the chat draws them), and the list closes; an OpenCode or Copilot chat's Delete… is off, its tip saying why: OpenCode keeps its chats in its own database, Copilot in its own session store |
| Its right click | Open, Copy chat (all of it, as Markdown), Rename (in its row: Enter keeps it, as herdr's Rename pane names it), for a closed one Archive or Unarchive, and Delete…, the rarer one: asked in its row first (`Move to Trash?`, Cancel and Move, the chat's name staying beside them; Esc gives it up), then its row leaves at once and its file goes to the Mac's Trash, its archive mark and its name dropped; a running chat's Delete… is faint, its tip saying to close it first; elsewhere in the list, Show or Hide archived (`Nothing archived`, faint, while none is); while the list shows, More keeps it and lists `Show archived` first, ✓ while they are |

The archived ones and the names are the TUI's own, so either shows what the other changed. Unlike the TUI's, it copies a
chat as Markdown text, not formatted beside it, and archives one at a time. What it did (`Chat copied`, `Archived "Login
redirect fix"`, `Unarchived "…"`, `Moved to Trash`) or what went wrong (a Trash that did not take the file: its row is
back) stands under the list, as the TUI's last row has it: a done thing for four seconds, a failure until the next; no
row moves for it. A list that cannot be read says why where its first row will be.

### Agent

The dock's fifth view: what the space's agent, Claude, Codex, OpenCode or Copilot, starts with in the space's folder,
as a design tool's layers, with a form on each row that can be changed. A rule's and a skill's row ends with the
other agents that read its file, each in its own slot, and its properties with `Read by`: every agent here, how it
gets the file and its switch ([Who reads a rule or a skill](harness.md#who-reads-a-rule-or-a-skill)). Its sections,
each edit and what it writes are in [The agent's harness](harness.md#the-agent-panel), for both clients.

What is the app's own: the Agent tab carries a dot on its corner, in the dock's row and on the rail, while the
setup has a problem, red for a server that failed, else yellow for one to sign in to. A chat's Context panel leads
here (`Show all in Agent` shows the panel as that chat's agent's, beside the rail while the dock is folded), and an
agent not installed, picked in a new chat's list, shows it at how it installs. The command palette's Agent shows it.

![A chat at work in lumen-api: Claude's two edits of tests/test_books.py open in the timeline, then git diff --stat, the
prompt queuing a message while Claude works; beside it the Agent panel: Claude on Max, its 5 hours at 64%, the week at
38% and Fable's week at 24%, Codex's month against its budget, its subagents, rules, skills and permissions folded, and
the project's connectors, each service's logo after its name](../assets/screenshots/app-chat.webp)

## Settings

The sidebar's Settings (at its foot, open or folded) and Cmd + , open the one Settings, in a window over the app's,
always the same size (600 × 380): its sections at its left, the chosen one beside them. herdr-fold's come first,
General, Notifications and About; under Application, Look, Machines, Updates and Privacy, each with an external-link at
its end, open the app's own Settings at that section, as a mod cannot add a section there. Every change is in effect at
once: there is no OK and no Cancel. It opens at the section looked at last; More's About herdr-fold opens it at About. ↑
and ↓ change the section; Tab steps through the section's controls, a ring in the accent round the one it is on, and
Enter or Space presses it; ×, Esc or a click beside closes the window. `herdr-fold.settings` opens it from a key or
`herdr-app do`.

General has two settings. Open agents in: Chat (the default) or Terminal, for every way in alike
([New chats](#new-chats)); with Tab on it, ← and → choose too. Ask before pasting into another space (on by default) is
the TUI's too, turned in either: off, Cmd + V is the app's own paste and Lock leaves the menus
([Pasting](usage.md#pasting)).

Notifications has two checkboxes, as every yes or no is. An agent waits on you (on by default): off, no note at the
window's corner when an agent asks or finishes; errors always show. herdr-fold's layout then names herdr-fold as its
toast, which closes every note at once (herdr-fold's own too, as an update's) but an error or a warning, which it draws
as the app's own toast (its icon or its level's dot, the title, the body's first line; a click runs its action and
closes it). Under it, Sound (off by default): on, a note comes with a sound, the app's own (its sounds turned on, your
own setting given back) and a chat's when it waits on you; off, or with An agent waits on you off, the app's sounds are
turned off (your own setting kept for when it is on again) and a chat's wait is quiet. An install whose app's sounds
played through the note alone has them turned off once, at its next start; turned on in the app's own Alerts after
that, they stay. Under them, Herdr app alerts opens the app's own Settings at Alerts, where its sounds are chosen.

About is as the TUI sidebar's About in herdr's popup and in the same words: herdr-fold's version and license (the
author's name an underlined link to their GitHub page, from the mod's LICENSE); the update check's state, Up to date and
when it looked (at its time today, else on its day), or the newer version with how to get it, or Couldn't check (in the
error's color, with the time of the last look that answered), or Checked by hand only, a spinner while a look runs;
What's new (this version's part of the CHANGELOG in the preview tab) or a newer one's Release notes, and Check now
(GitHub asked at once); Check for updates automatically; Third-party notices (in the preview tab). While a newer version
is out, [the status bar](#the-status-bar) says so at its end, a press opening Settings at About; More has no dot. After
an update, one toast says Updated to herdr-fold X, a click on it opening What's new.

## The tab's terminal

Under herdr-fold, each tab has a terminal of its own, as in the TUI: it starts the first time the tab shows, in the
space's folder on its machine, with that machine's shell, and switching tabs switches it. Like the tab's own terminals,
it keeps running when the app quits, and ends when the tab closes; a shell that exits makes way for a new one. It has no
header of its own; one that could not start says why in its place. With the dock open it stands at the dock's foot, two
sevenths of its height at first and 120 px at least, and the boundary between the views and the terminal drags, as the
TUI's does; with the dock folded to its rail it stands under the tab, the centre's full width, 240 px high at first, a
card of its own 8 px under the tab's, the edge between them resizing it; a tab with no terminal leaves the centre whole
there, as the TUI shows nothing under its agent then, until one comes, the rail's Terminal faint meanwhile (its tip `No
terminal in this tab`). The rail's Terminal shows or hides it there, lit while it shows (its tip `Terminal · shown`), as
the TUI's rail raises and lowers its terminal; More's Close terminal and Show terminal do the same wherever it stands,
at the dock's foot too. Its height stays for the next fold, and the dock opened again takes it back to its foot;
whether it shows stays for both, until the rail's Terminal, More's Show terminal or Cmd + Shift + O (Restore panels)
shows it again.

Cmd + click opens a link in any terminal: a page in the browser, a file by its path (`src/app.py:42`, on its machine) as
a click in [Files](#files) does, at its line, a picture in the preview; a folder goes the app's own way.

## The preview tab

A space has one, as in the TUI: the first file, diff, commit or issue opened makes it, named after what it shows
(`preview: docs/api.md`, `preview: #42 Pagination retur…`), and the next one shows there again. A changed file shows
whole, its changes in place, from the first one; it is numbered once, a removed line by the old file and the others by
the new one (in a commit's diff a thin rule where lines are left out); a line longer than the tab is reached sideways (a
trackpad, Shift + the wheel), its number staying, as in the TUI's; a commit shows its author, message and each file's
diff; an issue its state, its priority's word in its color and its type (its icon and word), read only (the list's right
click sets them), then its text and comments as markdown. A pull request shows its review, as GitHub's Files changed:
its title, state, branches and checks, each file's diff numbered, a long line wrapped, each thread under its line, its
replies folded (`2 replies`) and a resolved one folded to one line (`Resolved · tom-walker`), a press opening either
(Reply, Resolve, and on your own pull request To the agent, which sends the agent where the comment is and how to read
it, never its words, and says under the thread where it went); a press on a line's number writes a comment, added to the
review (`You · pending`, × takes it back); at the foot the summary, Comment, Approve (never on your own) or Request
changes, and Submit review, which sends it all in one request (Comment and Request changes need a summary) and says
above the summary what went (Review sent, Approved, Changes requested). A comment's or a reply's button is lit only with
words in it. An image on this Mac (any macOS reads, HEIC, AVIF, PSD, EXR and a camera's raw file too) is drawn, fitted
to the tab and never larger than it is; a PDF's pages one under another at their own size (smaller in a narrower tab), a
gap apart and clear of the scrollbar, scrolled, each drawn as it comes into view, the page at the middle and Open in
Browser above them; one on another machine is not. An image, a PDF and an SVG's picture zoom and move, as in the TUI:
the bar's − level + before Open in Browser (at an image's bar's end), the end reached dim, + and − stepping 25 · 50 · 75
· 100 · 150 · 200 · 300 · 400 · 600 · 800% from Fit (100%: a pixel or a point a point, Fit never larger), the level's
menu Fit (0), 100% (1), 200%, 400% and 800%, the level shown checked, as the right click offers them; while the picture
has the keys (a press on it gives them) + or =, −, 0 and 1, the arrows and h j k l, Space and the page keys, never with
⌘ (the app's own zoom); ⌘ or Ctrl + wheel and a pinch zoom about the pointer, the wheel moves it (Shift: sideways), and
while it is larger than its room a drag moves it (the hand, closed while it drags), two thin bars saying where, a bar's
thumb dragged too. A file opens at Fit, a resize keeps the level and the middle, and once the zoom has stayed 250 ms
what shows is drawn again sharp (`media.py region`: an image's part cut from the original, never past its pixels, a PDF
page's part or an SVG's drawn at the screen's pixels). An SVG or an HTML page on this Mac shows its code and its picture
side by side, as VS Code's preview to the side, or its code above its picture in a tab taller than wide: the divider
between them drags, and the page is drawn for its side as a browser that size shows it, once the divider is let go, on
the canvas as a design tool's artboard (an SVG at its own size, never larger, what it leaves empty clear); Code, Split
and Picture above them show either alone or both again, and the button beside them sets the two side by side or one
under the other. WebKit draws it offline, as in the TUI. Markdown is drawn the same way beside its code, as the issues'
text is (no image fetched, no HTML). Their code is the editor ([Editing files](#editing-files)): a page or an SVG saved
is drawn again, Markdown as you type. A right click in the tab offers those (Code, Split, Picture, then Side by side or
Stacked), an SVG's zoom levels, Open in Browser and Close Preview. Herdr-fold's panel stays beside it.

An image, audio or a video on this Mac shows under a bar with its path, its pixels or length (`1920×1080 · 0:05`) and,
where an agent made it, the chat it came from (`from the chat “Landing hero”`). A video shows a frame a tenth in, and
audio its waveform with its length; an MP3 plays in the app (Play, its waveform lit in the accent as far as it has
played, the time beside it), as the app's sounds do, which no button stops. Under it, where an agent made it, is where
it came from, as that chat tells it (`core/runs.py`): the model and the service, the prompt the agent gave it, the skill
in use and the calls of that service in that turn (a media service bills in credits). It is a file the chat names: one
a connector's result names, or one a command downloads from an address a result gave, a job's poll counted with the
call that asked for it. Its buttons: Show in Finder, Ask for another (lit while that chat runs here as a chat: it sends
the chat a request for another take with the same prompt, model and skill, and shows its tab; the agent makes it, not
herdr-fold) and Open in Browser, Preview or Player at the end (QuickTime Player, given only a real clip: a file named
like one that is none stays shut, and says so), what each did said at their left. Runs counts the same
files as its media.

![A PDF's pages one under another in the preview tab, where its first page meets the second, under the page count,
the zoom and Open in Browser; beside it Files](../assets/screenshots/app-pdf.webp)

![An HTML page's code above the page drawn for its width, under Code, Split and Picture; beside it
Files](../assets/screenshots/app-split.webp)

## Editing files

A text file (JSON, code, TOML, plain text, `.env`) opens in a tab of its own, named for its path, in the app's code
editor: the theme's colors, line numbers, folding. Every file has a tab of its own, never taking another's: opened
again, its tab shows. Typing edits at once, and while there are unsaved changes
a neutral dot stands in the tab's × place (× under the pointer). Cmd + S saves in place, keeping the file's line ends
and mode, with no window; Cmd + F opens the editor's find bar at its top right: the match count, Enter the next,
Shift + Enter the previous, Esc closes it (in a terminal or a chat Cmd + F keeps its meaning). Closing a tab with
unsaved changes asks nothing: a draft of them is written about once a second while you type, in herdr-fold's state
folder (`~/.local/state/herdr-fold/drafts`, its owner's only, never beside the file), and opening the file again brings
it back with its dot. A draft goes once saved, after Reload, or when its file is gone.

If the file changes on disk while you have unsaved changes (an agent wrote it), a quiet bar says so: Reload takes the
disk's text, Keep mine keeps yours for the next save; while it shows, Cmd + S writes nothing. With nothing unsaved the
tab reloads quietly. An agent's settings file (`.claude/settings*.json`, `.codex/config.toml`) opens the same way under
a line saying the Agent panel's forms are its checked way, with Show in Agent. What cannot be edited safely says why and
stays read only: a file over 1 MiB (its start shown), one that is not UTF-8 text, a link leading out of the folder, and
a file on another machine (the app writes on this computer only).

## Agents

A tab of the main area, one a space, under Lucide's share icon, with three views its head switches at its right end:
Graph, how the space's agent is wired in the folder, Usage, what the agents used and what that cost, and Runs, what
they ran in the background. All are in [The agent's harness](harness.md#the-graph), with [the Usage
view](harness.md#the-usage-view) and [the Runs view](harness.md#the-runs-view). The palette's Agents opens the tab on
its graph and the Agent panel's `Show in graph` on a row's node; the palette's Usage, the panel's Open Usage and a
chat's `Usage` open it on Usage (Open Usage on one of an agent's [accounts](harness.md#usage) on that account, a
window's figure on its row on that account's window, `5h limit` or `Week limit`, each account's chats by their share
of it, a chat's chevron unfolding the files it read; a list past 10 rows folds the rest into one row, and `Filter
chats` in the filters' row narrows every list); the palette's Runs and the status bar's `1 run working` on Runs;
opened again, the same tab is shown.

![The Agents tab's graph, Wiring: Claude in lumen-api, Opus 5.6 at High, Edit automatically, its hooks on it, between
the project's CLAUDE.md, AGENTS.md, its SessionStart hook and four skills on the left and Read · Edit · Write and Bash
with their allow, ask and deny gates and a hook (in brief, the canvas being narrow), and the project's ElevenLabs, fal,
GitHub, Linear, Runway and Sentry behind an ask on the right; six more subagents on
demand](../assets/screenshots/app-agents-graph.webp)

![The Agents tab's Usage on the 5h limit, all spaces: Claude on Max at 64% of its 5 hours, Fable's week at 24%, since
14:50 and resetting at 19:50, its three chats by their share of the window, the API docs chat unfolded to the files it
read and wrote (docs/api.md first) and Other; Codex on an API key telling no limit
windows](../assets/screenshots/app-agents-usage.webp)

## Machines

A tab of the main area, one a window, under Lucide's waypoints icon: how this Mac reaches each machine on herdr-fold's
list ([Remote machines](remote-machines.md)), as a graph in four columns: This computer, the networks (each with its
mark, its state while it is not on, its machines' count), the machines on them with what runs there (`2 spaces, Claude
working`, `Codex waiting 4m` in yellow: blocked, done and not seen yet, or marked unread, [Waiting for
you](#waiting-for-you)'s rule), and the machines behind another, beside their jump host. Each edge goes the way a
machine is reached: solid where the network says direct, dashed where it relays, dotted and faint for a machine's other
route (`standby route`), red and dashed where it is away; its label says the way and the time a login took. A machine's
node wears a mark at its corner, ringed in the canvas's color, while it waits for a restart (red) or security updates
wait there (yellow); plain updates mark nothing, and the legend names the marks shown. The status bar's machine opens
it, on that machine; opened again, the same tab is shown, in whichever space it is. When a look (this tab's, or the
minute's while a remote machine shows) finds a machine's state turned worse, a toast says it once, across the app and
the TUI: `lumen-api needs a restart` (red), or `lumen-api: 5 security updates` (yellow) where none waited, `Show in
Machines` under it; a press opens this tab with that machine chosen ([A machine's restart and
updates](remote-machines.md#a-machines-restart-and-updates)). Being a warning or an error, it shows with An agent waits
on you off too.

A press on a node chooses it: its properties stand at the canvas's lower left, as on the Agents tab (dragged by their
head anywhere on the canvas, where they stay; a double click on it puts them back), the same rows the TUI's Machines
view lists ([The Machines view](sidebar.md#the-machines-view)): a machine's name with `connected`, `not connected` or
`unreachable`, its address or routes (the one in use first), its user, network, the way to it behind another (`This
computer › Tailscale › lumen-api › build-01`), its key, its SSH server's `OpenSSH 8.4 · classical key exchange` in
yellow where it agrees no post-quantum one (its tip: why it matters, what to do), when it was seen, `Restart Required`
in red and why, its updates (`23 · 5 security · checked today 9:14`, the security ones yellow) with their names folded
under them (a click unfolds them), and what runs there; then Update… while updates wait (their own command on the
machine, sudo asking there), Status, Check now (its updates looked at again, asking the network; `Checking…`
meanwhile) and ⋯ with Show in Spaces (its head unfolded there), Set up again, Remove… (asked first in the buttons'
place: `Take build-01 off the list, and herdr-fold off it?`, Cancel then Remove) and, on a Linux or macOS machine, Look
around from here…, in one row as the TUI view has them. Each of those but Show in Spaces and Check now runs
`./machines.sh` in a terminal tab on this Mac, from the package's
folder the installer kept, so its questions and fingerprints stay there (with that folder gone, they stay faint, their
tip saying why). A machine or a network that is away says why in `./machines.sh`'s words (`NetBird is not running on
this computer.`) with the command to run in a box (`Start it: netbird up`, Copy), and Check again in place of the other
buttons, first Log in again… on one that does not take this Mac's key ([On a new
Mac](remote-machines.md#on-a-new-mac)); a network with none of its machines added yet offers them (`Add 3 machines…`,
as in Spaces), and with no machine on the list at all This computer says so (`No machine on the list yet.`) and offers
Add machine… there. Opened from Spaces, no node is chosen. Nodes drag and stay where they are let go, a double click
beside them lays them out again, the arrows step from node to node (into view), and Esc or the × in their head puts
the properties away (a Remove question first). A graph larger than the tab moves as the Agents tab's ([The
graph](harness.md#the-graph)): a drag beside the nodes or with Space held, the wheel (Shift: sideways), a trackpad,
the thin bars, Page Up and Page Down, Home and End.

Refresh stands at the canvas's top left (`Checking…` while it runs, its tip saying when the graph was looked at), the
edges' legend at its top right (direct, relayed, standby route, away), and each column's head over it (This computer,
Networks, Machines, Through). The tab looks at the networks as it opens and every minute while it shows, as the status
bar does: the networks' own status, the list and the app's own machines, never a login shown (a machine herdr is
connected to whose updates were looked at over half a day ago gets a login of its own for them). Refresh is the status
check: a login to each machine whose network lets it through, eight at a time, with `./machines.sh`'s own ssh options,
two minutes at most, only on your press; its times label the edges, and a machine that does not answer says so. Its
result stays until the next Refresh.

## The status bar

The window's foot is herdr-fold's own status bar, where the app's was, as the mockups draw it: on the side's level under
a hairline, the shown space's machine (This computer, else its name with its network's mark; a press shows it in the
[Machines](#machines) tab) and branch, then its agents, a dot and their words: those waiting on you first, as many as
[Waiting for you](#waiting-for-you) lists (`3 of 4 agents waiting for you`, the dot yellow), else those working (`2 of 4
agents working`, the dot in the accent), else how many (`1 agent`, `2 agents`, `No agents`); a press opens Waiting for
you, and the item keeps its fill while it is open. While a run works in the background, `1 run working` after them, a
press opening the Agents tab on [Runs](harness.md#the-runs-view). While Herdr has an update ready, a quiet item stands
at its right end: a dot in the accent and `Update ready: Herdr 0.1.16`, a press restarting into it, herdr-core with it
when it waits too, else `Update ready: herdr-core 0.1.21`, a press updating herdr-core while the terminals keep running
(a spinner and `Updating herdr-core to 0.1.21…` meanwhile); its tip says which. A herdr-core a package manager owns
shows none (it updates there). With neither ready, a newer herdr-fold stands there the same way, `herdr-fold 0.5.0 is
out`: a press updates nothing, it opens [Settings](#settings) at About, which says how. One item shows at a time, in
that order. This is the one place herdr-fold says it: the sidebar's Settings has no dot. The app's own notice in the
window's corner is Herdr's: a layout cannot turn it off, and its × closes it.

### Waiting for you

Every agent waiting on you, on this Mac and on the connected machines, in one list: one blocked (it asks you something),
one done and not seen yet, one marked unread (Cmd + Shift + U), and a chat tab that asks you something or is done and
not seen yet. The status bar's agents item opens it upward, 8 px over the item, its left edge on the item's fill, even
when none waits; so do Cmd + Shift + A and the palette's `Waiting for you…`. Under its name a row an agent, 32 px high:
its state's mark (yellow blocked, teal done), the agent's icon, its chat's name (a chat tab's name; the agent's name
where it has none), then, muted, why it waits (`Blocked`, `Done`, `Unread`), its space and its machine (`This
computer`), and at the end how long, in yellow (`waiting 1h`). The blocked come first, then the done and the unread,
each the one waiting longest first, the rule the TUI's has too; the list is as wide as its rows. The first row is lit:
↑ ↓ move it, Enter or a click goes to the agent (its space, tab and pane; a chat tab's tab) and closes the list, which
makes a done one seen; a row goes as soon as its agent waits no more. With none waiting it says `No agents waiting for
you`. Esc, the item again or a press beside it closes it. It lists what the Spaces rows' waits come from: the app's
own waits for the agents in panes (every machine's, as the app sees them) and the chat tabs'.

## Keys

The keys are in one table for both clients: [Keys](keybindings.md#the-herdr-app). In herdr-fold's layout the app
takes the TUI's keys, and a few are the app's own. Where a shared key does its work the app's way:

- Cmd + Shift + G and Cmd + Shift + I open the dock on their view; while the dock is a rail, the view floats beside
  it. Cmd + Shift + R shows the Chats list in the dock, opening it from its rail or hidden (the ✦ back if More hid
  it), as the TUI's opens its sidebar.
- Cmd + Shift + C writes the message into Changes' field, and Commit says Commit & Push for this one commit: Enter
  commits and pushes, ✦ writes another, Esc cancels. With nothing to commit it offers to push the commits ahead.
- Cmd + Shift + E hides the dock entirely, open or its rail, and shows it again as it was; Cmd + Option + B stays
  the fold.
- Cmd + Shift + L lists the files the focused terminal's agent links to, with its words for each, and those its output
  names, at the window's top, by the TUI's rules (core's `named_files.py`); a text file picked opens in its editor tab
  at its line. In this layout it takes the app's Next layout key, which stays in the palette.
- Cmd + S and Cmd + F are herdr-fold's while one of its views has the keys (`mod:herdr-fold` in `keys.json`): they save
  and find in the editor tab shown and in the preview tab's code (a page, an SVG or Markdown beside its picture), and do
  nothing elsewhere.
- Cmd + V in a terminal is herdr-fold's in this layout, and the app's own paste in the others; in a chat's prompt and an
  editor tab the text is in the field while the question is open: Cmd + V keeps it, Tab takes it to the space you last
  wrote in, Esc takes it out ([Pasting](usage.md#pasting)).
- Cmd + K, then Cmd + T sets the app's theme, from herdr-fold's themes by the TUI's names.
- Ctrl + B, then Shift + N opens the Mac's folder picker, then the space there, its agent started as Spaces' + starts
  one.

The layout takes the app's own Cmd + 1…9 (its tabs), Cmd + D (Split right: the palette), Cmd + N (New space: Spaces' +
and the palette) and Cmd + , (the app's Settings: herdr-fold's Settings, whose Application rows open it); the app's
other navigation keys stay as it has them, Cmd + T (a new terminal tab, as >_) and Cmd + Shift + ] / [ (the next /
previous tab) among them, the TUI's keys for these.

The mod takes commands for keys of your own: `herdr-fold.commit-push`, `herdr-fold.write`, `herdr-fold.commit` and
`herdr-fold.sync`, and `herdr-fold.files`, `herdr-fold.changes`, `herdr-fold.search` and `herdr-fold.issues` and
`herdr-fold.agent`, which show that view (Search with the keys in its field), `herdr-fold.pull-request`, which opens
Changes' new pull request form, `herdr-fold.chats`, which opens Chats with the keys in its filter,
`herdr-fold.new-agent`, which starts an agent as + does, `herdr-fold.sidebar` and `herdr-fold.panels`, which fold or
open the left sidebar and the dock (Cmd + B, Cmd + Option + B), `herdr-fold.unread`, which marks the focused agent
unread, `herdr-fold.waiting`, which opens or closes [Waiting for you](#waiting-for-you), `herdr-fold.palette`, which
opens or closes the command palette, `herdr-fold.new-space`, `herdr-fold.add-machine`, `herdr-fold.column`,
`herdr-fold.restore`, `herdr-fold.open-file` and `herdr-fold.theme`, the six commands the TUI has too,
`herdr-fold.agents`, which shows the space's [Agents](#agents) tab, `herdr-fold.usage`, which shows that tab's
[Usage](harness.md#the-usage-view), `herdr-fold.runs`, which shows its [Runs](harness.md#the-runs-view), and
`herdr-fold.settings`, which opens Settings; they reach a herdr-fold that shows, and in its layout the tab bar hands a
view's on to it, the view shown first. `herdr-fold.styleguide` opens the mod's parts, each in each of its states, in a
tab, an index of them at its side: [Styleguide](styleguide.md).

## On another machine

A space on another machine works the same: the git commands and the message writer run there, through the app's own
connection. `install.sh` (and `./machines.sh add` later) prepares each of herdr-fold's machines for the parts installed
and adds it to the app ([Remote machines](remote-machines.md)); one added in Settings → Machines works too, with git and
Python 3 there. The mod installs nothing there: it
carries its code and runs it with that machine's Python: `python3`, or on Windows the one herdr-fold's preparation
finds there (not the Store's alias). The message writer runs as a job of its own, so the app's connection ending does
not take it.

## Installing it

It needs the Herdr app, and Python 3 and git on the machine the space is on (Claude Code or Codex too, for the ✦, and
gh signed in to GitHub there, for Issues).

`./install.sh` sets it up: choose `2` (the Herdr app) or `3` (both) at its first question
([Installation](installation.md#the-tui-the-herdr-app-or-both)); where the app is not on the Mac yet, it offers the
app's own installer. It puts the mod, the layout, its themes and its keys in place and shows the layout in a running
app, or at the app's next start, its welcome then shut; an app never started opens behind the installer once, as its
first start writes the app's own keys, which herdr-fold's join, and a `keys.json` an earlier installer made before
that start, without the app's own keys (no shortcuts but herdr-fold's, Cmd + Q among the missing), is set aside on an
update for the app to write them, yours from it joining them
([What changes](installation.md#what-changes-on-your-mac)). An update closes a running app for that moment and opens
it again, on the new version ([Run it again](installation.md#run-it-again)). An update of the TUI alone asks once,
`Set up herdr-fold in the Herdr app too?`, where the app is on the Mac; one of an install from before 0.3.0 asks the
first question instead.
`./uninstall.sh` takes it off again, alone or with the TUI, herdr-fold's settings in the app too: a running app closes
for that moment and opens again ([Uninstall](uninstall.md)).

Without the installer, from the herdr-fold folder:

```bash
python3 lib/herdr_app.py install .
herdr-app do layout.switch --name herdr-fold
```

The first puts the mod, the layout, its themes and its keys (the `layout:herdr-fold` section of `keys.json`, and the
app's own Cmd + V moved from its `terminal` section, which wins over a layout's, to `global`) into the app's home
(`~/.config/herdr-app`, or `HERDR_APP_HOME`); run again after an update, it takes off what the earlier version put
there and this one no longer brings, and what the app kept of a part of the layout that is gone. Your own layout stays
as it was: the palette's Next layout or `Layout: Herdr` switches between the layouts (Cmd + Shift + L in the app's
other layouts). To remove it all, switch to another layout, end the terminals it started for tabs (`python3
lib/herdr_app.py end-terminals`), close the app (while it runs, it keeps herdr-fold's settings and writes them back),
then `python3 lib/herdr_app.py uninstall .`.

The `app/` folder is laid out as the app's home, the way the app's catalog of shared layouts takes one:
`app/RECIPE.md` is the brief another agent can build the layout from (what you see, how it behaves, what it is
built from, what to watch out for, when it is done), and `app/preview.png` is its picture.

Without the layout, herdr-fold also opens beside a terminal, as a pane of that tab:
`herdr-app do pane.split --direction right --mod herdr-fold`.

## What it runs and reads

- git, on the space's machine, and herdr-fold's own code with Python's `-I`: isolated, so no module in the repository's
  folder (a `json.py`) is ever imported in its place. Search runs ripgrep or git grep there, with no input, no terminal
  and a time limit; a hit's file is read with the app's own file reader, on that machine.
- The list and the diff are asked for unasked, so they run nothing a repository's own config names: no fsmonitor,
  filter, external diff, text conversion or submodule look. Staging (the ✦ and Commit) runs its filters, and
  committing and syncing its hooks, as git in a terminal does.
- The message writer hands Claude or Codex what the TUI's does, and nothing else; its answer waits in a temporary
  folder of its own, removed once read (or ten minutes after it is written, should the pane be closed meanwhile).
- A paste reads the Mac's clipboard at Cmd + V, and in a chat's prompt or an editor after a change no single key makes,
  to show the question its first lines ([The clipboard](../SECURITY.md#the-clipboard)).
- A tab's terminal is the app core's, on the space's machine, with that machine's shell: herdr-fold types nothing into
  it, and marks it with a label (`herdr-fold.tab`) to find it again.
- Issues runs gh on the space's machine, with that machine's sign-in; the Mac's never goes there. Anyone may write an
  issue: its text shows as markdown with no image fetched (a link in its place, so no address of yours reaches the
  image's host) and HTML as text.
- Chats reads the files Claude Code and Codex keep their chats in on this Mac (`~/.claude/projects` and each other
  Claude account's `projects`, `~/.codex/sessions`, Copilot's `~/.copilot/session-state`) and OpenCode's database
  (`~/.local/share/opencode/opencode.db`, opened read-only), and never writes them; a rename goes where herdr's Rename
  pane keeps names, the archived ones beside the TUI column's settings. Delete… alone moves one: a closed chat's own
  file, to the Trash, once you answer its question: [A chat you delete](../SECURITY.md#a-chat-you-delete). A closed one
  reopens only by an id that is one (letters, digits, `.`, `_`, `-`): read from a file, it is never taken for an option
  or a control code.
- Agent reads the agent's own files as text, and writes only on a form's Save: one key of its settings files at a
  time, or a Read by switch's `@AGENTS.md` line, `opencode.json` entry or skill's link; every other change is the
  agent's own command, run on your press. It starts no server and keeps no token: [What it reads and
  writes](harness.md#what-it-reads-and-writes).
- An SVG or a page is drawn with nothing asked of the network and none of its scripts run, so a file cannot learn who
  opened it.
- The Machines tab reads this Mac's network clients and the machine list on this Mac, as the status bar's look does, and
  checks what they say before it shows; it logs in to the machines on Refresh and Check now, and to one herdr is
  connected to whose updates are due, read-only and never as root (each against the key on the list, never writing
  `~/.ssh/known_hosts`: [Remote machines](../SECURITY.md#remote-machines)), and adds, changes, installs or removes
  nothing itself: its buttons run `./machines.sh` in a terminal tab, where you answer its questions.
- The mod itself sends nothing anywhere but two daily looks, each the request alone: for a newer herdr-fold
  (api.github.com) and for the model prices Usage's costs are counted with (LiteLLM's public table,
  raw.githubusercontent.com), both switched in herdr-fold's Settings, under About. The sync talks to the
  repository's remote, gh to GitHub, the AI tool to its own service.
