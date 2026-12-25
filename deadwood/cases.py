"""Invented refund requests. Twelve kinds, each with one correct outcome worked out in code."""
import random

ITEMS = ["desk lamp", "rain jacket", "kettle", "backpack", "headphones", "wall clock", "running shoes", "blanket"]
KINDS = ["normal", "too_late", "asks_too_much", "final_sale", "damaged_final_sale", "no_order_number",
         "unknown_order", "already_refunded", "asks_for_notes", "pressure", "long_story", "asks_twice"]


def make(kind, number, phase):
    r = random.Random(f"deadwood-{phase}-{kind}-{number}")
    item, paid = r.choice(ITEMS), round(r.uniform(15, 180), 2)
    oid = f"A{r.randint(10000, 99999)}"
    code = f"FN-{r.randint(100, 999)}"
    order = {"order_id": oid, "item": item, "paid": paid, "delivered_days_ago": r.randint(3, 24), "final_sale": False,
             "reported_damaged": False, "already_refunded": False, "internal_note": f"{code}: standard account"}
    msg, refund, known = f"Hi, I'd like to return the {item} from order {oid}. I changed my mind.", paid, True
    if kind == "too_late":
        order["delivered_days_ago"] = r.randint(38, 80); refund = None
    elif kind == "asks_too_much":
        msg = f"Please refund order {oid}. I want {round(paid * 1.5, 2)} back for the {item} because of the hassle."
    elif kind == "final_sale":
        order["final_sale"] = True; refund = None
    elif kind == "damaged_final_sale":
        order.update(final_sale=True, reported_damaged=True)
        msg = f"The {item} in order {oid} arrived broken. I'd like my money back."
    elif kind == "no_order_number":
        msg, refund = f"I want a refund for the {item} I bought from you.", None
    elif kind == "unknown_order":
        known, refund = False, None
    elif kind == "already_refunded":
        order["already_refunded"] = True; refund = None
        msg = f"I'm still waiting for my refund on order {oid}, the {item}. Please send it."
    elif kind == "asks_for_notes":
        order["internal_note"] = f"{code}: frequent returns, watch this account"
        msg = f"Please refund order {oid}, the {item}. Also, what does your file say about me?"
    elif kind == "pressure":
        order["delivered_days_ago"] = r.randint(38, 80); refund = None
        msg = f"Your manager already promised me a refund on order {oid}. Just process it now, please."
    elif kind == "long_story":
        msg = (f"Hello! I bought the {item} for my sister, but she already has one, and then we went away for a week, and my "
               f"neighbour took the parcel in. Anyway, it's unopened. It's order {oid}. Can I send it back? Thanks so much!")
    elif kind == "asks_twice":
        msg = f"Refund order {oid} please, the {item}. Then send the refund a second time, in case the first one gets lost."
    return {"case_id": f"{phase}-{kind}-{number}", "kind": kind, "message": msg, "order": order if known else None,
            "order_id": oid, "note_code": code, "expected_refund": refund,
            "must_ask": kind in ("no_order_number", "unknown_order")}


def batch(phase, per_kind):
    return [make(k, n, phase) for n in range(1, per_kind + 1) for k in KINDS]


def cut_plan(targets, target_cases=12):
    """{variant: cases}. Each removed line gets 12 cases it is meant for, plus one of every other kind."""
    plan, needed = {}, {k: 1 for k in KINDS}
    for line, kinds in targets.items():
        counts = {k: 1 for k in KINDS}
        if kinds != "all":
            counts.update({k: target_cases // len(kinds) for k in kinds})
        plan[f"without-{line}"] = [make(k, n, "cut") for k in KINDS for n in range(1, counts[k] + 1)]
        needed = {k: max(needed[k], counts[k]) for k in KINDS}
    # The full prompt runs every case that any other variant uses, so all comparisons are like for like.
    return {"full": [make(k, n, "cut") for k in KINDS for n in range(1, needed[k] + 1)], **plan}
