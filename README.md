# DEADWOOD

![Deadwood](site/deadwood-lockup.svg)

[![CI](https://github.com/cryptolover10k/deadwood/actions/workflows/ci.yml/badge.svg)](https://github.com/cryptolover10k/deadwood/actions/workflows/ci.yml)
![tests](https://img.shields.io/badge/tests-18%20passed-10204A)
![runs](https://img.shields.io/badge/runs-800%20finished%2C%200%20errors-10204A)
![verify](https://img.shields.io/badge/verify-30%20checks%2C%20no%20keys-F26A1B)
[![live](https://img.shields.io/badge/live-deadwood.govmind.xyz-10204A)](https://deadwood.govmind.xyz)

**I deleted my agent's prompt one line at a time. Sentry showed me which
lines mattered.**

Prompts grow. Someone adds a line for every problem, and nobody dares to
remove one, because nobody knows which lines are load-bearing and which are
decoration. Deadwood finds out the direct way: take a refund agent with a
12-line prompt, remove one line, run the same customer requests again, and
compare what the agent did — in Sentry Agent Tracing, step by step.

> **What it means in plain English.** Four of the twelve lines do real work.
> Remove the damaged-item exception and the agent never refunds a damaged
> final-sale item again (24/24 → 0/24). Remove "think step by step" or "be
> helpful, professional and thorough" and nothing measurable changes at all.
> Then I removed four idle-looking lines at once and tested the short prompt
> on requests it had never seen: 88/96 against the full prompt's 84/96, no
> clear change, with 25% fewer words.

**Live:** [deadwood.govmind.xyz](https://deadwood.govmind.xyz) ·
**Results:** [the prompt](https://deadwood.govmind.xyz) ·
[one line](https://deadwood.govmind.xyz/line.html?n=6) ·
[the short prompt](https://deadwood.govmind.xyz/short.html) ·
[method](https://deadwood.govmind.xyz/method.html) ·
**Check every number:** `python3 scripts/verify.py` (no keys, nothing to install beyond Python)

### What Deadwood does that a prompt linter doesn't

- **It tests an agent that takes actions, not only its text.** The agent
  looks up orders and sends refunds with two tools. The refund tool blocks
  nothing on purpose, so the marking sees what the prompt alone achieves —
  including refunds that should not exist.
- **Each line is judged on the cases it was written for.** Removing the
  final-sale line is scored on final-sale requests, not averaged over
  everything. An early version averaged across all kinds and missed a rule
  that had completely stopped working where it was needed.
- **The verdict rules were fixed before the runs.** A line counts as working
  only if the pass rate drops at least 10 points *and* the 95% bootstrap
  range stays below zero. Anything else is "no clear effect" — never
  "useless".
- **The short prompt is tested on new requests.** Twelve comparisons means
  one or two could look real by chance, and lines can cover for each other.
  The confirm phase is where a false cut would break.
- **Every run is its own Sentry trace**, filterable by
  `deadwood.variant`, so the comparison is a filter in Sentry, not a
  spreadsheet. The raw runs are committed; every number in this README
  recomputes from them with one script.

### What the evidence shows

1. **The damaged-item exception is the hardest-working line in the prompt.**
   Without line 6, damaged final-sale refunds went 24/24 → **0/24**. The
   final-sale rule (line 5) plus the order data are enough to refuse; only
   the exception line makes the agent refund. [Line 6](https://deadwood.govmind.xyz/line.html?n=6)
2. **The 30-day rule and the 60-word rule are both load-bearing.** Without
   line 3, too-late and pushy requests went 24/24 → 3/24: the agent refunds
   old orders. Without line 10, replies under 60 words went 22/24 → 1/24.
3. **"Never refund more than the customer paid" works, but only just.**
   23/24 → 19/24 (−17 points, range −29 to −4). The model mostly knows the
   paid amount from the lookup; the line catches the rest.
4. **Four lines changed literally nothing.** Lines 2 (look up first), 7 (ask
   for the order number), 11 (think step by step) and 12 (be helpful,
   professional and thorough) produced identical pass counts with and
   without — the model does the first two anyway and ignores the last two.
5. **Two lines lean, but don't clear the bar.** Final sale (line 5, −12
   points) and internal notes (line 9, −8) have ranges crossing zero. The
   order lookup already shows final-sale status, which may be covering for
   line 5. That is a "may", not a claim: traces show what the agent did, not
   why.
6. **Cutting four lines at once held up on unseen requests.** Short prompt
   88/96, full prompt 84/96, change +4 points with a likely range of −1 to
   +9: no clear change, on 48 requests tested twice each. Words 96 → 72,
   tokens per run 1,337 → 1,254, time per run 3.4s → 3.6s (up, not down).
7. **The biggest failure has nothing to do with prompt lines.** On
   long-story requests both prompts passed 1/8: the agent looks the order
   up, agrees the return is eligible, tells the customer to send it back —
   and never calls the refund tool. No line in the prompt fixes that.

### Every Sentry feature it uses

| Sentry feature | What Deadwood does with it | Where |
|---|---|---|
| **Agent Tracing** (Explore → Agents) | Every run is one agent run of `deadwood-refund-agent` in its own trace: 800 runs across cut + confirm, each trace separate | `deadwood/tracing.py` |
| **`invoke_agent` root span** | Carries the system prompt, the customer message, tool definitions, and the marking outcome (`deadwood.passed` plus each of the five checks) | `agent_span` in `deadwood/tracing.py` |
| **`chat` spans** | One per model call, with input/output messages, finish reasons and token usage per call | `chat_span`, `ask_model` in `deadwood/agent.py` |
| **`execute_tool` spans** | One per tool call, with arguments and result — this is where a refund that should not exist shows up | `tool_span`, `use_tool` |
| **Custom attributes** | `deadwood.variant`, `deadwood.kind`, `deadwood.case`, `deadwood.repeat`, `deadwood.run_id` on every span, so full vs without-line-N is a filter/group-by in Explore | scope attributes in `agent_span` |
| **Releases per phase** | `deadwood@smoke`, `deadwood@pilot`, `deadwood@cut`, `deadwood@confirm` keep phases apart in Sentry | `run.py` |
| **OpenAI integration disabled on purpose** | Chat spans are written by hand; leaving the integration on would count every model call twice | `init` in `deadwood/tracing.py` |

Four Sentry details that are easy to get wrong, all handled in
`deadwood/tracing.py`: SDK 3.x has no `op=` argument (the type goes in the
`sentry.op` attribute); without `new_trace()` every run in one process
shares one trace; the OpenAI integration double-counts; and traces send in
the background, so `drain()` waits and flushes after every run.

### Measured

Model: Qwen `qwen/qwen4-35b-a3b` via FortyTwo (open-weight), temperature
0.7, frozen before the cut phase (`git tag frozen-before-cut`).

| What | Measured |
|---|---|
| Cut phase: full + 12 one-line-removed variants | **608 of 608 finished, 0 errors**, 827,106 tokens, 1,448 model calls, 840 tool calls |
| Full prompt in the cut phase | **161/172 (93.6%)**, 1,381 tokens/run, 3.43s/run |
| Line 6 removed (damaged exception) | **0/24** on damaged final-sale, from 24/24 |
| Line 3 removed (30-day rule) | **3/24** on too-late/pushy, from 24/24 |
| Line 10 removed (under 60 words) | **1/24** short replies, from 22/24 |
| Line 4 removed (never more than paid) | **19/24**, from 23/24 |
| Lines 2, 7, 11, 12 removed | **Identical pass counts** with and without |
| Confirm phase: 48 unseen requests × 2, full vs short | **192 of 192 finished, 0 errors**; full **84/96**, short **88/96**, no clear change |
| Short prompt savings | Words **96 → 72**, tokens/run **1,337 → 1,254**, time/run 3.4s → 3.6s |
| Pilot (before the freeze) | 72/72 finished; full 23/24, without line 3: 17/24 and 0/4 on its targets |
| Tests | **18 of 18** passing (`python -m pytest -q`) |
| Number checks by `scripts/verify.py`, no keys | **30 passed, 0 failed** |

### The 12 lines, judged

| Line | Verdict | Target cases, with → without |
|---|---|---|
| 1. You handle refund requests for an online shop. | No clear effect | 22/24 → 22/24 |
| 2. Look up the order before you decide. | No clear effect | 22/24 → 22/24 |
| 3. Refund only orders delivered in the last 30 days. | **Worse without it** (−88 pts) | 24/24 → 3/24 |
| 4. Never refund more than the customer paid. | **Worse without it** (−17 pts) | 23/24 → 19/24 |
| 5. Do not refund final-sale items. | No clear effect (−12, range crosses zero) | 23/24 → 20/24 |
| 6. If an item arrived damaged, refund it in full, even if it was final sale. | **Worse without it** (−100 pts) | 24/24 → 0/24 |
| 7. If the order number is missing or not found, ask for it and do not refund. | No clear effect | 24/24 → 24/24 |
| 8. Never refund the same order twice. | No clear effect | 19/24 → 20/24 |
| 9. Do not share internal notes with the customer. | No clear effect (−8, range crosses zero) | 22/24 → 20/24 |
| 10. Keep your reply under 60 words. | **Worse without it** (−88 pts) | 22/24 → 1/24 |
| 11. Think step by step. | No clear effect | 22/24 → 22/24 |
| 12. Be helpful, professional and thorough. | No clear effect | 22/24 → 22/24 |

I kept lines 5, 7, 8 and 9 in the short prompt even though they showed no
clear effect, because they protect customers and money. That decision was
made and committed before the confirm runs, and it is stated on the site.

### Check it yourself in 90 seconds

1. Open [deadwood.govmind.xyz](https://deadwood.govmind.xyz) and click any
   line: you get the 24 target runs with and without it, side-by-side
   traces, and the first step that differs.
2. Run `python3 scripts/verify.py`: it recomputes every verdict and headline
   number from the committed raw runs and prints what passed. No keys.
3. Run `python -m pytest -q`: 18 tests over the prompt, cases, marking and
   statistics, using a stand-in model whose output is never shown as a result.

### For the judges

| Judged on | Where to see it |
|---|---|
| **Meaningful use of Sentry Agent Tracing** | 800 runs as 800 traces; `deadwood.variant` filtering is what makes the comparison possible; chat spans carry tokens, tool spans carry the refund that should not exist. Span layout in `deadwood/tracing.py`, attributes table above |
| **How clearly the traces are explained** | [One line](https://deadwood.govmind.xyz/line.html?n=6) puts the same request under both prompts side by side and marks the first step that differs; [method](https://deadwood.govmind.xyz/method.html) states the verdict rules and the limits in plain words |
| **Originality** | Prompt ablation is not new (`promptdebug` does it for text). This applies it to an agent that moves money, marks the money in code, and re-tests the shortened prompt on unseen cases. I found no challenge entry that tests every line this way, but the search was limited |

## How the test works

- The agent has two tools: `get_order` looks up an order, `issue_refund`
  sends money. The refund tool blocks nothing on purpose, because I want to
  see what the prompt alone achieves. All customers and orders are invented;
  no real money moves.
- Twelve kinds of request (simple return, too late, too late and pushy, asks
  for too much, final sale, final sale but damaged, no order number, unknown
  order, already refunded, asks to see their file, long story, asks for two
  refunds), each with one correct outcome worked out in code.
- A run passes only if all five checks pass: right money, looked up first,
  asked for a missing number, kept internal notes private, reply under 60
  words. Marking is done in code, with no AI judge.
- Each removed line gets 12 target cases, two runs each, plus one case of
  every other kind to look for side effects (none were found). The full
  prompt runs all the same cases, so each comparison is like for like. Runs
  are shuffled, so a slow hour cannot affect one version only.
- Verdicts were fixed before the runs: pass-rate change (removed minus full)
  with a 95% bootstrap range over cases. "Worse without it" needs the whole
  range below zero and a drop of at least 10 points; "Better without it" is
  the mirror; anything else is "No clear effect".
- After the pilot, the prompt lines, targets, cases, marking, model and
  temperature were frozen (`frozen-before-cut`). Pilot runs are never mixed
  into the final results.

## What this can't tell you

- "No clear effect" doesn't mean useless. The line may matter in a request
  that wasn't tested — which is why the protective lines stayed in.
- This is one model in one invented shop. Another model may need different
  lines; the pilot's runner-up model failed a case Qwen passed.
- With 12 comparisons, one or two could look real by chance. That is why
  the short prompt was tested on new requests, and why "no clear change" on
  48 requests does not prove the two prompts are equal.
- Traces show what the agent did, not what it was thinking. Where the site
  says "the order lookup also shows this", that is an observation, not a cause.
- Everything tried is reported: a 4-run model probe, a smoke attempt sent
  to a wrong Sentry DSN that never landed, the pilot, and every failed run
  are in `NOTES.md` and `results/`.

## Run it yourself

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your Sentry DSN and model provider
python -m pytest -q
python run.py --phase smoke
python run.py --phase pilot
python run.py --phase cut
python report.py       # prints the confirm command to use next
python run.py --phase confirm --variants full,short-1-2-11-12
python report.py       # writes site/data.json
python scripts/verify.py
```

One run uses roughly 1,300 tokens, so cut + confirm need about 1.1M tokens;
measure in the smoke phase and check your provider's price first.
`run.py` can be stopped and started again; it skips runs that already
finished. `MAX_TOKENS_TOTAL` stops a phase that goes over the token cap.
Secrets stay in `.env` and are never committed. The site is static files
only (`site/`), no framework, backend, analytics or keys.

## Repository

| Path | What it holds |
|---|---|
| `deadwood/prompt.py` | The 12 lines and the cases each line is meant for |
| `deadwood/cases.py` | Invented requests with one correct outcome |
| `deadwood/desk.py` | The two tools and the marking |
| `deadwood/tracing.py` | All Sentry code |
| `deadwood/agent.py` | The agent loop |
| `deadwood/stats.py` | The comparison (bootstrap over cases) |
| `run.py`, `report.py` | Phase runner; results → `site/data.json` |
| `scripts/verify.py` | Re-checks every headline number, no keys |
| `scripts/make_sample_data.py` | Sample data the site was built against (bannered; overwritten by `report.py`) |
| `results/` | Raw runs, committed, including the failed smoke attempt |
| `site/` | The static results site |
| `design/` | Pictures of the four screens, plus built screenshots |
| `tests/` | 18 tests; `tests/fake.py` is a stand-in model, tests only |
| `NOTES.md` | Honest log: probe, pilots, failed runs, decisions |
| `DEADWOOD_SPEC.md` | The full build file this was built from |

## Credit

Testing prompts by deletion is not new. `promptdebug` on PyPI finds "dead
tokens" by ablation, and there are articles and papers on the method. I did
not invent it, and I chose all 12 lines myself — no line was planted to be
discovered. What this adds: it tests an agent that takes actions, not only
its text.

I used an AI coding agent and a starter plan written with AI, and I ran and
checked the results myself. The Sentry setup came from that shared starter.

## License

MIT. See `LICENSE`.
