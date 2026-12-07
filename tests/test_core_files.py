"""Tests for core/files.py in a temporary HOME: the files a chat read and wrote and what they cost it, from Claude's
Read, Edit, Write, Grep and shell calls and Codex's commands and apply_patch, each counted on every later message
until a compaction; kept in its own index, read on where a file grew. The chats are invented."""
import json
import os
import sys

from support import PACKAGE

sys.path.insert(0, os.path.join(PACKAGE, "core"))
import files  # noqa: E402
import test_core_tokens as made  # noqa: E402
import tokens  # noqa: E402

SESSION, THREAD, FOLDER, WEB = made.SESSION, made.THREAD, made.FOLDER, "/Users/dev/harbor-web"
START = 1794564000              # Friday, 13 November 2026, 10:00 UTC: made.stamp(0)


def message(id, minute, *blocks, input=20_000):
    """A Claude message of INPUT tokens, a line a block as Claude writes them (its text first)."""
    blocks = blocks or ({"type": "text", "text": "Done."},)
    return "".join(made.line({"type": "assistant", "timestamp": made.stamp(minute), "cwd": FOLDER,
                              "sessionId": SESSION, "message": {"model": made.OPUS, "id": id, "role": "assistant",
                                                                "content": [block], "usage": made.usage(input=input)}})
                   for block in blocks)


def use(id, name, **told):
    return {"type": "tool_use", "id": id, "name": name, "input": told}


def answer(id, minute, text):
    return made.line({"type": "user", "timestamp": made.stamp(minute), "cwd": FOLDER, "sessionId": SESSION,
                      "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": id,
                                                               "content": [{"type": "text", "text": text}]}]}})


def compacted(minute):
    return made.line({"type": "system", "subtype": "compact_boundary", "timestamp": made.stamp(minute),
                      "content": "Conversation compacted"})


def item(minute, **payload):
    return made.line({"timestamp": made.stamp(minute), "type": "response_item", "payload": payload})


