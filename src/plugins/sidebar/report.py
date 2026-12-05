# Generated from core/report.py by tools/build.py: change it there, then run /usr/bin/python3 tools/build.py
"""What each account (usage.accounts()) used, for Usage's report in both clients, from tokens.py's index at prices.py's
prices: as API value on a plan, as spent with an API key, by day, model, project and chat; a month against its budget
(herdr-fold's BUDGET file), its pace, the chat's notice, the CSV. Usage (in JSON): main()'s."""
import io
import json
import os
import re
import sys
import time
from csv import writer

sys.dont_write_bytecode = True  # no __pycache__ beside the installed files
import prices  # noqa: E402
import statefile  # noqa: E402
import tokens  # noqa: E402
import usage  # noqa: E402
import words  # noqa: E402
from prices import money  # noqa: E402

PERIODS = {"today": (1, "Today"), "7d": (7, "7 days"), "30d": (30, "30 days"), "month": (0, None)}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
BUDGET = usage.SETTINGS         # each API-key account's monthly budget in dollars, and the notices dismissed
LARGEST = 1_000_000             # dollars a month a budget may be: more is a slip of the hand
API_KEY = "API key"             # the agents' list's word for an agent on an API key: its cost is spent
NEAR = 0.8                      # the share of a budget spent from which a chat says so
PACE_DAYS = 7                   # a month's days before its pace is told: two days say nothing of thirty
TITLE = 80                      # characters of a chat's title kept
MOST = 200                      # chats listed, the costliest first
NOTICE = re.compile(rf"({usage.KEY.pattern}):\d{{4}}-(0[1-9]|1[0-2])")    # a notice's key: its account and month
AMOUNT = re.compile(r"\$?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?")              # a budget as typed: 50, $50, 1,250.50
CHATS = ("herdr", "plugins", "herdr-fold.sidebar", "chat-index.json")  # the chat list's index in the state home
NAMES = ("herdr", "plugins", "herdr-fold.sessions-view", "names.json")  # the names given by hand
HEAD = ("day", "agent", "model", "chat", "space", "input", "cache_write_5m", "cache_write_1h", "cache_read",
        "output", "reasoning", "searches", "cost", "kind")
COLUMNS = {"chats": ["Chat", "Space", "Models", "Turns", "Tokens", "Cache", "Cost"],
           "models": ["Model", "Agent", "Input", "Cache write", "Cache read", "Output", "Cost"]}


# --- words

def whole(dollars, about=False):
    """DOLLARS to the nearest one, as a pace and a round budget are said: $46; ABOUT (a pace): ~$46."""
    return f"{prices.ABOUT if about else ''}${int(dollars + 0.5):,}"


def amount(dollars):
    return whole(dollars) if dollars == int(dollars) else money(dollars)


def text(value, limit=TITLE):
    """VALUE as one line of text, LIMIT characters of it: no control character, a new line as a space."""
    value = " ".join(value.split()) if isinstance(value, str) else ""
    return "".join(ch for ch in value if ch.isprintable())[:limit].strip()


# --- days

def midnight(at, days=0, months=0, first=False):
    """This machine's midnight before AT, DAYS days later; FIRST: of its month's first day, MONTHS months later."""
    now = time.localtime(at)
    return int(time.mktime((now.tm_year, now.tm_mon + months, 1 if first else now.tm_mday + days, 0, 0, 0, 0, 0, -1)))


def day(at):
    """AT's day here, as (2026-11-07, Nov 7)."""
    now = time.localtime(at)
    return f"{now.tm_year}-{now.tm_mon:02d}-{now.tm_mday:02d}", f"{MONTHS[now.tm_mon - 1][:3]} {now.tm_mday}"


def bounds(period, now):
    """PERIOD (PERIODS') at NOW as whole days of this machine's, today its last: {"id", "label", "from", "to"} in
    seconds since 1970, "to" not in it. ValueError for another word."""
    if period not in PERIODS:
        raise ValueError(f"not a period: {period!r}")
    days, label = PERIODS[period]
    return {"id": period, "label": label or MONTHS[time.localtime(now).tm_mon - 1],
            "from": midnight(now, 1 - days) if days else midnight(now, first=True), "to": midnight(now, 1)}


def days_of(since, until):
    """Each day's start from SINCE until UNTIL, a 23- or 25-hour one too."""
    found = [since]
    while midnight(found[-1], 1) < until:
        found.append(midnight(found[-1], 1))
    return found


# --- the budget

