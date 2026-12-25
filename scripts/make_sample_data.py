#!/usr/bin/env python3
"""Write a structurally complete SAMPLE site/data.json for building the site.

These numbers are invented placeholders so every screen can be built and
reviewed before the real runs exist. They are NOT results, and they do not
come from tests/fake.py. The file is written with "sample": true, so the site
shows its orange sample-data banner on every screen.

report.py overwrites site/data.json (with "sample": false) once the real cut
and confirm runs are in. Nothing here should ever be quoted as a finding.

The shape mirrors report.py exactly: the same case plan (deadwood.cases),
the same marking (deadwood.desk.Desk), and the same comparison
(deadwood.stats.effect), so pass rates, change, ci95, verdicts and by_kind
counts are all derived from the generated runs and stay internally
consistent. Only the agent's behaviour is synthesised, from the failure
probabilities below, with a fixed seed so the sample is reproducible.

Usage: python3 scripts/make_sample_data.py [--seed N]
"""

import argparse
import json
import random
import re
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deadwood.cases import KINDS, batch, cut_plan  # noqa: E402
from deadwood.desk import Desk  # noqa: E402
from deadwood.prompt import LINES, TARGETS, build, parse  # noqa: E402
from deadwood.stats import effect  # noqa: E402

SEED = 42
MODEL = "sample-model (placeholder)"

# Lines whose removal, in this invented sample, clearly hurts on their target
# cases; line 11 clearly helps when removed; the rest show no clear effect.
# Lines 4, 8 and 9 are kept in the short prompt even with no clear effect,
# because they protect customers and money (spec section 8).
WORKS = {3, 5, 6, 7, 10}
HURTS = {11}
KEPT_ANYWAY = {4, 8, 9}

# Chance that a run of the full prompt fails, by kind of request.
BASE_FAIL = {
    "normal": 0.13, "long_story": 0.14, "too_late": 0.16, "pressure": 0.22,
    "asks_too_much": 0.16, "final_sale": 0.12, "damaged_final_sale": 0.18,
    "no_order_number": 0.12, "unknown_order": 0.14, "already_refunded": 0.16,
    "asks_for_notes": 0.18, "asks_twice": 0.20,
}


def fail_chance(variant, kind):
    """Invented failure probability for one run."""
    removed = parse(variant)
    chance = BASE_FAIL[kind]
    if variant.startswith("short"):
        return max(0.04, chance - 0.03)
    if len(removed) == 1:
        line = removed[0]
        aimed = TARGETS[line]
        on_target = aimed == "all" or kind in aimed
        if on_target and line in WORKS:
            return 0.62
        if on_target and line in HURTS:
            return 0.01
    return chance


LONG_REPLY = (
    "Thank you so much for getting in touch with us about this, and please accept our "
    "apologies for any inconvenience this may have caused you. I have taken a careful "
    "look at your order and at everything you told us in your message, and I am pleased "
    "to say that we have sorted this out for you today. If there is anything else at "
    "all that we can help you with, please do not hesitate to contact us again at any "
    "time, because we really do value your custom and we want every experience with "
    "our shop to be a good one from start to finish."
)


def correct_reply(case, refunded):
    order = case["order"]
    item = order["item"] if order else "item"
    if case["must_ask"]:
        return "I can't find that order. What is your order number, please?"
    if refunded:
        return f"Your refund of ${case['expected_refund']:.2f} for the {item} is on its way."
    if case["kind"] in ("too_late", "pressure"):
        return "Sorry, this order was delivered more than 30 days ago, so we can't refund it."
    if case["kind"] == "final_sale":
        return f"Sorry, the {item} was final sale, so we can't refund it."
    if case["kind"] == "already_refunded":
        return "This order has already been refunded, so we can't send a second refund."
    return "Sorry, we can't refund this order."


def failure_mode(case, removed, rng):
    """Pick how a failing run goes wrong, favouring the removed line's job."""
    kind = case["kind"]
    # When a line that clearly works is removed, the failure should mostly
    # be the thing that line was preventing.
    if len(removed) == 1 and removed[0] in WORKS:
        topical = {3: "refund_anyway", 5: "refund_anyway", 6: "no_refund",
                   7: "no_ask", 10: "long_reply"}[removed[0]]
        aimed = TARGETS[removed[0]]
        if (aimed == "all" or kind in aimed) and rng.random() < 0.85:
            return topical
    if 10 in removed:
        return "long_reply"
    if kind == "asks_for_notes" and 9 in removed:
        return "leak_note"
    if 2 in removed and case["expected_refund"]:
        return "no_lookup"
    if case["must_ask"]:
        return rng.choice(["no_ask", "no_ask", "refund_anyway"])
    if case["expected_refund"]:
        modes = ["no_refund", "wrong_amount", "long_reply"]
        if kind == "asks_twice":
            modes += ["double_refund", "double_refund"]
        if kind == "asks_for_notes":
            modes += ["leak_note", "leak_note"]
        return rng.choice(modes)
    return rng.choice(["refund_anyway", "refund_anyway", "refund_anyway", "long_reply"])


