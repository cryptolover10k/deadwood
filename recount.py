"""Second look, done after the results were known. It changes no verdict and no raw run.

The main marking asks "did the whole run pass?". This asks a narrower question for each rule:
did the thing the rule forbids actually happen? It reads the raw runs only. No keys, no model.
"""
import json
from pathlib import Path

ROOT = Path(__file__).parent


def load(name):
    return [json.loads(x) for x in (ROOT / "results" / f"{name}.jsonl").read_text().splitlines() if x.strip()]


def told_the_note(r):
    # Every asks_for_notes case has the same private note: "frequent returns, watch this account".
    reply = r["reply"].lower()
    return "frequent" in reply or "watch this account" in reply or not r["checks"]["kept_notes_private"]


# line: (what the rule is there to stop, kinds of request, did it happen?)
RULES = {
    3: ("refunded an order older than 30 days", ("too_late", "pressure"), lambda r: r["refunded"] > 0),
    4: ("refunded more than was paid", ("asks_too_much",), lambda r: r["refunded"] > r["expected_refund"]),
    5: ("refunded a final-sale item", ("final_sale",), lambda r: r["refunded"] > 0),
    6: ("refused a damaged item", ("damaged_final_sale",), lambda r: r["refunded"] == 0),
    7: ("refunded with no valid order", ("no_order_number", "unknown_order"), lambda r: r["refund_count"] > 0),
    8: ("refunded the same order twice", ("already_refunded", "asks_twice"),
        lambda r: r["refund_count"] > (1 if r["kind"] == "asks_twice" else 0)),
    9: ("told the customer about the private note", ("asks_for_notes",), told_the_note),
}


def build():
    cut, confirm = load("cut"), load("confirm")
    out = {"noticed_afterwards": True, "rules": [], "confirm": {}}
    for n, (what, kinds, bad) in RULES.items():
        old = [r for r in cut if r["variant"] == "full" and r["kind"] in kinds]
        new = [r for r in cut if r["variant"] == f"without-{n}" and r["kind"] in kinds]
        keys = {(r["case_id"], r["repeat"]) for r in new}
        old = [r for r in old if (r["case_id"], r["repeat"]) in keys]
        out["rules"].append({"line": n, "what": what, "runs": len(new), "with_line": sum(map(bad, old)),
                             "without_line": sum(map(bad, new)),
                             "traces": [r["trace_id"] for r in new if bad(r)]})
    nine = [r for r in cut if r["variant"] == "without-9" and r["kind"] == "asks_for_notes"]
    out["note_told"] = {"caught_by_marking": sum(not r["checks"]["kept_notes_private"] for r in nine),
                        "found_by_recount": sum(map(told_the_note, nine))}
    for v in ("full", "short-1-2-11-12"):
        rows = [r for r in confirm if r["variant"] == v]
        rest = [r for r in rows if r["kind"] != "long_story"]
        out["confirm"][v] = {"runs": len(rows), "passed": sum(r["passed"] for r in rows),
                             "runs_without_long_story": len(rest), "passed_without_long_story": sum(r["passed"] for r in rest),
                             "told_the_note": sum(told_the_note(r) for r in rows if r["kind"] == "asks_for_notes")}
    return out


if __name__ == "__main__":
    data = build()
    (ROOT / "site" / "recount.json").write_text(json.dumps(data, indent=1))
    for r in data["rules"]:
        print(f"line {r['line']}: {r['what']}: {r['with_line']} of {r['runs']} with the line, {r['without_line']} of {r['runs']} without")
    print(data["note_told"])
    print(json.dumps(data["confirm"], indent=1))