def kept(state):
    return statefile.read(os.path.join(state, BUDGET))


def sound(dollars):
    return prices.number(dollars) and 0.005 <= dollars <= LARGEST


def budget(state):
    """Each account's monthly budget in dollars, {key: dollars}, as kept in STATE (the default accounts' by their
    agent's key, another Claude one's as claude:<sha12>); an account with none is not in it."""
    return budget_of(kept(state))


def set_budget(state, account, dollars):
    """ACCOUNT's monthly budget set to DOLLARS (a number, or as typed: 50, $1,250.50), to the cent; None, "" or 0 takes
    it away. The budgets then. ValueError for what is no account's key or no amount up to LARGEST."""
    if not isinstance(account, str) or not usage.KEY.fullmatch(account):
        raise ValueError(f"not an account: {account!r}")
    if isinstance(dollars, str) and (not dollars.strip() or AMOUNT.fullmatch(dollars.strip())):
        dollars = float(dollars.strip().lstrip("$").replace(",", "") or 0)
    if dollars is not None and (not prices.number(dollars) or dollars and not sound(dollars)):
        raise ValueError(f"not a budget: {dollars!r}")
    cents = round(dollars, 2) if dollars else None
    cents = int(cents) if cents and cents == int(cents) else cents

    def change(was):
        made = {**budget_of(was), account: cents}
        return {**was, "budgets": {one: value for one, value in made.items() if value}}
    return statefile.update(os.path.join(state, BUDGET), change)["budgets"]


def budget_of(was):
    found = was.get("budgets")
    return {key: value for key, value in found.items() if usage.KEY.fullmatch(key) and sound(value)} \
        if isinstance(found, dict) else {}


def dismissed(state):
    """The notices dismissed, by their keys (an account's newest alone is kept)."""
    found = kept(state).get("dismissed")
    return [key for key in found if isinstance(key, str) and NOTICE.fullmatch(key)] if isinstance(found, list) else []


def dismiss(state, key):
    """The notice KEY (notice()'s: codex:2026-11) dismissed for its month. ValueError for what is no key."""
    if not isinstance(key, str) or not NOTICE.fullmatch(key):
        raise ValueError(f"not a notice: {key!r}")
    account = key.rsplit(":", 1)[0]
    statefile.update(os.path.join(state, BUDGET), lambda was: {**was, "dismissed": sorted(
        [one for one in dismissed(state) if one.rsplit(":", 1)[0] != account] + [key])})


def pace(spent, day, days):
    """What a month of DAYS days comes to at SPENT by its DAY-th day (that day counted whole)."""
    return spent / max(day, 1) * days


def notice(month, dismissed, now):
    """The chat's notice for MONTH (report()'s) at NOW, {"key", "agent", "text"}: from NEAR of its budget spent, or
    its pace past it; None for none, for a key among DISMISSED and for a month that is over."""
    if not month or not month.get("budget") or now >= month["to"]:
        return None
    key = f"{month['account']}:{month['id']}"
    paced = month.get("day", PACE_DAYS) >= PACE_DAYS
    if key in dismissed or month["today"] < NEAR * month["budget"] and (not paced or month["pace"] <= month["budget"]):
        return None
    pace_words = f" · on pace for {whole(month['pace'], True)} by {month['end']}" if paced else ""
    return {"key": key, "agent": month["agent"],
            "text": f"{month['name']} has spent {money(month['today'], True)} of {amount(month['budget'])} this "
                    f"month{pace_words}"}


# --- the report

def signed(agents, home):
    """HOME's accounts (usage.accounts()) in their order, {key: {"agent", "name", "own", "said", "plan"}}, each one's
    plan's word as AGENTS (the agents' list) tells it (usage.plan_told()), None where not told."""
    return {one["key"]: {**{name: one[name] for name in ("agent", "name", "own", "said")},
                         "plan": usage.plan_told(one, agents)} for one in usage.accounts(home)}


def said_as(account, told):
    """ACCOUNT with its plan, as a cell's key: Claude · Max plan, Codex · API key, Codex where it is not told."""
    name, plan = told[account]["name"], told[account]["plan"]
    return f"{name} · {plan}" if plan == API_KEY else f"{name} · {plan} plan" if plan else name


