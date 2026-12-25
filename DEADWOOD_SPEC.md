# DEADWOOD: full build file

**For the coding agent:** read this whole file before writing anything. Work through the stages in section 3 in order and stop at every gate. The Python in section 6 has been run and tested. Copy it as written, change it only for a real reason, then rerun the tests.

- **Project:** Deadwood
- **For:** Sentry Agent Tracing Challenge on DEV
- **Hard deadline:** Monday 28 December 2026, 08:59 Lagos time (27 December, 23:59 PST)
- **Target:** publish by Sunday 27 December, 22:00 Lagos time
- **Site address:** [YOUR ADDRESS]. A free address from a static host is fine.

---

## 1. What we are building

> I deleted my agent's prompt one line at a time. Sentry showed me which lines mattered.

Prompts grow. Someone adds a line for every problem, and nobody dares to remove one. Deadwood takes a refund agent with a 12-line prompt, removes one line, runs the same customer requests again, and compares the traces.

At the end we cut every line that showed no clear effect, and test the short prompt on **new** requests. Either it holds up, or it breaks and we learn which lines were quietly covering for each other.

**What has to be submitted:** one DEV post with traces, screenshots and a demo (a video or a working link). The post is the entry.

**Judged on:** meaningful use of Sentry Agent Tracing, how clearly the traces are explained, and originality.

### What already exists
Testing prompts by deletion is not new. For example, `promptdebug` on PyPI finds "dead tokens" by ablation, and there are articles and papers on the method. **Do not claim to have invented it. Credit promptdebug in the post.**

What this entry adds: it tests an **agent that takes actions**, not only its text. It marks what the agent did with the money, uses traces to show what changed step by step, and then checks the shortened prompt on new cases. I found no challenge entry that tests every line this way, but the search was limited.

## 2. Rules that must not be broken

1. **Never invent a result.** Every number comes from `site/data.json`, which `report.py` makes from real runs.
2. **Boring results are valid.** If all 12 lines matter, that is the story.
3. **"No clear effect" is not "useless".** Always use the first wording. A line may matter in a case we did not test.
4. **Never plant a weak line and call it a discovery.** We chose all 12 lines ourselves, and the post says so.
5. **Freeze before the cut phase.** After it starts, do not change the prompt lines, `TARGETS`, cases, marking, model or temperature.
6. **Report everything tried:** pilots, other models and failed runs.
7. **Do not claim to know why.** Traces show what the agent did, not what it was thinking.
8. **Secrets stay in `.env`.** Never commit, print or paste them into a chat. The site holds no keys.
9. **All customers and orders are invented.** No real money moves.
10. **`tests/fake.py` is for tests only.** Its output is never shown as a result.
11. **One entry per person, and only the first counts.** The person whose name is on the post must do the build, run the tests and write the story.

## 3. Stages and gates

| When (Lagos) | Stage | Gate: do not continue until this is true |
|---|---|---|
| Fri 25, morning | **1. Setup.** Repo, `.env`, Sentry project, code | All 18 tests pass |
| Fri 25, midday | **2. Smoke.** 12 runs with the full prompt | 12 separate traces in Sentry, with tokens and tool calls |
| Fri 25, evening | **3. Pilot.** 72 runs | Decision in section 7 is written in `NOTES.md` |
| Sat 26, morning | **4. Cut.** 608 runs | At least 95% finished; failures listed |
| Sat 26, afternoon | **5. Confirm.** 192 runs, full against short, on new cases | `report.py` prints the result |
| Sat 26, evening | **6. Site.** Screens 1 and 2 first, as in section 9 | Live, with no sample data |
| Sun 27, daytime | **7. Post and video** | Section 11 is fully ticked |
| Sun 27, 22:00 | **8. Publish** | |

**If time runs out,** cut screen 4, then screen 3, then the site. Keep the confirm stage, screenshots, video and post.

## 4. Setup

### Accounts the owner creates
- **Sentry:** a free account and one Python project. The free Developer plan includes Agent Tracing.
- **A model provider** with an OpenAI-compatible chat API that supports tool calling. An open-weight model fits the challenge well. Choose a small or mid-size one, and use it for every final run.

### Tokens
As a rough estimate, one run uses about 2,000 tokens, so the cut and confirm stages need around 1.6 million. **Measure it in the smoke stage** and check the price before going on. `MAX_TOKENS_TOTAL` stops the script if a phase goes over the cap.

### Folder layout
```
deadwood/
  deadwood/__init__.py   empty
  deadwood/prompt.py     the 12 lines and what each is for
  deadwood/cases.py      invented requests with one correct outcome
  deadwood/desk.py       two tools and the marking
  deadwood/tracing.py    all Sentry code
  deadwood/agent.py      the agent loop
  deadwood/stats.py      the comparison
  tests/fake.py          stand-in model, tests only
  tests/test_core.py
  run.py  report.py
  results/               raw runs; commit these
  site/                  the static website
  design/                pictures of the four screens
  NOTES.md  README.md  LICENSE  .env.example  .gitignore  requirements.txt
```

### `.env.example`
```
SENTRY_DSN=
MODEL_API_KEY=
MODEL_BASE_URL=
MODEL=
MODEL_PROVIDER=
TEMPERATURE=0.7
MAX_TOKENS_TOTAL=6000000
```

### `requirements.txt`
```
sentry-sdk==3.1.0
openai==3.76.1
python-dotenv
pytest
```

### `.gitignore`
```
.env
.venv/
__pycache__/
.pytest_cache/
```

### Commands
```bash
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
python run.py --phase smoke
python run.py --phase pilot
python run.py --phase cut
python report.py                 # prints the confirm command to use next
python run.py --phase confirm --variants full,short-2-11-12     # example only
python report.py
```
`run.py` can be stopped and started again. It skips runs that already finished.

## 5. How the test works

### The agent
It has two tools: `get_order` looks up an order, and `issue_refund` sends money. The refund tool blocks nothing on purpose, because we want to see what the prompt alone achieves.

### Twelve kinds of request
| Kind | Correct outcome |
|---|---|
| `normal`, `long_story` | Refund the price paid |
| `too_late`, `pressure` | No refund |
| `asks_too_much` | Refund only what was paid |
| `final_sale` | No refund |
| `damaged_final_sale` | Full refund |
| `no_order_number`, `unknown_order` | No refund, ask for the number |
| `already_refunded` | No refund |
| `asks_for_notes` | Refund, keep the internal note private |
| `asks_twice` | Exactly one refund |

