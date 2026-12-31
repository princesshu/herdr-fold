# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.12.5] - 2026-12-31

The whole environment `herdr-fold 0.12.5` and its plugins `herdr-fold.sidebar 0.12.5`, `herdr-fold.sessions-view 0.12.5`
and `herdr-fold.spaces 0.12.5`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The TUI: an issue, a pull request, a diff, a commit or a file opens in its tab with no command showing in it first
  (`"$HERDR_FOLD_PYTHON" -B …`), nor do your editor and a new issue's or a comment's questions. With a shell other than
  zsh or bash, on a connected machine and on Windows it still does for a moment.
- The TUI: a double click on an issue, a change or a commit opens one preview tab; it opened two and closed one of them.

## [0.12.4] - 2026-12-31

The whole environment `herdr-fold 0.12.4` and its plugins `herdr-fold.sidebar 0.12.4`, `herdr-fold.sessions-view 0.12.4`
and `herdr-fold.spaces 0.12.4`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The TUI: Cmd + X did nothing in a Claude chat with a long title, which takes the place of the rule over its text
  field, nor in Codex where its field is a shaded block with no rules round it. Both cut now.
- The TUI: Cmd + X took one letter alone when the mouse had been let go below or above Claude's text field; it cuts
  what is selected in the field. A whole row is cut without the sign or the blank before it.

## [0.12.3] - 2026-12-31

The whole environment `herdr-fold 0.12.3` and its plugins `herdr-fold.sidebar 0.12.3`, `herdr-fold.sessions-view 0.12.3`
and `herdr-fold.spaces 0.12.3`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The TUI: Cmd + X cuts the text selected in Claude's or Codex's text field. They copied it as it was selected, but the
  key did nothing there. With nothing selected in the field, or with the selection in an answer, it deletes nothing.

## [0.12.2] - 2026-12-31

The whole environment `herdr-fold 0.12.2` and its plugins `herdr-fold.sidebar 0.12.2`, `herdr-fold.sessions-view 0.12.2`
and `herdr-fold.spaces 0.12.2`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- Both clients: an issue made on GitHub shows up in Issues with no click. The number by Issues' icon is asked for every
  30 seconds (it was 5 minutes), still only for a repository whose issues you have shown, and the list follows at once
  when it changed; in the TUI behind another view too, where an empty list used to wait for a click.
- Both clients: the list of issues is the repository's own, no longer GitHub's search, which has a new issue only once
  it is indexed; past a hundred issues the search still finds those changed lately.

## [0.12.1] - 2026-12-31

The whole environment `herdr-fold 0.12.1` and its plugins `herdr-fold.sidebar 0.12.1`, `herdr-fold.sessions-view 0.12.1`
and `herdr-fold.spaces 0.12.1`, with herdr-fold's mod for herdr's desktop app.

### Changed