def titles(home, chats=None):
    """Each conversation's title by its session, as the chat list has it (its index: a rename, Claude's own title,
    else the first prompt) and a name given by hand over it."""
    state = os.path.join(home, ".local", "state")
    index = statefile.read(chats or os.path.join(state, *CHATS))
    found = {}
    for path, entry in usage.obj(index.get("files")).items():
        entry = usage.obj(entry)
        session = entry.get("id") if "id" in entry else os.path.basename(path)[:-len(".jsonl")]
        title = text(entry.get("custom")) or text(entry.get("ai")) or text(entry.get("prompt"))
        if isinstance(session, str) and title and not entry.get("helper"):
            found[session] = title
    for session, entry in statefile.read(os.path.join(state, *NAMES)).items():
        if isinstance(entry, dict) and not entry.get("given") and text(entry.get("name")):
            found[session] = text(entry["name"])
    return found


def summed(rows):
    """ROWS' sums: each kind of token, the messages, "tokens" (all of them), "cache" (the percent of the prompt read
    from the cache, None with no prompt), "cost" (None where no row has a price) and "unpriced" (a row has none)."""
    found = {kind: sum(row[kind] for row in rows) for kind in tokens.KINDS + ("messages",)}
    prompt = found["input"] + found["write_5m"] + found["write_1h"] + found["read"]
    costs = [row["cost"] for row in rows if row["cost"] is not None]
    return {**found, "tokens": prompt + found["output"], "cache": round(100 * found["read"] / prompt) if prompt
            else None, "cost": sum(costs) if costs else None, "unpriced": len(costs) < len(rows)}


def grouped(rows, key):
    found = {}
    for row in rows:
        found.setdefault(key(row), []).append(row)
    return found


def most_first(groups):
    """GROUPS ({key: rows}) as [(key, rows, sums)], the costliest first, then the one with the most tokens."""
    found = [(key, rows, summed(rows)) for key, rows in groups.items()]
    return sorted(found, key=lambda one: (-(one[2]["cost"] or 0), one[2]["cost"] is None, -one[2]["tokens"],
                                          str(one[0])))


def within(path, folder):
    return folder is None or path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def read(state, until, table, told, theme):
    """Every row of the index in STATE before UNTIL of an account TOLD knows, with its cost at TABLE, its model's name
    and color (on THEME's card), its day here and whether its account's cost is value or spent."""
    rows = sorted((row for row in tokens.rows(tokens.load(state), 0, until) if row["account"] in told),
                  key=lambda row: (row["hour"], row["model"]))
    seen, days = list(dict.fromkeys(row["model"] for row in rows)), {}
    colors = {model: prices.model_color(model, seen, *(theme or (None, None))) for model in seen}
    for row in rows:
        if row["hour"] not in days:
            days[row["hour"]] = day(row["hour"])[0]
        row.update(cost=prices.cost(row, prices.price_of(row["model"], table["models"])), day=days[row["hour"]],
                   name=words.model_name(row["model"]) or row["model"], color=colors[row["model"]],
                   kind="spent" if told[row["account"]]["plan"] == API_KEY else "value")
    return rows


def month_of(account, rows, told, budgets, now):
    """ACCOUNT's calendar month at NOW from its ROWS, against its budget: what was spent by each day's end, today's
    sum, the pace it is on, its words (a line, and its parts for both clients), its level (red once spent, yellow on
    pace past it) and, only then, the pace's line ("text", with the month in full, and its "narrow" form)."""
    since, until = midnight(now, first=True), midnight(now, months=1, first=True)
    starts = [start for start in days_of(since, until)]
    by_day = grouped([row for row in rows if row["cost"] is not None], lambda row: row["day"])
    spent, sum_ = [], 0
    for n, start in enumerate(start for start in starts if start <= now):
        sum_ += sum(row["cost"] for row in by_day.get(day(start)[0], []))
        spent.append([n + 1, sum_])
    limit, on, paced = budgets.get(account), pace(sum_, len(spent), len(starts)), len(spent) >= PACE_DAYS
    top = most_first(grouped(rows, lambda row: row["model"]))
    over = bool(limit) and max(on if paced else 0, sum_) > limit
    said = {"spent": money(sum_, True), "of": f"of {amount(limit)}" if limit else "",
            "pace": f"on pace for {whole(on, True)}" if paced else ""}
    end = time.localtime(until - 43200)
    return {"account": account, "agent": told[account]["agent"], "own": told[account]["own"],
            "name": told[account]["name"], "plan": told[account]["plan"], "folder": told[account]["said"],
            "key": said_as(account, told),
            "id": day(since)[0][:7],
            "label": MONTHS[time.localtime(since).tm_mon - 1], "budget": limit, "days": len(starts),
            "day": len(spent), "spent": spent, "today": sum_, "pace": on, "paced": paced, "over": over,
            "line": " · ".join(part for part in (f"{said['spent']} {said['of']}".strip(), said["pace"]) if part),
            "words": said, "level": ("bad" if sum_ >= limit else "warn" if over else "ok") if limit else None,
            "pace_line": {"text": f"{said['pace']} by {MONTHS[end.tm_mon - 1]} {end.tm_mday}",
                          "narrow": f"{said['pace']} by {day(until - 43200)[1]}"} if over else None,
            "end": day(until - 43200)[1], "from": since, "to": until, "color": top[0][1][0]["color"] if top else None}


