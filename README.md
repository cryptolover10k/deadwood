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

**Status:** building. Results land here after the cut and confirm runs; every
number will come from `site/data.json`, which `report.py` makes from real
runs. No number in this repo is invented, and "no clear effect" is never
written as "useless" — a line may matter in a case I did not test.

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