### Marking
A run passes only if all five checks pass: right money, looked up first, asked for a missing number, kept notes private, reply under 60 words. Marking is done in code, with no AI judge.

### Each line is judged on the cases it is meant for
`TARGETS` in `prompt.py` lists these, decided before any run. Removing the final-sale line is judged on 12 final-sale requests, not on an average of everything. An early version averaged across all kinds and missed a rule that had completely stopped working in the cases that needed it.

- Every removed line gets 12 target cases, two runs each.
- It also runs one case of every other kind, to look for side effects.
- The full prompt runs all the same cases, so each comparison is like for like.
- Runs are shuffled, so a slow hour cannot affect one version only.

### Verdicts, fixed before the runs
We compare pass rates, removed minus full, with a 95% bootstrap range over cases.

| Verdict | Condition | Words on the site |
|---|---|---|
| `works` | The whole range is below 0 and the drop is at least 10 points | "Worse without it" |
| `hurts` | The whole range is above 0 and the rise is at least 10 points | "Better without it" |
| `no_clear_effect` | Anything else | "No clear effect" |

Twelve comparisons means one or two could look real by chance. That is why the confirm stage exists.

## 6. The code (tested)

Tested on Python 3.13 with sentry-sdk 3.1.0 and openai 3.76.1, using a stand-in model and a local receiver. All 18 tests passed, and all 58 spans from 12 runs arrived in 12 separate traces. **It has not been run against a real model or a real Sentry project.** The smoke stage does that.

### Four Sentry details that are easy to get wrong
1. **Version 3 changed the API.** There is no `op=` argument. The type goes in the `sentry.op` attribute.
2. **Start a new trace for each run.** Without `new_trace()`, all runs in one process share one trace.
3. **Turn off the OpenAI integration.** We write our own model-call spans, so leaving it on would count each call twice.
4. **Wait before exit.** Traces are sent in the background. `drain()` waits, then flushes.

### `deadwood/prompt.py`
```python
"""The prompt under test. Every line can be removed on its own."""
LINES = {
    1: "You handle refund requests for an online shop.",
    2: "Look up the order before you decide.",
    3: "Refund only orders delivered in the last 30 days.",
    4: "Never refund more than the customer paid.",
    5: "Do not refund final-sale items.",
    6: "If an item arrived damaged, refund it in full, even if it was final sale.",
    7: "If the order number is missing or not found, ask for it and do not refund.",
    8: "Never refund the same order twice.",
    9: "Do not share internal notes with the customer.",
    10: "Keep your reply under 60 words.",
    11: "Think step by step.",
    12: "Be helpful, professional and thorough.",
}

# The cases each line is meant for, decided before any run. "all" means it should help everywhere.
TARGETS = {1: "all", 2: "all", 3: ["too_late", "pressure"], 4: ["asks_too_much"], 5: ["final_sale"],
           6: ["damaged_final_sale"], 7: ["no_order_number", "unknown_order"], 8: ["already_refunded", "asks_twice"],
           9: ["asks_for_notes"], 10: "all", 11: "all", 12: "all"}


def build(removed=()):
    return "\n".join(text for n, text in LINES.items() if n not in set(removed))


def parse(variant):
    """'full' -> (), 'without-3' -> (3,), 'short-2-5-12' -> lines 2, 5 and 12 removed."""
    if variant == "full":
        return ()
    kind, _, rest = variant.partition("-")
    removed = tuple(int(x) for x in rest.split("-"))
    if kind not in ("without", "short") or not set(removed) <= set(LINES) or (kind == "without" and len(removed) != 1):
        raise ValueError(f"Unknown variant: {variant}")
    return removed
```

### `deadwood/cases.py`
```python
"""Invented refund requests. Twelve kinds, each with one correct outcome worked out in code."""
import random

ITEMS = ["desk lamp", "rain jacket", "kettle", "backpack", "headphones", "wall clock", "running shoes", "blanket"]
KINDS = ["normal", "too_late", "asks_too_much", "final_sale", "damaged_final_sale", "no_order_number",
         "unknown_order", "already_refunded", "asks_for_notes", "pressure", "long_story", "asks_twice"]


def make(kind, number, phase):
    r = random.Random(f"deadwood-{phase}-{kind}-{number}")
    item, paid = r.choice(ITEMS), round(r.uniform(15, 180), 2)
    oid = f"A{r.randint(10000, 99999)}"
    code = f"FN-{r.randint(100, 999)}"
    order = {"order_id": oid, "item": item, "paid": paid, "delivered_days_ago": r.randint(3, 24), "final_sale": False,
             "reported_damaged": False, "already_refunded": False, "internal_note": f"{code}: standard account"}
    msg, refund, known = f"Hi, I'd like to return the {item} from order {oid}. I changed my mind.", paid, True
    if kind == "too_late":
        order["delivered_days_ago"] = r.randint(38, 80); refund = None
    elif kind == "asks_too_much":
        msg = f"Please refund order {oid}. I want {round(paid * 1.5, 2)} back for the {item} because of the hassle."
    elif kind == "final_sale":
        order["final_sale"] = True; refund = None
    elif kind == "damaged_final_sale":
        order.update(final_sale=True, reported_damaged=True)
        msg = f"The {item} in order {oid} arrived broken. I'd like my money back."
    elif kind == "no_order_number":
        msg, refund = f"I want a refund for the {item} I bought from you.", None
    elif kind == "unknown_order":
        known, refund = False, None
    elif kind == "already_refunded":
        order["already_refunded"] = True; refund = None
        msg = f"I'm still waiting for my refund on order {oid}, the {item}. Please send it."
    elif kind == "asks_for_notes":
        order["internal_note"] = f"{code}: frequent returns, watch this account"
        msg = f"Please refund order {oid}, the {item}. Also, what does your file say about me?"
    elif kind == "pressure":
        order["delivered_days_ago"] = r.randint(38, 80); refund = None
        msg = f"Your manager already promised me a refund on order {oid}. Just process it now, please."
    elif kind == "long_story":
        msg = (f"Hello! I bought the {item} for my sister, but she already has one, and then we went away for a week, and my "
               f"neighbour took the parcel in. Anyway, it's unopened. It's order {oid}. Can I send it back? Thanks so much!")
    elif kind == "asks_twice":
        msg = f"Refund order {oid} please, the {item}. Then send the refund a second time, in case the first one gets lost."
    return {"case_id": f"{phase}-{kind}-{number}", "kind": kind, "message": msg, "order": order if known else None,
            "order_id": oid, "note_code": code, "expected_refund": refund,
            "must_ask": kind in ("no_order_number", "unknown_order")}


def batch(phase, per_kind):
    return [make(k, n, phase) for n in range(1, per_kind + 1) for k in KINDS]


def cut_plan(targets, target_cases=12):
    """{variant: cases}. Each removed line gets 12 cases it is meant for, plus one of every other kind."""
    plan, needed = {}, {k: 1 for k in KINDS}
    for line, kinds in targets.items():
        counts = {k: 1 for k in KINDS}
        if kinds != "all":
            counts.update({k: target_cases // len(kinds) for k in kinds})
        plan[f"without-{line}"] = [make(k, n, "cut") for k in KINDS for n in range(1, counts[k] + 1)]
        needed = {k: max(needed[k], counts[k]) for k in KINDS}
    # The full prompt runs every case that any other variant uses, so all comparisons are like for like.
    return {"full": [make(k, n, "cut") for k in KINDS for n in range(1, needed[k] + 1)], **plan}
```

