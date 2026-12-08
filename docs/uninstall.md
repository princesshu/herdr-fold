# Uninstall

In the `herdr-fold` folder (installed from herdr's marketplace: `~/.local/share/herdr-fold`):

```bash
./uninstall.sh
```

`herdr plugin uninstall herdr-fold` alone takes only the plugin that opened the installer off; the rest stays. The
uninstaller takes that plugin off too, and the folder in `~/.local/share` last. A plugin of herdr-fold's you had
installed alone from herdr's marketplace, which the installer then took over, goes too: the uninstaller names the
command that brings it back.

It works from the installer's records in `~/.local/state/herdr-fold/`. With the TUI and the Herdr app installed, it
asks first `Take off`: `1` the TUI, `2` the Herdr app or `3` both (the default); with one, it asks
`Take herdr-fold off this Mac?`. `HERDR_FOLD_PARTS=tui`, `app` or `both` answers either question; `HERDR_FOLD_YES=1`
takes the default.

## One part, or both

One part goes and the other keeps working: what both use goes with the last.

- **The TUI**: its files, the `~/.zshrc` block, herdr-fold's part of herdr's settings, its herdr plugins and
  integrations, Ghostty's icon, the sidebar's own state (the theme's colors, the column, the panels, the view each
  folder shows, the handovers, previews and issues it keeps), Spaces' (the spaces it follows, the one in front, the
  ones closed) and AI Sessions' waits. The remote machines stay in the Herdr app, and connected in herdr:
  `herdr machine remove <id>` disconnects one.
- **The Herdr app**: herdr-fold's mod, layout, themes, keys and settings in it, its chats' own files (what Claude waits
  on, the answers, the bar's numbers; the chats stay), the Windows machines' copy of the app's core
  (`~/.cache/herdr-fold/herdr-core/`), a `keys.json` the installer set aside and has not merged yet (kept in
  `changed-<date>/` with keys of yours in it), and the machines herdr-fold added there, as below. An update of the TUI
  does not offer it again; choosing it in the installer brings it back.
- **The last part**, or both: also the files both use (the status line, its `time.json` and the limits it keeps, Usage's
  token counts, prices and budgets, Runs' last list, the editor tab's drafts, the update check's last answer, the record
  of where the package is, the themes, the texts), Claude's earlier status line, the sidebar's settings (which keep the
  issue linked to each repository's next commit), the archived chats and the chat list's index (0.3.0's names for them
  too, where they were not taken over yet), the records, what was
  made on first use (`~/.cache/herdr-fold`, the preview's helpers), herdr-fold's plugin from herdr's marketplace and the
  package folder.

## What goes, and what stays

- the installed files go, and your own earlier ones come back;
- a file you changed since the install is set aside in `~/.local/state/herdr-fold/changed-<date>/`, not deleted;
- the `~/.zshrc` block and the parts added to your own herdr settings come out; a copy of those settings from before
  the first install stays in `~/.local/state/herdr-fold/original/`;
- the plugins and herdr integrations it put there are removed, with the empty folders herdr keeps of them;
- in the Herdr app: herdr-fold's mod, its layout, its themes, its keys and its settings, what the app keeps for them
  (the layout's `layouts/.state/herdr-fold.json`, the mod's `data/herdr-fold/` and its folder in `~/Library/Application
  Support/gpui-shell/apps/`), the preview tab's pictures (`herdr-fold-pictures/`), and the machines herdr-fold added
  there. A running app shows its main layout first, the terminals herdr-fold started for its tabs end, and it closes
  for that moment and opens again, as it would write herdr-fold's settings back (your terminals keep running); a closed
  one opens on its own layout again. Your own mods, layouts, themes, keys, settings, machines and terminals stay, and so
  does the app's record that its welcome was seen;
- Claude's earlier status line comes back (or herdr-fold's just goes);
- with the last part, herdr-fold's own Hosts go: first each machine that reaches herdr through one of them
  (`herdr-fold.<name>`) goes back to its first route's address, on the machine list and in herdr, a line each (herdr
  has no command that changes a machine's address, so it is removed and added again, as `./machines.sh` adds it; its
  questions come in a terminal); then the `Include ~/.config/herdr-fold/ssh_config` line at the top of `~/.ssh/config`
  and its comment line come out, and `~/.config/herdr-fold/ssh_config` goes. A machine herdr does not let go (herdr not
  running, say) or one reached through another machine keeps both, named with how to move it; one herdr does not take
  back at its address is named with the `herdr machine add` line that adds it again;
- Ghostty's own app icon comes back: the icons the themes drew go.

It never touches your chats (Claude's, Codex's, OpenCode's and Copilot's sessions and their names), herdr's own data, or
the programs: it prints the `brew uninstall` line for those. Codex keeps the status line items it was given (`[tui]
status_line` in its `config.toml`, its `CODEX_HOME`'s or `~/.codex`'s).

These stay too, because they are yours to keep: the SSH key and the `Host *` block in `~/.ssh/config`, the machines'
keys in `~/.ssh/known_hosts`, Homebrew's line in `~/.zprofile`, git's commit author and GitHub sign-in, and the
projects Claude trusts in `~/.claude.json`.

At the end it names what stays, each with where it is: AI Sessions' chat names, the machine list, the
private word list, your files' earlier versions, the machines still connected in herdr, and of the things above, those
the installer itself made (it records them in `~/.local/state/herdr-fold/outside.txt`), with the command that takes
one off where there is one, such as `gh auth logout`.

## A remote machine

```bash
./machines.sh remove alpha
```

This takes the machine off the list and the package off the machine (its files, the shell block, the plugins), and
puts Claude's earlier status line and the machine's own files that the package replaced back. The chats and
their names in AI Sessions stay there, and it says where the names are. Files changed there since stay on the
machine, in `~/.local/state/herdr-fold/prepared-changed-<date>/`
([Remote machines](remote-machines.md#what-the-installer-does-on-a-machine)). The machine leaves the Herdr app too,
where herdr-fold added it; the app's core there (herdr-core, which copies itself there, or which this Mac sent to a
Windows machine) stays, as the core's own copy does: its terminals may still run there. Nothing else of the package
is left on the machine, after a prepare cut short too.
