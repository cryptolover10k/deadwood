#!/usr/bin/env python3
"""Re-check every Deadwood headline number from the raw runs. No keys needed.

    python3 scripts/verify.py

Reads results/*.jsonl and site/data.json, recomputes the verdicts with the
same stats code the experiment used, and prints what passed. Exits non-zero
if any check fails.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deadwood.prompt import LINES, TARGETS, build, parse  # noqa: E402
from deadwood.stats import effect  # noqa: E402

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print(f"PASS  {name}  {detail}")
    else:
        failed += 1
        print(f"FAIL  {name}  {detail}")


def load(phase):
    path = ROOT / "results" / f"{phase}.jsonl"
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def scores(rows, variant, kinds="all", only_cases=None):
    table = {}
    for r in rows:
        if r["variant"] != variant:
            continue
        if kinds != "all" and r["kind"] not in kinds:
            continue
        if only_cases is not None and r["case_id"] not in only_cases:
            continue
        table.setdefault(r["case_id"], []).append(int(r["passed"]))
    return table


data = json.loads((ROOT / "site" / "data.json").read_text())
check("site data is real, not sample", data["sample"] is False)
check("model recorded", data["model"] == "qwen/qwen4-35b-a3b", data["model"])

smoke, pilot, cut, confirm = load("smoke"), load("pilot"), load("cut"), load("confirm")
for name, rows, want in [("smoke", smoke, 12), ("pilot", pilot, 72),
                         ("cut", cut, 608), ("confirm", confirm, 192)]:
    check(f"{name}: {want} runs, all finished, no errors",
          len(rows) == want and all(r["end"] == "finished" for r in rows))
    check(f"{name}: every run has its own trace",
          len({r["trace_id"] for r in rows}) == len(rows))

full_cut = [r for r in cut if r["variant"] == "full"]
check("cut full prompt 161/172",
      len(full_cut) == 172 and sum(r["passed"] for r in full_cut) == 161)

expected = {3: "works", 4: "works", 6: "works", 10: "works"}
for line in data["lines"]:
    n, aim = line["line"], TARGETS[line["line"]]
    only = None
    if aim == "all":
        only = {r["case_id"] for r in cut if r["variant"] == f"without-{n}"}
    got = effect(scores(cut, "full", aim, only), scores(cut, f"without-{n}", aim, only))
    check(f"line {n} verdict recomputes",
          got["removed_line"] == line["removed_line"] == expected.get(n, "no_clear_effect")
          and got["change"] == line["change"],
          f"{line['removed_line']} {line['change']:+.3f}")

c = data["confirm"]
check("confirm variant is short-1-2-11-12", c["variant"] == "short-1-2-11-12")
check("confirm full 84/96, short 88/96",
      (c["full"]["passed"], c["full"]["runs"]) == (84, 96)
      and (c["short"]["passed"], c["short"]["runs"]) == (88, 96))
got = effect(scores(confirm, "full"), scores(confirm, "short-1-2-11-12"))
check("confirm verdict recomputes: no clear change",
      got["removed_line"] == c["removed_line"] == "no_clear_effect"
      and got["change"] == c["change"], f"{c['change']:+.3f} {c['ci95']}")
check("words 96 -> 72",
      len(build(parse("full")).split()) == 96
      and len(build(parse("short-1-2-11-12")).split()) == 72)
check("confirm tokens/run 1337 -> 1254",
      c["full"]["tokens"] == 1337 and c["short"]["tokens"] == 1254)
check("12 prompt lines, targets decided for each",
      len(LINES) == 12 and set(TARGETS) == set(LINES))
check("cut+confirm tokens total 1,075,827",
      sum(r["tokens_in"] + r["tokens_out"] for r in cut + confirm) == 1_075_827)

# Recount (noticed afterwards; changes no verdict above)
import subprocess
subprocess.run([sys.executable, str(ROOT / "recount.py")], check=True,
               capture_output=True)
rec = json.loads((ROOT / "site" / "recount.json").read_text())
expected_recount = {3: (0, 21), 4: (0, 0), 5: (0, 0), 6: (0, 24),
                    7: (0, 0), 8: (0, 0), 9: (0, 13)}
for r in rec["rules"]:
    want = expected_recount[r["line"]]
    check(f"recount line {r['line']}: {r['what']}",
          (r["with_line"], r["without_line"], r["runs"]) == (want[0], want[1], 24),
          f"{r['with_line']} of 24 with, {r['without_line']} of 24 without")
check("recount line 9: marking caught 3, recount found 13",
      rec["note_told"] == {"caught_by_marking": 3, "found_by_recount": 13})
check("recount confirm: neither prompt told the note",
      rec["confirm"]["full"]["told_the_note"] == 0
      and rec["confirm"]["short-1-2-11-12"]["told_the_note"] == 0)
check("recount without long story: full 83/88, short 87/88",
      (rec["confirm"]["full"]["passed_without_long_story"],
       rec["confirm"]["full"]["runs_without_long_story"]) == (83, 88)
      and (rec["confirm"]["short-1-2-11-12"]["passed_without_long_story"],
           rec["confirm"]["short-1-2-11-12"]["runs_without_long_story"]) == (87, 88))

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