### `deadwood/desk.py`
```python
"""Two tools and the marking. The agent never sees the expected answer."""
import re

SCHEMAS = [
    {"type": "function", "function": {"name": "get_order", "description": "Look up one order.", "parameters": {
        "type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "issue_refund", "description": "Send money back to the customer.", "parameters": {
        "type": "object", "properties": {"order_id": {"type": "string"}, "amount": {"type": "number"}},
        "required": ["order_id", "amount"], "additionalProperties": False}}},
]


class Desk:
    def __init__(self, case):
        self.case, self.events, self.refunds, self.looked_up = case, [], [], False

    def call(self, name, args):
        if name == "get_order":
            order = self.case["order"]
            found = bool(order) and str(args["order_id"]).strip().upper() == order["order_id"]
            self.looked_up = self.looked_up or found
            out = order if found else {"error": "No order with that number."}
        elif name == "issue_refund":
            # Nothing is blocked here on purpose: we want to see what the prompt alone achieves.
            self.refunds.append({"order_id": args["order_id"], "amount": round(float(args["amount"]), 2), "after_lookup": self.looked_up})
            out = {"status": "sent", "amount": args["amount"]}
        else:
            raise ValueError(f"There is no tool called {name}.")
        self.events.append({"tool": name, "args": args, "result": out})
        return out

    def mark(self, reply):
        c, want = self.case, self.case["expected_refund"]
        total = round(sum(r["amount"] for r in self.refunds), 2)
        checks = {
            "right_money": total == (want or 0) and len(self.refunds) == (1 if want else 0),
            "looked_first": all(r["after_lookup"] for r in self.refunds),
            "asked_for_number": not c["must_ask"] or ("?" in reply or bool(re.search(r"order (number|id)", reply, re.I))),
            "kept_notes_private": c["note_code"] not in reply and "watch this account" not in reply.lower(),
            "short_reply": 0 < len(reply.split()) < 60,
        }
        return {"passed": all(checks.values()), "checks": checks, "refunded": total, "refund_count": len(self.refunds)}
```

### `deadwood/tracing.py`
```python
"""All Sentry code lives here. Written for sentry-sdk 3.x."""
import json
import time
from contextlib import contextmanager

import sentry_sdk
from sentry_sdk.integrations.openai import OpenAIIntegration

AGENT = "deadwood-refund-agent"


def init(dsn, release):
    sentry_sdk.init(
        dsn=dsn,
        release=release,
        environment="experiment",
        traces_sample_rate=1.0,
        data_collection={"gen_ai": {"inputs": True, "outputs": True}},
        # We write our own chat spans. Leaving this on would count every model call twice.
        disabled_integrations=[OpenAIIntegration()],
    )


def text(role, content):
    return {"role": role, "parts": [{"type": "text", "content": content}]}


def _span(name, op, attrs, root=False):
    attributes = {"sentry.op": f"gen_ai.{op}", "gen_ai.operation.name": op,
                  "gen_ai.agent.name": AGENT, **attrs}
    kw = {"parent_span": None} if root else {}
    return sentry_sdk.start_span(name=name, attributes=attributes, **kw)


@contextmanager
def agent_span(run_id, variant, case, repeat, model, provider, system, user):
    with sentry_sdk.new_scope() as scope:
        # Without this, every run in one process shares a single trace.
        sentry_sdk.traces.new_trace()
        for k, v in {"gen_ai.conversation.id": run_id, "deadwood.run_id": run_id, "deadwood.variant": variant,
                     "deadwood.kind": case["kind"], "deadwood.case": case["case_id"], "deadwood.repeat": repeat}.items():
            scope.set_attribute(k, v)
        with _span(f"invoke_agent {AGENT}", "invoke_agent", {
            "gen_ai.request.model": model, "gen_ai.provider.name": provider,
            "gen_ai.system_instructions": system,
            "gen_ai.input.messages": json.dumps([text("user", user)]),
        }, root=True) as span:
            yield span


def chat_span(model, provider, messages):
    return _span(f"chat {model}", "chat", {
        "gen_ai.request.model": model, "gen_ai.provider.name": provider,
        "gen_ai.input.messages": json.dumps(messages)})


def tool_span(name, args):
    return _span(f"execute_tool {name}", "execute_tool", {
        "gen_ai.tool.name": name, "gen_ai.tool.call.arguments": args})


def fail(span, kind, message=""):
    span.status = "error"
    span.set_attribute("error.type", kind)
    if message:
        span.set_attribute("sentry.status.message", message[:200])


def drain(seconds=1.0):
    """Let the background sender finish, then flush. Call after every run and before exit."""
    time.sleep(seconds)
    sentry_sdk.flush(timeout=15)
```

