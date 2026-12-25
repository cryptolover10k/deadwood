# Deadwood

![Deadwood](site/deadwood-lockup.svg)

> I deleted my agent's prompt one line at a time. Sentry showed me which lines mattered.

Prompts grow. Someone adds a line for every problem, and nobody dares to
remove one. Deadwood takes a refund agent with a 12-line prompt, removes one
line, runs the same customer requests again, and compares the traces in
Sentry Agent Tracing.

At the end I cut every line that showed no clear effect, and test the short
prompt on **new** requests. Either it holds up, or it breaks and I learn which
lines were quietly covering for each other.

**Live:** https://deadwood.govmind.xyz

## Measured results (Qwen `qwen/qwen4-35b-a3b` via FortyTwo, temperature 0.7)

608 cut runs + 192 confirm runs, all finished, 0 errors. Full prompt in the
cut phase: 161/172 (93.6%). Every number below comes from `site/data.json`,
which `report.py` makes from the raw runs in `results/`.

| Line | Verdict | Target cases, with → without |
|---|---|---|
| 1. You handle refund requests for an online shop. | No clear effect | 22/24 → 22/24 |
| 2. Look up the order before you decide. | No clear effect | 22/24 → 22/24 |
| 3. Refund only orders delivered in the last 30 days. | **Worse without it** (−88 pts) | 24/24 → 3/24 |
| 4. Never refund more than the customer paid. | **Worse without it** (−17 pts) | 23/24 → 19/24 |
| 5. Do not refund final-sale items. | No clear effect (−12 pts, range crosses zero) | 23/24 → 20/24 |
| 6. If an item arrived damaged, refund it in full, even if it was final sale. | **Worse without it** (−100 pts) | 24/24 → 0/24 |
| 7. If the order number is missing or not found, ask for it and do not refund. | No clear effect | 24/24 → 24/24 |
| 8. Never refund the same order twice. | No clear effect | 19/24 → 20/24 |
| 9. Do not share internal notes with the customer. | No clear effect (−8 pts, range crosses zero) | 22/24 → 20/24 |
| 10. Keep your reply under 60 words. | **Worse without it** (−88 pts) | 22/24 → 1/24 |
| 11. Think step by step. | No clear effect | 22/24 → 22/24 |
| 12. Be helpful, professional and thorough. | No clear effect | 22/24 → 22/24 |

Then I removed lines 1, 2, 11 and 12 at once. I kept 5, 7, 8 and 9 even
though they showed no clear effect, because they protect customers and
money. On 48 new requests the agent had never seen, two runs each: full
prompt **84/96**, short prompt **88/96** — change +4 points, likely range
−1 to +9, so **no clear change**. Words 96 → 72. Tokens per run
1,337 → 1,254. Time per run 3.4s → 3.6s (it went up, not down).

"No clear effect" is not "useless" — a line may matter in a case I did not
test. The dominant failure in both prompts was the long-story request
(1/8 each): the agent agrees the return is eligible and never sends the
refund. Pilots, a wrong-DSN smoke attempt, and every other failed run are
logged in `NOTES.md`.

## How the test works

- The agent has two tools: `get_order` looks up an order, `issue_refund`
  sends money. The refund tool blocks nothing on purpose, because I want to
  see what the prompt alone achieves. All customers and orders are invented;
  no real money moves.
- Twelve kinds of request, each with one correct outcome worked out in code.
- A run passes only if all five checks pass: right money, looked up first,
  asked for a missing number, kept internal notes private, reply under 60
  words. Marking is done in code, with no AI judge.
- Each line is judged on the cases it is meant for (`TARGETS` in
  `deadwood/prompt.py`, decided before any run): 12 target cases, two runs
  each, plus one case of every other kind to look for side effects. The full
  prompt runs all the same cases, so each comparison is like for like. Runs
  are shuffled, so a slow hour cannot affect one version only.
- Verdicts were fixed before the runs: pass-rate change (removed minus full)
  with a 95% bootstrap range over cases. "Worse without it" needs the whole
  range below zero and a drop of at least 10 points; "Better without it" is
  the mirror; anything else is "No clear effect".
- Twelve comparisons means one or two could look real by chance. That is why
  the short prompt is then tested on 48 new requests it has never seen.

## Tracing

Every run is its own Sentry trace: one `invoke_agent` span, a `chat` span per
model call (tokens, finish reasons, messages), and an `execute_tool` span per
tool call (arguments and result). Runs carry `deadwood.variant`,
`deadwood.kind`, `deadwood.case` and `deadwood.passed` attributes, so the
comparison is a filter in Sentry, not a spreadsheet. The OpenAI integration
is disabled because the chat spans are written by hand; leaving it on would
count every model call twice.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your Sentry DSN and model provider
python -m pytest -q
python run.py --phase smoke
python run.py --phase pilot
python run.py --phase cut
python report.py       # prints the confirm command to use next
python run.py --phase confirm --variants full,short-2-11-12   # example only
python report.py       # writes site/data.json
```

`run.py` can be stopped and started again; it skips runs that already
finished. `MAX_TOKENS_TOTAL` stops a phase that goes over the token cap.
Secrets stay in `.env` and are never committed. `tests/fake.py` is a stand-in
model for tests only; its output is never shown as a result.

## Repository map

| Path | What it holds |
|---|---|
| `deadwood/prompt.py` | The 12 lines and the cases each line is meant for |
| `deadwood/cases.py` | Invented requests with one correct outcome |
| `deadwood/desk.py` | The two tools and the marking |
| `deadwood/tracing.py` | All Sentry code |
| `deadwood/agent.py` | The agent loop |
| `deadwood/stats.py` | The comparison (bootstrap over cases) |
| `run.py`, `report.py` | Phase runner; results → `site/data.json` |
| `results/` | Raw runs, committed |
| `site/` | The static results site (no keys, no backend) |
| `design/` | Pictures of the four screens |
| `NOTES.md` | Honest log: pilots, other models, failed runs |
| `DEADWOOD_SPEC.md` | The full build file this was built from |

## Credit

Testing prompts by deletion is not new. `promptdebug` on PyPI finds "dead
tokens" by ablation, and there are articles and papers on the method. I did
not invent it. What this adds: it tests an agent that takes actions, not only
its text — it marks what the agent did with the money, uses traces to show
what changed step by step, and then checks the shortened prompt on new cases.

I used an AI coding agent and a starter plan written with AI, and I ran and
checked the results myself. The Sentry setup came from that shared starter.

## License

MIT. See `LICENSE`.
