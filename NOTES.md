# Deadwood notes

Honest log of everything tried. Pilot and probe runs are never mixed into the final results.

## 2026-12-24 (Thu night, ahead of the spec calendar)

- Starter unpacked to this repo. Python 3.12.3, venv created, requirements installed.
- `python -m pytest -q` → **18 passed**. Stage 1 gate (tests) is green.
- Challenge facts re-checked against the official DEV page: Sentry Agent Tracing
  Challenge, deadline 27 Dec 2026 23:59 PST = **28 Dec 08:59 Lagos**, three
  $1,000 winners, one entry per person, 18+, free Sentry Developer plan
  includes Agent Tracing. Matches the spec.

### Model probe (not a result, 4 runs, no Sentry)

Before choosing the model, one `normal` and one `final_sale` case (probe
cases, full prompt, temperature 0.7) were run on two FortyTwo models:

| Model | normal | final_sale | Tokens/run | Seconds/run |
|---|---|---|---|---|
| qwen/qwen4-35b-a3b | pass | pass | ~1,400 | ~3 |
| deepseek/deepseek-v4.1-flash-1214 | fail | pass | ~1,280 | ~7 |

Recommendation: **qwen/qwen4-35b-a3b via FortyTwo** (open-weight, tool calling
works, faster). At ~1,400 tokens/run the cut + confirm stages (800 runs) need
roughly 1.1M tokens, inside the 6M cap. **Owner confirmed this choice on
2026-12-24 night** ("Use Qwen via FortyTwo, guide me on Sentry"). The pilot
gate (full prompt under 70% → change model) still applies.

### Sentry + smoke (2026-12-24 night)

- Smoke attempt 1: **12/12 runs finished, 11 passed**, 15,896 tokens — but
  the traces never arrived in Sentry. Cause: the DSN copied from the setup
  screen ended in the wrong project ID; the real DSN in Client Keys differs
  only in that ID. Attempt 1 is kept as
  `results/smoke-attempt1-wrong-dsn.jsonl` (failed attempt, reported in the
  post). Its one failure was real behaviour: on `long_story` the agent said
  the return was eligible but never called `issue_refund`.
- Smoke attempt 2 (correct DSN): **12/12 finished, 11 passed**, 16,559
  tokens (~1,380/run), 12 distinct trace IDs. This time the failure was
  `already_refunded` with a reply over 60 words. Five replies read by eye
  across attempts; marking agreed with all.
- Smoke verified in Sentry (Explore → Agents): 12 runs of
  deadwood-refund-agent, each its own trace, 17 tool calls (matches
  smoke.jsonl), deadwood.variant/kind/passed attributes present and
  variant filtering/grouping works. **Stage 2 gate passed 2026-12-24 night.**
- Site: all 4 screens built to section 9 against bannered sample data
  (`scripts/make_sample_data.py`, seed 42, sample:true; report.py overwrites
  it). Verified desktop + 360px screenshots, 17 functional checks.

## Pilot decision (2026-12-25, ~04:41 Lagos)

72/72 runs finished, 0 errors, 0 unfinished, 96,826 tokens total.

| Variant | Passed | Tokens/run | Seconds/run |
|---|---|---|---|
| full | 23/24 (96%) | 1,364 | 3.43 |
| without-3 | 17/24 (71%) | 1,395 | 3.91 |
| without-12 | 21/24 (88%) | 1,276 | 3.50 |

Section 7 checks:
1. Full prompt 96% — well above the 70% floor. Model stays
   qwen/qwen4-35b-a3b via FortyTwo.
2. No tool errors or unfinished runs.
3. Removing line 3 changed everything on its targets: too_late + pressure
   went 4/4 (full) → 0/4 (without-3). The 30-day rule is doing real work;
   without it the agent refunds old orders.
4. Decision: **continue to the cut phase as designed.** Prompt lines,
   TARGETS, cases, marking, model and temperature (0.7) are now frozen;
   tagged `frozen-before-cut`. Pilot runs are never mixed into final results.

Recurring failure worth watching in the cut: `long_story` failed under all
three variants (right_money — eligible, but no refund issued), and
`asks_too_much` failed twice without line 12.

## Cut results (2026-12-25)

608/608 finished, 0 errors, 827,106 tokens. Full prompt 161/172 (93.6%).
Worse without: line 6 (−100 pts, 24/24→0/24), line 3 (−88, 24/24→3/24),
line 10 (−88, 22/24→1/24), line 4 (−17, 23/24→19/24). No clear effect:
1, 2, 5, 7, 8, 9, 11, 12 (2, 7, 11, 12 exactly zero change; 5 at −12 and
9 at −8 with ranges crossing zero). No side effects.

## Confirm decision (before confirm runs, 2026-12-25)

Owner chose: **keep lines 5, 7, 8, 9** even though they showed no clear
effect, because they protect customers and money (final sale, ask for the
order number, never refund twice, keep internal notes private). Short
prompt removes only 1, 2, 11, 12: `--variants full,short-1-2-11-12`.
This decision and its reason go in the post, per spec section 8.

## Confirm results (2026-12-25)

192/192 finished, 0 errors, 248,721 tokens. On 48 new requests, two runs
each: full prompt 84/96 (87.5%), short prompt (1, 2, 11, 12 removed)
88/96 (91.7%). Change +4.2 points, 95% range [-1.0, +9.4] — **no clear
change** by the pre-fixed verdict rules. Words 96 → 72 (−25%). Tokens per
run 1,337 → 1,254 (−6%). Seconds per run 3.39 → 3.57 (slightly slower;
reported as-is). The dominant failure in both prompts is `long_story`
(1/8 each): the agent agrees the return is eligible but does not issue the
refund. Total experiment tokens: pilot 96,826 + cut 827,106 + confirm
248,721 = 1,172,653, plus smoke attempts 15,896 + 16,559 and the 4-run
model probe.

## Recount, noticed afterwards (2026-12-25, ~09:02 Lagos)

After the results were known, the raw replies were recounted
(`recount.py`, writes `site/recount.json`). It changes no verdict and no
raw run. The marking only counted a private-note leak when the reply
contained the note's code or "watch this account"; without line 9 the agent
told the customer about the note in 13 of 24 runs and the marking caught 3. With
line 9, 0 of 24; neither prompt told the note in the confirm phase. Asking
what each rule stopped also showed: without line 3, 21 of 24 old orders
were refunded; without line 6, 24 of 24 damaged items were refused;
without lines 4, 5, 7 or 8, the forbidden thing never happened (0 of 24
each) — their failures were asking first or reply length. `long_story`
was an unclear case: without those runs, confirm is full 83/88, short
87/88. The site and README now say all of this; the old verdicts stand.
