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
