"""Tests for core/report.py in a temporary HOME: what each account used in a period, as value on a plan and as spent
with an API key, by day, model, project and conversation, the month against its budget and its pace, the chat's notice
and the CSV. The sessions and prices are invented; nothing here reaches the network or runs git."""
import contextlib
import io
import json
import os
import subprocess
import sys
import time
from unittest import mock

from support import PACKAGE, jsonl, set_env

sys.path.insert(0, os.path.join(PACKAGE, "core"))
import chat_index  # noqa: E402
import chats  # noqa: E402
import prices  # noqa: E402
import report  # noqa: E402
import test_core_tokens as made  # noqa: E402
import tokens  # noqa: E402
import usage  # noqa: E402

DAY = 86400
NOW = 1794484800                # Thursday, 12 November 2026, 12:00 UTC
SESSION, OTHER, THREAD = made.SESSION, made.OTHER, made.THREAD
WORK = "3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e6f"         # a chat of Claude's second account
DOCS, PAGE = "4d5e6f7a-8b9c-4d0e-9f1a-2b3c4d5e6f7a", "6f7a8b9c-0d1e-4f2a-8b3c-4d5e6f7a8b9c"    # in a window
LUMEN, HARBOR, TIDEPOOL = "/Users/dev/lumen-api", "/Users/dev/harbor-web", "/Users/dev/tidepool"
OPUS, HAIKU, GPT, REVIEW = "claude-opus-5-5", "claude-haiku-5-5", "gpt-6-astra", "codex-auto-review"
AGENTS = [{"key": "claude", "name": "Claude", "plan": "Max"}, {"key": "codex", "name": "Codex", "plan": "API key"}]
# invented prices, dollars a token: Opus 10 a million in, 50 out, its cache 12.50, 20 and 1; the others' input alone
TABLE = {"as_of": "2026-11-09", "source": "kept", "models": {
    OPUS: prices.price({"input_cost_per_token": 1e-5, "output_cost_per_token": 5e-5,
                        "cache_creation_input_token_cost": 1.25e-5,
                        "cache_creation_input_token_cost_above_1hr": 2e-5, "cache_read_input_token_cost": 1e-6}),
    HAIKU: prices.price({"input_cost_per_token": 1e-6, "output_cost_per_token": 5e-6}),
    GPT: prices.price({"input_cost_per_token": 1e-5, "output_cost_per_token": 0})}}


def at(day, hour=10, minute=0):
    """A time on November DAY, 2026 (UTC), as the agents write a line's."""
    return f"2026-11-{day:02d}T{hour:02d}:{minute:02d}:00.000Z"


def said(id, when, model=OPUS, session=SESSION, folder=LUMEN, **counts):
    entry = json.loads(made.said(id, model=model, session=session, folder=folder, **counts))
    return made.line({**entry, "timestamp": when})


def record(response, when, turn="turn-1", **counts):
    return made.line({**json.loads(made.record(response, turn=turn, **counts)), "timestamp": when})


def turn(model, id, when, folder=TIDEPOOL):
    entry = json.loads(made.turn(model, id))
    return made.line({**entry, "timestamp": when, "payload": {**entry["payload"], "cwd": folder}})


def meta(folder=TIDEPOOL):
    entry = json.loads(made.meta())
    return made.line({**entry, "payload": {**entry["payload"], "cwd": folder}})


class Used(made.Home):
    """A home with twelve days of November: a Claude conversation in lumen-api with its Explore subagent, an older
    one in harbor-web, and a Codex one in tidepool with a model that has no price."""

    def setUp(self):
        super().setUp()
        set_env(self, TZ="UTC", HERDR_FOLD_NO_UPDATE_CHECK="1", HERDR_PLUGIN_STATE_DIR=None)
        time.tzset()
        self.addCleanup(time.tzset)
        self.chats = os.path.join(self.home, ".local", "state", "herdr", "plugins", "herdr-fold.sidebar")
        first = self.session(said("msg_01", at(10, 10, 5), input=20_000, write_1h=100_000, read=880_000,
                                  output=10_000) + said("msg_02", at(11, 9), input=100_000))
        self.sub(said("msg_03", at(10, 10, 6), model=HAIKU, input=200_000))
        self.write(f".claude/projects/-Users-dev-harbor-web/{OTHER}.jsonl",
                   said("msg_04", at(3), session=OTHER, folder=HARBOR, input=500_000))
        rollout = self.write(f".codex/sessions/2026/11/02/rollout-2026-11-02T10-00-00-{THREAD}.jsonl",
                             meta() + turn(GPT, "turn-1", at(2)) + record("resp_01", at(2), input_tokens=980_000)
                             + record("resp_02", at(10), input_tokens=860_000) + turn(REVIEW, "turn-2", at(10, 11))
                             + record("resp_03", at(10, 11), turn="turn-2", input_tokens=900_000,
                                      cached_input_tokens=100_000))
        tokens.index(self.state, self.home)
        self.index({first: {"prompt": "fix it", "ai": "Fix the page past the last one"},
                    rollout: {"id": THREAD, "prompt": "Spike the search API"}})
        self.write(".local/state/herdr-fold/limits/claude.json", json.dumps({
            "five_hour": {"used": 72, "resets": NOW + 3600}, "week": {"used": 16, "resets": NOW + 3 * DAY},
            "at": NOW - 60}))

    def index(self, files):
        """The chat list's index with FILES' entries ({path: what it read}), each up to date with its file."""
        self.write(".local/state/herdr/plugins/herdr-fold.sidebar/chat-index.json", json.dumps({
            "version": chat_index.INDEX_VERSION, "files": {path: {**entry, "size": os.stat(path).st_size,
                                                       "mtime": os.stat(path).st_mtime}
                                                for path, entry in files.items()}}))

    def report(self, period="7d", agent=None, folder=None, now=NOW, agents=AGENTS, **more):
        return report.report(self.state, self.home, period, agent, folder, now, agents=agents, table=TABLE, **more)

    def cell(self, found, key):
        return next(one for one in found["summary"] if one["key"].startswith(key))