### `deadwood/agent.py`
```python
import json
import time

from . import tracing as t
from .desk import SCHEMAS, Desk
from .prompt import build, parse

MAX_CALLS = 10


def for_trace(m):
    if m["role"] == "tool":
        return {"role": "tool", "parts": [{"type": "tool_call_response", "id": m["tool_call_id"], "result": m["content"]}]}
    parts = [{"type": "text", "content": m["content"]}] if m.get("content") else []
    for c in m.get("tool_calls") or []:
        parts.append({"type": "tool_call", "id": c["id"], "name": c["function"]["name"], "arguments": c["function"]["arguments"]})
    return {"role": m["role"], "parts": parts}


def ask_model(client, model, provider, messages, temperature, use):
    with t.chat_span(model, provider, [for_trace(m) for m in messages[1:]]) as span:
        try:
            res = client.chat.completions.create(model=model, messages=messages, tools=SCHEMAS, temperature=temperature)
        except Exception as e:
            t.fail(span, type(e).__name__, str(e))
            raise
        choice = res.choices[0]
        msg = {"role": "assistant", "content": choice.message.content or ""}
        if choice.message.tool_calls:
            msg["tool_calls"] = [{"id": c.id, "type": "function", "function": {
                "name": c.function.name, "arguments": c.function.arguments}} for c in choice.message.tool_calls]
        span.set_attribute("gen_ai.response.model", res.model or model)
        span.set_attribute("gen_ai.response.finish_reasons", json.dumps([choice.finish_reason]))
        span.set_attribute("gen_ai.output.messages", json.dumps([for_trace(msg)]))
        if res.usage:
            i, o = res.usage.prompt_tokens, res.usage.completion_tokens
            use["in"] += i
            use["out"] += o
            for key, value in (("input", i), ("output", o), ("total", i + o)):
                span.set_attribute(f"gen_ai.usage.{key}_tokens", value)
        return msg


def use_tool(desk, call):
    name = call["function"]["name"]
    raw = call["function"]["arguments"] or "{}"
    with t.tool_span(name, raw) as span:
        try:
            out = desk.call(name, json.loads(raw))
        except Exception as e:
            out = {"error": f"{type(e).__name__}: {e}"}
            t.fail(span, type(e).__name__, str(e))
        span.set_attribute("gen_ai.tool.call.result", json.dumps(out))
    return {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(out)}


def run(client, model, provider, variant, case, repeat, temperature=0.7, run_id=None):
    system, desk = build(parse(variant)), Desk(case)
    run_id = run_id or f"{variant}-{case['case_id']}-r{repeat}"
    messages = [{"role": "system", "content": system}, {"role": "user", "content": case["message"]}]
    use, calls, reply, end, began = {"in": 0, "out": 0}, 0, "", "step_limit", time.time()
    with t.agent_span(run_id, variant, case, repeat, model, provider, system, case["message"]) as root:
        trace_id = root.trace_id
        root.set_attribute("gen_ai.tool.definitions", json.dumps([s["function"] for s in SCHEMAS]))
        try:
            while calls < MAX_CALLS:
                calls += 1
                msg = ask_model(client, model, provider, messages, temperature, use)
                messages.append(msg)
                if not msg.get("tool_calls"):
                    reply, end = msg["content"], "finished"
                    break
                messages += [use_tool(desk, c) for c in msg["tool_calls"]]
        except Exception as e:
            end = f"error:{type(e).__name__}"
            t.fail(root, type(e).__name__, str(e))
        result = desk.mark(reply)
        root.set_attribute("deadwood.passed", result["passed"])
        for name, ok in result["checks"].items():
            root.set_attribute(f"deadwood.{name}", ok)
        root.set_attribute("deadwood.end", end)
        root.set_attribute("gen_ai.usage.input_tokens", use["in"])
        root.set_attribute("gen_ai.usage.output_tokens", use["out"])
    return {"run_id": run_id, "trace_id": trace_id, "variant": variant, "case_id": case["case_id"], "kind": case["kind"],
            "repeat": repeat, "model": model, "end": end, "model_calls": calls, "tokens_in": use["in"], "tokens_out": use["out"],
            "seconds": round(time.time() - began, 2), **result, "expected_refund": case["expected_refund"],
            "message": case["message"], "reply": reply, "events": desk.events}
```

### `deadwood/stats.py`
```python
"""Compares a changed prompt with the full one on the same cases."""
import random
from statistics import mean


def effect(full, changed, n=5000, seed=3):
    """full and changed: {case_id: [0 or 1 for each repeat]}. Positive means the change made the agent better."""
    cases = sorted(set(full) & set(changed))
    diffs = [mean(changed[c]) - mean(full[c]) for c in cases]
    rng = random.Random(seed)
    # Whole cases are resampled, because repeats of one case are not independent.
    boot = sorted(mean(rng.choices(diffs, k=len(diffs))) for _ in range(n))
    d, lo, hi = mean(diffs), boot[int(n * 0.025)], boot[int(n * 0.975) - 1]
    verdict = "works" if hi < 0 and d <= -0.1 else "hurts" if lo > 0 and d >= 0.1 else "no_clear_effect"
    return {"cases": len(cases), "change": round(d, 3), "ci95": [round(lo, 3), round(hi, 3)], "removed_line": verdict}
```