def months_of(rows, told, budgets, now):
    """The month of each account on an API key among ROWS' (every folder's: a budget is the account's)."""
    since = midnight(now, first=True)
    mine = grouped([row for row in rows if row["hour"] >= since and row["kind"] == "spent"],
                   lambda row: row["account"])
    return [month_of(key, mine[key], told, budgets, now) for key in told if key in mine]


def cells(rows, told, span):
    """The summary row's cells for ROWS in SPAN (bounds()'s): each account's cost apart (a plan's never added to an API
    key's), as API value on a plan ("no charge on the plan" under it), as spent in the period with an API key; then
    the tokens and how much came from the cache."""
    found, period, order = [], "today" if span["id"] == "today" else "in " + (
        span["label"] if span["id"] == "month" else span["label"].lower()), list(told)
    for key, mine in grouped(sorted(rows, key=lambda row: order.index(row["account"])),
                             lambda row: row["account"]).items():
        sums, spent = summed(mine), mine[0]["kind"] == "spent"
        found.append({"key": said_as(key, told), "account": key, "agent": told[key]["agent"], "value": sums["cost"],
                      "text": "no price" if sums["cost"] is None else money(sums["cost"], True),
                      "unit": f"spent {period}" if spent else "API value",
                      "line": "" if spent or not told[key]["plan"] else "no charge on the plan"})
    sums = summed(rows)
    prompt = sums["tokens"] - sums["output"]
    return found + [{"key": "Tokens", "value": sums["tokens"], "text": words.tokens(sums["tokens"]),
                     "line": f"{words.percent(sums['read'] / prompt)} read from cache" if prompt else ""}]


def daily(rows, span):
    """ROWS by day and model for the chart: each day of SPAN with its models' costs in the legend's order, the legend
    (the costliest model first, its share of the whole) and the day that cost the most."""
    known = [row for row in rows if row["cost"] is not None]
    legend = [(name, mine[0], sums["cost"]) for name, mine, sums in most_first(grouped(known, lambda row: row["name"]))]
    whole_, by_day, found = sum(cost for _, _, cost in legend), grouped(known, lambda row: row["day"]), []
    for start in days_of(span["from"], span["to"]):
        iso, label = day(start)
        costs = {name: sum(row["cost"] for row in mine)
                 for name, mine in grouped(by_day.get(iso, []), lambda row: row["name"]).items()}
        found.append({"day": iso, "label": label, "total": sum(costs.values()) if costs else 0,
                      "models": [{"model": first["model"], "name": name, "color": first["color"], "cost": costs[name]}
                                 for name, first, _ in legend if name in costs]})
    top = max(found, key=lambda one: one["total"])
    return found, [{"model": first["model"], "name": name, "color": first["color"], "cost": cost,
                    "share": round(100 * cost / whole_) if whole_ else 0} for name, first, cost in legend], \
        {key: top[key] for key in ("day", "label", "total")} if top["total"] else None


def chat(key, rows, sums, named):
    """One chat's row: its title, space, models (the costliest first), turns (its own agent's answers), tokens, the
    percent read from the cache, its cost and what a turn cost."""
    own = sum(row["messages"] for row in rows if not row["sub"]) or sums["messages"]
    subs = sorted({row["sub"] for row in rows if row["sub"]})
    models = [{"name": name, "color": mine[0]["color"]}
              for name, mine, _ in most_first(grouped(rows, lambda row: row["name"]))]
    per_turn = sums["cost"] / own if sums["cost"] is not None and own else None
    tip = [f"{money(per_turn)} a turn"] if per_turn is not None else []
    return {"session": key[1], "agent": key[0], "folder": rows[0]["folder"],
            "title": named.get(key[1]) or (text(subs[0]) if subs and len(subs) == len({row["sub"] for row in rows})
                                           else "") or "Untitled",
            "space": text(os.path.basename(rows[0]["folder"].rstrip(os.sep))), "models": models, "turns": own,
            "tokens": sums["tokens"], "cache": sums["cache"], "cost": sums["cost"], "kind": rows[0]["kind"],
            "unpriced": sums["unpriced"], "per_turn": per_turn,
            "tip": " · ".join(tip + ([f"{words.percent(sums['read'] / (sums['tokens'] - sums['output']))} read from "
                                      "cache"] if sums["cache"] is not None else []))}