class Chat(made.Home):
    """Claude's docs chat: a Read of docs/api.md (40,000 characters), its Edit, a Write, a cat of store.py, then a
    compaction; six messages of 20k tokens each."""

    def setUp(self):
        super().setUp()
        self.path = self.session(
            message("msg_01", 0, {"type": "thinking", "thinking": ""},
                    use("t1", "Read", file_path=f"{FOLDER}/docs/api.md"))
            + answer("t1", 0, "x" * 40_000)
            + message("msg_02", 1, use("t2", "Edit", file_path=f"{FOLDER}/docs/api.md", old_string="a" * 100,
                                         new_string="b" * 300, replace_all=False))
            + answer("t2", 1, "The file was updated")
            + message("msg_03", 2, use("t3", "Write", file_path="docs/new.md", content="c" * 2000))
            + answer("t3", 2, "Created")
            + message("msg_04", 3, use("t4", "Bash", command="cat src/lumen/store.py | head -n 40"))
            + answer("t4", 3, "s" * 8000)
            + message("msg_05", 4) + compacted(5) + message("msg_06", 6))
        tokens.index(self.state, self.home)

    def of(self, since=START, until=START + 3600, chat=120_000, agent="claude", session=SESSION):
        return files.of(self.state, tokens.load(self.state), agent, session, since, until, chat)

    def test_each_file_on_every_later_message_until_the_compaction(self):
        # api.md's read on msg_02 to msg_05 (40,000 / 4 × 4), its edit's 420 characters on three; new.md's 2,007 on
        # two, store.py's on one; what no file is, the chat's Other; msg_06 after the compaction counts none
        found = self.of()
        self.assertEqual([(one["path"], one["reads"], one["tokens"], one["share"]) for one in found["files"]],
                         [("docs/api.md", 2, 40_315, 34), ("src/lumen/store.py", 1, 2000, 2),
                          ("docs/new.md", 1, 1004, 1)])
        self.assertEqual(found["files"][0]["open"], f"{FOLDER}/docs/api.md")
        self.assertEqual(found["other"], {"tokens": 120_000 - 40_315 - 2000 - 1004, "share": 64})
        self.assertTrue(found["kept"])

    def test_a_span_counts_its_own_messages_alone(self):
        # from msg_03's minute: api.md stayed in the context for msg_03 to msg_05, a read before the span counted
        found = self.of(since=START + 120)
        self.assertEqual([(one["path"], one["reads"], one["tokens"]) for one in found["files"]][0],
                         ("docs/api.md", 2, round(40_000 * 3 / 4 + 420 * 3 / 4)))
        self.assertEqual(self.of(since=START + 360)["files"], [])          # after the compaction: nothing in it

    def test_the_files_never_cost_more_than_the_chat(self):
        found = self.of(chat=20_000)
        self.assertEqual(sum(one["tokens"] for one in found["files"]) + found["other"]["tokens"], 20_000)
        self.assertLessEqual(found["other"]["tokens"], len(found["files"]))      # the files' rounding alone

    def test_the_index_reads_on_where_the_file_grew(self):
        self.of()
        kept = files.load(self.state)[self.path]
        self.assertEqual((len(kept["messages"]), kept["compactions"], kept["tools"]), (6, [5], 4))
        with mock_read() as reads:
            self.of()
        self.assertEqual(reads, [])                                         # as it was: nothing read
        self.session(message("msg_07", 7, use("t5", "Read", file_path="docs/api.md")) + answer("t5", 7, "y" * 400)
                     + message("msg_08", 8), mode="a")
        tokens.index(self.state, self.home)
        with mock_read() as reads:
            found = self.of(chat=160_000)
        self.assertEqual(len(reads), 1)
        self.assertEqual(found["files"][0]["reads"], 3)
        self.assertEqual(len(files.load(self.state)[self.path]["messages"]), 8)

    def test_a_message_written_again_after_a_compaction_is_in_the_context_anew_not_read_again(self):
        self.session(message("msg_03", 9, use("t3", "Write", file_path="docs/new.md", content="c" * 2000))
                     + answer("t3", 9, "Created") + message("msg_09", 10), mode="a")
        tokens.index(self.state, self.home)
        new = next(one for one in self.of(chat=200_000)["files"] if one["path"] == "docs/new.md")
        self.assertEqual((new["reads"], new["tokens"]), (1, 1004 + 2007 // 4))

    def test_a_grep_counts_its_lines_by_their_file(self):
        self.session(message("msg_10", 9, use("t6", "Grep", pattern="page", output_mode="content", path=FOLDER))
                     + answer("t6", 9, "src/a.py:12:page = 1\nsrc/b.py:3:pages\nFound 2 files")
                     + message("msg_11", 10), mode="a")
        tokens.index(self.state, self.home)
        found = {one["path"]: one["tokens"] for one in self.of(chat=200_000)["files"]}
        self.assertEqual((found["src/a.py"], found["src/b.py"]), (round(len("src/a.py:12:page = 1\n") / 4),
                                                                  round(len("src/b.py:3:pages\n") / 4)))

    def test_codexs_commands_and_patches(self):
        # a sed of index.html (12,000 characters on two later responses), apply_patch's part of pricing.css and a
        # code-mode exec's cat of it; Codex's own tools (wait) none
        patch = "*** Begin Patch\n*** Update File: styles/pricing.css\n@@\n-.card { height: auto }\n+.card {}\n" \
            "*** End Patch"
        self.write(f".codex/sessions/2026/11/13/rollout-2026-11-13T10-00-00-{THREAD}.jsonl",
                   made.meta() + made.turn(made.GPT) + made.record("r1", 0, input_tokens=10_000)
                   + item(0, type="function_call", name="shell", call_id="c1", arguments=json.dumps(
                       {"command": ["bash", "-lc", "sed -n '1,200p' index.html"], "workdir": FOLDER}))
                   + item(0, type="function_call_output", call_id="c1", output=json.dumps(
                       {"output": "h" * 12_000, "metadata": {"exit_code": 0}}))
                   + made.record("r2", 1, input_tokens=10_000)
                   + item(1, type="custom_tool_call", name="apply_patch", call_id="c2", input=patch)
                   + item(1, type="custom_tool_call_output", call_id="c2", output="Done!")
                   + item(1, type="function_call", name="wait", call_id="c3", arguments='{"cell_id": "1"}')
                   + item(1, type="function_call_output", call_id="c3", output="ok")
                   + made.record("r3", 2, input_tokens=10_000)
                   + item(2, type="custom_tool_call", name="exec", call_id="c4",
                          input='const r = await exec_command({cmd: "cat styles/pricing.css"});')
                   + item(2, type="custom_tool_call_output", call_id="c4",
                          output=[{"type": "input_text", "text": "p" * 4000}])
                   + made.record("r4", 3, input_tokens=10_000))
        tokens.index(self.state, self.home)
        found = self.of(chat=40_000, agent="codex", session=THREAD)
        part = len(patch) - patch.index("*** Update")
        self.assertEqual([(one["path"], one["reads"], one["tokens"]) for one in found["files"]], [
            ("index.html", 1, 9000), ("styles/pricing.css", 2, round((part + 5) * 2 / 4 + 1000))])
        self.assertTrue(found["kept"])

    def test_a_chat_with_no_tool_output_says_so(self):
        self.write(f".codex/sessions/2026/11/13/rollout-2026-11-13T10-00-00-{THREAD}.jsonl",
                   made.meta() + made.turn(made.GPT) + made.record("r1", 0, input_tokens=10_000))
        tokens.index(self.state, self.home)
        found = self.of(chat=10_000, agent="codex", session=THREAD)
        self.assertEqual((found["files"], found["other"], found["kept"]), ([], {"tokens": 10_000, "share": 100},
                                                                           False))


class Words(made.Home):
    def test_a_commands_files_without_its_options_patterns_or_scripts(self):
        self.assertEqual(files.named("sed -n '1,80p' src/x.py && rg -n 'page.size' lib/ src/y.py; head -n 5 a.md"
                                     " | grep -e a.b c.txt", FOLDER),
                         [f"{FOLDER}/src/x.py", f"{FOLDER}/src/y.py", f"{FOLDER}/a.md", f"{FOLDER}/c.txt"])
        self.assertEqual(files.named("ls -la src && git status && echo done.", FOLDER), [])
        self.assertEqual(files.named("cat ~/notes.md /etc/hosts.txt", WEB),
                         [os.path.join(self.home, "notes.md"), "/etc/hosts.txt"])

    def test_a_patch_names_each_file_with_its_part(self):
        patch = "*** Begin Patch\n*** Add File: a.md\n+hi\n*** Update File: b/c.py\n@@\n-x\n+y\n*** End Patch"
        self.assertEqual(files.patched(patch, WEB), {f"{WEB}/a.md": len("*** Add File: a.md\n+hi\n"),
                                                     f"{WEB}/b/c.py": len(patch) - patch.index("*** Update")})


class mock_read:
    """Each read files.py makes of a chat's file, while it is in place."""

    def __enter__(self):
        self.real, self.reads = files.tokens.marked, []

        def marked(path, *args):
            self.reads.append(path)
            return self.real(path, *args)
        files.tokens.marked = marked
        return self.reads

    def __exit__(self, *exc):
        files.tokens.marked = self.real