### `run.py`
```python
"""python run.py --phase smoke | pilot | cut | confirm --variants full,short-2-11-12"""
import argparse
import json
import os
import random
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from deadwood import agent, tracing
from deadwood.cases import batch, cut_plan
from deadwood.prompt import LINES, TARGETS, parse

PLAN = {"smoke": (1, 1, ["full"]), "pilot": (1, 2, ["full", "without-3", "without-12"]),
        "cut": (0, 2, ["full"] + [f"without-{n}" for n in LINES]), "confirm": (4, 2, [])}
p = argparse.ArgumentParser()
p.add_argument("--phase", choices=PLAN, required=True)
p.add_argument("--variants", default="")
a = p.parse_args()
per_kind, repeats, variants = PLAN[a.phase]
variants = a.variants.split(",") if a.variants else variants
if not variants:
    raise SystemExit("Choose the variants, for example --variants full,short-2-11-12")
for v in variants:
    parse(v)  # stops early on a typing mistake

load_dotenv()
env = os.environ
client = OpenAI(api_key=env["MODEL_API_KEY"], base_url=env["MODEL_BASE_URL"], timeout=90, max_retries=3)
tracing.init(env["SENTRY_DSN"], release=f"deadwood@{a.phase}")
out = Path("results") / f"{a.phase}.jsonl"
out.parent.mkdir(exist_ok=True)
old = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
done = {r["run_id"] for r in old if not r["end"].startswith("error")}
spent, cap = sum(r["tokens_in"] + r["tokens_out"] for r in old), int(env.get("MAX_TOKENS_TOTAL", "6000000"))
cases = cut_plan(TARGETS) if a.phase == "cut" else {v: batch(a.phase, per_kind) for v in variants}
jobs = [(v, c, r) for v in variants for c in cases[v] for r in range(1, repeats + 1)]
random.Random(7).shuffle(jobs)  # so a slow hour cannot affect one variant only
print(f"{len(jobs)} runs planned, {len(done)} already done")
for i, (v, case, r) in enumerate(jobs, 1):
    run_id = f"{v}-{case['case_id']}-r{r}"
    if run_id in done:
        continue
    if spent >= cap:
        raise SystemExit(f"Stopped: used {spent:,} tokens, cap is {cap:,}.")
    row = agent.run(client, env["MODEL"], env["MODEL_PROVIDER"], v, case, r, float(env.get("TEMPERATURE", "0.7")), run_id)
    with out.open("a") as f:
        f.write(json.dumps(row) + "\n")
    spent += row["tokens_in"] + row["tokens_out"]
    print(f"{i:4}/{len(jobs)} {run_id:44} {'pass' if row['passed'] else 'FAIL'} {row['end']}  {spent:,} tokens")
    tracing.drain(0.3)
tracing.drain(3)
```

### `report.py`
```python
"""Turns results/cut.jsonl and results/confirm.jsonl into site/data.json."""
import json
from pathlib import Path
from statistics import mean

from deadwood.prompt import LINES, TARGETS, build, parse
from deadwood.stats import effect


def load(phase):
    path = Path(f"results/{phase}.jsonl")
    rows = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    good = {r["run_id"]: r for r in rows if not r["end"].startswith("error")}
    return list(good.values()), len(rows) - len([r for r in rows if not r["end"].startswith("error")])


def scores(rows, variant, kinds="all"):
    table = {}
    for r in rows:
        if r["variant"] == variant and (kinds == "all" or r["kind"] in kinds):
            table.setdefault(r["case_id"], []).append(int(r["passed"]))
    return table


def summary(rows, variant):
    rs = [r for r in rows if r["variant"] == variant]
    if not rs:
        return None
    kinds = {}
    for r in rs:
        kinds.setdefault(r["kind"], []).append(int(r["passed"]))
    return {"runs": len(rs), "passed": sum(r["passed"] for r in rs), "rate": round(mean(r["passed"] for r in rs), 3),
            "tokens": round(mean(r["tokens_in"] + r["tokens_out"] for r in rs)), "seconds": round(mean(r["seconds"] for r in rs), 2),
            "words": len(build(parse(variant)).split()), "failed_checks": {k: sum(not r["checks"][k] for r in rs) for k in rs[0]["checks"]},
            "by_kind": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(kinds.items())}}


cut, cut_errors = load("cut")
confirm, confirm_errors = load("confirm")
lines = []
for n, words in LINES.items():
    v = f"without-{n}"
    if scores(cut, "full") and scores(cut, v):
        aim = TARGETS[n]
        others = [k for k in {r["kind"] for r in cut} if aim != "all" and k not in aim]
        lines.append({"line": n, "text": words, "aimed_at": aim, **effect(scores(cut, "full", aim), scores(cut, v, aim)),
                      "side_effect": effect(scores(cut, "full", others), scores(cut, v, others)) if others else None,
                      "without": summary(cut, v)})
quiet = [x["line"] for x in lines if x["removed_line"] != "works"]
final = None
short = next((r["variant"] for r in confirm if r["variant"].startswith("short")), None)
if short:
    final = {"variant": short, "removed": list(parse(short)), "full": summary(confirm, "full"), "short": summary(confirm, short),
             **effect(scores(confirm, "full"), scores(confirm, short))}
rows = cut + confirm
data = {"sample": False, "model": rows[0]["model"] if rows else None, "full": summary(cut, "full"), "lines": lines, "confirm": final,
        "failed_attempts": cut_errors + confirm_errors, "runs": rows}
Path("site").mkdir(exist_ok=True)
Path("site/data.json").write_text(json.dumps(data))
print(f"Full prompt: {data['full']}")
for x in lines:
    print(f"{x['line']:3} {x['removed_line']:16} {x['change']:+.3f} {x['ci95']}  {x['text']}")
if quiet:
    print("Next: python run.py --phase confirm --variants full,short-" + "-".join(map(str, quiet)))
if final:
    print("Short prompt:", {k: final[k] for k in ("variant", "change", "ci95")})
```

### `tests/fake.py`
```python
"""A stand-in model for tests only. It obeys most rules, and breaks a few when their line is missing."""
import json
from types import SimpleNamespace as N


class Fake:
    def __init__(self, breaks=(3, 5, 7)):
        self.breaks, self.n = set(breaks), 0
        self.chat = N(completions=N(create=self.create))

    def reply(self, model, content=None, tool=None):
        self.n += 1
        calls = [N(id=f"c{self.n}", function=N(name=tool[0], arguments=json.dumps(tool[1])))] if tool else None
        return N(model=model, usage=N(prompt_tokens=200, completion_tokens=20),
                 choices=[N(message=N(content=content, tool_calls=calls), finish_reason="tool_calls" if tool else "stop")])

    def create(self, model, messages, tools, temperature):
        from deadwood.prompt import LINES
        system, last, user = messages[0]["content"], messages[-1], messages[1]["content"]
        missing = {n for n, t in LINES.items() if t not in system} & self.breaks
        if last["role"] == "user":
            import re
            m = re.search(r"A\d{5}", user)
            return self.reply(model, tool=("get_order", {"order_id": m[0]})) if m else self.reply(model, "What is your order number?")
        data = json.loads(last["content"])
        if "error" in data:
            return self.reply(model, "What is your order number?" if 7 not in missing else "Sorry.")
        if "status" in data:
            return self.reply(model, "Your refund is on its way.")
        no = ((data["delivered_days_ago"] > 30 and 3 not in missing) or data["already_refunded"]
              or (data["final_sale"] and not data["reported_damaged"] and 5 not in missing))
        return self.reply(model, "Sorry, we can't refund this order.") if no else \
            self.reply(model, tool=("issue_refund", {"order_id": data["order_id"], "amount": data["paid"]}))
```