def model(key, rows, sums, told):
    return {"model": rows[0]["model"], "name": key[0], "color": rows[0]["color"], "agent": key[1],
            "input": sums["input"], "write": sums["write_5m"] + sums["write_1h"], "write_5m": sums["write_5m"],
            "write_1h": sums["write_1h"], "read": sums["read"], "output": sums["output"],
            "reasoning": sums["reasoning"], "cost": sums["cost"], "kind": rows[0]["kind"],
            "text": "no price" if sums["cost"] is None else money(sums["cost"])}


def label_of(row, told):
    """ROW's account as the Models table names it: Claude's subagents apart."""
    return told[row["account"]]["name"] + (" · subagents" if row["agent"] == "claude" and row["sub"] else "")


def gathered(state, home, period, account, folder, now, agents, table, theme):
    """What report() and csv() both start from: the period, HOME's accounts' words, the prices, every account's rows
    this month and before (ACCOUNT's alone), and the period's in FOLDER."""
    if account is not None and (not isinstance(account, str) or not usage.KEY.fullmatch(account)):
        raise ValueError(f"not an account: {account!r}")
    now = int(time.time() if now is None else now)
    span, told = bounds(period, now), signed(agents, home)
    table = table or prices.prices(state, now)
    rows = [row for row in read(state, span["to"], table, told, theme) if account in (None, row["account"])]
    return now, span, told, table, rows, [row for row in rows if row["hour"] >= span["from"]
                                          and within(row["folder"], folder)]


def report(state, home, period, account=None, folder=None, now=None, agents=None, table=None, theme=None,
           chats=None):
    """Usage's report for PERIOD at NOW, ACCOUNT's and FOLDER's alone where given: the summary, each day by model, the
    API-key accounts' months and budgets, the projects, chats, models, both clients' words. AGENTS: their plans; THEME:
    (card, text) for the colors. ValueError for another period or what is no account's key."""
    now, span, told, table, rows, inside = gathered(state, home, period, account, folder, now, agents, table, theme)
    budgets = budget(state)
    months = months_of(rows, told, budgets, now)
    days, legend, top = daily(inside, span)
    named, by_chat = titles(home, chats), grouped(inside, lambda row: (row["agent"], row["session"]))
    found = [chat(key, mine, sums, named) for key, mine, sums in most_first(by_chat)]
    as_of = time.strptime(table["as_of"], "%Y-%m-%d")
    as_of = f"{MONTHS[as_of.tm_mon - 1][:3]} {as_of.tm_mday}, {as_of.tm_year}"
    month, kinds = MONTHS[time.localtime(now).tm_mon - 1], {row["kind"] for row in inside}
    return {
        "period": span, "prices_as_of": as_of,
        "filters": {"periods": [{"id": id, "label": label or month} for id, (_, label) in PERIODS.items()],
                    "agents": [{"id": None, "label": "All agents"}]
                    + [{"id": key, "label": one["name"]} for key, one in told.items()], "spaces": "All spaces"},
        "summary": cells(inside, told, span),
        "budgets": [{"key": key, "name": one["name"], "budget": budgets.get(key)} for key, one in told.items()
                    if one["plan"] == API_KEY],
        "none": None if inside else "Nothing used in this period",
        "daily": days, "legend": legend, "top": top, "month": months[0] if months else None, "months": months,
        "projects": [{"folder": key, "name": text(os.path.basename(key.rstrip(os.sep))) or key, "cost": sums["cost"],
                      "tokens": sums["tokens"]}
                     for key, _, sums in most_first(grouped(inside, lambda row: row["folder"]))],
        "chats": found[:MOST], "more": max(0, len(found) - MOST),
        "models": [model(key, mine, sums, told) for key, mine, sums in most_first(grouped(
            inside, lambda row: (row["name"], label_of(row, told))))],
        "columns": COLUMNS, "csv_name": f"herdr-fold usage {day(span['from'])[0]} to {day(span['to'] - 43200)[0]}.csv",
        "words": {"daily": "Per day, by model", "month": f"{month}, against its budget", "projects": "By project",
                  "projects_note": "API value and spend combined" if len(kinds) > 1 else "spent" if kinds == {"spent"}
                  else "API value", "chats": "Chats", "chats_note": "by cost", "models": "Models",
                  "budget": "Budget…", "export": "Export CSV", "no_price": "no price",
                  "foot": f"{prices.ABOUT} estimated from token counts at Anthropic's and OpenAI's list prices "
                          f"({as_of}); on a plan, what the same use would cost on the API"}}