class Periods(Used):
    def test_each_period_is_whole_local_days_ending_today(self):
        midnight = NOW - 12 * 3600
        for id, label, start in (("today", "Today", midnight), ("7d", "7 days", midnight - 6 * DAY),
                                 ("30d", "30 days", midnight - 29 * DAY), ("month", "November", midnight - 11 * DAY)):
            with self.subTest(id):
                self.assertEqual(self.report(id)["period"],
                                 {"id": id, "label": label, "from": start, "to": midnight + DAY})

    def test_the_filters_are_named_once_for_both_clients(self):
        found = self.report()["filters"]
        self.assertEqual(found["periods"], [{"id": "today", "label": "Today"}, {"id": "7d", "label": "7 days"},
                                            {"id": "30d", "label": "30 days"}, {"id": "month", "label": "November"},
                                            {"id": "five_hour", "label": "5h limit"},
                                            {"id": "week", "label": "Week limit"}])
        # Codex on an API key tells no window: picked alone, the calendar's periods alone
        self.assertEqual(found["agents"], [{"id": None, "label": "All agents"}, {"id": "claude", "label": "Claude"},
                                           {"id": "codex", "label": "Codex"}])
        self.assertEqual(found["spaces"], "All spaces")
        self.assertEqual([one["id"] for one in self.report(agent="codex")["filters"]["periods"]],
                         ["today", "7d", "30d", "month"])

    def test_a_day_is_this_machines_across_the_utc_date_line(self):
        # Auckland is 13 hours ahead in November: 12:00 UTC on the 12th is 1 AM on the 13th there, and the 13th
        # began at 11:00 UTC; msg_02 (the 11th, 9:00 UTC) was said at 10 PM on the 11th there
        set_env(self, TZ="Pacific/Auckland")
        time.tzset()
        self.session(said("msg_05", at(12, 10, 30), input=300_000) + said("msg_06", at(12, 11, 5), input=700_000),
                     session="9c8b7a6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d")
        tokens.index(self.state, self.home)
        today = self.report("today")
        self.assertEqual(today["period"]["from"], NOW - 3600)
        self.assertEqual(today["period"]["to"], NOW - 3600 + DAY)
        self.assertEqual([(one["day"], round(one["total"], 2)) for one in today["daily"]], [("2026-11-13", 7.0)])
        week = {one["day"]: round(one["total"], 2) for one in self.report("7d")["daily"]}
        self.assertEqual(list(week), [f"2026-11-{day:02d}" for day in range(7, 14)])
        self.assertEqual((week["2026-11-12"], week["2026-11-13"], week["2026-11-11"]), (3.0, 7.0, 1.0))

    def test_an_unknown_period_is_refused(self):
        with self.assertRaises(ValueError):
            self.report("year")


class Summary(Used):
    def test_a_plans_figure_is_api_value_never_spent(self):
        found = self.report()
        cell = self.cell(found, "Claude")
        self.assertEqual(cell, {"key": "Claude · Max plan", "account": "claude", "agent": "claude",
                                "value": cell["value"], "text": "~$4.78", "unit": "API value",
                                "line": "no charge on the plan"})
        self.assertAlmostEqual(cell["value"], 4.78)
        claude = self.report(agent="claude")
        self.assertNotIn("spent", json.dumps(claude))
        self.assertEqual({one["kind"] for one in claude["chats"] + claude["models"]}, {"value"})
        # the period said once, by the filters: never in a note
        self.assertEqual(claude["words"]["projects_note"], "API value")
        self.assertEqual(found["words"]["projects_note"], "API value and spend combined")
        self.assertEqual(self.report(agent="codex")["words"]["projects_note"], "spent")

    def test_an_agent_whose_sign_in_is_not_told_is_never_spent(self):
        for agents in (None, [], "no", [{"key": "codex", "plan": None}], [{"key": "codex"}, 7]):
            with self.subTest(agents=agents):
                cell = self.cell(self.report(agents=agents), "Codex")
                self.assertEqual((cell["key"], cell["unit"], cell["line"]), ("Codex", "API value", ""))

    def test_an_api_keys_figure_is_spent_in_the_period_with_no_month_repeated(self):
        report.set_budget(self.state, "codex", 50)
        cell = self.cell(self.report(), "Codex")
        self.assertEqual((cell["key"], cell["text"], cell["unit"], cell["line"]),
                         ("Codex · API key", "~$8.60", "spent in 7 days", ""))
        self.assertEqual([self.cell(self.report(period), "Codex")["unit"] for period in ("30d", "month")],
                         ["spent in 30 days", "spent in November"])

    def test_the_tokens_and_the_share_read_from_the_cache(self):
        cell = self.cell(self.report(), "Tokens")
        self.assertEqual(cell, {"key": "Tokens", "value": 3_070_000, "text": "3.1M", "line": "32% read from cache"})

    def test_a_period_with_nothing_used_says_so(self):
        found = self.report("today")
        self.assertEqual((found["summary"], found["chats"], found["models"], found["projects"]),
                         ([{"key": "Tokens", "value": 0, "text": "0", "line": ""}], [], [], []))
        self.assertEqual(found["none"], "Nothing used in this period")

    def test_no_commit_count_beside_the_costs(self):
        # a conversation's or a project's commits tell nothing about its cost (the owner, 2026-11-20): none counted
        found = self.report()
        self.assertEqual(found["summary"][-1]["key"], "Tokens")
        self.assertEqual(found["columns"]["chats"], ["Chat", "Space", "Models", "Turns", "Tokens", "Cache", "Cost"])
        gone = {"commits", "about", "commits_text", "added", "removed", "changed", "per_commit", "commits_tip"}
        self.assertEqual([key for one in found["chats"] + found["projects"] for key in one if key in gone], [])
        self.assertEqual((found["words"]["chats"], found["words"]["chats_note"]), ("Chats", "by cost"))
        self.assertNotIn("models_note", found["words"])

    def test_the_prices_day_and_the_foot(self):
        # where the prices come from, said once: estimated, from tokens, each maker's API list prices, their day, and
        # that a plan's figure is what the use would cost on the API
        found = self.report()
        self.assertEqual(found["prices_as_of"], "Nov 9, 2026")
        self.assertEqual(found["words"]["foot"], "~ estimated from token counts at Anthropic's and OpenAI's list "
                                                 "prices (Nov 9, 2026); on a plan, what the same use would cost on "
                                                 "the API")

    def test_a_figure_herdr_fold_computes_wears_a_tilde_a_cell_of_the_tables_and_the_csv_none(self):
        report.set_budget(self.state, "codex", 50)
        found = self.report()
        self.assertEqual([one["text"][:2] for one in found["summary"][:2]], ["~$", "~$"])
        self.assertEqual(found["months"][0]["line"], "~$18.40 of $50 · on pace for ~$46")        # the budget none
        self.assertTrue(all(one["text"].startswith("$") or one["text"] == "no price" for one in found["models"]))
        self.assertTrue(all(one["tip"].startswith("$") for one in found["chats"] if one["tip"]))
        self.assertNotIn("~", report.csv(self.state, self.home, "7d", now=NOW, agents=AGENTS, table=TABLE))