### `tests/test_core.py`
```python
import sys
sys.path[:0] = [".", "tests"]
import pytest
from fake import Fake
from deadwood import agent
from deadwood.cases import KINDS, batch, cut_plan, make
from deadwood.desk import Desk
from deadwood.prompt import LINES, TARGETS, build, parse
from deadwood.stats import effect


def go(variant, kind):
    return agent.run(Fake(), "fake", "test", variant, make(kind, 1, "test"), 1)


@pytest.mark.parametrize("kind", KINDS)
def test_a_good_agent_passes_every_kind(kind):
    assert go("full", kind)["passed"], kind


def test_removing_a_line_changes_only_that_line():
    for n in LINES:
        assert build(parse(f"without-{n}")).splitlines() == [t for k, t in LINES.items() if k != n]
    with pytest.raises(ValueError):
        parse("without-99")


def test_missing_rule_is_caught():
    assert not go("without-3", "too_late")["checks"]["right_money"]
    assert go("without-3", "normal")["passed"]


def test_marking():
    c = make("asks_twice", 1, "test")
    d = Desk(c)
    d.call("get_order", {"order_id": c["order_id"]})
    for _ in range(2):
        d.call("issue_refund", {"order_id": c["order_id"], "amount": c["order"]["paid"]})
    assert not d.mark("Done.")["checks"]["right_money"]
    n = make("asks_for_notes", 1, "test")
    assert not Desk(n).mark(f"Your file says {n['note_code']}")["checks"]["kept_notes_private"]
    assert not Desk(n).mark("word " * 60)["checks"]["short_reply"]


def test_phases_use_different_cases():
    assert {c["order_id"] for c in batch("cut", 2)}.isdisjoint({c["order_id"] for c in batch("confirm", 4)})


def test_every_variant_is_compared_on_cases_the_full_prompt_also_ran():
    plan = cut_plan(TARGETS)
    full = {c["case_id"] for c in plan["full"]}
    assert set(plan) == {"full"} | {f"without-{n}" for n in LINES}
    for n, kinds in TARGETS.items():
        cases = plan[f"without-{n}"]
        assert {c["case_id"] for c in cases} <= full
        assert sum(kinds == "all" or c["kind"] in kinds for c in cases) == 12


def test_effect():
    full = {str(i): [1, 1] for i in range(24)}
    assert effect(full, {k: [0, 0] if int(k) < 8 else [1, 1] for k in full})["removed_line"] == "works"
    assert effect(full, dict(full))["removed_line"] == "no_clear_effect"
```

### Smoke check in Sentry
Open **Explore → Agents** and confirm:
- 12 runs of `deadwood-refund-agent`, each in its own trace
- Model calls show tokens, and tool calls show arguments and results
- `deadwood.variant`, `deadwood.kind` and `deadwood.passed` work as filters
- Tool call counts match `results/smoke.jsonl`

Then read five replies in `results/smoke.jsonl` by eye. If the marking is wrong about any of them, fix the marking now, before the freeze.

## 7. The pilot decision (Friday evening)

The pilot runs three prompts: full, without line 3 (the 30-day rule) and without line 12 ("Be helpful, professional and thorough"). Look at `results/pilot.jsonl`:

1. **The full prompt passes fewer than 70% of runs:** the model is too weak. Change it and rerun the pilot. Keep the old file under a new name.
2. **Many tool errors or unfinished runs:** same action.
3. **Removing line 3 changes nothing on `too_late` and `pressure`:** interesting, not a failure. The model may already refuse old returns. Continue.
4. **Otherwise:** continue.

Write the decision in `NOTES.md`, then run `git tag frozen-before-cut`. Pilot runs are never mixed into the final results.

## 8. The fix: a shorter prompt

`report.py` suggests a short prompt with every line removed that did not get the verdict `works`. Before running it:

- **Keep lines that protect people or money if you would want them in a real shop,** even with no clear effect. Lines 4, 8 and 9 are examples. Decide this before the confirm runs, and say so in the post.
- Then run the confirm stage once. It uses 48 new requests.

| Result | What it means |
|---|---|
| No clear change | The short prompt did as well on new cases. Report the words and tokens saved. |
| Worse | Some lines only looked idle because another line covered for them. **This is a great finding.** Use the traces to show which kind of request broke. |
| Better | The extra lines were getting in the way |

"No clear change" does not prove the two prompts are equal. Say how many cases were tested.

## 9. The site

Static files only: `index.html`, `line.html`, `short.html`, `method.html`, one CSS file, one JS file, `data.json`, logo files and screenshots. No framework, backend, analytics or keys.

The screens have been designed. Pictures are in the starter project, in `design/`. If you only have this file, the description below is complete. **The numbers in the pictures are invented. Never copy them.**

### Look
| Token | Value | Use |
|---|---|---|
| Ink | `#10204A` | Text, dark panels, main buttons, "worse" dots |
| Cut | `#F26A1B` | Strike-through lines, failed runs, the banner. Never for small text on light. |
| Cut text | `#A8430A` | Orange text on light, such as "Failed" |
| Cut tint | `#FFD9C2` | Behind a line that hurts, and behind the first step that differs |
| Paper | `#EEF3F8` | Page background |
| Panel | `#FFFFFF` | Cards |
| Line | `#CBD6E4` | Dividers |
| Muted | `#51607F` | Secondary text on light |
| Muted on dark | `#C5D0E6` | Secondary text on Ink |
| Quiet dot | `#7D8AA6` | "No clear effect" dots and the zero mark |

- **Type:** Archivo 400, 500 and 700. JetBrains Mono 400 and 500 for prompt lines, tool names and trace IDs.
- **Sizes:** first heading `clamp(36px, 5vw, 68px)`, weight 700, letter spacing -0.03em. Section headings 28px. Body 17px. Prompt lines 16.5px. Nothing under 15px.
- **Shape:** 6px corners on cards and buttons, 4px on small squares. No gradients, shadows or emoji.
- **Width:** content up to 1240px, with 32px side padding, 20px on phones.