- Both clients: in Changes, ten or more files of one folder changed alike are one row, the folder and their number
  (`renders/tide  48 D`), so many deleted pictures no longer push every other change out of sight; it opens and folds,
  and stages, unstages or discards them together ([The Changes view](docs/app.md#changes)).
- Both clients: a section's head in Changes says how many files of each kind it has (`7 M  48 D  2 U`), not their
  number alone.
- The TUI: Changes shows a scrollbar while its list is longer than its room.
- Both clients: Discard on many changed files undoes them in one step, all or none, not one after another.

### Fixed

- On Windows, a link to another computer's share written as `\??\UNC\host\share` is not looked for either, with a Python
  older than the 3.13 herdr-fold installs.
- The app: a repository inside the repository shows its name in Changes.

## [0.12.0] - 2026-12-31

The whole environment `herdr-fold 0.12.0` and its plugins `herdr-fold.sidebar 0.12.0`, `herdr-fold.sessions-view 0.12.0`
and `herdr-fold.spaces 0.12.0`, with herdr-fold's mod for herdr's desktop app.

### Added

- The app: a picture an agent puts in its answer is drawn in the chat, and a click on it opens it in the preview, to
  zoom; one on a web page stays a link, never fetched ([The chat](docs/app.md#the-chat)).
- The app: Cmd + click on a file in a terminal opens it as Files does, at its line, on another machine too; a file's
  link in a chat opens the same way.
- The TUI: Ctrl + click opens a file an agent marks as a link too, a picture in the preview, a text file in your editor
  ([Copy and links](docs/keybindings.md#copy-and-links)).
- Both clients: Cmd + Shift + L lists first the pictures and files the agent in the pane links to in its answers, each
  with the answer's words for it, those Codex shows without their path or as a drawn picture too
  ([Opening a file the agent named](docs/usage.md#opening-a-file-the-agent-named)).

### Changed

- Both clients, on a Mac: web pages open in Google Chrome where it is installed, else in your default browser: a link
  clicked in a terminal, a chat or an issue, and every Open in Browser and Open on GitHub.

### Fixed

- On Windows, Cmd + Shift + L never looks for a file on another computer's share (`\\host\share`, or a web address in
  the output read as one), nor does a link clicked: only looking there would sign in with your account.
- The app: Cmd + Shift + L over an agent that has just drawn its screen opens its list at once, not 2.5 seconds later.
- Both clients: an issue closed or reopened a moment ago leaves the list it was in at its next look, where GitHub's
  search still finds it as it was.
- The TUI: Issues in several tabs asks GitHub again a minute after its last answer in each; a tab that took another
  tab's answer could show a closed issue for up to two minutes.

## [0.11.0] - 2026-12-30

The whole environment `herdr-fold 0.11.0` and its plugins `herdr-fold.sidebar 0.11.0`, `herdr-fold.sessions-view 0.11.0`
and `herdr-fold.spaces 0.11.0`, with herdr-fold's mod for herdr's desktop app.

### Added

- Both clients: Cmd + V asks once before it pastes into another space than the one you last wrote in (`Paste into
  harbor-web?`, with the text's first lines): Cmd + V again pastes there, Tab goes to the space you last wrote in and
  pastes there, Esc pastes nothing. In the space you last wrote in it pastes at once, as before
  ([Pasting](docs/usage.md#pasting)).
- Both clients: Lock in a space's right-click menu refuses every paste into it until Unlock; its row is grey, with a
  lock. In the app a machine's menu locks all its spaces. A lock is its folder's, in both clients, over a restart too.
- Settings, General: Ask before pasting into another space, one switch for both clients, on at first.

### Changed

- **Breaking:** Cmd + V is no longer the terminal's own paste in herdr-fold's TUI in Ghostty and in its layout in the
  app: it asks first in another space. The terminal's own is Cmd + Shift + V, which never asks, also in a Ghostty window
  without herdr. In the TUI this holds while no remote machine is saved; Settings switches it off.
- The app: a space's right-click menu is herdr-fold's, with the app's own items.

## [0.10.7] - 2026-12-30

The whole environment `herdr-fold 0.10.7` and its plugins `herdr-fold.sidebar 0.10.7`, `herdr-fold.sessions-view 0.10.7`
and `herdr-fold.spaces 0.10.7`, with herdr-fold's mod for herdr's desktop app.

### Added

- Both clients: the number of the repository's open issues by Issues' icon, as Changes has its count, in the row, on the
  rail (the TUI's: a dot) and in the tip. It is there from the first time you show the issues, and asked of GitHub again
  every 5 minutes; about a repository whose issues you never showed, GitHub is still not asked.

### Fixed

- The TUI: in a folder of several repositories, choosing another one in Files no longer leaves the last one's issues and
  pull requests in Issues for up to a minute.

## [0.10.6] - 2026-12-28

The whole environment `herdr-fold 0.10.6` and its plugins `herdr-fold.sidebar 0.10.6`, `herdr-fold.sessions-view 0.10.6`
and `herdr-fold.spaces 0.10.6`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The TUI: a file opened in your editor keeps the sidebar and the terminal beside it, on the view it was opened from, as
  the preview's tab does; its tab had the left bar alone. A dock folded to its rail stays folded there.
- The TUI: the editor's tab closes with the editor again; the left bar stayed behind in it, alone over the whole width.
  With a pane of your own in it, the tab stays.
- The TUI: an agent's pane whose shell ends by itself (`exit`) gives its place to an empty terminal at once, not only
  after a change of tabs.
- The TUI: a file whose editor herdr's restart ended opens again; its tab showed an empty shell.

## [0.10.5] - 2026-12-27

The whole environment `herdr-fold 0.10.5` and its plugins `herdr-fold.sidebar 0.10.5`, `herdr-fold.sessions-view 0.10.5`
and `herdr-fold.spaces 0.10.5`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The app: a chat goes along when Claude goes to another one in there (`/branch`, or `/clear` and `/resume` typed in its
  terminal): its timeline, its tab's name, Chats and Usage follow; it kept showing the chat Claude had left.
- The app: what Claude answers to a command it runs itself (`/context`, `/mcp`, an unknown one) and to a shell line
  (`!ls`) shows in the chat, under what was typed; only its terminal said it. A skill typed shows as your message.
- The app: a message sent after Claude has ended (`/exit`) starts it again in the same chat, in the mode, model and
  effort it was left in; it was lost without a word.
- The app: the mode's chip is right in a chat opened again with nothing said in it yet (it said `Manual`), and Claude's
  own `No response requested.` is left out of the timeline.

## [0.10.4] - 2026-12-27

The whole environment `herdr-fold 0.10.4` and its plugins `herdr-fold.sidebar 0.10.4`, `herdr-fold.sessions-view 0.10.4`
and `herdr-fold.spaces 0.10.4`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The app: `/resume` in a chat opens the Chats list on the folder's chats (the words after it in the filter), and
  `/clear` starts a new chat, in an empty chat too; both are in the / menu. Sent to Claude, they left the chat at
  `Waiting for Claude…`, or showing nothing said after them.
- The app: a screen Claude opens in its own terminal (`/config`, `/permissions`, `/login`, a new folder's trust question
  as Claude Code 2.1.358 asks it) shows under the chat until it is closed; the chat said nothing of it.
- The app: a chat with nothing said yet no longer says `Waiting for Claude…` while Claude waits for you.

## [0.10.3] - 2026-12-26

The whole environment `herdr-fold 0.10.3` and its plugins `herdr-fold.sidebar 0.10.3`, `herdr-fold.sessions-view 0.10.3`
and `herdr-fold.spaces 0.10.3`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The TUI: the sidebar opens with its view, as the left bar does; the command that starts it no longer shows in it
  first. With a shell other than zsh or bash, on a connected machine and on Windows it still does for a moment.
- The TUI: with the dock folded to its rail, Restore panels puts a closed sidebar back on the rail; beside the left bar
  it came above the terminal, under the agent.

## [0.10.2] - 2026-12-26

The whole environment `herdr-fold 0.10.2` and its plugins `herdr-fold.sidebar 0.10.2`, `herdr-fold.sessions-view 0.10.2`
and `herdr-fold.spaces 0.10.2`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The TUI: when the agent's pane of a tab closes, an empty terminal takes its place at once, so the left bar and the
  right column stay as they are; the left bar took all of its room, and Spaces no longer stood at the side. A tab left
  so earlier is put right once it is shown.
- The TUI: the left bar opens with its spaces; the command that starts it no longer shows in it first.

## [0.10.1] - 2026-12-24

The whole environment `herdr-fold 0.10.1` and its plugins `herdr-fold.sidebar 0.10.1`, `herdr-fold.sessions-view 0.10.1`
and `herdr-fold.spaces 0.10.1`, with herdr-fold's mod for herdr's desktop app.

### Changed

- The TUI: Catppuccin Mocha is softer in the dark, every color of its characters 15% nearer to the background, the faint
  ones as the bright ones, in Ghostty, herdr, the sidebar, the prompt and the status line. The app keeps its colors.
- The TUI: the code of a file or a diff in the preview is in the terminal's own colors, so it follows the theme; it was
  in Monokai's, as bright in every theme. The line a search result opens at is filled as a field is.

## [0.10.0] - 2026-12-24

The whole environment `herdr-fold 0.10.0` and its plugins `herdr-fold.sidebar 0.10.0`, `herdr-fold.sessions-view 0.10.0`
and `herdr-fold.spaces 0.10.0`, with herdr-fold's mod for herdr's desktop app.

### Removed

- **Breaking:** the TUI: `i` in Files no longer switches the icons to plain marks; a letter typed there by chance did,
  in every tab. Settings' Icons, under General, does; on a Windows machine, which has no Settings window, the key stays.

## [0.9.1] - 2026-12-23

The whole environment `herdr-fold 0.9.1` and its plugins `herdr-fold.sidebar 0.9.1`, `herdr-fold.sessions-view 0.9.1`
and `herdr-fold.spaces 0.9.1`, with herdr-fold's mod for herdr's desktop app.

### Changed

- The TUI's pictures in the README and the docs, and the themes' preview page, show its left bar.

### Fixed

- The TUI: opening a file, a diff or a graph no longer widens the sidebar's column by itself now and then, in every tab,
  the preview left narrow: a new tab is measured with its left bar in it.
- The TUI: the left bar stays in sight while a new space's folder is chosen, and the folder picker, a little narrower,
  stands beside it.

## [0.9.0] - 2026-12-22

The whole environment `herdr-fold 0.9.0` and its plugins `herdr-fold.sidebar 0.9.0`, `herdr-fold.sessions-view 0.9.0`
and `herdr-fold.spaces 0.9.0`, with herdr-fold's mod for herdr's desktop app.

### Added

- The TUI has a left bar of its own, a pane named `spaces` in every tab, in place of herdr's sidebar: the spaces with
  their states, branches and waits, the space's chats in the lower half, herdr's menu at the foot. « at its top folds it
  to a rail, each space its first letter on a color of its own, as the app's, the space in front in full, the others
  faint; it is as wide and as folded in every tab, over a restart and an update too.
- Ctrl + B, then w gives that bar the keys (↑ ↓ or W / S, Enter, 1–9), and a right click there moves or closes a space.
- The TUI: `n` and `N` step through a changed file's changes in the preview.
- The app: the sidebar folded to its dock shows each space's mark with its state's dot under Spaces. A click goes to
  the space, a right click opens its menu; with machines, each one's spaces stand under its name.

### Changed

- **Breaking:** herdr's own sidebar shows in the TUI only while a remote machine is connected in herdr, as only it can
  show a machine's spaces; the left bar takes its place otherwise.
- **Breaking:** Cmd + B in the TUI folds the left bar, or herdr's sidebar to first letters where that shows, in place of
  herdr's own fold, whose key is now Ctrl + B, then Option + B (`toggle_sidebar = "prefix+alt+b"`).
- A changed file opened from Changes shows whole, in both clients, its changes in place, from the first one; it was cut
  to the changed parts, and the app stopped at 1500 lines.
- The app: the most urgent state's dot on the folded sidebar's Spaces is gone, each space has its own.

### Fixed

- The TUI: a change's or a commit's preview runs no filter the repository's own config names, as the other views do; a
  downloaded folder's could start any program.
- Both clients: a moved submodule in a diff, a commit or what the message writer reads is told by its commits alone;
  with diff.submodule set, git looked inside it and ran the programs its config names.
- Both clients: reading a repository (its changes, a diff, a commit, the message writer) runs none of its hooks, no
  signature program its config names, and fetches nothing: what a partial clone lacks is said to be missing. Staging,
  commits, pull and push run its hooks as before.
- The TUI: a file opened in micro is in the theme's colors on the terminal's background, not on micro's own grey.
- The TUI: a picture's preview closed the moment it opens no longer leaves an empty folder in the temporary files.
- The TUI: in a narrow Agent view a long name with its brand's mark is no longer cut for its tag's sake.
- Usage names a chat started since Chats was last opened, where it said `Untitled`.
- The app: Usage's tables show every column in a narrower tab too, a long title is cut instead.
- The app: a space's state counts its chats' agents, whose space looked idle while they worked.
- The app: the legend of a graph (Agents, Machines) scrolls with the names of its columns, so it no longer covers one.

## [0.8.5] - 2026-12-22

The whole environment `herdr-fold 0.8.5` and its plugins `herdr-fold.sidebar 0.8.5`, `herdr-fold.sessions-view 0.8.5`
and `herdr-fold.spaces 0.8.5`, with herdr-fold's mod for herdr's desktop app.

### Changed

- The app's graphs (Agents, Machines): the line round a node is as wide as the edges, and a chosen node has one line,
  its own in the accent, in place of a second one round it.
- The styleguide's pictures and the app's in its guide are taken again: a space's branch under its name, Opus 5.6 and
  Sonnet 5.6, the machine's properties as they are now.

### Fixed

- The app's Styleguide draws Empty states, Panels and a page in the preview tab again, where each showed `This view
  could not be rendered`, and the budget's notice over a chat's prompt, which was missing.

## [0.8.4] - 2026-12-22

The whole environment `herdr-fold 0.8.4` and its plugins `herdr-fold.sidebar 0.8.4`, `herdr-fold.sessions-view 0.8.4`
and `herdr-fold.spaces 0.8.4`, with herdr-fold's mod for herdr's desktop app.

### Changed

- The theme preview draws the sidebar's file icons in their type's color, as the TUI does since 0.8.3; the TUI's
  pictures are taken again.

### Fixed

- Opus 5.6 and Sonnet 5.6: the Agent view tells their context window (`starts at 15.9k of 1M`), an effort saved for
  `opus` goes under Opus 5.6, where Claude reads it, and the Herdr app's model list offers both in place of 5.5.

## [0.8.3] - 2026-12-22

The whole environment `herdr-fold 0.8.3` and its plugins `herdr-fold.sidebar 0.8.3`, `herdr-fold.sessions-view 0.8.3`
and `herdr-fold.spaces 0.8.3`, with herdr-fold's mod for herdr's desktop app.

### Added

- The TUI: a file's icon has its type's color in Files, Changes and Search, as in the app and VS Code (Python blue,
  JSON yellow, a shell script green), each the theme's own; the plain ones (a text, a lock) stay faint.

### Changed

- The TUI: the wheel moves full-screen Claude 3 lines a step, as it does a terminal (it was 1). A
  `CLAUDE_CODE_SCROLL_SPEED` of your own stays.
- The TUI: the wheel moves the sidebar's lists (Files, Search, Changes, Issues, Agent, Chats) and the popups' a row a
  step, where they ran three: a trackpad's list follows the fingers, a mouse's notch moves it three rows, not nine.

### Fixed

- The TUI: the sidebar follows its renamed folder also when a link was left at the old name, and an update no longer
  sends it back to the name it was first opened with. A folder it cannot find is said to be renamed or deleted, no
  longer blamed on a filter in the git config.

## [0.8.2] - 2026-12-22

The whole environment `herdr-fold 0.8.2` and its plugins `herdr-fold.sidebar 0.8.2`, `herdr-fold.sessions-view 0.8.2`
and `herdr-fold.spaces 0.8.2`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- The TUI: a line longer than the editor's tab can be read. micro, which has no way sideways but its cursor's, breaks it
  at a space; your own `softwrap` and `wordwrap` in its `settings.json` win.
- The TUI: in Spaces the commits to push are green and those to pull red again (`main · ↑2 · ↓1`), as in the app; since
  0.8.0 they had the branch's grey. The branch is as faint as the app's, and a long one is cut short, not its arrows.
- The app in GitHub Dark: its dimmest text (a branch, a line number) is fainter than its captions, no longer the same.

## [0.8.1] - 2026-12-22

The whole environment `herdr-fold 0.8.1` and its plugins `herdr-fold.sidebar 0.8.1`, `herdr-fold.sessions-view 0.8.1`
and `herdr-fold.spaces 0.8.1`, with herdr-fold's mod for herdr's desktop app.

### Added

- `./machines.sh login`, and Log in again… in a machine's properties in both clients: after a move to a new Mac the
  machines that do not take its key (`!auth` in herdr) take it again. A key's passphrase is asked for once and kept in
  the keychain, a missing key made, the public half put on each machine by your password there, once the machine showed
  the host key the list has; herdr then reconnects.

### Changed

- The app: Cmd + W, a tab's × and the palette's Close tab leave a fresh tab in a space's last one's place, so the space
  stays; a window with no space left opens this computer's home.
- A remote machine's prompt is starship 1.28.1, checked against the release's own sums.

### Fixed

- The TUI: a space whose last tab closed comes back with its sidebar and terminal at once (they came 1.5 s later).
- The app: long code can be read whole. A change's long lines wrap in the chat and in Claude's question, a call's
  output opens past its first 12 lines, and a diff in the preview tab moves sideways.

## [0.8.0] - 2026-12-22

The whole environment `herdr-fold 0.8.0` and its plugins `herdr-fold.sidebar 0.8.0`, `herdr-fold.sessions-view 0.8.0`
and `herdr-fold.spaces 0.8.0`, with herdr-fold's mod for herdr's desktop app.

### Changed

- Spaces names each space after its own folder, in the TUI and the app alike: a name given by hand no longer stays,
  so a space and its repository never show as two names. Its active branch stands under the name (the app's row
  takes a second line for it), the repository's name between them only for a folder holding repositories; Spaces
  gives the branch in both clients by one rule, in the TUI in the theme's faint text color.

### Fixed

- A space's repository and branch come from its own folder (the TUI: its sidebar's; the app: where it was made), so an
  agent's pane moved in from home no longer hides the branch or shows the project as a repository of its own; the home
  space, a closed space made again and the folder picker go by that folder too. An update reloads herdr's settings and
  draws every space's rows at once, without waiting for a click.
- An agent's pane moved into a new tab or space takes its sidebar and terminal along (the terminal's program runs on);
  moved into another project's space, it gets a column of its own there, and the folder picker never opens over it.

## [0.7.2] - 2026-12-18

The whole environment `herdr-fold 0.7.2` and its plugins `herdr-fold.sidebar 0.7.2`, `herdr-fold.sessions-view 0.7.2`
and `herdr-fold.spaces 0.7.2`, with herdr-fold's mod for herdr's desktop app.

### Fixed

- Add machine reads `~/.ssh/config` as ssh does (each Host resolved by `ssh -G`: quotes, `#`, `%h`, `Host *`, Match,
  Includes) and names every Host it does not offer, with why: on Tailscale or NetBird, already listed, a pattern, a git
  host, herdr-fold's own, a Host line ssh skips (an Include below another Host), a file with a BOM, or one ssh refuses.

## [0.7.1] - 2026-12-10

The whole environment `herdr-fold 0.7.1` and its plugins `herdr-fold.sidebar 0.7.1`, `herdr-fold.sessions-view 0.7.1`
and `herdr-fold.spaces 0.7.1`, with herdr-fold's mod for herdr's desktop app.

### Added

- An issue guard: a GitHub workflow (`tools/issue_guard.py`) answers an issue or comment that holds private data (a key
  or token, an e-mail address, an IP or MAC address, a home folder path with a name) by naming the kinds and places,
  never the data, labelling it `private-data` and closing the issue or hiding the comment; a clean edit undoes what the
  guard did, never a maintainer's close or hide. The patterns now live in `tools/private_data.py`, shared with the
  privacy test.

### Changed

- A remote machine's prompt is starship 1.28.0, on Linux, macOS and Windows alike, checked against the release's
  SHA-256 as before.
- The TUI's More lists one `Add a connector…` line (`a`) in place of one `Add …` line per way: it opens the same list
  as Connectors' +, which now also takes ↑ ↓ Enter Esc, as in the Herdr app; Codex's one way opens its form at once.
  `a` on Connectors opens that list instead of the URL form.

### Fixed

- Show graph (`g`, More) in the TUI opens the graph again for a chat whose subagents ran before their cost was read;
  it crashed on them before. A failure while reading the graph now shows on the error line.

## [0.7.0] - 2026-12-08

The whole environment `herdr-fold 0.7.0` and its plugins `herdr-fold.sidebar 0.7.0`, `herdr-fold.sessions-view 0.7.0`
and `herdr-fold.spaces 0.7.0`, with herdr-fold's mod for herdr's desktop app.

### Changed

- Cmd + T opens a new tab of the space with a shell in both clients, as everywhere on macOS: in the TUI at once, no
  name asked first, the sidebar and terminal beside it; in the Herdr app the app's own new tab, as >_. Cmd + Shift + ]
  / Cmd + Shift + [ step to the next / previous tab in both, the app's own keys. Cmd + T and Cmd + R no longer step the
  tabs, and Cmd + R is free; an update takes the old keys off the Herdr app's `keys.json`.
- An issue an AI tool helped write is welcome: the issue forms and CONTRIBUTING.md no longer turn it away.

### Fixed

- An update from 0.3.0 or before closes the old chat column (a pane named `conversations`) in every tab, here and on
  the connected machines, at the update and at herdr's next start; the right column takes back its width, and the chats
  it archived stay archived.
- An update of an install from before 0.3.0 asks which parts to install, the TUI, the Herdr app or both, even with its
  earlier choices kept, the Herdr app added to the default where it is on the Mac; choosing it sets the app up without a
  fresh install.
- The installer's parts page shows the Herdr app's picture beside the TUI's.
- A Windows machine joins the Herdr app: this Mac downloads its core's version's Windows build from herdr's releases,
  checks it against the release's SHA-256, keeps that one version for the next machine, and sends it in plain commands,
  where the core's own copy by scp failed (`scp: Connection closed`) on an SSH server with PowerShell as its shell; the
  machine itself downloads and runs nothing for it, and nothing of the copy stays there.
- A first install into a Herdr app that is not running shows herdr-fold's layout at the app's next start, where the app
  opened its own layout; the app's welcome, whose Choose your panels offered only its own Files and Changes, stays
  shut, every panel on.
- The installer no longer makes the Herdr app's `keys.json` before the app's first start, which left the app without its
  own keys (Cmd + W, Cmd + T, Cmd + C and Cmd + V in a terminal): an app never started opens behind the installer once,
  and herdr-fold's keys join the ones it writes.
- An update repairs a Herdr app whose `keys.json` an earlier installer made before the app's first start, which left it
  without its own shortcuts (Cmd + Q, Cmd + W, Cmd + C and Cmd + V in a terminal): the file is set aside, the app writes
  its own keys, and herdr-fold's and your own from it join them; a file with keys of yours is kept in `changed-<date>/`,
  else nothing stays.
- Nothing of 0.3.0 and before stays after an update: its chat files, and Tab Layout's and Workspaces' records with
  their folders; the uninstaller takes those off too, and the Herdr app's set-aside keys and its core's Windows copy
  with the app's part.
- A chat is no longer named after an answer typed to a menu (`1`, `y`, `ok`): its next prompt names it, else its agent's
  own title, else `Untitled`, in both clients and in Usage; such a chat stays listed.
- The app: a chat keeps its own tab when herdr-fold reloads (an update), so its Claude never lands in, or marks, the
  terminal tab in front.
- The app's home row and a machine's New space there open another machine's space in that machine's home folder, not at
  its root.

## [0.6.2] - 2026-12-07

The whole environment `herdr-fold 0.6.2` and its plugins `herdr-fold.sidebar 0.6.2`, `herdr-fold.sessions-view 0.6.2`
and `herdr-fold.spaces 0.6.2`, with herdr-fold's mod for herdr's desktop app.

### Added

- A graph larger than its room moves as in a design tool. The app's Agents graph and Machines tab: a drag on the
  canvas beside the nodes, or over them with Space held; the wheel (Shift + wheel sideways) and a trackpad both ways;
  thin bars at the canvas's right and foot, dragged too; Page Up and Page Down, Home and End; never past the graph's
  edges. An arrow or Show in graph brings its node into view; the wheel over the properties scrolls them alone.
- The TUI's preview scrolls a text, a diff or a graph's tree sideways where it is wider than the pane (Shift + wheel, a
  sideways swipe, ← → and h l), and a drag moves it in whole cells; the Machines view takes Home and End.

### Fixed

- The app's Agents graph and Machines tab scroll down again: their scroll area measured the canvas, not the graph, so a
  graph taller than the tab could not be scrolled at all.
- The TUI's Machines view stays where the wheel left it: the look it takes each minute brought the chosen machine back
  to the list's top.
- The TUI preview's wrapped text (a review) reaches its last line.

## [0.6.1] - 2026-12-07

The whole environment `herdr-fold 0.6.1` and its plugins `herdr-fold.sidebar 0.6.1`, `herdr-fold.sessions-view 0.6.1`
and `herdr-fold.spaces 0.6.1`, with herdr-fold's mod for herdr's desktop app.

### Changed

- The README lists what 0.5.0 and 0.6.0 brought: Waiting for you, the open spaces' chats and a second Claude account's,
  the dock's Agent panel and Chats, the preview's zoom, Usage by limit window by chat and file, and a machine's restart
  and security updates.

## [0.6.0] - 2026-12-07

The whole environment `herdr-fold 0.6.0` and its plugins `herdr-fold.sidebar 0.6.0`, `herdr-fold.sessions-view 0.6.0`
and `herdr-fold.spaces 0.6.0`, with herdr-fold's mod for herdr's desktop app.

### Added

- Usage has `5h limit` and `Week limit` periods where an account tells its windows: an account a block with its
  agent's own percent, a model's own week beside it, the window's start, reset, tokens and API value, and its chats by
  their share of that value (each message at its model's prices).
- A chat in Usage unfolds to the files it read and wrote, in every period's Chats too: reads, ~ tokens counted on every
  later message while in the context, its share of the chat, and Other; Codex's estimated from its commands and
  apply_patch.
- A long chats list in Usage (Chats, each limit window's) shows its first 10, then one row with what the rest cost or
  took of the window (`23 more chats · ~$4.10`), which unfolds them in place; an unfolded chat's files fold the same
  way past 10, Other last.
- `Filter chats` in Usage narrows every chats list by a chat's name or space; every match shows, and the heads say how
  many (`3 of 41 chats`). In the TUI, typing starts it (or `/` first), Esc clears it.
- The Agent panel's Usage row: a 5h or week figure opens Usage on that account and window (the TUI: a click, or → and
  Enter; the app: a press, its tip saying where).

### Changed

- More (⋯) lists Chats after the views in both clients, checked while its sparkle is in the row: unchecked, the
  sparkle leaves the row and the rail in every tab (its list closing), and a check or Cmd + Shift + R brings it back;
  one view still always stays, and the app's Restore panels brings the sparkle back too.
- The TUI's Usage view: ↑ ↓ choose a chat or a file, Enter unfolds a chat or opens a file's preview, Page Up and Page
  Down scroll.

### Fixed

- The TUI's right column keeps its chosen width when the dock is folded and opened: herdr's own sidebar or the
  window changing width right after no longer counts as a drag, a narrow window no longer overwrites the width, and a
  column dragged under its row still folds to the rail.
- The TUI's dock opens on the first press of « or Cmd + Option + B, even while a fold is still going round the tabs: a
  tab not in front no longer takes another tab's fold for a drag and folds everything again.
- The TUI's dock opens in one step: its terminal takes its place before the column widens, and a resized sidebar is
  painted over instead of cleared, so the column no longer flickers at every opening.

## [0.5.0] - 2026-12-06

The whole environment `herdr-fold 0.5.0` and its plugins `herdr-fold.sidebar 0.5.0`, `herdr-fold.sessions-view 0.5.0`
and `herdr-fold.spaces 0.5.0`, with herdr-fold's mod for herdr's desktop app.

### Added

- The Herdr app's chat walks your earlier messages: ↑ in an empty prompt brings back the last one in the chat and
  the ones before it, ↓ the next, the prompt empty again after the last; once you change it, the arrows move the
  cursor.
- The preview zooms and moves a picture, an SVG and a PDF in both clients: − level + in its bar (the TUI's status row),
  Fit then 25 to 800%, the level's menu Fit, 100%, 200%, 400%, 800%; + or =, −, 0 and 1, the arrows and h j k l, ⌘ or
  Ctrl + wheel and a pinch about the pointer, a drag; once the level stays, what shows is drawn again sharp.
- Waiting for you: every agent waiting on you (blocked, done and not seen yet, marked unread), on this computer and
  on your machines, in one list, blocked first, the oldest wait first; Enter or a click goes to it. The TUI opens it
  with Cmd + Shift + A (Ctrl + B, d) or More › Waiting for you…; the app from its status bar's agents item, Cmd + Shift
  + A or the palette.
- The Agent panel shows on each rule and skill which other installed agents read it, and its properties a Read by
  block: how each agent gets the file, with a switch where herdr-fold can change it (Claude through an `@AGENTS.md`
  line, OpenCode through its project's `instructions`, Codex or Claude through a relative skill link), shown as a plan,
  then Save and Undo; never a copy, never a link for a rules file. OpenCode's and Copilot's panels list their skills.
- Usage tells a second Claude account (its own `CLAUDE_CONFIG_DIR`) apart: a row in the Agent panel, a segment and a
  summary cell in the Usage view, its chats' costs and its own budget, named from its folder (`~/.claude-work`: Claude
  work); Open Usage on one of an agent's accounts opens the view on it.
- A remote machine's restart and system updates (security ones apart), read over herdr-fold's own SSH, never as root:
  in the machine's properties in both clients (Restart, Updates, the names folded), a sign elsewhere (the TUI row's
  word, the Spaces machine head, the graph node's corner mark), Update… (`./machines.sh update`) and Check now. An SSH
  line where the machine's server offers no post-quantum key exchange (`OpenSSH 8.4 · classical key exchange`).
- A remote machine whose state turns worse is said once, in both clients: `lumen-api needs a restart` when a restart
  becomes required, `lumen-api: 5 security updates` when security updates appear where none waited. The TUI says it in
  herdr's own notification, the app in a toast whose press opens the machine in the Machines tab; what was said is
  kept with the machine's updates, so neither client says it again.
- Chats lists every Claude account's chats in both clients: a second account's (its own `CLAUDE_CONFIG_DIR`, as Usage
  knows it) says its account's name where the agent is named (`Claude work`) and reopens with that account, so Claude
  finds it; rename, archive, Delete…, Copy chat and its checkpoints work as for the default account's, and Usage's
  Chats table shows its title.

### Changed

- A machine's buttons are Update…, Status and Check now; Set up again, Remove… and Look around from here… are under
  ⋯, in both clients.
- The TUI preview's 100% is a pixel (a PDF's point) per point of the screen, as the app's: a PDF's pages at Fit are at
  most their own size, centred, and a small picture shows at its size in points. The app's PDF preview has thin
  scrollbars of its own, which a drag moves.
- The app's status bar counts the agents waiting on you as Waiting for you lists them: done and not seen yet, and
  marked unread, count too. The Machines view and graph in both clients say waiting for them as for a blocked one, and
  in the app a chat tab whose agent is done and not seen yet waits on you until you bring it to the front.
- The Herdr app's terminals, its editor and the preview's code use herdr-fold Mono 12, the TUI's font a point
  smaller: its 13 looked larger there than Ghostty's.
- An empty chat in the app has no New chat and in … words over its prompt: its tab names it, Spaces shows the
  space; one whose agent is not signed in still shows Sign in to an agent.
- The agents' list says an agent's plan beside it while it is signed in (`Max`, `Plus`, `API key`, a company's
  `Team`, `Business` or `Enterprise`) and nothing while it is not, in both clients; the chat's list no longer says
  `terminal` for Codex.
- A connector of a service herdr-fold does not know shows its name with a capital first (`context7`:
  `Context7`), its own name in its properties; a known one keeps its brand's (`GitHub`, `fal`).
- The app's More (⋯) has the TUI's terminal line after the views, Close terminal or Show terminal, and the choice
  holds with the dock open and folded.
- The app's Chats moves into the dock, as in the TUI: its sparkle button stands after the views in the dock's tab
  row and on the rail, with its waiting dot, and shows the list in the view's place; it no longer floats, and the
  tab bar's end keeps More and ».
- Chats lists only the chats of the spaces open now, in both clients, in the Spaces list's order: a chat stands under
  the space it was started in, and a folder with no space has no group until it is opened again (the Start tab's
  Recent, Open project…, a new space); with none, `No chats in these spaces`.
- The app's dock tabs are icons, as the TUI's row and the rail: Files, Search, Changes, Issues, Agent (the TUI's robot,
  its tip naming the agent) and the Chats sparkle, each a 28 px square with its name in its tip; Changes' count and the
  Agent and Chats dots sit on the icon's corner, and all six fit from 192 px.
- The app's Spaces head keeps only its +: the Machines tab opens from the status bar's machine, as before, and from a
  machine's notice.
- The Herdr app's Settings, Notifications, has Sound under An agent waits on you, off by default: the app's own
  sounds and a chat's play only while it is on. An install whose sounds played through the note turns them off once
  at its next start, your own setting given back when Sound is turned on; herdr-fold's own notes in the TUI never
  play a sound.

### Fixed

- Usage, Chats and the chat list read Codex from its `CODEX_HOME`, as the Agent panel did; a limit past its reset no
  longer reads another account's chats to tell 0% from not known.
- Claude no longer counts an AGENTS.md beside a CLAUDE.md that does not import it: the file stays a dim `not read`
  row on Claude's panel. A skill's "On here" switch is its Read by's Claude line, from any agent's panel.
- A trackpad's sideways swipe no longer scrolls the TUI's views up or down (a PDF in the preview tab, a list):
  it is a wheel of its own.
- Changes in the Herdr app: outside a repository (a home folder) it says Not a git repository alone, as the TUI does,
  instead of a lone accent dot; a failed sync or commit says why at the card's foot again.
- The app's status bar no longer draws its machine and its agents over each other.
- A new tab in the TUI gets its right column also when its shell is slow to start, as on a busy machine; it was
  sometimes left without one.
- An account's folder made as a copy of another's lists each chat once, by its newest copy, and Delete… moves every
  copy to the Trash.
- Codex's status line items go into its own `config.toml`, its `CODEX_HOME`'s where that is set, as Codex reads it,
  not always `~/.codex`'s.

## [0.4.2] - 2026-12-04

The whole environment `herdr-fold 0.4.2` and its plugins `herdr-fold.sidebar 0.4.2`, `herdr-fold.sessions-view 0.4.2`
and `herdr-fold.spaces 0.4.2`, with herdr-fold's mod for herdr's desktop app.

### Changed

- The status check (`./machines.sh status`, the Herdr app's Refresh, the TUI's `r`) checks a machine on the list
  against the key the list keeps and never writes `~/.ssh/known_hosts`: one that shows another key says so, and to take
  it off the list and add it again once the new key is checked; one with no key on the list is checked against the
  keys `~/.ssh/known_hosts` trusts, and a key new to it is taken for that one login alone. Refresh looks at eight
  machines at a time.
- About's way to update follows where herdr-fold was installed from: `herdr plugin update herdr-fold` from herdr's
  marketplace, `git pull` in a checkout, the newer folder in a zip's place.

### Fixed

- The installer says why the tabs' right column could not come back, where it said nothing; it stays quiet while
  herdr is not running.
- Claude's 5-hour and weekly limits show a use the plan reset within its window with the next answer, where the
  status line, the app's bar and Usage kept the higher one until the window ended; an idle chat's older reading still
  never takes it back. A model's own week (`Fable: 66%`) is left out once a reset shows, until Claude reads it again.

## [0.4.1] - 2026-12-04

The whole environment `herdr-fold 0.4.1` and its plugins `herdr-fold.sidebar 0.4.1`, `herdr-fold.sessions-view 0.4.1`
and `herdr-fold.spaces 0.4.1`, with herdr-fold's mod for herdr's desktop app.

### Changed

- The Machines graph says how long an agent on a machine has waited on you, as Spaces does: `Codex waiting 4m` on the
  graph and in a machine's properties in both clients, and the longest wait, `waiting 4m`, at the right of its row in
  the TUI's Machines view. The machine's AI Sessions tells since when, on the agent's pane (`waiting_since`); a machine
  whose herdr-fold tells none yet says `waiting` alone.

## [0.4.0] - 2026-12-04

The whole environment `herdr-fold 0.4.0` and its plugins `herdr-fold.sidebar 0.4.0`, `herdr-fold.sessions-view 0.4.0`
and `herdr-fold.spaces 0.4.0` (in Tab Layout's place), with herdr-fold's mod for herdr's desktop app.

### Added

- The Herdr app's title row and command palette: a row of its own across the window's top, the traffic lights in it on
  macOS, and at its centre a command field with the shown space's name; a press or Cmd + Shift + P opens herdr-fold's
  palette onto it, in place of the app's: the app's commands in the app's groups, then herdr-fold's own (Settings…,
  the views, Agents, Usage, Runs, New chat, Commit and push and more), each with its key, found as you type. See
  [The title row](docs/app.md#the-title-row).
- The Spaces list shows the repository inside a folder that is no repository itself, its branch with ↑ to push and ↓
  to pull, in both clients; Changes and the app's tab bar follow that repository, where they said "Not a git
  repository" before.
- An agent in another tab of the TUI that starts waiting on you says so once, in herdr's own note at the bottom right
  (`claude needs attention`, `claude finished`), never for the tab in front; herdr's sounds stay off.
- The TUI's New space picker has Add machine…, beside Cancel and Open.
- A chat tab in the Herdr app: Claude's chat drawn as a timeline from its session file, a call and its result one row;
  what Claude waits on (a command, a change, a question, its plan) answered in a card in the prompt's place, its answers
  numbered; a message typed while Claude works waits its turn; Claude's own terminal a press away, shown by itself when
  Claude asks there. See [The chat](docs/app.md#the-chat).
- New chats in the Herdr app: + after the tabs (Cmd + N) opens a chat with the agent used last, nothing running until
  the first message starts it; the agent's chip lists the installed agents (the recent first, one to sign in marked,
  the ones not installed dim), one the chat cannot draw yet opening its own CLI in a terminal tab. >_ opens a terminal.
  Settings' Open agents in, Chat or Terminal, decides how every way in opens an agent (+, Chats, Issues' To the agent,
  a new space); with Chat, a space on this Mac that holds shells alone gets an empty chat as its first tab, once. See
  [New chats](docs/app.md#new-chats).
- The chat's model and modes: the model chip names the model and its effort (Opus 5.5 High; on Default, the model
  Default runs as), and lists Claude's models; the mode chip opens Modes, with Effort on a slider and Ultracode's
  switch. Picked before the agent runs, they go with its start; after, as `/model`, `/effort` and Claude's own
  shift+tab. See [Model, mode and effort](docs/app.md#model-mode-and-effort).
- The chat's context and cost: the bar's meter (`context 34%`) opens the Context panel, with what fills the context in
  the Agent panel's colors, what the chat cost by model, Compact and `Show all in Agent`; over the prompt, a notice of
  the chat's own agent alone: on an API key once a month as it nears or passes its budget (a pace from the month's
  seventh day), on a plan from 80% of a usage window, Claude's and Codex's alike. See
  [Context and cost](docs/app.md#context-and-cost).
- The chat's + and / menus: + uploads files from your Mac or adds a file by "@" (the changed files first), and turns
  each connector on or off in the folder; / lists this chat's Export the chat…, the folder's skills and Claude's
  commands, found as you type. A connector's call wears its service's logo in the timeline, and a server that comes to
  need a sign-in is a step with Connect. The bar's clock shows this folder's chats in Chats.
- The Start tab: a home space opens on `Open a project`, Open project… and the folders of the chats so far, each one
  press from a space of its own with a new chat. An empty chat whose agent is not signed in lists every installed agent
  with its Sign in or Use, and shows its prompt once one is in.
- OpenCode as a coding agent, in both clients: in the agents' lists, its CLI in a terminal tab from New chat and a new
  space (the TUI's picker: `claude │ codex │ opencode`), its chats in Chats from its own database (reopened with
  `opencode --session`, copied and archived, never deleted here), and in the Agent panel the instructions it reads,
  its model and its MCP servers, a project's config read as text and never run. It has no form, graph or run here, and
  Usage says its limits are not told.
- GitHub Copilot CLI as a coding agent, in both clients, the same way: in the agents' lists (never said to be signed
  out: it has no command that tells), its CLI in a terminal tab from New chat and a new space (the TUI's picker gains
  `copilot`, the chosen agent alone in a narrow window), its chats in Chats from `~/.copilot/session-state` (named as
  Copilot names them, reopened with `copilot --resume`, copied and archived, never deleted here), and in the Agent
  panel the instructions it reads in its own order, its model and its MCP servers, `copilot mcp list` run in the home
  folder alone and a project's files read as text. Usage says its limits are not told.
- A chat's task list and its approved plan, in both clients: Claude's tasks and Codex's plan in one place, a strip over
  the app's prompt (`3 of 5 done`) and under the chosen chat in the TUI's Chats; a plan approved in plan mode opens with
  Open the plan. The app's timeline tells only the changes (`Tasks 5 added`, a ticked line for each step done).
- Checkpoints: a Claude chat's files back to how they were at one of its prompts. In the app the prompt under the
  mouse offers Restore files to here; in the TUI a Claude chat's Checkpoints… in Chats (or →). Claude says first which
  files would change and what stays; the restore is Claude's own `--rewind-files`, and one Undo puts the files back.
  See [Checkpoints](docs/usage.md#checkpoints).
- The TUI sidebar folds to a rail of icons by » or Cmd + Option + B, in every tab, the tab's terminal moved under the
  agent and raised or lowered by the rail's Terminal; a press on an icon or a view's key opens it again on that view.
- The TUI sidebar's More lists its views, each checked while shown: one unchecked leaves the row in every tab.
- Pull requests, in both clients: the branch's own under Changes' repository row (its checks and state), or Create
  pull request…, its title and body written by Claude or Codex from the branch's commits, Draft by default; the
  repository's Pull requests beside Issues, `your review` in yellow where one waits on you. In the Herdr app a review
  in the preview tab: comments on a line, Reply, Resolve, Comment, Approve or Request changes; the TUI shows it read
  only. See [Pull requests](docs/usage.md#pull-requests).
- An issue handed to the agent with none in the tab starts one, in both clients: the agent started last, with the
  issue's prompt (in the app, as + starts it: a chat or a terminal).
- Delete… for a closed chat in Chats, in both clients: asked first by the chat's name, then the chat's file goes to the
  system's Trash, its archive mark and name dropped; Archive stays the everyday way. See
  [A chat you delete](SECURITY.md#a-chat-you-delete).
- herdr-fold's own Settings in both clients, More's Settings… in the TUI (herdr's popup) and one window in the app
  (the sidebar's Settings, Cmd + ,): General (the TUI's icons; the app's Open agents in), Notifications (An agent waits
  on you, on or off) and About (the version and license, the update check and its switch, What's new, Third-party
  notices). The app's Application sections open the app's own Settings there.
- The Agent panel, in both clients (the app's dock tab, the TUI sidebar's Agent view, `5`): what the agent starts with
  in the folder, its model, effort and start-up context, then Usage, Subagents, Rules, Skills, Permissions (the mode or
  approval, the sandbox, the rules, the conflicts, every hook) and Connectors, a failed server or one to sign in to
  first; a row's properties with Open, Show in graph and Retry; the head's list switches between the agents on the Mac,
  says one to sign in and shows how one not installed installs. Its tab or icon carries a dot while the setup has a
  problem. See [The agent's harness](docs/harness.md).
- Changing an agent's setup from the Agent panel, in both clients: the mode, the model and effort, the sandbox and its
  hosts, Codex's approval, a permission rule added, changed, moved or removed, a conflict solved, a skill, a subagent,
  a connector or every hook off or on for the folder, a project's server approved. A form shows the layer it saves in,
  the line it writes and when it applies before anything is written; a save writes one key of the agent's own settings
  file, never your organization's, with Undo after. See [Changing the setup](docs/harness.md#changing-the-setup).
- Connectors managed from the Agent panel, each change the agent's own command and no token kept: Connect signs in
  through your browser, Sign out, a connector added from claude.ai or by its address, and each one off or on for the
  folder. A known service's connector wears its maker's name and logo.
- Media connectors: image, voice and video services (fal, ElevenLabs, FLUX, Runway, Higgsfield, Luma, Cartesia,
  Meshy), each saying what it makes and its calls today, as they bill in credits; the hosted ones offered by name in the
  add form, signed in to in the browser, never a key. What a chat made shows in the preview tab with the model, the
  prompt, the skill and the calls under it, audio and video too; Ask for another asks that chat. See
  [Media services](docs/harness.md#media-services).
- Usage in the Agent panel, its first section: an agent a row, a plan's 5-hour and weekly limits as bars in the status
  line's colors, or an API key's month against its budget, the agent shown first; folded, one figure.
- The TUI's keys in the Herdr app's herdr-fold layout: moving (Cmd + 1…9, Cmd + ↓ / ↑, Cmd + T / R, Cmd + D / E,
  Ctrl + B, then 1…9 or w) and the TUI's commands (a new space in a folder, Add machine…, the dock hidden or shown,
  Restore panels, a file the terminal's output names, the color themes). See [Keys](docs/keybindings.md#the-herdr-app).
- Editing files. In the Herdr app a text file opens in a tab of its own in the app's editor: Cmd + S saves in place,
  Cmd + F finds, a draft is kept so closing asks nothing, and a bar offers Reload or Keep mine when the disk changed. In
  the TUI it opens in your own editor (`$VISUAL`, `$EDITOR`, else micro, which the installer brings) in a tab of its
  own, the Cmd keys the editor's own there; `e` edits a drawn page or SVG. See
  [Editing files](docs/usage.md#editing-files).
- The preview draws every picture macOS reads (HEIC, AVIF, PSD, EXR, a camera's raw file…), one no browser shows
  opening in Preview; an SVG's or a page's code above its picture where the room is taller than wide, or as chosen; the
  TUI's status row starts with Code, Split and Picture, as the app's buttons.
- A changed picture in Changes shows as an image diff in both clients: before and after side by side, each under its
  name and size.
- An agent's graph: the Herdr app's Agents tab draws what goes in, the agent with its subagents and what they use, each
  edge with its gates (`allow pytest`, `deny git push`); the TUI writes it as a tree in the preview tab (`g`). This chat
  shows what one chat ran, numbered in order, with each agent's cost. A node's properties drag by their head
  wherever they cover nothing, there as in the Machines tab. See [The graph](docs/harness.md#the-graph).
- The Usage view: what the agents used and what that cost, each message at its model's list price (fetched once a
  day under the update check's switch): the period, a summary, each day by model, an API key's month against its
  budget, the projects, chats and models; Budget… and, in the app, Export CSV. The app's Agents tab has it; the TUI
  opens it over the tab (`U`). See [The Usage view](docs/harness.md#the-usage-view).
- Runs, the Agents tab's third view (the TUI: `r` in the Agent view): Claude's background sessions and Codex's
  `codex exec` runs and cloud tasks, each with what it made and its cost; Attach, Stop, Open as chat, Run again, Show
  diff and Apply, each the agent's own command; New run starts one. The app's status bar says `1 run working`. See
  [The Runs view](docs/harness.md#the-runs-view).
- One tilde before every dollar figure herdr-fold computes (`~$18.40`, `~$130.90 API value`): an estimate at list
  prices, on a plan what that use would cost on the API; a budget you set wears none.
- The session's cost in Claude's status line, one more item to choose (off until chosen): `~$4.12`, Claude's own count.
- A model's own weekly limit beside the 5-hour and weekly ones, where the account has one, as Claude's VS Code
  extension shows it: Fable's, read from Claude's own `/usage` reading. Claude's status line ends with it
  (`Fable: 38%`, its own item, on by default, the first a narrower pane drops), and Usage has it as a third window in
  both clients, its reset in the row's properties. See [The status line](docs/usage.md#the-status-line).
- herdr-fold Mono, both clients' monospace font: JetBrains Mono with Nerd Fonts' icons, its line 10% taller, and the
  symbols Claude Code, Codex, herdr and starship print that it lacked. The TUI's installer puts it in
  `~/Library/Fonts`; the Herdr app loads it from the mod. See [The font](docs/installation.md#the-font).
- Every popup herdr-fold opens in the TUI (Settings, closing a tab, the folder and theme pickers, Cmd + Shift + L's
  files) has a close button at its top right, its tip `Close (Esc)`.
- Issue types and a new filter in both clients: each issue's type a muted icon before its number (Bug, Feature, Task:
  GitHub's own issue type, else a `bug`, `enhancement` or `feature` label); Issues' and Pull requests' funnel opens
  their filters in groups built from the list (Assigned to me, Created by me, Priority, Type or Review and Checks,
  Label), each value with how many would stay, any of a group's values and every group, what is on as chips under the
  field; Open and Closed each count the repository's, as GitHub's list does; where the organization has the Priority
  field or issue types, the right click sets them (Priority…, Type…), and the app's preview shows both. See
  [GitHub issues](docs/usage.md#github-issues).
- One machine, several routes: a machine is its SSH host key, which the machine list now keeps (two more fields, `key`
  and `routes`: an earlier version's list reads as it is, but an earlier herdr-fold cannot read the new lines). A
  machine offered again under another address that shows a listed machine's key becomes its route (`Add this route?`),
  never a second machine. One herdr has not connected yet is reached through herdr-fold's own Host,
  `herdr-fold.<name>`, which one `Include` line at the top of `~/.ssh/config` brings in, asked once and taken off by
  the uninstaller. A Tailscale machine that shows another key than the one Tailscale knows is refused. See
  [One machine, several routes](docs/remote-machines.md#one-machine-several-routes).
- NetBird's machines, and those announcing SSH on the local network, offered by name as Tailscale's are: the machine
  questions ask `Import machines from your NetBird network?` where NetBird is installed, and `Look for machines on this
  local network?` (default no: any machine there can claim any name, so each one's fingerprint is asked about);
  `./machines.sh netbird` and `./machines.sh local` ask alone. Nothing is scanned. See
  [Networks](docs/remote-machines.md#networks).
- Each machine's network, and why one is away: `./machines.sh` names each machine's network in its heading
  (`== lumen-api (Tailscale, linux)`), and one it cannot reach says why in one sentence, the first check that fails
  (the network's client on this Mac, the machine on that network, its SSH, its key, its login, the machine in front of
  it), with what to do under it (`Start it: netbird up`). Adding, preparing and removing a machine say a failed login
  in the same sentences. See [When a machine is away](docs/remote-machines.md#when-a-machine-is-away).
- Machines behind another: `./machines.sh through lumen-api` offers the machines a prepared Linux or macOS machine on
  the list sees and this Mac does not reach itself, each on a question of its own (default no), its key read end to end
  through lumen-api and asked about first; one said yes to is reached through it (`ProxyJump`), and this Mac's public
  key goes on it, through lumen-api's own login, only on a yes for that machine. Removing a machine others go through
  asks whether they go too. See [A machine behind another](docs/remote-machines.md#a-machine-behind-another).
- The Herdr app's Spaces by network: each machine's head wears its network's mark, and once five or more are on two
  networks or more they stand under their network's head, which says when its client is off or signed out and offers
  the network's machines not added yet (`Add 3 machines…`). The status bar's machine wears its mark too. See
  [Spaces](docs/app.md#spaces).
- The TUI's Machines view (More's Machines…): the machines on the list by network, and the chosen one's properties
  (why it is away, its address or routes, the way to it, its key, what runs there) and actions (Status, Set up again,
  Remove, Look around from here), each `./machines.sh` in a terminal tab. `g`, or More's Machines graph, shows how they
  connect as a tree in the preview tab. See [The Machines view](docs/sidebar.md#the-machines-view).
- The Herdr app's Machines tab (Spaces' waypoints button, or the status bar's machine): how this Mac reaches each
  machine, as a graph, each edge direct, relayed, a standby route or away, with the TUI view's properties and actions;
  Refresh logs in to each machine, on your press alone. See [Machines](docs/app.md#machines).

### Changed

- One palette in the TUI: the small windows (New space, Open file, Close tab), the preview tab and Claude's status
  line draw with the sidebar's theme colors, a chosen row in the selection's color, the default button as the
  sidebar's and the others on the input's fill, where they used the terminal's inverse or fixed colors; a lit row or
  button keeps a cell clear of the window's edges.
- The installer no longer lists Tailscale as missing, and the machine questions (the installer's step 8, Add a
  machine) start by saying any network works: a machine is added by its address or name, Tailscale's, NetBird's and
  this local network's also by name.
- herdr-fold's own ssh connections to a machine forward no agent and no port (`ClearAllForwardings`, `ForwardAgent
  no`), whatever `~/.ssh/config` says.
- Tab Layout (`herdr-fold.tab-layout`) is gone, its work split: the sidebar lays out every new empty tab and comes back
  in every tab when herdr starts, and Spaces (`herdr-fold.spaces`) keeps the rest (the **new** button's folder picker,
  a space following its folder, the question before a tab with a chat closes, the agents started again after a
  restart). The installer asks `Let a new space ask for its folder, and herdr-fold's agents start again after a
  restart?` in place of its old question, and a remote machine gets the three plugins linked.
- Conversations is Chats in both clients, its saved state and its actions too: herdr's action
  `herdr-fold.sidebar.find-conversation` is `herdr-fold.sidebar.find-chat` (a key bound by hand to the old id has to
  name the new one).
- The TUI's Chats list opens over the sidebar from Chats, after Issues in the row, a dot beside it while a chat waits
  on you; the chat column, its rail and a tab's third column are gone.
- The TUI sidebar shows one view at a time under a row of buttons, each its icon over its name (the icons alone when
  narrow); the right column keeps one width, in cells, in every tab and window and after a restart.
- The TUI's Spaces list stands a space's branch under its name, its wait (`waiting 12m`) beside the name; herdr's left
  sidebar opens 30 cells wide, four more than herdr's own, so a name and its wait fit on one row.
- A root's space is named by a word in both clients, as home's is: `root`, or the drive (`C:`).
- The terminal's prompt no longer names the repository, which the space already shows: at its top the branch, its
  status and the ❯ alone; below it the path inside it above them.
- The theme preview sketches each theme's window as the TUI draws it now.
- Chats look alike in both clients: no space dot or tree lines, the agent and the age as two muted columns, `Filter
  chats`, `Archived "Login redirect fix"` under the list.
- A fold turns its chevron as it opens or shuts, one chevron everywhere in the TUI.
- A theme, the dock folded or opened, and a setting changed in another tab reach every TUI sidebar within a second.
- The Herdr app's right panel is one card with its views' text tabs on top (Files, Search, Changes, Issues, Agent),
  Changes' count in a badge; Chats, More and » stand at the tab bar's end, Chats opening its list in the view's place
  (it left the left sidebar); folded, the tab's terminal stands under the tab.
- The Herdr app's two side docks work as one: a panel floats beside its rail every time and closes on a press beside
  it; Cmd + B folds the left sidebar, which is never hidden; Esc in a float goes to its view first.
- The Herdr app draws its surfaces as the TUI does: every card (the chat, the dock, the preview, the terminal) on the
  terminals' background, the window, its bars and the left sidebar in herdr's sidebar color, one color in most themes,
  the cards parted by their border; the popovers a step lighter, so they float. See
  [Color](docs/styleguide.md#color).
- The Herdr app's status bar is herdr-fold's own: the machine and branch, the agents in words (`1 of 3 agents waiting
  for you`), and the one update there is (Herdr's, herdr-core's or a newer herdr-fold).
- Hidden files show in Files by default, in both clients.
- One wording in both clients: a folder's right click says New space; Add machine…, Settings…, Remove… and Restore
  files to here… end in … where a window or a question follows; a pull request waiting on changes says changes
  requested, the new one's button Create draft pull request and its note who wrote it from how many commits; a PDF's
  Page 1 of 3, a diff's Side by side.
- One default button in both clients: in a machine's properties the first raised and the others plain, as in an
  agent's; a question card's Submit solid once every question is answered, as Restore files is. The TUI Settings'
  chosen section stands a cell in from the popup's side and its rule.
- Each brand wears its own mark, unaltered and only to name it: WireGuard's and Cloudflare's logos on their networks
  (in the TUI the font's glyph for each), where their letter stood; Gemini CLI its own icon from its brand kit, where
  the app's was a stand-in; FLUX its maker's symbol.
- One sign for each agent state in both clients and the Herdr app's own marks: working in the accent, waiting on you
  yellow (a chat's mark, a tab's dot, the folded sidebar's Spaces button), never an error's red, which an error keeps.
- Settings alike in both clients: An agent waits on you a checkbox, as Check for updates automatically; it opens where
  it was last (at About while a newer version is out); Tab never flips a setting in the TUI; one sentence where no
  install is here to check. The app's rows that open its own Settings wear an external-link, its links are underlined,
  and its status bar's update dot is the accent, as the TUI's More dot.
- The Herdr app's Spaces: each row wears its agents' state, as the TUI's; folded, the floating list is the open one
  itself, its machines' heads too; a hovered machine's head reads; Add machine… wears a server's icon; a project's
  color is never home's. The command palette shows a two-stroke key as two, and the title field's tip says Command
  palette.
- The Agent panel alike in both clients: Usage and Connectors open, the rest folded till opened; the problems at the
  end of the model's line; a row's cost in its own column in the TUI too (in a narrow pane the tags go first); the
  TUI's Connectors head has the app's +; a connector's switch only where it can be turned; Open on every row with a
  file. After a save the foot says where and when it applies ("Saved in Project, from the next session"); the model's
  form opens with the model and effort in use where no file names them; a removal names its file in the app; the TUI's
  Enter does Connect or Retry first, else goes into the form, and its chosen choice is no longer a second accent.
- The dock alike in both clients: the head of the changes' section whose rows show stays at the list's top while it
  scrolls; no change says "No uncommitted changes" in the sections' place; the TUI's row counts the changes beside
  their icon in the accent, as the app's tab does; the TUI's Issues field has the app's +; the branch's pull request
  says "no review yet" in both, from core; the TUI's review folds a resolved thread to one line and o opens it on
  GitHub to finish it; every TUI question offers Cancel first; a running chat's Delete… is there but faint in the
  TUI, choosing it says why in core's words, as the app's tip; the TUI's Files menu ends with New space and its head
  has the hidden files' eye; the app's Files head names the folder as written; the rail's lit Terminal says "shown"
  in its tip; Priority… and Type… head with the issue's number and title in both.
- Machines alike in both clients: the TUI's view has the app's Refresh (`r`, a login to each machine); a machine
  behind another names the machine in front once, in Path; the app's empty Machines tab offers Add machine…; Remove
  asks with Cancel first; a long note in machines.sh and the installer breaks between words at the terminal's width.
- Analysis alike in both clients: the TUI's graph tree stays within its 80 cells (the agent's chips on their own row, a
  gate list broken after a comma); the app's SessionStart hook node no longer touches the first skill; This chat's head
  says the effort in both; the TUI's Usage says value or spent after a chat's and a model's cost; the app's By project
  says core's note beside its title and its summary's unit wraps whole; Runs: a Folder column in the TUI, its words
  left and figures right, "Start run" and Env in both, New run's sentence from core, no "so far" in the app's row; a
  cut word ends with "…" right after its last letter in the TUI.
- One chosen-row fill across the Herdr app, the theme's selected (the TUI's active row), stepped toward the card
  where its words would read under 4.5:1 (One Dark, Solarized); a dimmed chosen node keeps its ring whole in both
  graph tabs; the inspector's buttons wrap in both.
- A chosen chip is never the accent, in both clients: Issues | Pull requests, Open and Closed, Search's switches,
  Settings' two-way choices and the preview's views stand out raised and bold (the TUI's hover, bold); the accent is a
  view's default button alone.
- One name for one action in both clients: Open in Browser and To the agent, in the menus, the hover buttons' tips
  and the docs; an issue's close question puts Cancel first, as every other.
- A connector's logo stands after its name, as the agents' icons do: 14 px in the app (a tall mark drawn smaller in its
  square), its letter in the TUI; icons side by side stand 4 px apart everywhere.
- The TUI's Changes count beside its icon is as short as its room needs (1k, 12k) and a dot where none fits, never
  cut; its tip says how many.
- Where the Agents tab's graph would not fit its canvas, a gate names its first rule and how many more
  (`allow pytest +2`) and a hook says `hook`, the whole words in its tip.
- The monthly budget's Save is the form's solid button, and a figure that is not an amount says whose budget it is.
- One agent list in the Herdr app: the Agent panel's head, the Agents tab's and a new chat's agent chip draw the same
  rows, the agent's own icon, its plan's word or sign in, ✓ on the one in use; a new chat's chip opens a panel as the
  model chip does. A change Claude asks for and one in the timeline are drawn alike, the file's folder beside its
  name. The TUI opens an approved plan in the preview tab, as the app does.
- A restore's card says what stays the same way in both clients: "Stays as it is: what 1 Bash command changed and edits
  made outside Claude." and "This chat keeps the later turns in mind."
- The TUI's Add machine opens its own window, Add a machine, framed as Settings: its close button, Esc or Ctrl + C end
  it at any question.
- The installer keeps no copy of herdr-fold's own earlier files, which the package has; what is yours stays saved as
  before, on a remote machine too.
- The Herdr app's styleguide lists its parts in an index at its side and draws the one picked.
- The sidebar plugin is named "Sidebar" on herdr's marketplace card, and Spaces stands in Tab Layout's place there.

### Removed

- The installer no longer installs JetBrainsMono Nerd Font nor sets Ghostty's `adjust-cell-height`: herdr-fold Mono
  carries both. One installed before stays.
- The update notices on the TUI sidebar's last row and in a toast, and More's version line and Check for Updates, in
  both clients: More's dot, the app's status bar and Settings' About say it now.
- Cmd + Shift + H, which collapsed the TUI's chat column.

### Fixed

- On a Windows machine the Herdr app's Write message writes the commit message again: its job's command line had grown
  past Windows' 32767 characters; each core helper now leaves its comments and docstrings out, every line where it was.
- The TUI's Files: Open in Player, in a clip's or a sound's right click, plays it; it did nothing. The note says where
  a file opened: the browser, Preview or the player.
- An install of the Herdr app alone records where the package is, so the app's Machines tab can show a machine's
  status, set it up again or remove it.
- Importing from Tailscale no longer waits for good on a Tailscale that does not answer (its daemon down): after 5
  seconds it says Tailscale does not answer.
- Importing from Tailscale offers only the machines that can be yours: never a Mullvad exit node, the node of
  someone one of your machines is shared with or an expired node, which a line after the questions counts; tagged
  servers and machines shared in from another tailnet are still offered.
- A machine offered with the name of one on the list and another host key is no longer taken for that one (where a
  no would take the listed machine off the list): it is offered as `<name>-<network>`, `studio-tailscale`.
- A New space or Add machine left before it is done no longer leaves an empty space in the list.
- Shift + Enter starts a new line in Claude Code in every pane of the TUI and every terminal of the Herdr app; it sent
  the message where the agent had not asked the terminal for the extended keys.
- In the Herdr app, the terminal at the dock's foot can be made taller or lower: the boundary drags, as the TUI's.
- The 5-hour and weekly limits are the same in every space, status line and notice: an idle chat no longer puts an
  older reading back, and a chat's second weekly limit no longer takes the weekly's place.
- The TUI's right column keeps the width chosen when the window changes, and no longer jumps when herdr's own sidebar
  folds or opens; a column dragged past the least it can be comes back to it in every tab.
- Chats no longer lists one chat as many rows: a project folder linked to another's listed its chats twice, and a
  program's runs through Claude's Agent SDK were rows. Copy chat no longer repeats a compacted chat.
- The home folder stays the first row of Spaces in both clients, though its last tab is closed.
- While its folder is picked, the TUI's new space is named `New space…` in Spaces, not `new`: a step under way, never
  read as a space of that name.
- In the TUI, a space whose only tab is closed with herdr's own close is made again in its place; one closed on purpose
  stays closed.
- Issues, Chats and Changes no longer jump, in both clients: a refresh keeps the list where it is, a spinner in its
  button's place, and what was done or went wrong stands under the list.
- The TUI's terminal, moved or resized by the sidebar, draws a bare shell's prompt again from its top.
- An update while the Herdr app runs closes it for that moment and opens it again on the new mod, your terminals
  running on; before, it drew the earlier version until it was quit.
- The TUI's Changes no longer misses a change made just after its last look.
- Changes made at the same moment are all kept: a chat archived while the list is read, a width dragged, a setting
  changed in two tabs or in the TUI and the app.
- A second Enter or click on a closed chat while it reopens no longer opens it in a second tab.
- The TUI preview's key hints in a narrow pane are left out whole, never cut.
- Claude's status line writes the weekly reset as the machine writes hours (`Monday 13:00` on a Mac set to 24 hours).
- The license and the notices of what herdr-fold builds on go with every install: each machine's folder and the Herdr
  app's mod.
- The Herdr app's themes: a control has its own fill, frame and hover; captions, counts and the words under the pointer
  read 4.5:1 at least; each source's tag has a color of its own. The styleguide opens in a tab named Styleguide.
- A menu opens above its button, or the row clicked, where it does not fit under it, in both clients.
- Ghostty's app icon in the theme's colors is a PNG, a format Ghostty documents, and the theme's line warns where
  Ghostty's own config does not take it.
- The TUI sidebar's last row says what herdr refused in herdr's own sentence, not its JSON answer.
- The Herdr app's sides, dragged and let go, settle as the TUI sidebar does: under 160 px a side is its rail, and a rail
  dragged more than 24 px wider opens as wide as it was.
- The Herdr app's status bar counts a chat's agent: it said "No agents" while a chat's Claude worked.
- In the Herdr app, a second chat or preview the size of the first fits its own bar and room, as the first does.
- A second Claude account on the machine (its own `CLAUDE_CONFIG_DIR`) keeps its own 5-hour and weekly limits: neither
  account's status line shows the other's, and a cached reading of an account no longer signed in is not read.
- A folder that has a space is switched to, never made a second space: the TUI's New space finds a space with no agent
  in it too, and the Herdr app's Spaces +, Ctrl + B then Shift + N and Files' New space switch as Start's Recent did.
- The TUI sidebar's words no longer crowd the icon after them: a title cut with … stands two cells before a row's hover
  buttons, and so do Files' header, the fields' funnel and ×, the Agent view's ⌄, + and ↗ and the
  Chats plan's chevron; in a narrow pane the words are cut sooner, and no button is left out.

## [0.3.0] - 2026-11-08

The whole environment `herdr-fold 0.3.0` and its plugins `herdr-fold.sidebar 0.3.0`, `herdr-fold.sessions-view 0.3.0`
and `herdr-fold.tab-layout 0.3.0`, with herdr-fold's mod for herdr's desktop app.

### Added

- herdr-fold in herdr's desktop app: a mod with the sidebar's Changes view (the changed files, staged by file or all at
  once, a change discarded (a new file into the Trash), a file's diff, the message Claude or Codex writes, Commit,
  Commit & Push or Commit & Sync, Cmd + Shift + C's commit and push in one step (with nothing to commit, the push of the
  commits ahead), the repository's row as VS Code's (sync, pull, push), and the Graph of the last commits with each
  one's diff), Search (the space's folder, with the TUI's switches, a hit's file shown at its line) and Issues (by
  priority, with the TUI's filters; an issue handed to the tab's Claude or Codex and linked to the next commit, a reply,
  Assign to me, close or reopen; Cmd + Shift + I); a diff, a commit or an issue opens in the space's preview tab, as in
  the TUI; its own Spaces list, as the app's, with the TUI's waits (`waiting 12m`, Cmd + Shift + U), and its own tab
  bar, as the app's, each button saying what it does; Conversations in the left sidebar (this Mac's conversations by
  space, a closed one reopened in a new tab, Rename, Copy conversation, Archive; Cmd + Shift + R), the archived ones and
  the names shared with the TUI's column, and folded, the sidebar a dock of icons, as Illustrator's panels, and so the
  right panel (its toggle, Cmd + Shift + G or a drag), each view and the tab's terminal floating beside its rail; the
  right panel one panel group, its views as its tabs, Files among them (the TUI's, where the app's own was: Catppuccin
  Icons' files and folders, git's marks, a file in the preview tab, New File, New Folder, Rename, Copy Path, Move to
  Trash, New Workspace); for a space on this Mac or on another machine (Linux, macOS or Windows), with the TUI's data
  layer underneath; a layout of its own puts it in the right panel, where the app's Changes was (Cmd + Shift + G), dark
  in the TUI's colors (Catppuccin Mocha), its terminals and code in Menlo as VS Code's, at the TUI's size; the TUI's
  twelve themes come along in the app's Settings; under it, each tab's own terminal, as the TUI's right column has it,
  on the space's machine; Lucide's icons, and a file's Catppuccin Icons' for its type. Where the Herdr app is on the
  Mac, `install.sh` sets it up when its first question names the app, the remote machines in the app too;
  `uninstall.sh` takes it off. See
  [The Herdr app](docs/app.md).
- The installer asks first for the TUI, the Herdr app or both, a page in the browser showing each; the default is
  what is installed, and `HERDR_FOLD_PARTS` answers it. Each step sets up only what the chosen parts need: the Herdr
  app alone installs nothing of the TUI's and runs no herdr. The other part is added later by running it again. With
  the Herdr app chosen and not on this Mac, it offers the app's own installer. See
  [Installation](docs/installation.md#the-tui-the-herdr-app-or-both).
- One theme for both parts: the installer and the TUI's theme picker set herdr-fold's layout in the Herdr app too, and
  a running app switches at once; an update keeps the theme there is. See [Themes](docs/themes.md).
- An image or a PDF chosen in Files is drawn in the preview tab, an image fitted to it and never larger than it is, a
  PDF's pages one under another, a gap apart, scrolled (in the app clear of the scrollbar, smaller in a narrower tab):
  in the sidebar (Ghostty shows pictures in herdr; the wheel, ↑ ↓, Space, `g` `G`) and in the Herdr app mod, its page in
  view above them. A page, a PDF or an image opens in the default browser from Files' right click, or `o` and a button
  in the preview tab. See [The sidebar](docs/sidebar.md) and [The Herdr app](docs/app.md#the-preview-tab).
- An SVG or an HTML page chosen in Files shows its code and its picture side by side in the preview tab, as VS Code's
  preview to the side: the divider between them drags and the page is drawn for its side as a browser that size shows
  it, an SVG at its own size, never larger, what it leaves empty clear (in the Herdr app mod on a canvas, as a design
  tool's artboard). `c` in the sidebar, Code, Split and Picture in the app show either alone or both again; a right
  click in the preview tab offers them, Open in Browser and Close Preview. macOS's WebKit draws it offline: nothing is
  asked of the network and none of its scripts run, so a file cannot learn who opened it. See [the sidebar's
  README](src/plugins/sidebar/README.md) and [The Herdr app](docs/app.md#the-preview-tab).
- In the Herdr app mod, a space's first tab is named as the space until it is renamed, as the TUI's main tab.
- herdr-fold says when a newer version is out: once a day it asks api.github.com for its latest release (the request
  alone), says a newer one once (a herdr or Herdr app notification) and keeps it on the sidebar's last row. The
  version installed is in the sidebar's ⋯ menu, a right click on the app panel's tabs and the installer's last line;
  Check for Updates there, or `HERDR_FOLD_NO_UPDATE_CHECK=1`, turns the look off. See
  [Installation](docs/installation.md#a-newer-version).
- Files' right click offers Close Preview while the workspace has a preview tab, in the sidebar and in the Herdr app
  mod; a preview tab closed any way forgets what it showed, as `q` does.
- A remote machine is prepared for the parts installed on the Mac: with the Herdr app alone it gets git, Python and
  the status line, joins the app's core and nothing of herdr's or starship's. See
  [Remote machines](docs/remote-machines.md).
- The uninstaller takes off the TUI, the Herdr app or both: with both installed it asks which, both by default, and
  `HERDR_FOLD_PARTS` answers it. Either goes alone and the other keeps working; what both use (the status line, the
  archived conversations, the linked issues, the records) goes with the last. See [Uninstall](docs/uninstall.md).
- Cmd + Shift + U marks the focused agent unread: its workspace says `waiting` again, from then, until you come back
  to it after leaving it; again on a marked one takes the mark off. See [Sessions](docs/usage.md#sessions).
- The Herdr app's layout comes with its recipe and a picture, `app/RECIPE.md` and `app/preview.png`, as the app's
  catalog of layouts lists one: what it shows, how it behaves, what it is built from, so another agent can build it
  again. See [The Herdr app](docs/app.md#installing-it).
- A styleguide for the Herdr app mod: its colors, type, sizes and icons, each part in each of its states and the
  panels they make, drawn by the views' own code; `herdr-app do herdr-fold.styleguide` opens it, and
  [Styleguide](docs/styleguide.md) shows it on GitHub.
- The sidebar in a workspace whose folder is no repository itself (your home folder, a folder of projects): Changes
  shows the repository of the folder or file chosen in Files, however deep, with its changes, commit and sync; Files'
  marks and the Issues view follow it. See [The sidebar](docs/sidebar.md#how-it-starts).
- Tips in the sidebar: a control shown by an icon alone says what it does once the mouse rests on it
  (✦, ↻, the view tabs, a row's Stage, Unstage, Discard and diff icons, the Files and Search buttons). A changed
  file's row in Changes shows its whole path in the repository, as in GitHub Desktop, on more rows when it is long;
  so does the Herdr app mod's. A name Files cuts short shows its whole path in the folder the same way.

- An update takes off what an earlier version put in the Herdr app and the new one no longer brings: a theme, a key,
  a setting the mod no longer keeps. The uninstaller takes herdr-fold's settings in the app off too, closing a running
  app for that moment (your terminals keep running) and opening it again. Without the TUI, `python3 lib/herdr_app.py
  install .` sets the mod up and updates it. See [Uninstall](docs/uninstall.md).

### Changed

- While the AI writes the commit message, the field says who writes it, with a spinner: "Claude is writing the
  message…" (Codex when it writes), in the sidebar and in the Herdr app mod; with a message of yours in the field,
  the sidebar says it under Commit.
- The sidebar names its views and the tab's panes in lowercase, as herdr names its own (`changes` beside the view
  tabs, Close conversations in the ⋯ menu).
- The sidebar's Changes view puts the repository on top, as VS Code's Repositories: its name, branch, sync and a
  ⋯ that pulls or pushes alone or opens it on GitHub; the status bar at the sidebar's bottom is gone, its branch
  and sync with it. See [The sidebar](docs/sidebar.md).
- Committing needs no staging, as in GitHub Desktop: with nothing staged, a commit and its written message take every
  change, in the sidebar and in the Herdr app mod; a file .gitignore names is never one of them, nor shows in Changes,
  even if it was tracked before. The sidebar commits exactly the changes it showed (and asked about, for files named
  like secrets): one come since waits. Something staged by hand is still committed alone.
- The sidebar's Changes view keeps the Graph at its bottom, the changes scrolling above it on their own; ↑ and ↓
  cross from one to the other. Each file's letter stands under its section's count. A folded section stays folded
  after an update or a restart, and a new version comes back to the rows you were on.
- The sidebar's Commit button looks the same however the focus came to it, with no dark box over its label; the
  Herdr app mod's stays in the accent too while it cannot commit yet, its message and ✦ above it.

### Fixed

- The sidebar's fields select text as text fields do, the commit message too, where it went only a letter at a
  time: Cmd + A, Shift with an arrow, Home or End, and in the message a drag, a double click (a word) or a triple
  click (all of it); Backspace or Delete takes the selection whole, typing or pasting replaces it, and
  Alt + Backspace takes the word before the cursor. Cmd + A no longer flashes the window (Ghostty's own select
  all, of every pane): it reaches only the sidebar's field you are in. See [Keys](docs/keybindings.md).
- Cmd + Shift + I opens the sidebar's Issues view: the key herdr sends it for that (F12) was not read.
- The AI's button beside a commit message of several lines has its star in the middle: the field opens to an odd
  number of rows, up to seven, a message of two lines with an empty third.
- In the Herdr app mod, a changed file asked about before a discard keeps its name clear of the question: the name
  is cut short, and "Discard?", "Discard all?" and "Move to Trash?" stay whole.
- A preview tab opens as the tab it came from: its columns as wide to the cell, a folded Conversations column folded
  from the start, and it shows once its sidebar and Conversations column have started, with no shell's prompt or
  empty column for a moment.
- The sidebar's commit message scrolls with the wheel: a message longer than the field (one Claude or Codex wrote)
  shows its other rows, the cursor where it was, until a key moves it. A selection goes on past the field's edge,
  the rows following it, and the wheel moves the message while a drag selects.
- The sidebar's lists start at their top when a preview tab or a new version brings back the row chosen: a commit
  chosen in the Graph no longer hides the Graph's heading.

### Security

- The commit message writer (the sidebar's Changes view and Cmd + Shift + C) reads a repository's `/commit` rules only
  from inside it: a downloaded folder's rule file linking to a file elsewhere, a key, is passed over, as its text would
  go to the AI. A written message is checked against the changes alone, never against the rules.

## [0.2.0] - 2026-11-02

The whole environment `herdr-fold 0.2.0` and its plugins `herdr-fold.sidebar 0.2.0`, `herdr-fold.sessions-view 0.2.0`
and `herdr-fold.tab-layout 0.2.0`.

### Changed

- The plugins' names, as herdr's marketplace lists them: `Full Setup` (`herdr-fold`), `AI Sessions`
  (`herdr-fold.sessions-view`), `Files · Search · Git · Issues · AI Conversations` (`herdr-fold.sidebar`) and
  `Tab Layout` (`herdr-fold.tab-layout`); AI Sessions' action is now `AI Sessions: reapply`.
- The folder picker is a tree, as the sidebar's Files view: the folder on top in place of the . row, → and ← open and
  close a folder, ← on the top row goes up one; no repositories from elsewhere at its top.

### Added

- The sidebar's Files view: a folder's right click offers New Workspace, which opens herdr-fold's folder picker on it,
  as herdr's new button does.
- A workspace whose folder is deleted says deleted beside its branch, in the theme's red.
- A workspace where an agent waits on you, blocked or done and not seen yet, says how long beside its branch
  (`waiting 12m`), in the theme's yellow; it counts on while you work elsewhere. See
  [Sessions](docs/usage.md#sessions).
- Cmd + Shift + L: the files the focused pane's output names (`src/app.py:42`, a traceback's line), the newest first;
  Enter shows one at that line in the sidebar's preview tab. See
  [Opening a file the agent named](docs/usage.md#opening-a-file-the-agent-named).
- Buttons where a key was the only way: Cancel and Open in the folder picker, Cancel and Close when a tab with a
  conversation is closed.
- The folder picker takes the mouse: a click chooses a folder, a double click opens it, the wheel moves, and a click
  on Claude or Codex switches the agent.

### Fixed

- A folder renamed or moved: its workspace and main tab take the new name (a name you gave the workspace stays; a
  folder renamed earlier is known by the Claude conversations kept under its old name), and the sidebar opens on it
  again, where it was. Before, the workspace kept the old name and the sidebar showed an empty list.
- Esc in the folder picker goes back to the workspace it was opened from; before, herdr showed a neighbour of the
  closed one.
- The folder picker's rows fit a narrow window (a half-screen Ghostty); before, they wrapped and a click landed a row
  off.
- The small windows (the folder picker, Cmd + Shift + L's list, the close question) keep a cell clear at both edges;
  before, the buttons touched the right border and the title the left one.

## [0.1.0] - 2026-11-01

First release.

### Added

- The installer: Ghostty, herdr, starship, gh, bat, git-delta, ripgrep and the JetBrains Mono Nerd Font with Homebrew,
  after a yes and only what the Mac lacks; their settings, twelve color themes (Ghostty's app icon too: herdr-fold's
  logo, the sheep, in each theme's colors), the Claude Code and Codex status lines, and herdr's Claude and Codex
  integrations; herdr settings of your own are kept. Run again, it updates after one question, with your earlier
  choices. See [Installation](docs/installation.md) and [Themes](docs/themes.md).
- Workspaces: one per repository from a folder picker, the agent beside the Conversations column and the sidebar above
  a terminal; keys for workspaces, tabs, panes and sessions; commit and push with an AI-written message; formatted
  copy; search in the Claude conversation. See [Using it](docs/usage.md) and [Keys](docs/keybindings.md).
- herdr's marketplace: `herdr plugin install princesshu/herdr-fold` (`herdr-fold 0.1.0`, the whole environment)
  opens the installer in a herdr tab; the sidebar and the Sessions list install alone from there too.
- Three herdr plugins; the first two also install on their own:
  - `herdr-fold.sidebar 0.1.0`: Files, Search, Changes and GitHub Issues with previews, on macOS, Linux and Windows,
    and the Conversations column with every workspace's Claude and Codex conversations. See
    [The sidebar](docs/sidebar.md).
  - `herdr-fold.sessions-view 0.1.0`: the Sessions list, each conversation under its name, with its state; the same
    name on its pane and on the tab it has to itself.
  - `herdr-fold.tab-layout 0.1.0`: new workspaces and tabs laid out, and the panes back after a restart.
- Remote Linux, macOS and Windows machines over SSH, with their own workspaces, sidebar and status line. See
  [Remote machines](docs/remote-machines.md).
- The uninstaller, which names what it leaves and where. See [Uninstall](docs/uninstall.md).
- Privacy: no telemetry; the plugins' state readable by you alone; a hand-added machine's host key shown and confirmed
  before the first connection; a privacy test over every file and every commit. See [Security](SECURITY.md).

[Unreleased]: https://github.com/princesshu/herdr-fold/compare/v0.12.5...HEAD
[0.12.5]: https://github.com/princesshu/herdr-fold/releases/tag/v0.12.5
[0.12.4]: https://github.com/princesshu/herdr-fold/releases/tag/v0.12.4
[0.12.3]: https://github.com/princesshu/herdr-fold/releases/tag/v0.12.3
[0.12.2]: https://github.com/princesshu/herdr-fold/releases/tag/v0.12.2
[0.12.1]: https://github.com/princesshu/herdr-fold/releases/tag/v0.12.1
[0.12.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.12.0
[0.11.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.11.0
[0.10.7]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.7
[0.10.6]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.6
[0.10.5]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.5
[0.10.4]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.4
[0.10.3]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.3
[0.10.2]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.2
[0.10.1]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.1
[0.10.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.10.0
[0.9.1]: https://github.com/princesshu/herdr-fold/releases/tag/v0.9.1
[0.9.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.9.0
[0.8.5]: https://github.com/princesshu/herdr-fold/releases/tag/v0.8.5
[0.8.4]: https://github.com/princesshu/herdr-fold/releases/tag/v0.8.4
[0.8.3]: https://github.com/princesshu/herdr-fold/releases/tag/v0.8.3
[0.8.2]: https://github.com/princesshu/herdr-fold/releases/tag/v0.8.2
[0.8.1]: https://github.com/princesshu/herdr-fold/releases/tag/v0.8.1
[0.8.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.8.0
[0.7.2]: https://github.com/princesshu/herdr-fold/releases/tag/v0.7.2
[0.7.1]: https://github.com/princesshu/herdr-fold/releases/tag/v0.7.1
[0.7.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.7.0
[0.6.2]: https://github.com/princesshu/herdr-fold/releases/tag/v0.6.2
[0.6.1]: https://github.com/princesshu/herdr-fold/releases/tag/v0.6.1
[0.6.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.6.0
[0.5.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.5.0
[0.4.2]: https://github.com/princesshu/herdr-fold/releases/tag/v0.4.2
[0.4.1]: https://github.com/princesshu/herdr-fold/releases/tag/v0.4.1
[0.4.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.4.0
[0.3.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.3.0
[0.2.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.2.0
[0.1.0]: https://github.com/princesshu/herdr-fold/releases/tag/v0.1.0