class Breakdown(Used):
    def test_each_day_has_its_models_in_the_legends_order(self):
        found = self.report()
        self.assertEqual([one["day"] for one in found["daily"]], [f"2026-11-{day:02d}" for day in range(6, 13)])
        tenth = found["daily"][4]
        self.assertEqual((tenth["label"], round(tenth["total"], 2)), ("Nov 10", 12.38))
        self.assertEqual([(one["name"], one["color"], round(one["cost"], 2)) for one in tenth["models"]],
                         [("GPT-6 Astra", "#c98500", 8.6), ("Opus 5.5", "#3987e5", 3.58),
                          ("Haiku 5.5", "#199e70", 0.2)])
        self.assertEqual([(one["name"], one["share"]) for one in found["legend"]],
                         [("GPT-6 Astra", 64), ("Opus 5.5", 34), ("Haiku 5.5", 1)])
        self.assertEqual(found["daily"][0], {"day": "2026-11-06", "label": "Nov 6", "total": 0, "models": []})
        self.assertEqual(found["top"], {"day": "2026-11-10", "label": "Nov 10", "total": tenth["total"]})

    def test_the_colors_are_lifted_on_a_theme_that_needs_it(self):
        found = self.report(theme=("#3b4252", "#eceff4"))       # Nord's card and text
        self.assertEqual([one["color"] for one in found["legend"]], ["#c98500", "#4b91e6", "#2ea67d"])

    def test_the_projects_the_most_first(self):
        self.assertEqual([(one["folder"], one["name"], round(one["cost"], 2)) for one in self.report()["projects"]],
                         [(TIDEPOOL, "tidepool", 8.6), (LUMEN, "lumen-api", 4.78)])
        self.assertEqual([one["name"] for one in self.report("30d")["projects"]],
                         ["tidepool", "harbor-web", "lumen-api"])

    def test_a_conversations_row(self):
        rows = self.report()["chats"]
        self.assertEqual([one["title"] for one in rows], ["Spike the search API", "Fix the page past the last one"])
        row = rows[1]
        self.assertEqual({key: row[key] for key in ("session", "agent", "folder", "space", "turns", "tokens", "cache",
                                                    "kind", "unpriced")},
                         {"session": SESSION, "agent": "claude", "folder": LUMEN, "space": "lumen-api", "turns": 2,
                          "tokens": 1_310_000, "cache": 68, "kind": "value", "unpriced": False})
        self.assertEqual(row["models"], [{"name": "Opus 5.5", "color": "#3987e5"},
                                         {"name": "Haiku 5.5", "color": "#199e70"}])
        self.assertAlmostEqual(row["cost"], 4.78)
        self.assertAlmostEqual(row["per_turn"], 2.39)
        self.assertEqual(row["tip"], "$2.39 a turn · 68% read from cache")

    def test_a_conversation_with_a_model_that_has_no_price_keeps_its_tokens(self):
        row = self.report()["chats"][0]
        self.assertEqual((row["tokens"], round(row["cost"], 2), row["kind"], row["unpriced"], row["turns"]),
                         (1_760_000, 8.6, "spent", True, 2))

    def test_a_title_is_text_and_a_conversation_without_one_is_untitled(self):
        path = os.path.join(self.chats, "chat-index.json")
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
        first = next(one for one in kept["files"] if one.endswith(f"{SESSION}.jsonl"))
        kept["files"][first] = {"prompt": "Fix\x1b[31m the\npage " + "x" * 300}
        self.write(os.path.relpath(path, self.home), json.dumps(kept))
        titles = {one["session"]: one["title"] for one in self.report("30d")["chats"]}
        self.assertEqual(titles[SESSION], "Fix[31m the page " + "x" * 63)
        self.assertEqual(titles[OTHER], "Untitled")

    def test_a_chat_the_chat_list_has_not_seen_yet_has_its_title(self):
        # started since Chats was last drawn: the index is brought up to date, not only read
        title = json.dumps({"type": "ai-title", "aiTitle": "Tidy the harbor map", "sessionId": OTHER},
                           separators=(",", ":"))
        self.write(f".claude/projects/-Users-dev-harbor-web/{OTHER}.jsonl",
                   said("msg_04", at(3), session=OTHER, folder=HARBOR, input=500_000) + title + "\n")
        titles = {one["session"]: one["title"] for one in self.report("30d")["chats"]}
        self.assertEqual((titles[SESSION], titles[OTHER]), ("Fix the page past the last one", "Tidy the harbor map"))

    def test_a_name_given_by_hand_is_the_title(self):
        self.write(".local/state/herdr/plugins/herdr-fold.sessions-view/names.json",
                   json.dumps({SESSION: {"name": "Paging"}, OTHER: {"name": "made up", "given": True}}))
        titles = {one["session"]: one["title"] for one in self.report("30d")["chats"]}
        self.assertEqual((titles[SESSION], titles[OTHER]), ("Paging", "Untitled"))

    def test_the_models_table_tells_sub_agents_apart_and_no_price(self):
        rows = self.report()["models"]
        self.assertEqual([(one["name"], one["agent"], one["input"], one["write"], one["read"], one["output"],
                           one["cost"] and round(one["cost"], 2), one["kind"], one["text"]) for one in rows],
                         [("GPT-6 Astra", "Codex", 860_000, 0, 0, 0, 8.6, "spent", "$8.60"),
                          ("Opus 5.5", "Claude", 120_000, 100_000, 880_000, 10_000, 4.58, "value", "$4.58"),
                          ("Haiku 5.5", "Claude · subagents", 200_000, 0, 0, 0, 0.2, "value", "$0.20"),
                          ("Codex Auto Review", "Codex", 800_000, 0, 100_000, 0, None, "spent", "no price")])

    def test_one_agent_alone(self):
        found = self.report(agent="codex")
        self.assertEqual([one["key"] for one in found["summary"]], ["Codex · API key", "Tokens"])
        self.assertEqual({one["agent"] for one in found["chats"]}, {"codex"})
        with self.assertRaises(ValueError):
            self.report(agent="gemini")

    def test_one_folder_alone_with_what_is_under_it(self):
        self.write(f".claude/projects/-Users-dev-lumen-api-docs/{OTHER[:-1]}0.jsonl",
                   said("msg_07", at(11), session=OTHER[:-1] + "0", folder=LUMEN + "/docs", input=100_000)
                   + said("msg_08", at(11), session=OTHER[:-1] + "0", folder=LUMEN + "-old", input=100_000))
        self.write(f".claude/projects/-Users-dev-lumen-api-old/{OTHER[:-1]}1.jsonl",
                   said("msg_09", at(11), session=OTHER[:-1] + "1", folder=LUMEN + "-old", input=100_000))
        tokens.index(self.state, self.home)
        found = self.report(folder=LUMEN)
        self.assertEqual(sorted(one["folder"] for one in found["projects"]), [LUMEN, LUMEN + "/docs"])
        self.assertEqual([one["key"] for one in found["summary"]][0], "Claude · Max plan")