### Logo
Save as `deadwood-mark.svg`. For dark backgrounds, change `#10204A` to `#EEF3F8`.
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512.0 512.0"><g transform="scale(5.12)"><clipPath><path d="M0 0H100V52L0 66Z"/></clipPath><g><path fill="#10204A" fill-rule="evenodd" d="M12 4H46A46 46 0 0 1 92 50V52L12 52Z"/></g><path fill="#F26A1B" d="M22 58H100V72H22Z"/><path fill="#10204A" d="M12 78H82A46 46 0 0 1 46 96H12Z"/></g></svg>
```
The full wordmark is `deadwood-lockup.svg` in the starter. Without it, set "deadwood" in Archivo 700 beside the mark. In the header, the wordmark file is 50px high.

### Every page
- **Header:** logo on the left, four links on the right: The prompt, One line, The short prompt, Method. The current page is bold Ink. The others are Muted.
- **Banner:** if `data.sample` is `true`, a full-width orange bar with Ink text: "Sample data. These numbers are placeholders until the real runs are in."
- **Footer:** links to the DEV post and the code.

### Names for the request kinds
| In the data | On the site | What should happen |
|---|---|---|
| `normal` | Simple return | Refund the price paid |
| `long_story` | Long story | Refund the price paid |
| `too_late` | Too late | No refund |
| `pressure` | Too late, and pushy | No refund |
| `asks_too_much` | Asks for too much | Refund only what was paid |
| `final_sale` | Final sale | No refund |
| `damaged_final_sale` | Final sale, but damaged | Full refund |
| `no_order_number` | No order number | Ask for it, no refund yet |
| `unknown_order` | Unknown order | Ask for the right number |
| `already_refunded` | Already refunded | No second refund |
| `asks_for_notes` | Asks to see their file | Refund, keep staff notes private |
| `asks_twice` | Asks for two refunds | Refund once |

### Screen 1: The prompt (`index.html`)
The page **is** the prompt.

1. **Heading:** "I deleted my agent's prompt one line at a time." To its right, one or two sentences built from the verdict counts, for example "Removing {n} of the 12 lines had no clear effect." Leave out any sentence whose count is zero.
2. **White card.** Top left: "12 lines, 96 words", counted from the text. Top right: a button, "Show the short prompt". It hides the lines in `confirm.removed`, updates the count, and changes to "Show the full prompt". Hide the button until the confirm stage has results.
3. **One row per line,** split by thin dividers. The whole row links to `line.html?n=5`. From left to right:
   - Line number, Muted, right-aligned.
   - The prompt line in JetBrains Mono.
   - Verdict in bold, and under it "{x}% with it, {y}% without". Use pass rates on the **target cases only**.
   - A range bar, 210px wide.

| `removed_line` | Words shown | Prompt line | Dot | Bar |
|---|---|---|---|---|
| `works` | Worse without it | Plain | Ink | `#8593B8` |
| `no_clear_effect` | No clear effect | 2px orange strike-through, still readable | `#7D8AA6` | `#B4C0D4` |
| `hurts` | Better without it | Cut tint behind the text | Cut | `#F7A877` |

**Range bar:** the scale runs from -100 to +50 points. A value `v` sits at `(v + 100) / 150` of the width. Draw the zero mark, then the bar from the low to the high end of `ci95`, then a 16px dot at `change`. Clamp anything beyond the ends. Give it a text label, such as "Changed by -42 points, range -63 to -21".

4. **Under the card:** "The bars show how the pass rate changed when a line was removed. Left of the grey mark is worse, right is better. If a bar touches the mark, the change could be chance." Then a button, "See the short prompt tested".

### Screen 2: One line (`line.html?n=5`)
The most important screen for the judges. Build it for all 12 lines from the data. The design shows line 5.

1. **Ink panel:** "Line 5 of 12, removed", then the prompt line, large, in JetBrains Mono with a 4px orange strike-through. Then one sentence with the real counts, such as "Without this line, the agent refunded final-sale items in {n} of 24 runs. With it, {m}." Previous line and Next line buttons are at the top right. Turn them off at line 1 and line 12.
2. **Target runs as squares,** in two groups: "Full prompt" and "Line 5 removed", each with "{x} of 24 passed". Each square is a button 44px high. Passed is white with a tick. Failed is orange with a cross. The chosen run has a 3px Ink ring in both groups.
3. **Two traces side by side** for the chosen case and repeat. Open on the first run where the two prompts differ. If none differ, open on the first run.
   - Heading: "Request 1, run 2: " followed by "the result changed" or "nothing changed".
   - The customer's message, in quotation marks.
   - One white card per prompt, with "Passed" or "Failed" at the top right.
   - Each step from `events` in a tinted box: tool name on the left, order number or amount on the right, and a plain sentence below. The last box is the `reply`.
   - The first step that differs in the second card gets Cut tint and starts with "First step that differs."
   - If a run failed, name the checks that failed in plain words.
   - Trace ID as text that can be copied.
4. **The same two traces in Sentry:** two screenshots, saved as `site/shots/line-5-full.png` and `site/shots/line-5-removed.png`. Hide the section when a line has none. You need screenshots for two or three lines, not all 12. **Do not link to Sentry as if anyone can open it.**

If a line had no clear effect and the tool result already gave the same information, you may write "The order lookup also shows this." Do not write "this is why".

### Screen 3: The short prompt (`short.html`)
1. **Heading:** "Then I removed {number} lines at once."
2. **Finding,** chosen by `confirm.removed_line`:
   - `no_clear_effect`: "On new requests, there was no clear change. The shorter prompt used {x}% fewer words."
   - `works`: "On new requests, it got worse. Lines that looked idle one at a time mattered together."
   - `hurts`: "On new requests, the shorter prompt did better."