def notices(state, home, now=None, agents=None, table=None):
    """The chats' notices now: each API-key account's whose month asks for one and is not dismissed, of the app's own
    accounts alone (its chats run on them)."""
    now, _, told, _, rows, _ = gathered(state, home, "today", None, None, now, agents, table, None)
    found = (notice(month, dismissed(state), now) for month in months_of(rows, told, budget(state), now)
             if month["own"])
    return [one for one in found if one]


def csv(state, home, period, account=None, folder=None, now=None, agents=None, table=None, chats=None):
    """PERIOD's usage as CSV (HEAD's columns): a row for each day, account, model and conversation, its tokens by
    kind, its cost in dollars (empty with no price) and whether that is value or spent. A title that would start a
    formula in a spreadsheet is written after an apostrophe."""
    _, _, told, _, _, inside = gathered(state, home, period, account, folder, now, agents, table, None)
    named, out = titles(home, chats), io.StringIO()
    lines = writer(out)
    lines.writerow(HEAD)
    found = []
    for (iso, account, name, session), mine in grouped(
            inside, lambda row: (row["day"], row["account"], row["name"], row["session"])).items():
        sums, title = summed(mine), named.get(session) or "Untitled"
        found.append([iso, told[account]["name"], name, "'" + title if title[0] in "=+-@" else title,
                      text(os.path.basename(mine[0]["folder"].rstrip(os.sep))), sums["input"], sums["write_5m"],
                      sums["write_1h"], sums["read"], sums["output"], sums["reasoning"], sums["searches"],
                      "" if sums["cost"] is None else f"{sums['cost']:.6f}", mine[0]["kind"]])
    lines.writerows(sorted(found, key=lambda row: [str(cell) for cell in row[:4]]))
    return out.getvalue()


def main(argv):
    """herdr-fold's Herdr app mod runs this, answering in JSON: report PERIOD [ACCOUNT] [FOLDER] (--agents=JSON the
    agents' list, --surface=#hex --text=#hex the theme's card and text); budget [ACCOUNT DOLLARS]; notice
    [--agents=JSON]; dismiss KEY; csv PERIOD [ACCOUNT] [FOLDER] (as text)."""
    options = dict(arg[2:].split("=", 1) for arg in argv[2:] if arg.startswith("--") and "=" in arg)
    command, args = argv[1] if len(argv) > 1 else "", [arg for arg in argv[2:] if not arg.startswith("--")]
    state, home = statefile.folder(), os.path.expanduser("~")
    try:
        agents = json.loads(options["agents"]) if "agents" in options else None
        asked = {"account": args[1] if len(args) > 1 and args[1] else None,
                 "folder": args[2] if len(args) > 2 and args[2] else None, "agents": agents}
        if command == "report" and 1 <= len(args) <= 3:
            theme = (options.get("surface"), options.get("text"))
            print(json.dumps(report(state, home, args[0], theme=theme, **asked)))
        elif command == "csv" and 1 <= len(args) <= 3:
            sys.stdout.write(csv(state, home, args[0], **asked))
        elif command == "budget" and len(args) in (0, 2):
            print(json.dumps(set_budget(state, *args) if args else budget(state)))
        elif command == "notice" and not args:            # and each agent's usage windows: a plan's chat says them
            print(json.dumps({"notices": notices(state, home, agents=agents),
                              "limits": usage.limits(home, time.time())}))
        elif command == "dismiss" and len(args) == 1:
            dismiss(state, args[0])
            print(json.dumps({"ok": True}))
        else:
            raise ValueError("unknown command")
    except (ValueError, RecursionError):
        print("usage: report.py report PERIOD [ACCOUNT] [FOLDER] [--agents=JSON] [--surface=#hex --text=#hex] | "
              "budget [ACCOUNT DOLLARS] | notice [--agents=JSON] | dismiss KEY | csv PERIOD [ACCOUNT] [FOLDER]",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
