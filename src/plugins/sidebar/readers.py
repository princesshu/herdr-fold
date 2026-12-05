# Generated from core/readers.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""Who reads a rules file or a skill in a folder and how, each agent by its own convention, for the Agent panel's rows
and their Read by; the edits that make one read it or no longer (Claude's @AGENTS.md line, a skill's relative link,
OpenCode's instructions), never a copy or a rules file's link. Only read: harness.py plans, harness_edit.py writes."""
import json
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import agent_setup  # noqa: E402  (its find by the module: what a test stands in for)
import copilot_setup  # noqa: E402
import opencode_setup  # noqa: E402
from agent_setup import (KNOWN, PROJECT, READERS, ancestors, claude_md, codex_rules, codex_skills,  # noqa: E402
                         inside, plugged, project_folders, read_text, rule_name, rules, skills, strings)

# how an agent gets the file, as its line says it
OWN, ITSELF, LINKED, LISTED = "its own", "reads it itself", "linked", "listed in opencode.json"
NOT_READ, PLUGIN, IMPORTED, INSTEAD = "not read", "from its plugin", "imported by {}", "reads {} here"
SHARED = "AGENTS.md"            # the rules file Claude imports and Codex reads
LINKS = {"claude": ".claude", "codex": ".agents"}       # where a skill's link is made for its reader: <this>/skills
# why a line has no switch where its agent does not read the file: its hint
RULE_HINTS = {"claude": "Claude reads CLAUDE.md: import it there",
              "codex": "Codex reads only AGENTS.md here: share through it",
              "opencode": "OpenCode reads it once its instructions list it",
              "copilot": "Copilot reads the repository's top and this folder"}
SKILL_HINTS = {"claude": "Claude reads .claude/skills alone", "codex": "Codex reads .agents/skills alone",
               "opencode": "OpenCode reads .claude/skills: share it with Claude",
               "copilot": "Copilot reads .claude/skills: share it with Claude"}
PLUGGED = "Comes with a plugin: not shared from here"
TAKEN = "{} has another skill of that name"


def real(path):
    return os.path.realpath(path)


def its(path, owned):
    """How an agent gets the file PATH it found: through a link, as its own (OWNED: in its own place), or itself."""
    return LINKED if os.path.islink(path) else OWN if owned else ITSELF


def parts(path):
    return path.split(os.sep)


def place_of(path):
    """The folder whose rules file PATH is (.claude's own folder for one in it): where another agent reads its own."""
    names = parts(path)
    return os.sep.join(names[:len(names) - 1 - names[::-1].index(".claude")]) if ".claude" in names[:-1] \
        else os.path.dirname(path)


def reading(agent, folder, home):
    """What AGENT reads in FOLDER, by the files' real paths: {"rule": {real: (its path, how, the file that brings it
    in)}, "skill": {real folder: (its folder, how, its name)}, "instead": {a folder: the rules file it reads there in
    another's place}, "off": Claude's skills turned off here}."""
    found = {"rule": {}, "skill": {}, "instead": {}, "off": set()}
    rule, skill = found["rule"], found["skill"]
    if agent == "claude":
        found["off"] = set(agent_setup.turned_off(folder, home)["skills"])
        for one in rules(folder, home):
            owned = os.path.basename(one["path"]) != SHARED or ".claude" in parts(one["path"])
            rule[real(one["path"])] = (one["path"], IMPORTED.format(rule_name(one["via"], one["scope"], folder, home))
                                       if one["via"] else its(one["path"], owned), one["via"])
        for one in skills(folder, home):
            base = os.path.dirname(one["path"])
            skill[real(base)] = (base, PLUGIN if plugged(one) else its(base, True), one["name"])
    elif agent == "codex":
        for one in codex_rules(folder, home):
            rule[real(one["path"])] = (one["path"], its(one["path"], True), None)
            found["instead"][place_of(one["path"])] = os.path.basename(one["path"])
        skill.update({real(os.path.dirname(one["path"])): (os.path.dirname(one["path"]), its(os.path.dirname(
            one["path"]), True), one["name"]) for one in codex_skills(folder, home)})
    elif agent == "opencode":
        own = opencode_setup.config_home(home)
        for path, _ in opencode_setup.rule_paths(folder, home):
            rule[real(path)] = (path, its(path, inside(path, own)), None)
            if os.path.basename(path) == SHARED and not inside(path, own):
                found["instead"][place_of(path)] = SHARED
        for key, (path, config) in opencode_setup.instructions(folder, home).items():
            rule.setdefault(key, (path, LISTED, config))
        skill.update({real(os.path.dirname(one["path"])): (os.path.dirname(one["path"]), its(os.path.dirname(
            one["path"]), inside(one["path"], own) or ".opencode" in parts(one["path"])), one["name"])
            for one in opencode_setup.skills(folder, home)})
    else:
        own = copilot_setup.copilot_home(home)
        rule.update({real(path): (path, its(path, inside(path, own) or ".github" in parts(path)), None)
                     for path, _ in copilot_setup.rule_paths(folder, home) if os.path.isfile(path)})
        skill.update({real(os.path.dirname(one["path"])): (os.path.dirname(one["path"]), its(os.path.dirname(
            one["path"]), inside(one["path"], own) or ".github" in parts(one["path"])), one["name"])
            for one in copilot_setup.skills(folder, home)})
    return found


def installed(agent):
    """The agents a Read by names: AGENT and every other one here that herdr-fold reads, in the agents' order."""
    return [key for key in READERS if key == agent or agent_setup.find(key)]


def lines_of(path):
    return (read_text(path) or "").split("\n")


def import_line(path, folder):
    """The CLAUDE.md that would import the AGENTS.md PATH and the line it would take ("@AGENTS.md"): the folder's
    own, of the folders Claude reads; None where it has none (Claude reads that AGENTS.md itself) or PATH is another."""
    here = os.path.dirname(path)
    target = claude_md(here) if os.path.basename(path) == SHARED and here in ancestors(folder) else None
    return target and (target, "@" + os.path.relpath(path, os.path.dirname(target)).replace(os.sep, "/"))


def opencode_entry(path, folder):
    """The entry the project's opencode.json would list the rules file PATH by in its instructions, and those it lists
    now: (entry, [entries]); None where herdr-fold lists none: PATH outside the project, its opencode.json a link or no
    plain JSON object, or an opencode.jsonc there in its place."""
    config = agent_setup.opencode_config(folder)
    top = os.path.dirname(config)
    if not inside(path, top) or not path.endswith(".md") or os.path.islink(config) or not os.path.lexists(config) \
            and os.path.lexists(os.path.join(top, "opencode.jsonc")):
        return None
    try:
        data = json.loads(read_text(config) or "{}") if os.path.lexists(config) else {}
    except ValueError:
        return None
    return (os.path.relpath(path, top).replace(os.sep, "/"), strings(data.get("instructions"))) \
        if isinstance(data, dict) else None


def rule_switch(path, key, mine, found, folder):
    """KEY's way to the rules file PATH (MINE: its reading's entry, else None): (how, on, edits, hint)."""
    if key == "claude":
        made = import_line(path, folder)
        if mine:
            on = bool(made) and mine[2] == made[0] and sum(one.strip() == made[1] for one in lines_of(made[0])) == 1
            return mine[1], True, [{"file": made[0], "line": made[1], "add": False}] if on else None, None
        if made:
            return NOT_READ, False, [{"file": made[0], "line": made[1], "add": True}], None
    entry = opencode_entry(path, folder) if key == "opencode" else None
    edit = entry and {"agent": "opencode", "layer": PROJECT, "key": ["instructions"]}
    if mine:
        on = bool(entry) and mine[1] == LISTED and entry[0] in entry[1]
        return mine[1], True, [{**edit, "remove": entry[0]}] if on else None, None
    how = INSTEAD.format(found["instead"][place_of(path)]) if place_of(path) in found["instead"] else NOT_READ
    return (how, False, [{**edit, "add": entry[0]}], None) if entry else (how, False, None, RULE_HINTS[key])


def source(key, read):
    """The skill folder KEY (its real path) as Claude or Codex has it of its own, no link on its way: (its folder, the
    agent); PLUGIN for a plugin's; None for another's."""
    for agent in ("claude", "codex"):
        entry = read[agent]["skill"].get(key)
        if entry and entry[1] == PLUGIN:
            return PLUGIN
        if entry and entry[1] == OWN and not any(os.path.islink(one) for one in (
                os.path.dirname(entry[0]), os.path.dirname(os.path.dirname(entry[0])))):
            return entry[0], agent
    return None


def link_place(folder_of, agent, folder, home):
    """Where AGENT's link to the skill folder FOLDER_OF goes: its skills folder in FOLDER for a project's skill, in
    HOME for one of the user's; None for one elsewhere."""
    base = folder if any(inside(folder_of, here) for here in project_folders(folder)) else home \
        if inside(folder_of, home) else None
    return base and os.path.join(base, LINKS[agent], "skills", os.path.basename(folder_of))


def skill_switch(key, mine, whose, found, folder, home):
    """KEY's way to a skill (MINE: its reading's entry, else None; WHOSE: source()'s): (how, on, edits or the skill's
    own switch's ask, hint). Claude's own: its skillOverrides; a link where Claude's or Codex's own reaches the
    other."""
    if mine and key == "claude" and mine[1] == OWN:
        return OWN, mine[2] not in found["off"], {"action": "skill", "name": mine[2]}, None
    at = key in LINKS and isinstance(whose, tuple) and whose[1] != key and link_place(whose[0], key, folder, home)
    if mine:
        on = bool(at) and mine[1] == LINKED and at == mine[0]
        return mine[1], True, [{"unlink": at, "to": os.readlink(at)}] if on else None, None
    if whose == PLUGIN or not at or os.path.lexists(at):
        return NOT_READ, False, None, PLUGGED if whose == PLUGIN else TAKEN.format(KNOWN[key]["name"]) if at \
            else SKILL_HINTS[key]
    return NOT_READ, False, [{"link": at, "to": os.path.relpath(whose[0], os.path.dirname(at))}], None


def line(kind, path, key, folder, home, read):
    """KEY's line in the Read by of PATH (a rules file, a skill's SKILL.md), READ the agents' readings (KEY's, Claude's
    and Codex's): {agent, name, how, reads, on, ask (what its switch asks harness.py to plan: the reader, how it is,
    the edits that turn it over; Claude's own skill its skillOverrides), dim, hint}."""
    found = read[key]
    if kind == "rule":
        mine = found["rule"].get(real(path))
        how, on, edits, hint = rule_switch(path, key, mine, found, folder)
    else:
        mine = found["skill"].get(real(os.path.dirname(path)))
        how, on, edits, hint = skill_switch(key, mine, source(real(os.path.dirname(path)), read), found, folder, home)
    ask = edits if isinstance(edits, dict) else {"action": "reader", "reader": key, "was": on, "edits": edits} \
        if edits else None
    return {"agent": key, "name": KNOWN[key]["name"], "how": how, "reads": bool(mine), "on": on, "ask": ask,
            "dim": not mine and not ask, "hint": hint}


def mark(setup, agent, folder, home):
    """SETUP (AGENT's in FOLDER) with each rule and skill's readers: "agents" the installed ones that read it, "readers"
    its Read by (line()'s); on Claude's, each AGENTS.md of its folders it does not read after its
    rules, "read" False, so it is turned on there. "others": the installed agents but AGENT, its rows' columns."""
    keys = installed(agent)
    read = {key: reading(key, folder, home) for key in dict.fromkeys(keys + ["claude", "codex"])}
    if agent == "claude":
        seen = set(read["claude"]["rule"])
        setup["rules"] += [{"path": path, "scope": PROJECT, "tokens": agent_setup.tokens(read_text(path) or ""),
                            "paths": [], "via": None, "read": False}
                           for path in (os.path.join(here, SHARED) for here in ancestors(folder))
                           if os.path.isfile(path) and real(path) not in seen]
    for kind, items in (("rule", setup["rules"]), ("skill", setup["skills"])):
        for one in items:
            one["readers"] = [line(kind, one["path"], key, folder, home, read) for key in keys]
            one["agents"] = [each["agent"] for each in one["readers"] if each["reads"]]
    setup["others"] = [key for key in keys if key != agent]
    return setup

