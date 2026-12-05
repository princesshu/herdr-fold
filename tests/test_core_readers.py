"""Tests for core/readers.py in a temporary home and folder with stand-in agents: who reads a rules file or a skill,
how, by each agent's convention; the Read by's switches and hints; an AGENTS.md Claude does not read as a dim row;
each switch's edits planned (harness.py), made and taken back (harness_edit.py); a read writes nothing."""
import json
import os
import sys
import unittest

from support import PACKAGE, AgentHome, set_env

sys.path.insert(0, os.path.join(PACKAGE, "core"))
import agent_layers    # noqa: E402
import agent_setup    # noqa: E402
import copilot_setup    # noqa: E402
import harness    # noqa: E402
import opencode_setup    # noqa: E402
import readers    # noqa: E402

SKILL = "---\nname: problem-details\ndescription: Answers an error as RFC 9457 problem details\n---\n"
SETUPS = {"claude": lambda folder, home: agent_setup.claude_setup(folder, home),
          "codex": agent_setup.codex_setup, "opencode": opencode_setup.setup, "copilot": copilot_setup.setup}


class Readers(AgentHome, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.programs({"claude": {}, "codex": {}, "opencode": {}, "copilot": {}})
        set_env(self, XDG_CONFIG_HOME=None, COPILOT_HOME=None, OPENCODE_DISABLE_CLAUDE_CODE=None,
                OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=None)
        self.claude_md = self.put(os.path.join(self.folder, "CLAUDE.md"), "@AGENTS.md\n# lumen-api\n")
        self.agents_md = self.put(os.path.join(self.folder, "AGENTS.md"), "# Agents\n")
        self.skill = self.put(os.path.join(self.folder, ".claude", "skills", "problem-details", "SKILL.md"), SKILL)
        self.link = os.path.join(self.folder, ".agents", "skills", "problem-details")

    def marked(self, agent="claude"):
        return readers.mark(SETUPS[agent](self.folder, self.home), agent, self.folder, self.home)

    @staticmethod
    def text(path):
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()

    @staticmethod
    def item(found, kind, path):
        return next(one for one in found[kind + "s"] if one["path"] == path)

    def lines(self, kind, path, agent="claude"):
        """The Read by of PATH on AGENT's panel: {agent: (how, on, its switch's ask's action or None, dim, hint)}."""
        return {one["agent"]: (one["how"], one["on"], (one["ask"] or {}).get("action"), one["dim"], one["hint"])
                for one in self.item(self.marked(agent), kind, path)["readers"]}

    def ask(self, kind, path, reader, agent="claude"):
        return next(one for one in self.item(self.marked(agent), kind, path)["readers"]
                    if one["agent"] == reader)["ask"]

    def plan(self, ask, on, agent="claude"):
        return harness.plan(agent, self.folder, self.home, {**ask, "on": on})

    def save(self, plan, agent="claude"):
        done = harness.apply(agent, self.folder, self.home, plan["edits"])
        self.assertTrue(done["applied"], done["error"])
        return done

    def test_each_agent_reads_by_its_own_convention_as_its_line_says(self):
        before = self.files()
        found = self.marked()
        self.assertEqual(self.files(), before)                      # a read writes nothing
        self.assertEqual(found["others"], ["codex", "opencode", "copilot"])
        # CLAUDE.md: Codex and OpenCode read the AGENTS.md beside it instead; OpenCode's instructions can list it
        self.assertEqual(self.lines("rule", self.claude_md), {
            "claude": ("its own", True, None, False, None),
            "codex": ("reads AGENTS.md here", False, None, True, "Codex reads only AGENTS.md here: share through it"),
            "opencode": ("reads AGENTS.md here", False, "reader", False, None),
            "copilot": ("reads it itself", True, None, False, None)})
        # AGENTS.md: Codex's own, Claude's through the import line, which its switch takes out
        self.assertEqual(self.lines("rule", self.agents_md), {
            "claude": ("imported by CLAUDE.md", True, "reader", False, None),
            "codex": ("its own", True, None, False, None), "opencode": ("reads it itself", True, None, False, None),
            "copilot": ("reads it itself", True, None, False, None)})
        # a skill: Claude's switch its skillOverrides, Codex's a link; OpenCode and Copilot read .claude/skills
        self.assertEqual(self.lines("skill", self.skill), {
            "claude": ("its own", True, "skill", False, None), "codex": ("not read", False, "reader", False, None),
            "opencode": ("reads it itself", True, None, False, None),
            "copilot": ("reads it itself", True, None, False, None)})
        self.assertEqual([one["agents"] for one in found["rules"]], [["claude", "copilot"],
                                                                     ["claude", "codex", "opencode", "copilot"]])
        self.assertEqual(found["skills"][0]["agents"], ["claude", "opencode", "copilot"])
        self.assertEqual(self.ask("skill", self.skill, "claude"), {"action": "skill", "name": "problem-details"})

    def test_only_the_agents_here_have_a_line_and_a_slot(self):
        for name in ("opencode", "copilot"):
            os.remove(os.path.join(self.bin, name))
        found = self.marked()
        self.assertEqual(found["others"], ["codex"])
        self.assertEqual([one["agent"] for one in found["rules"][0]["readers"]], ["claude", "codex"])
        self.assertEqual(found["rules"][0]["agents"], ["claude"])
        # on Codex's panel its own line is there, Claude's slot the others'
        self.assertEqual(self.marked("codex")["others"], ["claude"])

    def test_the_rows_carry_their_readers_and_the_answer_its_slots(self):
        found = agent_layers.layers(self.marked(), "claude", self.folder, self.home)
        rules = next(one for one in found["sections"] if one["id"] == "rules")
        self.assertEqual(found["others"], ["codex", "opencode", "copilot"])
        self.assertEqual([(row["name"], row["agents"]) for row in rules["rows"]], [
            ("CLAUDE.md", ["claude", "copilot"]), ("AGENTS.md", ["claude", "codex", "opencode", "copilot"])])
        self.assertEqual([one["name"] for one in rules["rows"][1]["properties"]["readers"]],
                         ["Claude", "Codex", "OpenCode", "Copilot"])
        # read without the readers (the graph's), a row has no Read by and its own agent alone
        plain = agent_layers.layers(agent_setup.claude_setup(self.folder, self.home), "claude", self.folder,
                                    self.home)
        row = next(one for one in plain["sections"] if one["id"] == "rules")["rows"][0]
        self.assertEqual((row["agents"], "readers" in row["properties"], plain["others"]), (["claude"], False, []))

    def test_codex_reads_a_skill_through_its_link_and_undo_takes_only_that_back(self):
        plan = self.plan(self.ask("skill", self.skill, "codex"), True)
        self.assertEqual((plan["changes"], plan["when"], plan["done"], plan["error"], plan["submit"]), (
            [{"path": ".agents/skills/problem-details", "lines": [["+", "link to .claude/skills/problem-details"]]}],
            "From Codex's next session", "Saved in Project, from Codex's next session", None, "Save"))
        self.assertFalse(os.path.lexists(self.link))                 # planned: nothing written
        done = self.save(plan)
        self.assertEqual(os.readlink(self.link), os.path.join("..", "..", ".claude", "skills", "problem-details"))
        self.assertEqual([one["name"] for one in agent_setup.codex_skills(self.folder, self.home)], ["problem-details"])
        self.assertEqual(self.lines("skill", self.skill)["codex"], ("linked", True, "reader", False, None))
        # on Codex's panel: its row says linked, Claude's line is the skill's own switch
        codex = agent_layers.layers(self.marked("codex"), "codex", self.folder, self.home)
        row = next(one for one in codex["sections"] if one["id"] == "skills")["rows"][0]
        self.assertEqual((row["name"], row["note"], row["agents"]), ("problem-details", "linked",
                                                                    ["claude", "codex", "opencode", "copilot"]))
        mine = os.path.join(self.link, "SKILL.md")
        self.assertEqual(self.lines("skill", mine, "codex")["claude"], ("its own", True, "skill", False, None))
        harness.apply("claude", self.folder, self.home, done["undo"])
        self.assertFalse(os.path.lexists(os.path.join(self.folder, ".agents")))      # its folders, made for it
        self.assertEqual(self.text(self.skill), SKILL)

    def test_an_undo_leaves_a_skills_folder_it_did_not_make_and_turning_off_takes_out_only_the_link(self):
        own = self.put(os.path.join(self.folder, ".agents", "skills", "routes", "SKILL.md"), "---\nname: routes\n---\n")
        done = self.save(self.plan(self.ask("skill", self.skill, "codex"), True))
        self.assertEqual(done["undo"][0]["folders"], [])
        harness.apply("claude", self.folder, self.home, done["undo"])
        self.assertTrue(os.path.isfile(own))
        os.symlink(os.path.join("..", "..", ".claude", "skills", "problem-details"), self.link)    # the user's own
        plan = self.plan(self.ask("skill", self.skill, "codex"), False)
        self.assertEqual(plan["changes"][0]["lines"], [["-", "link to .claude/skills/problem-details"]])
        done = self.save(plan)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(self.text(self.skill), SKILL)          # never the skill itself
        harness.apply("claude", self.folder, self.home, done["undo"])
        self.assertEqual(os.readlink(self.link), os.path.join("..", "..", ".claude", "skills", "problem-details"))

    def test_claude_reads_agents_md_by_one_import_line_at_the_top_of_its_claude_md(self):
        plan = self.plan(self.ask("rule", self.agents_md, "claude", "codex"), False, "codex")
        self.assertEqual((plan["changes"], plan["when"]), ([{"path": "CLAUDE.md", "lines": [["-", "@AGENTS.md"]]}],
                                                          "From Claude's next session"))
        done = self.save(plan, "codex")
        self.assertEqual(self.text(self.claude_md), "# lumen-api\n")
        # Claude's panel keeps it, dim and not read, so it is turned on there again; it loads nothing
        found = agent_layers.layers(self.marked(), "claude", self.folder, self.home)
        rules = next(one for one in found["sections"] if one["id"] == "rules")
        row = rules["rows"][1]
        self.assertEqual((row["name"], row["dim"], row["state"], row["agents"], rules["count"]),
                         ("AGENTS.md", True, {"text": "not read", "tone": "off"}, ["codex", "opencode", "copilot"], 1))
        self.assertEqual([one["id"] for one in row["properties"]["actions"]], ["open"])     # not in the graph
        self.assertEqual(found["bar"][0]["tokens"], rules["rows"][0]["tokens"])
        self.assertEqual(self.lines("rule", self.agents_md)["claude"], ("not read", False, "reader", False, None))
        harness.apply("codex", self.folder, self.home, done["undo"])
        self.assertEqual(self.text(self.claude_md), "@AGENTS.md\n# lumen-api\n")
        # turned on from Claude's own panel: the line at the top, the file's own line ends kept
        self.put(self.claude_md, "# lumen-api\r\nRoutes answer JSON.\r\n")
        plan = self.plan(self.ask("rule", self.agents_md, "claude"), True)
        self.assertEqual(plan["changes"], [{"path": "CLAUDE.md", "lines": [["+", "@AGENTS.md"]]}])
        self.save(plan)
        self.assertEqual(self.text(self.claude_md), "@AGENTS.md\r\n# lumen-api\r\nRoutes answer JSON.\r\n")

    def test_an_import_written_in_the_text_is_read_and_left_to_the_file(self):
        self.put(self.claude_md, "# lumen-api\nSee @AGENTS.md for the rest.\n")
        self.assertEqual(self.lines("rule", self.agents_md)["claude"], ("imported by CLAUDE.md", True, None, False,
                                                                        None))
        # a .claude/CLAUDE.md imports it from its own folder
        os.remove(self.claude_md)
        own = self.put(os.path.join(self.folder, ".claude", "CLAUDE.md"), "# lumen-api\n")
        self.save(self.plan(self.ask("rule", self.agents_md, "claude"), True))
        self.assertEqual(self.text(own), "@../AGENTS.md\n# lumen-api\n")
        # no CLAUDE.md at all: Claude reads AGENTS.md itself, nothing to switch
        os.remove(own)
        self.assertEqual(self.lines("rule", self.agents_md)["claude"], ("reads it itself", True, None, False, None))

    def test_opencode_reads_claude_md_once_the_projects_instructions_list_it(self):
        config = os.path.join(self.folder, "opencode.json")
        plan = self.plan(self.ask("rule", self.claude_md, "opencode"), True)
        self.assertEqual((plan["changes"], plan["done"]), (
            [{"path": "opencode.json", "lines": [["+", '"instructions": ["CLAUDE.md"]']]}],
            "Saved in Project, from OpenCode's next session"))
        done = self.save(plan)
        with open(config, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"instructions": ["CLAUDE.md"]})
        self.assertEqual(self.lines("rule", self.claude_md)["opencode"], ("listed in opencode.json", True, "reader",
                                                                          False, None))
        found = agent_layers.layers(self.marked("opencode"), "opencode", self.folder, self.home)
        row = next(one for one in next(one for one in found["sections"] if one["id"] == "rules")["rows"]
                   if one["name"] == "CLAUDE.md")
        self.assertEqual(row["note"], "listed in opencode.json")
        harness.apply("claude", self.folder, self.home, done["undo"])
        self.assertFalse(os.path.lexists(config))                    # the file it made goes with its Undo
        # a config of the project's own keeps every other key; off takes out the one entry
        self.put(config, json.dumps({"$schema": "https://opencode.ai/config.json", "instructions": ["CLAUDE.md",
                                                                                                    "docs/x.md"]}))
        self.save(self.plan(self.ask("rule", self.claude_md, "opencode"), False))
        with open(config, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"$schema": "https://opencode.ai/config.json",
                                            "instructions": ["docs/x.md"]})
        # a project whose config is an opencode.jsonc: no switch, and why
        os.remove(config)
        self.put(os.path.join(self.folder, "opencode.jsonc"), "{ // the project's\n}\n")
        self.assertEqual(self.lines("rule", self.claude_md)["opencode"], (
            "reads AGENTS.md here", False, None, True, "OpenCode reads it once its instructions list it"))

    def test_where_no_switch_changes_it_the_line_says_why(self):
        # a plugin's skill is shared with its plugin alone
        roots = self.install("design")
        plugin = self.put(os.path.join(roots["design"], "skills", "look", "SKILL.md"), "---\nname: look\n---\n")
        self.settings("user", enabledPlugins={"design@market": True})
        said = self.lines("skill", plugin)
        self.assertEqual(said["claude"], ("from its plugin", True, None, False, None))
        self.assertEqual({said[key][4] for key in ("codex", "opencode", "copilot")},
                         {"Comes with a plugin: not shared from here"})
        # Codex's own skill of that name: no link over it
        self.put(os.path.join(self.link, "SKILL.md"), "---\nname: problem-details\n---\nCodex's own")
        self.assertEqual(self.lines("skill", self.skill)["codex"], ("not read", False, None, True,
                                                                    "Codex has another skill of that name"))
        # Codex's own on its panel: OpenCode and Copilot read .claude/skills, Claude's link is made from Claude's side
        said = self.lines("skill", os.path.join(self.link, "SKILL.md"), "codex")
        self.assertEqual(said["opencode"][3:], (True, "OpenCode reads .claude/skills: share it with Claude"))
        self.assertEqual(said["codex"], ("its own", True, None, False, None))

    def test_a_codex_skill_reaches_claude_by_a_link_in_its_skills_and_a_global_one_under_home(self):
        theirs = self.put(os.path.join(self.folder, ".agents", "skills", "release", "SKILL.md"),
                          "---\nname: release\n---\n")
        self.assertEqual(self.lines("skill", theirs, "codex")["claude"], ("not read", False, "reader", False, None))
        self.save(self.plan(self.ask("skill", theirs, "claude", "codex"), True, "codex"), "codex")
        self.assertEqual(os.readlink(os.path.join(self.folder, ".claude", "skills", "release")),
                         os.path.join("..", "..", ".agents", "skills", "release"))
        self.assertEqual(self.lines("skill", theirs, "codex")["claude"], ("linked", True, "reader", False, None))
        mine = self.put(os.path.join(self.home, ".claude", "skills", "notes", "SKILL.md"), "---\nname: notes\n---\n")
        plan = self.plan(self.ask("skill", mine, "codex"), True)
        self.assertEqual((plan["changes"][0]["path"], plan["done"], plan["warns"]), (
            "~/.agents/skills/notes", "Saved in Global, from Codex's next session", []))
        self.save(plan)
        self.assertEqual(os.readlink(os.path.join(self.home, ".agents", "skills", "notes")),
                         os.path.join("..", "..", ".claude", "skills", "notes"))

    def test_a_project_in_git_says_the_team_gets_it(self):
        self.put(os.path.join(self.folder, ".git", "HEAD"), "ref: refs/heads/main\n")
        plan = self.plan(self.ask("skill", self.skill, "codex"), True)
        self.assertEqual(plan["warns"], [harness.IN_GIT])

    def test_opencode_and_copilot_list_the_skills_they_read(self):
        self.put(os.path.join(self.folder, ".opencode", "skill", "deploy", "SKILL.md"), "---\nname: deploy\n---\n")
        self.put(os.path.join(self.folder, ".github", "skills", "triage", "SKILL.md"), "---\nname: triage\n---\n")
        self.assertEqual([(one["name"], one["scope"]) for one in opencode_setup.setup(self.folder, self.home)[
            "skills"]], [("deploy", "Project"), ("problem-details", "Project")])
        self.assertEqual([(one["name"], one["scope"]) for one in copilot_setup.setup(self.folder, self.home)[
            "skills"]], [("triage", "Project"), ("problem-details", "Project")])
        set_env(self, OPENCODE_DISABLE_CLAUDE_CODE="1")              # OpenCode's switch: no .claude ones
        self.assertEqual([one["name"] for one in opencode_setup.skills(self.folder, self.home)], ["deploy"])


if __name__ == "__main__":
    unittest.main()
