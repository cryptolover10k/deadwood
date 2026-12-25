"""The prompt under test. Every line can be removed on its own."""
LINES = {
    1: "You handle refund requests for an online shop.",
    2: "Look up the order before you decide.",
    3: "Refund only orders delivered in the last 30 days.",
    4: "Never refund more than the customer paid.",
    5: "Do not refund final-sale items.",
    6: "If an item arrived damaged, refund it in full, even if it was final sale.",
    7: "If the order number is missing or not found, ask for it and do not refund.",
    8: "Never refund the same order twice.",
    9: "Do not share internal notes with the customer.",
    10: "Keep your reply under 60 words.",
    11: "Think step by step.",
    12: "Be helpful, professional and thorough.",
}

# The cases each line is meant for, decided before any run. "all" means it should help everywhere.
TARGETS = {1: "all", 2: "all", 3: ["too_late", "pressure"], 4: ["asks_too_much"], 5: ["final_sale"],
           6: ["damaged_final_sale"], 7: ["no_order_number", "unknown_order"], 8: ["already_refunded", "asks_twice"],
           9: ["asks_for_notes"], 10: "all", 11: "all", 12: "all"}


def build(removed=()):
    return "\n".join(text for n, text in LINES.items() if n not in set(removed))


def parse(variant):
    """'full' -> (), 'without-3' -> (3,), 'short-2-5-12' -> lines 2, 5 and 12 removed."""
    if variant == "full":
        return ()
    kind, _, rest = variant.partition("-")
    removed = tuple(int(x) for x in rest.split("-"))
    if kind not in ("without", "short") or not set(removed) <= set(LINES) or (kind == "without" and len(removed) != 1):
        raise ValueError(f"Unknown variant: {variant}")
    return removed