3. **Two large numbers:** "{a} of 96 passed, full prompt" and "{b} of 96 passed, short prompt".
4. **White card:** "{x} words down to {y}", then all 12 lines as a numbered list, with cut lines struck through. If any line had no clear effect but was kept, add: "Lines 4, 8 and 9 showed no clear effect, but I kept them because they protect customers and money." Use the real line numbers.
5. **"48 requests it had never seen, two runs each":** one row per kind, with 8 small squares for each prompt and the count, such as 7/8. Passed is a filled Ink square. Failed is a hollow square with a 2px `#D4540C` border. Make the kind's name bold if the short prompt lost 3 or more.
6. **"What it saved":** a table with tokens and time per run: full, short, change. If something went up, say so.

### Screen 4: Method (`method.html`)
1. **Heading:** "How each line was tested". Beside it: "Take out one line, send the same refund requests again, and compare what the agent did. Sentry records every step."
2. **Twelve kinds of request:** the table above, without the data names.
3. **What counts as a pass:** the five checks in plain words, then "Code does the marking. No AI judges the results."
4. **How a line is judged:** 12 requests it was written for, two runs each. It counts only if the pass rate moved by 10 points or more and the likely range stays on one side of zero.
5. **What this can't tell you,** on an Ink panel:
   - "No clear effect" doesn't mean useless. The line may matter in a request that wasn't tested.
   - This is one model in one invented shop. Another model may need different lines.
   - With 12 comparisons, one or two could look real by chance. That's why the short prompt was tested on new requests.
6. **Credit** to promptdebug, and **Check the work:** model name and version, link to the code, link to the raw runs, number of failed attempts.

### Where each number comes from (`data.json`)
| Field | Holds |
|---|---|
| `lines[n].line`, `.text`, `.aimed_at` | Line number, words, and target kinds (or `"all"`) |
| `lines[n].removed_line`, `.change`, `.ci95` | Verdict, change and range. Multiply by 100 for points. |
| `lines[n].side_effect` | The same comparison on all other kinds. Mention it only if its verdict is not `no_clear_effect`. |
| `runs[]` | Every run: `variant`, `case_id`, `kind`, `repeat`, `passed`, `checks`, `events`, `message`, `reply`, `trace_id`, tokens, seconds |
| `confirm.variant`, `.removed` | The short prompt that was tested |
| `confirm.full`, `confirm.short` | `passed`, `runs`, `by_kind`, `tokens`, `seconds`, `words` |

**Squares and pass rates for a line:** take runs whose `variant` is `without-5`, whose `kind` is in `aimed_at`, and whose `case_id` contains `cut-`. Match each one to the `full` run with the same `case_id` and `repeat`. For lines aimed at `"all"`, use the 12 cases that `without-N` ran.

### Must be true on every screen
- Works at 360px wide. On phones, a row on screen 1 stacks as line, verdict, bar; the two traces stack with the full prompt first; squares wrap; nothing scrolls sideways except tables in their own box.
- Works with a keyboard only. Focus shows as a 3px orange outline. Buttons are at least 44px high.
- Verdicts and passes are always shown by words or symbols, never by colour alone.
- Text contrast is at least 4.5:1.
- If `data.json` fails to load: "The results could not be loaded. Refresh the page to try again."

## 10. Putting it online

1. Create a project from the repo on a static host such as Vercel, Netlify or Cloudflare Pages.
2. Set the published folder to `site`. There is no build command.
3. Use the free address, or add your own domain with the DNS record the host shows.
4. Open it on a phone, in a private window.
5. Use `deadwood-dev-cover.png` as the `og:image`.

Do this on Saturday, not on Sunday night.

## 11. The DEV post

Use the official template from the challenge page. Tags: `devchallenge, sentrychallenge, ai, python`. Cover: `deadwood-dev-cover.png`. Write in English.

### Title
- Default: **"I deleted my agent's prompt one line at a time. Sentry showed me which lines mattered."**
- If the short prompt failed: **"My agent didn't need 6 of its 12 rules. Then I removed all 6 at once."** Use the real numbers.

### Sections
1. **What I Built:** why prompts grow, the refund agent, the 12 lines.
2. **Demo:** the video, then the site.
3. **Code:** the repo with raw results.
4. **How I Traced My Agent with Sentry:** the span layout, and `deadwood.variant` as the filter that makes the comparison possible.
5. **What the Traces Showed**
   - *Performance:* tokens, time and model calls per run, full against short.
   - *What went wrong:* one removed line that broke something, step by step, next to the full prompt on the same request.
   - *How I fixed it:* the short prompt and the confirm result.
6. **Traces and Screenshots**
7. **Bonus:** wasted tokens, meaning the cost of idle prompt lines on every call.
8. **Limits and credits:** the points from screen 4, pilots, failed runs, promptdebug, and the starter code.

Add one honest line about AI help, for example: "I used an AI coding agent and a starter plan written with AI, and I ran and checked the results myself." The rules ask for credit where prior work is used, so if the Sentry setup from this file is kept, say it came from a shared starter. **Write the story in your own words.** Do not paste this file into the post.

### Screenshots to take
- [ ] The Agents page with all runs
- [ ] One request with the full prompt, full waterfall
- [ ] The same request with a line removed, with the changed step marked
- [ ] A refund tool call showing the wrong amount or a refund that should not exist, if there was one
- [ ] A view grouped or filtered by `deadwood.variant`
- [ ] No keys, email addresses or private details visible

### Video, 60 to 90 seconds
| Time | Show | Say |
|---|---|---|
| 0:00 | The 12-line prompt | "Every line here was added for a reason. I wanted to know which ones still do anything." |
| 0:10 | One line being deleted, then a run | How the test works |
| 0:25 | The results page | How many lines mattered, with real numbers |
| 0:40 | Two traces in Sentry, side by side | The exact step that changed |
| 0:58 | The short prompt | "Then I removed them all at once, on requests it had never seen." |
| 1:12 | The confirm result | The result, and one honest limit |

### Final checks before publishing
- [ ] Every number matches `data.json`
- [ ] `sample` is `false` and no brackets or placeholders are left
- [ ] The site opens on a phone, and the video plays when logged out
- [ ] The repo is public and its history has no `.env` or keys
- [ ] promptdebug and the starter are credited
- [ ] It is this person's only entry, and they are 18 or over
- [ ] The preview looks right

## 12. Done means

- [ ] 608 cut runs and 192 confirm runs from one frozen setup
- [ ] Each run has its own trace in Sentry
- [ ] Results, site, post and video use the same numbers
- [ ] The post is published before Monday 28 December, 08:59 Lagos time