class Month(Used):
    def test_the_month_against_its_budget(self):
        report.set_budget(self.state, "codex", 50)
        found = self.report("today")                    # the month is the calendar's, whatever the period
        month = found["month"]
        self.assertEqual(found["months"], [month])
        self.assertEqual({key: month[key] for key in ("agent", "name", "key", "id", "label", "budget", "days", "day",
                                                      "over", "line", "end", "color")},
                         {"agent": "codex", "name": "Codex", "key": "Codex · API key", "id": "2026-11",
                          "label": "November", "budget": 50, "days": 30, "day": 12, "over": False,
                          "line": "~$18.40 of $50 · on pace for ~$46", "end": "Nov 30", "color": "#c98500"})
        self.assertEqual([[day, round(sum, 2)] for day, sum in month["spent"]],
                         [[1, 0]] + [[day, 9.8] for day in range(2, 10)] + [[10, 18.4], [11, 18.4], [12, 18.4]])
        self.assertAlmostEqual(month["today"], 18.4)
        self.assertAlmostEqual(month["pace"], 46)
        self.assertEqual(found["words"]["month"], "November, against its budget")
        # its words for both clients' lines and its folded row: the spent, the budget (no tilde), the pace; its level
        self.assertEqual((month["words"], month["level"]), ({"spent": "~$18.40", "of": "of $50",
                                                             "pace": "on pace for ~$46"}, "ok"))

    def test_a_months_level_yellow_on_pace_past_its_budget_red_once_spent_and_none_without_one(self):
        self.assertIsNone(self.report()["month"]["pace_line"])           # no pace line while under
        report.set_budget(self.state, "codex", 40)
        month = self.report()["month"]
        self.assertEqual((month["level"], month["pace_line"]), ("warn", {
            "text": "on pace for ~$46 by November 30", "narrow": "on pace for ~$46 by Nov 30"}))
        report.set_budget(self.state, "codex", 18)
        self.assertEqual(self.report()["month"]["level"], "bad")
        report.set_budget(self.state, "codex", None)
        month = self.report()["month"]
        self.assertEqual((month["words"]["of"], month["level"]), ("", None))

    def test_a_plan_has_no_month_and_a_budget_kept_for_it_is_not_shown(self):
        report.set_budget(self.state, "claude", 100)
        found = self.report(agent="claude")
        self.assertEqual((found["month"], found["months"]), (None, []))
        self.assertEqual(self.cell(found, "Claude")["line"], "no charge on the plan")

    def test_the_pace_is_the_month_at_the_days_so_far(self):
        self.assertAlmostEqual(report.pace(18.40, 12, 30), 46)
        self.assertEqual(report.pace(0, 1, 31), 0)
        self.assertAlmostEqual(report.pace(45.10, 23, 30), 58.826, places=2)
        self.assertEqual(report.pace(5, 0, 30), 150)         # never by nothing: the first day counts whole

    def month(self, today, pace, budget=50, day=12):
        return {"account": "codex", "agent": "codex", "name": "Codex", "id": "2026-11", "budget": budget,
                "today": today, "pace": pace,
                "day": day, "end": "Nov 30", "to": NOW + 18 * DAY}

    def test_no_pace_before_the_months_seventh_day(self):
        # two days tell nothing of a month (the owner, 2026-12-02: "on pace for ~$291 by Dec 31" on its second day):
        # what was spent alone until its seventh, no pace past the budget, no notice for one
        report.set_budget(self.state, "codex", 50)
        month = self.report("today", now=NOW - 10 * DAY)["month"]
        self.assertEqual((month["day"], month["line"], month["over"], month["level"], month["pace_line"]),
                         (2, "~$9.80 of $50", False, "ok", None))
        self.assertEqual((month["words"]["pace"], month["paced"]), ("", False))
        self.assertTrue(self.report("today")["month"]["paced"])             # its twelfth day: told
        self.assertIsNone(report.notice(self.month(12, 147, day=2), [], NOW))
        self.assertEqual(report.notice(self.month(45.10, 147, day=2), [], NOW)["text"],
                         "Codex has spent ~$45.10 of $50 this month")
        self.assertEqual(report.notice(self.month(12, 51, day=7), [], NOW)["text"],
                         "Codex has spent ~$12.00 of $50 this month · on pace for ~$51 by Nov 30")

    def test_the_notice_from_four_fifths_of_the_budget_or_a_pace_past_it(self):
        self.assertEqual(report.notice(self.month(45.10, 58.2), [], NOW),
                         {"key": "codex:2026-11", "agent": "codex",
                          "text": "Codex has spent ~$45.10 of $50 this month · on pace for ~$58 by Nov 30"})
        self.assertEqual(report.notice(self.month(40, 48), [], NOW)["text"],
                         "Codex has spent ~$40.00 of $50 this month · on pace for ~$48 by Nov 30")
        self.assertEqual(report.notice(self.month(12, 51), [], NOW)["text"],
                         "Codex has spent ~$12.00 of $50 this month · on pace for ~$51 by Nov 30")
        self.assertIsNone(report.notice(self.month(39.99, 50), [], NOW))
        self.assertIsNone(report.notice(self.month(45.10, 58.2, budget=None), [], NOW))
        self.assertIsNone(report.notice(None, [], NOW))

    def test_a_notice_dismissed_stays_away_for_its_month(self):
        month = self.month(45.10, 58.2)
        self.assertIsNone(report.notice(month, ["codex:2026-11"], NOW))
        self.assertIsNotNone(report.notice(month, ["codex:2026-10", "claude:2026-11"], NOW))
        self.assertIsNone(report.notice(month, [], month["to"]))        # a month that is over says nothing

    def test_the_notices_of_this_home_and_one_dismissed(self):
        report.set_budget(self.state, "codex", 20)
        found = report.notices(self.state, self.home, NOW, agents=AGENTS, table=TABLE)
        self.assertEqual(found, [{"key": "codex:2026-11", "agent": "codex",
                                  "text": "Codex has spent ~$18.40 of $20 this month · on pace for ~$46 by Nov 30"}])
        report.dismiss(self.state, "codex:2026-11")
        self.assertEqual(report.notices(self.state, self.home, NOW, agents=AGENTS, table=TABLE), [])
        self.assertEqual(report.budget(self.state), {"codex": 20})      # the budget stays
        for key in ("codex", "gemini:2026-11", "codex:2026-13", "codex:2026-11\n", 7):
            with self.subTest(key=key), self.assertRaises(ValueError):
                report.dismiss(self.state, key)


