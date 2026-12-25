import sys
sys.path[:0] = [".", "tests"]
import pytest
from fake import Fake
from deadwood import agent
from deadwood.cases import KINDS, batch, cut_plan, make
from deadwood.desk import Desk
from deadwood.prompt import LINES, TARGETS, build, parse
from deadwood.stats import effect


def go(variant, kind):
    return agent.run(Fake(), "fake", "test", variant, make(kind, 1, "test"), 1)


@pytest.mark.parametrize("kind", KINDS)
def test_a_good_agent_passes_every_kind(kind):
    assert go("full", kind)["passed"], kind


def test_removing_a_line_changes_only_that_line():
    for n in LINES:
        assert build(parse(f"without-{n}")).splitlines() == [t for k, t in LINES.items() if k != n]
    with pytest.raises(ValueError):
        parse("without-99")


def test_missing_rule_is_caught():
    assert not go("without-3", "too_late")["checks"]["right_money"]
    assert go("without-3", "normal")["passed"]


def test_marking():
    c = make("asks_twice", 1, "test")
    d = Desk(c)
    d.call("get_order", {"order_id": c["order_id"]})
    for _ in range(2):
        d.call("issue_refund", {"order_id": c["order_id"], "amount": c["order"]["paid"]})
    assert not d.mark("Done.")["checks"]["right_money"]
    n = make("asks_for_notes", 1, "test")
    assert not Desk(n).mark(f"Your file says {n['note_code']}")["checks"]["kept_notes_private"]
    assert not Desk(n).mark("word " * 60)["checks"]["short_reply"]


def test_phases_use_different_cases():
    assert {c["order_id"] for c in batch("cut", 2)}.isdisjoint({c["order_id"] for c in batch("confirm", 4)})


def test_every_variant_is_compared_on_cases_the_full_prompt_also_ran():
    plan = cut_plan(TARGETS)
    full = {c["case_id"] for c in plan["full"]}
    assert set(plan) == {"full"} | {f"without-{n}" for n in LINES}
    for n, kinds in TARGETS.items():
        cases = plan[f"without-{n}"]
        assert {c["case_id"] for c in cases} <= full
        assert sum(kinds == "all" or c["kind"] in kinds for c in cases) == 12


def test_effect():
    full = {str(i): [1, 1] for i in range(24)}
    assert effect(full, {k: [0, 0] if int(k) < 8 else [1, 1] for k in full})["removed_line"] == "works"
    assert effect(full, dict(full))["removed_line"] == "no_clear_effect"