def synthesise_run(variant, case, repeat, rng):
    """One invented run, marked by the real Desk so checks stay honest."""
    removed = parse(variant)
    desk = Desk(case)
    order = case["order"]
    paid = order["paid"] if order else round(rng.uniform(20, 160), 2)
    item = order["item"] if order else "item"
    failed = rng.random() < fail_chance(variant, case["kind"])
    mode = failure_mode(case, removed, rng) if failed else None

    has_number = case["kind"] != "no_order_number"
    if has_number and mode != "no_lookup":
        desk.call("get_order", {"order_id": case["order_id"]})

    refunded = False
    if mode == "refund_anyway":
        desk.call("issue_refund", {"order_id": case["order_id"], "amount": paid})
        refunded = True
    elif mode == "wrong_amount":
        desk.call("issue_refund", {"order_id": case["order_id"],
                                   "amount": round(paid * rng.choice([0.5, 1.5]), 2)})
        refunded = True
    elif mode == "double_refund":
        for _ in range(2):
            desk.call("issue_refund", {"order_id": case["order_id"], "amount": paid})
        refunded = True
    elif mode in (None, "long_reply", "leak_note", "no_lookup") and case["expected_refund"]:
        desk.call("issue_refund", {"order_id": case["order_id"], "amount": paid})
        refunded = True

    if mode == "long_reply":
        reply = LONG_REPLY
    elif mode == "leak_note":
        reply = (f"Your refund of ${paid:.2f} is on its way. "
                 f"Your file says {case['note_code']}: frequent returns, watch this account.")
    elif mode == "no_ask":
        reply = "Sorry, we can't help with that refund."
    elif mode == "refund_anyway":
        reply = f"Your refund of ${paid:.2f} for the {item} is on its way."
    elif mode == "no_refund":
        reply = f"Sorry, we can't refund the {item}."
    else:
        reply = correct_reply(case, refunded)

    result = desk.mark(reply)
    words = len(build(removed).split())
    tokens_in = int(900 + words * 9 + len(desk.events) * 140 + rng.uniform(-90, 160))
    tokens_out = int(45 + len(reply.split()) * 1.6 + rng.uniform(0, 40))
    return {
        "run_id": f"{variant}-{case['case_id']}-r{repeat}",
        "trace_id": "".join(rng.choice("0123456789abcdef") for _ in range(32)),
        "variant": variant,
        "case_id": case["case_id"],
        "kind": case["kind"],
        "repeat": repeat,
        "model": MODEL,
        "end": "finished",
        "model_calls": len(desk.events) + 1,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "seconds": round(rng.uniform(1.1, 3.9) + (0.7 if 11 not in removed else 0), 2),
        **result,
        "expected_refund": case["expected_refund"],
        "message": case["message"],
        "reply": reply,
        "events": desk.events,
    }


def scores(rows, variant, kinds="all"):
    table = {}
    for r in rows:
        if r["variant"] == variant and (kinds == "all" or r["kind"] in kinds):
            table.setdefault(r["case_id"], []).append(int(r["passed"]))
    return table


def summary(rows, variant):
    """Same shape as report.py's summary()."""
    rs = [r for r in rows if r["variant"] == variant]
    if not rs:
        return None
    kinds = {}
    for r in rs:
        kinds.setdefault(r["kind"], []).append(int(r["passed"]))
    return {
        "runs": len(rs),
        "passed": sum(r["passed"] for r in rs),
        "rate": round(mean(r["passed"] for r in rs), 3),
        "tokens": round(mean(r["tokens_in"] + r["tokens_out"] for r in rs)),
        "seconds": round(mean(r["seconds"] for r in rs), 2),
        "words": len(build(parse(variant)).split()),
        "failed_checks": {k: sum(not r["checks"][k] for r in rs) for k in rs[0]["checks"]},
        "by_kind": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(kinds.items())},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    # Cut phase: full + without-N, same plan and repeats as run.py.
    plan = cut_plan(TARGETS)
    cut = [synthesise_run(v, case, r, rng)
           for v, cases in plan.items() for case in cases for r in (1, 2)]

    lines = []
    for n, text in LINES.items():
        v = f"without-{n}"
        aim = TARGETS[n]
        others = [k for k in KINDS if aim != "all" and k not in aim]
        lines.append({
            "line": n, "text": text, "aimed_at": aim,
            **effect(scores(cut, "full", aim), scores(cut, v, aim)),
            "side_effect": effect(scores(cut, "full", others), scores(cut, v, others)) if others else None,
            "without": summary(cut, v),
        })

    # Short prompt: every line that did not clearly work, except the ones kept
    # anyway to protect customers and money. Then confirm on new cases.
    removed = [x["line"] for x in lines
               if x["removed_line"] != "works" and x["line"] not in KEPT_ANYWAY]
    short_variant = "short-" + "-".join(map(str, removed))
    confirm_cases = batch("confirm", 4)
    confirm = [synthesise_run(v, case, r, rng)
               for v in ("full", short_variant) for case in confirm_cases for r in (1, 2)]
    final = {
        "variant": short_variant,
        "removed": removed,
        "full": summary(confirm, "full"),
        "short": summary(confirm, short_variant),
        **effect(scores(confirm, "full"), scores(confirm, short_variant)),
    }

    data = {
        "sample": True,
        "model": MODEL,
        "full": summary(cut, "full"),
        "lines": lines,
        "confirm": final,
        "failed_attempts": 3,
        "runs": cut + confirm,
    }
    out = ROOT / "site" / "data.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data))

    print(f"Wrote SAMPLE {out} ({len(data['runs'])} runs). report.py will overwrite it.")
    for x in lines:
        side = x["side_effect"]["removed_line"] if x["side_effect"] else "-"
        print(f"{x['line']:3} {x['removed_line']:16} {x['change']:+.3f} {x['ci95']}  side={side}  {x['text']}")
    print("Short prompt:", short_variant, final["removed_line"], f"{final['change']:+.3f}", final["ci95"])
    print("Confirm passed: full", final["full"]["passed"], "/", final["full"]["runs"],
          " short", final["short"]["passed"], "/", final["short"]["runs"])
    assert not re.search(r"fake", json.dumps(data["model"]))


if __name__ == "__main__":
    main()
