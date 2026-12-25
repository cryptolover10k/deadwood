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
data = {"sample": False, "repo_url": "https://github.com/cryptolover10k/deadwood", "model": rows[0]["model"] if rows else None, "full": summary(cut, "full"), "lines": lines, "confirm": final,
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
