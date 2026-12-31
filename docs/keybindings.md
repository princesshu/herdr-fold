# Keys

Ghostty turns the Cmd keys below into herdr commands. herdr's own keys start with Ctrl + B; Ctrl + B, then ? lists them
all.

## Spaces and sessions

| Key | What it does |
|---|---|
| Cmd + 1…9 | jump to space 1…9 |
| Cmd + ↓ / Cmd + ↑ | next / previous space, wrapping around |
| Cmd + → / Cmd + ← | next / previous pane of the tab (the agent, the sidebar, the terminal), wrapping around; in typing, Ctrl + A / Ctrl + E (or Fn + ← / Fn + →) go to the start or end of the line |
| Ctrl + B, then w | the keys to the Spaces list: W / S or ↑ / ↓ move the highlight, Enter switches, Esc goes back to the agent, 1–9 jumps |
| Ctrl + B, then Shift + N | new space, with the folder picker (the same as the **+** beside Spaces) |
| Cmd + D / Cmd + E | next / previous session of the current space, even while typing; wraps around |
| Cmd + Shift + U | mark the focused agent unread: its space says `waiting` again, from now, until you come back to it after leaving it; again on a marked one takes the mark off |
| Cmd + Shift + A | Waiting for you: every agent waiting on you (blocked, done and not seen yet, marked unread), on this computer and on the machines, the blocked first; ↑ ↓ choose, Enter goes to one, Esc closes it ([Waiting for you](sidebar.md#waiting-for-you)) |
| Cmd + B | fold the left bar (Spaces and Sessions) to a rail of first letters in every tab / open it again, as its « and » do ([Spaces](usage.md#spaces)) |
| Ctrl + B, then Option + B | with a remote machine connected: herdr's own fold of its sidebar, the « at its foot, a narrower bar of numbers |
| Ctrl + B, then Shift + M | Add a machine: the installer's machine questions, in a window, for one more remote machine ([Remote machines](remote-machines.md#adding-a-machine-later)) |

## Panes and tabs

| Key | What it does |
|---|---|
| Cmd + Shift + E | show / hide the right column (sidebar and terminal); a sidebar or terminal closed by hand comes back |
| Cmd + Shift + O | restore panels: every pane closed by hand in the tab comes back (sidebar, terminal), the right column shown |
| Cmd + Option + B | fold the sidebar to its rail of icons in every tab, or open it again, as its » and « do |
| Cmd + Shift + G | the sidebar's Changes view, the sidebar opened in every tab while it is a rail |
| Cmd + Shift + I | the sidebar's Issues view, for a repository on GitHub, opened as Changes is |
| Cmd + A | in the sidebar's field you are in (the commit message, a search): select its whole text, for Backspace, typing or a paste; in an editor's tab, [the editor's own](#the-editor-tab); in other panes it does nothing |
| Cmd + Shift + C | commit and push, with a message written by Claude or Codex: Enter commits and pushes, `e` edits, `r` writes a new one, Esc cancels |
| Cmd + Shift + L | open a file the focused pane's agent links to or its output names (`src/app.py:42`, a traceback's line), at that line: a text file in your editor, a picture in the sidebar's preview tab; the newest first, type to narrow the list |
| `e` | in the preview of a page or an SVG: Edit, the file in your editor in a tab of its own |
| `+` or `=`, `-`, `0`, `1` | in the preview of an image, an SVG or a PDF: zoom in, out, Fit, 100% (the status row's − level +, a click on the level lists the levels); the arrows and `h` `j` `k` `l` move a zoomed picture, Ctrl + wheel zooms about the pointer, a drag moves it in whole cells |
| `n` / `N` | in the preview of a changed file, which shows whole from its first change: the next / previous change |
| ← → or `h` `l`, Shift + wheel | in the preview of a text, a diff or a graph's tree wider than the pane: scroll sideways (a sideways swipe too); a drag moves it in whole cells, the wheel and Page Up / Page Down up and down |
| Cmd + T | new tab of the space with a shell, the sidebar and terminal beside it as in any new tab |
| Cmd + Shift + ] / Cmd + Shift + [ | next / previous tab of the space, wrapping around; keep Cmd + Shift held and tap again to step on |
| Ctrl + B, then 1…9 | tab 1…9 of the space |
| Cmd + W | close the active tab, never the main tab (a space's first); a tab with a chat asks first; in an editor's tab, the editor quits instead ([below](#the-editor-tab)) |

## Chats

| Key | What it does |
|---|---|
| Cmd + Shift + R | find a chat: the sidebar opens its ✦'s list in this tab (on its rail, the sidebar opened in every tab; a sidebar closed by hand comes back, a tab without one goes to the space's first; the ✦ back on the row if More hid it), its filter empty and the keys going to it; Enter goes to a running one or reopens a closed one in a new tab; Esc closes it |
| Space / Shift + ↑ ↓ | in the sidebar's Chats, with nothing typed: mark closed chats, to archive them together with a right click on one of them; Esc unmarks them |
| → | in the sidebar's Chats, on a Claude chat (its plan's done steps listed first): its checkpoints; there Enter asks Claude what `Restore files to here…` would change, Enter again restores, Esc gives it up, `u` undoes the last restore, ← goes back to the chats |
| Cmd + F | search the Claude chat: Enter accepts, `n` / `N` next / previous match, Esc goes back to typing; in an editor's tab, the editor's own find (micro, nano) |

## Usage

| Key | What it does |
|---|---|
| → | in the sidebar's Agent view, on a Usage row: onto its 5 hours' figure, again onto its week's; Enter opens the Usage view on that account and window, ← goes back to the row |
| ↑ ↓ / Enter | in the Usage view: choose a chat, one of its files or a list's `N more` row (where none shows, scroll); Enter unfolds a chat to the files it read and wrote, or a list past its first 10, or opens a file's preview; Page Up / Page Down scroll, Tab steps the periods, `a` the accounts, Esc closes it ([The Usage view](harness.md#the-usage-view)) |
| `/` or typing | in the Usage view: filter every chats list by a chat's name or space, as in Chats (a letter starts it; `/` first for a word starting with `a` or `q`, the view's keys); Backspace edits, Esc clears it |

## Copy and links

| Key | What it does |
|---|---|
| mouse | select text; in a Claude or Codex pane it is copied when you release |
| Cmd + C | copy the selection (in other panes); text selected from a Claude or Codex reply is copied formatted too |
| Cmd + X | in Claude's and Codex's text field: cut the selected text, copied already as you selected it (Ctrl + _ in Claude brings it back); in an editor's tab, [the editor's own](#the-editor-tab) |
| Cmd + V | paste: at once into the space you last wrote in, another one asks first, a locked one refuses it ([Pasting](usage.md#pasting)) |
| Cmd + Shift + V | the terminal's own paste, which never asks |
| Ctrl + click | open a link, also one that shows only its title: a page in Chrome, or without it in your default browser; a file an agent marks as a link in the preview tab or your editor |

Cmd + click does not open links in the TUI: herdr handles the mouse and does not see Cmd. A path an agent only writes
out is no link there: Cmd + Shift + L lists those ([Opening a file the agent
named](usage.md#opening-a-file-the-agent-named)). In the app Cmd + click opens both. On a remote machine's herdr a page
opens in the default browser of the computer in front of you.

## The editor tab

A text file opens in your editor in a tab of its own ([Editing files](usage.md#editing-files)). There the Cmd keys
are the editor's own:

| Key | micro | nano | nano on macOS (pico) |
|---|---|---|---|
| Cmd + A | select all | — | — |
| Cmd + C / Cmd + X | copy / cut the selection, to the Mac's clipboard | — | — |
| Cmd + V | paste | paste | paste |
| Cmd + Z / Cmd + Shift + Z | undo / redo | undo / redo | — |
| Cmd + S | save | save | write out: Enter saves |
| Cmd + F | find | find | find |
| Cmd + W | quit; with unsaved changes it asks first, in its own line | exit, asking to save | exit, asking to save |

In vim only Cmd + V works (a paste), as vim's own keys depend on its mode; Cmd + W never closes the tab under an
editor. A selection Ghostty or herdr holds (Shift + drag) is copied by Cmd + C first, as in any pane, and Cmd + Z first
undoes a Ghostty window or tab closed a few seconds before. In every other pane each key does what it did.

## Ghostty

| Key | What it does |
|---|---|
| Cmd + K, then Cmd + T | pick a color theme |
| Cmd + Shift + , | reload Ghostty's settings |
| Ctrl + Option + 0 | type a zero, on the keyboard layouts that put it there |

Cmd + K starts a key sequence, so Ghostty's own clear screen is not available.

## The Herdr app

In herdr-fold's layout the app takes the TUI's keys. The same in both:

| Key | In both clients |
|---|---|
| Cmd + 1…9 | space 1…9 |
| Cmd + ↓ / Cmd + ↑ | next / previous space |
| Cmd + T | new tab with a shell (in the app, as >_ after the tabs) |
| Cmd + Shift + ] / Cmd + Shift + [ | next / previous tab |
| Cmd + D / Cmd + E | next / previous agent (the TUI: session of the space) |
| Cmd + B / Cmd + Option + B | the left sidebar / the right column folded or opened |
| Cmd + Shift + G / Cmd + Shift + I | Changes / Issues |
| Cmd + Shift + E / Cmd + Shift + O | the right column shown or hidden / restore panels |
| Cmd + Shift + C / Cmd + Shift + L | commit and push / open a file the output names |
| Cmd + Shift + R / Cmd + Shift + U | find a chat / mark the agent unread |
| Cmd + Shift + A | Waiting for you (in the app, upward from the status bar's agents item) |
| Cmd + V / Cmd + Shift + V | paste, asking first in another space / the terminal's own paste, which never asks |
| Cmd + W | close the tab (in the app, a space's last one leaves a fresh tab, so the space stays) |
| Ctrl + B, then 1…9 | tab 1…9 of the space |
| Ctrl + B, then w | the Spaces list (in the app, Go to space or tab) |
| Ctrl + B, then Shift + N / Shift + M | a new space in a folder / add a machine (in the app, its own Add machine) |
| Cmd + K, then Cmd + T | pick a color theme |
| Shift + Enter | in a terminal, a new line in Claude Code and in a shell's command line |
| + or =, −, 0, 1 | in the preview of an image, an SVG or a PDF: zoom in, out, Fit, 100%; the arrows and h j k l move it (in the app while the picture has the keys, never with Cmd: Cmd + =, Cmd + − and Cmd + 0 stay the app's own zoom) |
| wheel, Shift + wheel, a drag | a graph larger than its room moves: the app's Agents graph and Machines tab (a drag beside the nodes, or with Space held over them; Page Up / Page Down, Home and End), the TUI's tree of either in the preview (← → and h l sideways, a drag in whole cells) |

The app's own, in that layout:

| Key | In the app |
|---|---|
| Cmd + N | starts an agent, as + after the last tab: a new chat, or with Open agents in: Terminal the agent's CLI |
| Cmd + Shift + F | shows Search, its field taking the keys |
| Cmd + , | opens Settings |
| Cmd + Shift + P | opens the command palette onto the title row's field; again, it closes |
| Cmd + P | Go to space or tab, the app's picker |
| Cmd + Option + arrows | step the tab's panes |
| Cmd + S | in an editor tab: save in place, no window |
| Cmd + F | in an editor tab: its find bar (Enter / Shift + Enter the next / previous, Esc closes); a terminal's own search elsewhere |

One differs: Cmd + → / ← step the tab's panes in the TUI; in the app they are a terminal's line start and end.
Shift + Enter is sent as Option + Enter (ESC CR) by Ghostty's config and by the app's keys, in every layout, whatever
the agent asked of the terminal. How a shared key does its work in the app: [The Herdr app](app.md#keys).

## Without Ghostty

In another terminal, the same commands are on herdr's keys:

| Cmd key | herdr key |
|---|---|
| Cmd + 1…9 | Option + 1…9 |
| Cmd + ↓ / Cmd + ↑ | Ctrl + B, then ↓ / Ctrl + B, then ↑ |
| Cmd + → / Cmd + ← | Ctrl + B, then Tab / Ctrl + B, then Shift + Tab |
| Cmd + T | Ctrl + B, then c |
| Cmd + Shift + ] / Cmd + Shift + [ | Ctrl + B, then n / Ctrl + B, then p |
| Cmd + D / Cmd + E | Ctrl + B, then Shift + ↓ / Ctrl + B, then Shift + ↑ |
| Cmd + B | Ctrl + B, then b |
| Cmd + Shift + E | Ctrl + B, then f |
| Cmd + Shift + O | Ctrl + B, then Shift + O |
| Cmd + Option + B | Ctrl + B, then Shift + B |
| Cmd + Shift + G | Ctrl + B, then u |
| Cmd + Shift + I | Ctrl + B, then Shift + I |
| Cmd + A | Ctrl + B, then Shift + A |
| Cmd + W | Ctrl + B, then t |
| Cmd + Shift + C | Ctrl + B, then y |
| Cmd + Shift + L | Ctrl + B, then Shift + L |
| Cmd + F | Ctrl + B, then a |
| Cmd + V | Ctrl + B, then Option + V |
| Cmd + Shift + R | Ctrl + B, then m |
| Cmd + Shift + U | Ctrl + B, then Shift + U |
| Cmd + Shift + A | Ctrl + B, then d |
| Cmd + K, then Cmd + T | Ctrl + B, then i |

## Remapping keys

When you run the installer again, it puts its own `~/.config/ghostty/config` and `~/.config/herdr/config.toml` back
(the herdr file only if it is not your own with herdr-fold's added) and keeps yours in
`~/.local/state/herdr-fold/changed-<date>/`. To keep a change, carry it into the package first: `./tools/sync.sh` in
the `herdr-fold` folder copies this Mac's settings back.

- **A Cmd key:** in `~/.config/ghostty/config`, change the left side of its `keybind = <keys>=text:…` line (for example
  `super+d` → `super+alt+s`), keep the right side, then press Cmd + Shift + ,. Use a Cmd combination: Ghostty sends
  Ctrl combinations such as Ctrl + Tab on release, or macOS takes them.
- **The W / S keys of herdr's own Spaces list** (with a remote machine connected): `navigate_workspace_up` and
  `navigate_workspace_down` in the `[keys]` section of `~/.config/herdr/config.toml` (each can hold several keys), then
  Ctrl + B, then Shift + R.

Check that a key is free first:

```bash
/Applications/Ghostty.app/Contents/MacOS/ghostty +list-keybinds | grep -i 'super+alt+s'
```

herdr's keys: Ctrl + B, then ?. Claude Code's: `~/.claude/keybindings.json`.
