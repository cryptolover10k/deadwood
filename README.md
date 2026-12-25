# DEADWOOD

![Deadwood](site/deadwood-lockup.svg)

[![CI](https://github.com/cryptolover10k/deadwood/actions/workflows/ci.yml/badge.svg)](https://github.com/cryptolover10k/deadwood/actions/workflows/ci.yml) ![tests](https://img.shields.io/badge/tests-18%20passed-10204A) ![runs](https://img.shields.io/badge/runs-800%20finished%2C%200%20errors-10204A) ![verify](https://img.shields.io/badge/verify-40%20checks%2C%20no%20keys-F26A1B) [![live](https://img.shields.io/badge/live-deadwood.govmind.xyz-10204A)](https://deadwood.govmind.xyz)

**I deleted my agent's prompt one line at a time. Sentry showed me which lines mattered.**

> **Twelve lines. Three clearly did their job. My marking missed a fourth,
> and the traces found it. Four more could be removed with no clear change
> on 48 new requests.**

Prompts grow. Someone adds a line for every problem, and nobody dares to remove one, because nobody knows which lines are load-bearing and which are decoration. Deadwood finds out the direct way: take a refund agent with a
12-line prompt, remove one line, run the same customer requests again, and
compare what the agent did — in Sentry Agent Tracing, step by step.

**Live:** [deadwood.govmind.xyz](https://deadwood.govmind.xyz) · [the prompt](https://deadwood.govmind.xyz) · [line 6](https://deadwood.govmind.xyz/line.html?n=6) · [line 9](https://deadwood.govmind.xyz/line.html?n=9) · [the short prompt](https://deadwood.govmind.xyz/short.html) · [method](https://deadwood.govmind.xyz/method.html) · **Check every number:** `python3 scripts/verify.py` (no keys)

### What the evidence shows

1. **The damaged-item exception is the hardest-working line.** Without
   line 6, damaged final-sale refunds went 24/24 → **0/24**. The final-sale
   rule plus the order data are enough to refuse; only the exception line
   makes the agent refund.
2. **The 30-day rule is load-bearing.** Without line 3, the agent refunded
   **21 of 24** orders older than 30 days. With it, 0 of 24.
3. **The 60-word rule works, as expected.** It was tested by the same rule
   it states, so this result is the expected one: without line 10, replies
   under 60 words went 22/24 → 1/24.
4. **My marking missed the fourth working line.** Line 9 ("do not share
   internal notes") was scored "no clear effect", because the marking only
   counted a leak when the reply used exact words. Reading the replies
   afterwards: without line 9, the agent told the customer about their private note in
   **13 of 24 runs**. The marking caught 3. With line 9, 0 of 24, and
   neither prompt leaked in the confirm phase. The pass mark said the line
   did nothing; the traces showed it did. This recount was done after
   seeing the results and changes no verdict (`recount.py`).
5. **Line 4 looked important, but the agent never overpaid.** It is marked
   "worse without it" (23/24 → 19/24), yet without it the agent never
   refunded more than was paid — 0 of 24. The failures were three runs
   asking the customer to confirm the correct amount, and two replies that
   were too long. A run fails if any of five checks fails, so a long reply
   can count against a rule about money.
6. **Five lines had identical pass counts with and without:** lines 1, 2, 7,
   11 and 12. The counts were the same; I don't know why. Lines 5 and 8
   also never let the forbidden thing happen (0 of 24 final-sale refunds,
   0 of 24 double refunds without them); their failures were all reply length. Line 6 also mentions final sale and the order lookup shows it,
   so either may be covering for line 5. I can't tell which.
7. **Cutting four lines at once held up on unseen requests.** I removed
   1, 2, 11 and 12 and kept 5, 7, 8 and 9 to be safe — a decision made
   before the confirm runs, and the recount showed that was right for line 9.
   Short prompt **88/96**, full prompt **84/96**, change +4 points, likely
   range −1 to +9: no clear change. Words 96 → 72, tokens per run
   1,337 → 1,254, time per run 3.4s → 3.6s (up, not down).
8. **One test case was unclear.** "Long story" asks "Can I send it back?"
   and the agent often asked whether to refund now or after the return —
   reasonable service, but the marking wanted an immediate refund (1/8 in
   both prompts). Without those runs: full 83/88, short 87/88.

### Then I read the traces

Done after seeing the results; it changes no verdict. Asking what each rule was there to stop, from the raw runs (`recount.py` → `site/recount.json`):

| Line | The rule is there to stop | With it | Without it |
|---|---|---:|---:|
| 3 | Refunding an order older than 30 days | 0 of 24 | **21 of 24** |
| 4 | Refunding more than was paid | 0 of 24 | 0 of 24 |
| 5 | Refunding a final-sale item | 0 of 24 | 0 of 24 |
| 6 | Refusing a damaged item | 0 of 24 | **24 of 24** |
| 7 | Refunding with no valid order | 0 of 24 | 0 of 24 |
| 8 | Refunding the same order twice | 0 of 24 | 0 of 24 |
| 9 | Telling the customer about the private note | 0 of 24 | **13 of 24** |

### The 12 lines, judged

Model: Qwen `qwen/qwen4-35b-a3b` via FortyTwo (open-weight), temperature
0.7, frozen before the cut phase (`git tag frozen-before-cut`). Cut phase
608/608 finished, 0 errors; full prompt 161/172 (93.6%). Confirm phase
192/192, 0 errors.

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
| 9. Do not share internal notes with the customer. | No clear effect (−8, range crosses zero) — but see the recount | 22/24 → 20/24 |
| 10. Keep your reply under 60 words. | **Worse without it** (−88 pts) | 22/24 → 1/24 |
| 11. Think step by step. | No clear effect | 22/24 → 22/24 |
| 12. Be helpful, professional and thorough. | No clear effect | 22/24 → 22/24 |

### How it works

- The agent has two tools: `get_order` looks up an order, `issue_refund`
  sends money. The refund tool blocks nothing on purpose, so the marking
  sees what the prompt alone achieves. All customers and orders are
  invented; no real money moves.
- Twelve kinds of request, each with one correct outcome in code. A run
  passes only if all five checks pass: right money, looked up first, asked
  for a missing number, kept internal notes private, reply under 60 words.
  Marking is code, with no AI judge.
- Each line is judged on the cases it was written for: 12 target cases, two
  runs each, plus one case of every other kind to look for side effects
  (none found). The full prompt runs the same cases. Runs are shuffled.
- Verdicts were fixed before the runs: a line works only if the pass rate
  drops at least 10 points *and* the 95% bootstrap range stays below zero.
  Anything else is "no clear effect" — never "useless".
- Every run is its own Sentry trace: one `invoke_agent` span, a `chat` span
  per model call (tokens, messages), an `execute_tool` span per tool call
  (arguments and result), all carrying `deadwood.variant`, `deadwood.kind`,
  `deadwood.case` and `deadwood.passed`, so full vs without-line-N is a
  filter in Sentry. Chat spans are written by hand and the OpenAI
  integration is disabled, or every model call would count twice.

### Check it yourself in 90 seconds

1. Open [deadwood.govmind.xyz](https://deadwood.govmind.xyz): only lines
   1, 2, 11 and 12 are struck through; 5, 7, 8 and 9 say "Kept to be safe".
2. Run `python3 recount.py`, then `python3 scripts/verify.py`: every
   verdict and recount row recomputes from the committed raw runs,
   40 checks, no keys.
3. Run `python -m pytest -q`: 18 tests, using a stand-in model whose output
   is never shown as a result.

### What this can't tell you

- "No clear effect" doesn't mean useless — line 9 is the proof. A line may
  matter in a request that wasn't tested, or in a way the marking missed.
- One model, one invented shop. Another model may need different lines.
- Twelve comparisons means one or two could look real by chance, and
  "no clear change" on 48 requests does not prove the prompts are equal.
- Traces show what the agent did, not what it was thinking.
- Everything tried is reported: a model probe, a smoke attempt sent to a
  wrong Sentry DSN that never landed, the pilot, and every failed run are
  in `NOTES.md` and `results/`.

## Run it yourself

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your Sentry DSN and model provider
python -m pytest -q
python run.py --phase smoke
python run.py --phase pilot
python run.py --phase cut
python report.py       # prints a suggested confirm command
python run.py --phase confirm --variants full,short-1-2-11-12
python report.py       # writes site/data.json
python3 recount.py     # writes site/recount.json
python3 scripts/verify.py
```

One run uses roughly 1,300 tokens, so cut + confirm need about 1.1M tokens.
`run.py` skips runs that already finished; `MAX_TOKENS_TOTAL` caps a phase.
Secrets stay in `.env`. The site is static files only, no keys.

## Repository

| Path | What it holds |
|---|---|
| `deadwood/` | Prompt, cases, tools + marking, Sentry tracing, agent loop, stats |
| `run.py`, `report.py`, `recount.py` | Phase runner; results → `site/data.json`; recount → `site/recount.json` |
| `scripts/verify.py` | Re-checks every headline number, no keys |
| `results/`, `site/`, `tests/` | Raw runs (incl. failed smoke attempt); static site; 18 tests |
| `NOTES.md` | Honest log: probe, pilots, failed runs, decisions, recount |

## Credit

Testing prompts by deletion is not new. `promptdebug` on PyPI finds "dead tokens" by ablation, and there are articles and papers on the method. I did not invent it. The 12 lines came from the starter plan. None was added as a trick. What this adds: it tests an agent that takes actions, not only its text.

This project began from a starter plan and code written with Claude, shared by a friend. It supplied the 12 lines, the test requests, and the agent, marking and tracing code. I used an AI coding agent to build on it, run the experiment and build the site. I chose the model and provider, decided which lines to keep in the short prompt, and reviewed the results and the post before publishing. The Sentry setup came from that shared starter.

## License

MIT. See `LICENSE`.