class Budget(Used):
    def test_a_budget_is_kept_in_herdr_folds_own_state_its_owners_only(self):
        self.assertEqual(report.budget(self.state), {})
        self.assertEqual(report.BUDGET, usage.SETTINGS)          # one file, the blocks opened in Usage beside it
        self.assertEqual(report.set_budget(self.state, "codex", 50), {"codex": 50})
        self.assertEqual(report.set_budget(self.state, "claude", "$1,250.505"), {"codex": 50, "claude": 1250.51})
        path = os.path.join(self.state, "usage.json")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"budgets": {"codex": 50, "claude": 1250.51}})
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
        self.assertEqual(report.budget(self.state), {"codex": 50, "claude": 1250.51})

    def test_no_budget_takes_it_away(self):
        report.set_budget(self.state, "codex", 50)
        for none in (None, "", 0, "0"):
            with self.subTest(none=none):
                report.set_budget(self.state, "codex", 50)
                self.assertEqual(report.set_budget(self.state, "codex", none), {})

    def test_what_is_no_amount_or_no_agent_is_refused(self):
        report.set_budget(self.state, "codex", 50)
        for agent, dollars in (("codex", -1), ("codex", "fifty"), ("codex", True), ("codex", float("nan")),
                               ("codex", float("inf")), ("codex", 1_000_001), ("codex", "1e3"), ("codex", [50]),
                               ("codex", 0.001), ("gemini", 50), ("", 50), (None, 50), ("codex\n", 50)):
            with self.subTest(agent=agent, dollars=dollars), self.assertRaises(ValueError):
                report.set_budget(self.state, agent, dollars)
        self.assertEqual(report.budget(self.state), {"codex": 50})

    def test_a_damaged_file_is_no_budget(self):
        for kept in ("[]", "{", json.dumps({"budgets": []}),
                     json.dumps({"budgets": {"codex": "50", "gemini": 5, "claude": -2}})):
            with self.subTest(kept=kept):
                self.write(".local/state/herdr-fold/usage.json", kept)
                self.assertEqual(report.budget(self.state), {})


class Accounts(Used):
    """A second Claude account (its own CLAUDE_CONFIG_DIR, known once its status line ran): its chats' cost its own, a
    segment and a summary cell of its own, its plan and its budget apart."""

    def setUp(self):
        super().setUp()
        self.work = os.path.join(self.home, ".claude-work")
        self.key = usage.account_key("claude", self.work, self.home)
        self.write(f".local/state/herdr-fold/limits/{self.key.replace(':', '-')}.json",
                   json.dumps({"folder": self.work}))
        self.write(f".claude-work/projects/-Users-dev-tidepool/{WORK}.jsonl",
                   said("msg_21", at(11, 9), session=WORK, folder=TIDEPOOL, input=50_000, output=2_000))
        tokens.index(self.state, self.home)
        self.agents = [{**AGENTS[0], "accounts": {self.key: "Team"}}, AGENTS[1]]

    def test_an_account_a_segment_and_a_summary_cell_of_its_own(self):
        found = self.report(agents=self.agents)
        self.assertEqual(found["filters"]["agents"], [
            {"id": None, "label": "All agents"}, {"id": "claude", "label": "Claude"},
            {"id": self.key, "label": "Claude work"}, {"id": "codex", "label": "Codex"}])
        self.assertEqual([one["key"] for one in found["summary"]],
                         ["Claude · Max plan", "Claude work · Team plan", "Codex · API key", "Tokens"])
        self.assertAlmostEqual(self.cell(found, "Claude work")["value"], 0.6)
        self.assertAlmostEqual(self.cell(found, "Claude ·")["value"], 4.78)      # the app's own as it was

    def test_its_segment_filters_every_block(self):
        found = self.report(agent=self.key, agents=self.agents)
        self.assertEqual([one["key"] for one in found["summary"]], ["Claude work · Team plan", "Tokens"])
        self.assertEqual(([one["session"] for one in found["chats"]], [one["name"] for one in found["projects"]],
                          [one["agent"] for one in found["models"]], found["months"]),
                         ([WORK], ["tidepool"], ["Claude work"], []))
        self.assertAlmostEqual(sum(day["total"] for day in found["daily"]), 0.6)
        self.assertNotIn(WORK, [one["session"] for one in self.report(agent="claude", agents=self.agents)["chats"]])
        self.assertEqual(self.report(agent="claude:0123456789ab")["summary"][0]["key"], "Tokens")    # gone: none
        for key in ("claude:0123", "claude:0123456789AB", "codex:0123456789ab"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.report(agent=key)

    def test_its_chats_go_by_their_titles_as_chats_lists_them(self):
        # Chats lists its chats with the default one's, so its index holds their titles too
        self.write(f".claude-work/projects/-Users-dev-tidepool/{WORK}.jsonl", jsonl(
            {"type": "user", "isSidechain": False, "cwd": TIDEPOOL, "message": {"content": "Chart the tides"}})
            + jsonl({"type": "ai-title", "aiTitle": "Tide chart"}), mode="a")
        chats.local(self.chats)
        titles = {one["session"]: one["title"] for one in self.report("30d", agents=self.agents)["chats"]}
        self.assertEqual(titles[WORK], "Tide chart")

    def test_on_an_api_key_its_own_month_budget_and_spend(self):
        agents = [{**AGENTS[0], "accounts": {self.key: "API key"}}, AGENTS[1]]
        report.set_budget(self.state, self.key, 1)
        found = self.report(agents=agents)
        self.assertEqual([(one["account"], one["agent"], one["own"], one["key"], one["budget"])
                          for one in found["months"]],
                         [(self.key, "claude", False, "Claude work · API key", 1),
                          ("codex", "codex", True, "Codex · API key", None)])
        self.assertEqual(found["budgets"], [{"key": self.key, "name": "Claude work", "budget": 1},
                                            {"key": "codex", "name": "Codex", "budget": None}])
        self.assertEqual((self.cell(found, "Claude work")["unit"], self.cell(found, "Claude ·")["unit"]),
                         ("spent in 7 days", "API value"))           # a plan's value never added to a key's spend
        # the app's chats run on its own accounts: another one's month has no notice there
        self.assertEqual(report.notices(self.state, self.home, NOW, agents=agents, table=TABLE), [])
        self.assertEqual(report.budget(self.state), {self.key: 1})
        with open(os.path.join(self.state, "usage.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"budgets": {self.key: 1}})

    def test_a_dismissed_notice_is_its_accounts(self):
        report.dismiss(self.state, f"{self.key}:2026-11")
        report.dismiss(self.state, "codex:2026-11")
        report.dismiss(self.state, f"{self.key}:2026-12")
        self.assertEqual(report.dismissed(self.state), [f"{self.key}:2026-12", "codex:2026-11"])

    def test_the_csv_names_the_account(self):
        lines = report.csv(self.state, self.home, "7d", now=NOW, agents=self.agents, table=TABLE).split("\r\n")
        self.assertTrue(any(line.startswith("2026-11-11,Claude work,Opus 5.5,Untitled,tidepool,") for line in lines))


class Csv(Used):
    def test_its_head_and_a_row(self):
        lines = report.csv(self.state, self.home, "7d", now=NOW, agents=AGENTS, table=TABLE).split("\r\n")
        self.assertEqual(lines[0], "day,agent,model,chat,space,input,cache_write_5m,cache_write_1h,"
                                   "cache_read,output,reasoning,searches,cost,kind")
        self.assertIn("2026-11-11,Claude,Opus 5.5,Fix the page past the last one,lumen-api,100000,0,0,0,0,0,0,"
                      "1.000000,value", lines)
        self.assertIn("2026-11-10,Codex,Codex Auto Review,Spike the search API,tidepool,800000,0,0,100000,0,0,0,,"
                      "spent", lines)
        self.assertEqual((len(lines), lines[-1]), (7, ""))
        self.assertEqual(lines[1:-1], sorted(lines[1:-1]))

    def test_a_title_never_starts_a_formula(self):
        path = os.path.join(self.chats, "chat-index.json")
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
        for entry in kept["files"].values():
            entry.update(prompt='=HYPERLINK("https://example.com", "x")', ai=None)
        self.write(os.path.relpath(path, self.home), json.dumps(kept))
        text = report.csv(self.state, self.home, "7d", now=NOW, agents=AGENTS, table=TABLE)
        self.assertIn(',"\'=HYPERLINK(""https://example.com"", ""x"")",', text)
        self.assertNotIn(",=", text)

    def test_its_files_name(self):
        self.assertEqual(self.report()["csv_name"], "herdr-fold usage 2026-11-06 to 2026-11-12.csv")


class Reads(Used):
    def test_nothing_is_written_but_herdr_folds_own_state(self):
        def tree():
            return {os.path.join(folder, name): os.stat(os.path.join(folder, name)).st_mtime_ns
                    for folder, _, names in os.walk(self.home) for name in names}
        def outside(files):
            return {path: at for path, at in files.items() if not path.startswith(self.chats)}
        first = tree()
        self.report("30d")                                      # the chat list's index, brought up to date
        before = tree()
        self.assertEqual(outside(before), outside(first))
        self.report("30d")
        report.csv(self.state, self.home, "30d", now=NOW, agents=AGENTS, table=TABLE)
        self.assertEqual(tree(), before)

    def test_the_prices_are_not_asked_for_with_the_daily_look_off(self):
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("the network")):
            found = report.report(self.state, self.home, "7d", now=NOW, agents=AGENTS)
        self.assertEqual(found["prices_as_of"][-4:], "2026")

    def test_money_and_tokens_as_both_clients_write_them(self):
        self.assertEqual([report.money(n) for n in (0, 0.004, 4.126, 130.9, 1234.5)],
                         ["$0.00", "$0.00", "$4.13", "$130.90", "$1,234.50"])
        self.assertEqual([report.whole(n) for n in (50, 45.6, 1250.51, 1250)], ["$50", "$46", "$1,251", "$1,250"])
        self.assertEqual((report.money(130.9, about=True), report.whole(45.6, about=True)), ("~$130.90", "~$46"))
        self.assertEqual(self.cell(self.report(), "Tokens")["text"], "3.1M")      # the number rule, words.py's


class Windows(Used):
    """Claude's 5 h window from 8:24 to 13:24 on the 12th, its week since the 8th at noon, Fable's own week: two chats
    in the 5 h, on Opus and on Haiku; Codex on an API key tells none."""

    def setUp(self):
        super().setUp()
        self.write(".local/state/herdr-fold/limits/claude.json", json.dumps({
            "five_hour": {"used": 64, "resets": NOW + 5040}, "week": {"used": 38, "resets": NOW + 4 * DAY},
            "models": [{"name": "Fable", "used": 24, "resets": NOW + 4 * DAY}], "at": NOW - 60}))
        self.session(said("msg_10", at(12, 8, 10), input=1_000_000) + said("msg_11", at(12, 8, 30), input=100_000)
                     + said("msg_12", at(12, 10), output=1_000), session=DOCS)
        self.write(f".claude/projects/-Users-dev-harbor-web/{PAGE}.jsonl",
                   said("msg_13", at(12, 9, 15), model=HAIKU, session=PAGE, folder=HARBOR, input=500_000))
        tokens.index(self.state, self.home)

    def test_a_window_is_a_block_an_account_its_chats_by_their_share_of_its_value(self):
        # from 8:24 alone (msg_10 at 8:10 not in it): Opus's $1.05 against Haiku's $0.50, though Haiku's chat has
        # five times the tokens; the head's percent the agent's own, Fable's week beside it
        found = self.report("five_hour")
        self.assertEqual((found["period"]["id"], found["period"]["label"], found["none"]), ("five_hour", "5h limit",
                                                                                          None))
        claude, codex = found["windows"]
        self.assertEqual((claude["name"], claude["plan"], claude["none"], claude["tokens"], claude["line"]),
                         ("Claude", "Max plan", None, 601_000, "601k tokens · ~$1.55 API value"))
        self.assertAlmostEqual(claude["value"], 1.55)
        self.assertEqual((claude["meter"]["label"], claude["meter"]["text"], claude["meter"]["level"]),
                         ("5h", "64%", "warn"))
        self.assertEqual([(one["label"], one["text"]) for one in claude["models"]], [("Fable", "24%")])
        self.assertEqual((claude["since"], claude["resets"]), (
            {"at": NOW - 4 * 3600 + 24 * 60, "words": "since {time}"}, {"at": NOW + 5040, "words": "resets {time}"}))
        self.assertEqual([(one["session"], one["tokens"], one["share"]) for one in claude["chats"]],
                         [(DOCS, 101_000, 68), (PAGE, 500_000, 32)])
        self.assertEqual(codex, {"account": "codex", "agent": "codex", "name": "Codex", "plan": "API key",
                                 "none": "tells no limit windows"})
        self.assertTrue(found["words"]["foot"].startswith("Share is of the account's window by API value"))
        self.assertEqual((found["months"], found["csv_name"]), ([], "herdr-fold usage 5h limit 2026-11-12.csv"))

    def test_the_week_from_its_own_start(self):
        found = self.report("week")
        claude = found["windows"][0]
        self.assertEqual((claude["meter"]["label"], claude["since"]["words"], claude["resets"]["words"]),
                         ("wk", "since {day} {time}", "resets {day} {time}"))
        self.assertEqual({one["session"] for one in claude["chats"]}, {SESSION, DOCS, PAGE})

    def test_an_account_that_tells_no_window_falls_back_to_the_opening_period(self):
        found = self.report("five_hour", agent="codex")
        self.assertEqual((found["period"]["id"], found["windows"]), (report.PERIOD, None))
        self.assertEqual(self.report("five_hour", agents=[AGENTS[0], {**AGENTS[1], "plan": "Pro"}])["windows"][1][
            "none"], usage.UNTOLD)                                  # on a plan with no reading: not told

    def test_a_window_with_no_price_says_its_tokens_alone(self):
        claude = report.report(self.state, self.home, "five_hour", None, None, NOW, agents=AGENTS, table={
            **TABLE, "models": {}})["windows"][0]
        self.assertEqual((claude["value"], claude["line"], claude["chats"][0]["share"]), (None, "601k tokens", None))

    def test_a_chats_files_in_its_window(self):
        self.session(said("msg_14", at(12, 10, 5)).replace(
            '"content":[{"type":"text","text":"Done."}]',
            '"content":[{"type":"tool_use","id":"t1","name":"Read","input":{"file_path":"' + LUMEN + '/docs/api.md"}}]')
            + jsonl({"type": "user", "timestamp": at(12, 10, 5), "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "x" * 4000}]}})
            + said("msg_15", at(12, 10, 6), input=9_000), session=DOCS, mode="a")
        tokens.index(self.state, self.home)
        found = report.chat_files(self.state, self.home, "five_hour", "claude", DOCS, "claude", NOW)
        self.assertEqual([(one["path"], one["reads"], one["tokens"]) for one in found["files"]],
                         [("docs/api.md", 1, 1000)])
        self.assertEqual(found["other"]["tokens"], 101_000 + 9_000 - 1000)
        week = report.chat_files(self.state, self.home, "7d", "claude", DOCS, None, NOW)["other"]["tokens"]
        self.assertEqual(week, 1_101_000 + 9_000 - 1000)            # the 7 days hold msg_10 too


class Folds(Used):
    """A long list shows its first ten rows, then one row that folds the rest; a filter finds a chat by its title or
    space, any case."""

    def test_a_list_folds_past_its_first_ten_never_for_one_row(self):
        rows = [{"cost": 0.5, "tokens": 1000}] * 12 + [{"cost": None, "tokens": 2000}]
        self.assertEqual(report.cut(rows, lambda rest: f"{len(rest)} more chats · {report.worth(rest)}"),
                         {"after": 10, "words": "3 more chats · ~$1.00"})
        self.assertIsNone(report.cut(rows[:11], report.worth))              # one row behind it: all shown
        self.assertEqual(report.worth(rows[-1:]), "2.0k tokens")            # no price: its tokens
        self.assertEqual(report.share_of([{"cost": 0.2}, {"cost": None}], 0.8), "25% of the window")

    def test_the_reports_chats_and_a_windows_fold_their_rest_with_what_it_cost(self):
        # twelve chats of 10k to 120k input on Opus ($0.10 to $1.20) in the 5 h window, and so in the 7 days
        self.write(".local/state/herdr-fold/limits/claude.json", json.dumps({
            "five_hour": {"used": 64, "resets": NOW + 5040}, "at": NOW - 60}))
        for n in range(12):
            session = f"{n:08d}-0000-4000-8000-000000000000"
            self.write(f".claude/projects/-Users-dev-lumen-api/{session}.jsonl",
                       said(f"msg_fold_{n:02d}", at(12, 10, n), session=session, input=10_000 * (n + 1)))
        tokens.index(self.state, self.home)
        found = self.report()
        rest = found["chats"][report.FIRST:]
        self.assertEqual((found["count"], found["cut"]), (len(found["chats"]), {
            "after": report.FIRST, "words": f"{len(rest)} more chats · {report.worth(rest)}"}))
        claude = self.report("five_hour")["windows"][0]
        self.assertEqual((claude["count"], claude["cut"]["words"]),
                         (12, f"2 more chats · {round(100 * (0.10 + 0.20) / claude['value'])}% of the window"))

    def test_a_chat_is_found_by_its_title_or_space_in_any_case(self):
        row = next(one for one in self.report()["chats"] if one["session"] == SESSION)
        self.assertEqual(row["find"], "fix the page past the last one lumen-api")
        self.assertEqual([report.found_in(row, typed) for typed in ("PAGE", " lumen", "harbor", "")],
                         [True, True, False, True])

    def test_a_chats_files_fold_past_their_first_ten(self):
        found = {"files": [{"tokens": 1000 * (20 - n)} for n in range(13)], "other": {"tokens": 0, "share": 0},
                 "kept": True}
        with mock.patch.object(report.files, "of", return_value=found):
            folded = report.chat_files(self.state, self.home, "7d", "claude", SESSION, None, NOW)
        self.assertEqual(folded["cut"], {"after": 10, "words": "3 more files · ~27.0k"})


class Spanned(made.Home):
    """A span from inside an hour: the index keeps hours, so that hour is read again by message."""

    def test_a_span_that_starts_inside_an_hour_reads_that_hour_by_message(self):
        # from 10:24: 10:00's files read again for 10:24 on alone; a file with nothing that hour is not, nor one
        # the span does not keep
        self.session(made.said("msg_01A", 10, output=1) + made.said("msg_01B", 30, output=2)
                     + made.said("msg_01C", 5, hour=11, output=4))
        self.rollout(made.meta() + made.turn(GPT) + made.record("resp_1", 40, output_tokens=8))
        tokens.index(self.state, self.home)
        index, since = tokens.load(self.state), made.TEN + 24 * 60
        with mock.patch.object(report, "every", wraps=report.every) as read:
            rows = sorted((row["hour"], row["output"], row["messages"], row["account"])
                          for row in report.spanned(index, since, made.TEN + 2 * 3600))
        self.assertEqual(rows, [(made.TEN, 2, 1, "claude"), (made.TEN, 8, 1, "codex"),
                                (made.TEN + 3600, 4, 1, "claude")])
        self.assertEqual(read.call_count, 2)
        with mock.patch.object(report, "every", wraps=report.every) as read:
            claude = report.spanned(index, since, made.TEN + 3600, lambda entry: entry["agent"] == "claude")
        self.assertEqual(([(row["agent"], row["output"]) for row in claude], read.call_count), ([("claude", 2)], 1))
        self.assertEqual(report.spanned(index, since, since + 60), [])                  # 10:24 to 10:25


class Cli(Used):
    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()), \
                mock.patch("time.time", return_value=NOW):
            code = report.main(["report.py", *args])
        return code, out.getvalue()

    def test_report_budget_csv_and_notice(self):
        code, out = self.run_cli("budget", "codex", "20")
        self.assertEqual((code, json.loads(out)), (0, {"codex": 20}))
        self.assertEqual(json.loads(self.run_cli("budget")[1]), {"codex": 20})
        agents = "--agents=" + json.dumps(AGENTS)
        code, out = self.run_cli("report", "7d", "codex", TIDEPOOL, agents, "--surface=#3b4252", "--text=#eceff4")
        found = json.loads(out)
        self.assertEqual((code, found["period"]["label"], found["summary"][0]["unit"]), (0, "7 days",
                                                                                         "spent in 7 days"))
        self.assertEqual(json.loads(self.run_cli("report", "month")[1])["summary"][0]["unit"], "API value")
        self.assertEqual(json.loads(self.run_cli("notice", agents)[1])["notices"][0]["key"], "codex:2026-11")
        self.assertEqual(self.run_cli("dismiss", "codex:2026-11"), (0, '{"ok": true}\n'))
        # and each agent's usage windows as read (usage.py's limits()): a chat on a plan says its own from 80%
        found = json.loads(self.run_cli("notice", agents)[1])
        self.assertEqual((found["notices"], [one["agent"] for one in found["limits"]]), ([], ["claude"]))
        self.assertEqual(set(found["limits"][0]) >= {"five_hour", "week"}, True)
        code, out = self.run_cli("csv", "7d", agents)
        self.assertEqual((code, out.split("\r\n")[0][:10]), (0, "day,agent,"))
        code, out = self.run_cli("files", "7d", "claude", SESSION, "")
        self.assertEqual((code, json.loads(out)["kept"]), (0, False))

    def test_what_it_cannot_take_is_refused_with_its_usage(self):
        for args in ((), ("report",), ("report", "year"), ("report", "7d", "gemini"), ("budget", "codex"),
                     ("budget", "codex", "fifty"), ("dismiss", "codex"), ("csv",), ("report", "7d", "--agents=["),
                     ("files", "7d", "claude"), ("files", "year", "claude", SESSION)):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args), (2, ""))

    def test_it_runs_alone_as_the_mod_runs_it(self):
        sys.path.insert(0, os.path.join(PACKAGE, "tools"))
        import build
        done = subprocess.run([sys.executable, "-c", build.runnable("report.py"), "budget"], capture_output=True,
                              text=True, env={**os.environ, "HOME": self.home}, timeout=60)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "{}\n", ""))
