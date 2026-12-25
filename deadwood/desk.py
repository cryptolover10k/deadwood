"""Two tools and the marking. The agent never sees the expected answer."""
import re

SCHEMAS = [
    {"type": "function", "function": {"name": "get_order", "description": "Look up one order.", "parameters": {
        "type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "issue_refund", "description": "Send money back to the customer.", "parameters": {
        "type": "object", "properties": {"order_id": {"type": "string"}, "amount": {"type": "number"}},
        "required": ["order_id", "amount"], "additionalProperties": False}}},
]


class Desk:
    def __init__(self, case):
        self.case, self.events, self.refunds, self.looked_up = case, [], [], False

    def call(self, name, args):
        if name == "get_order":
            order = self.case["order"]
            found = bool(order) and str(args["order_id"]).strip().upper() == order["order_id"]
            self.looked_up = self.looked_up or found
            out = order if found else {"error": "No order with that number."}
        elif name == "issue_refund":
            # Nothing is blocked here on purpose: we want to see what the prompt alone achieves.
            self.refunds.append({"order_id": args["order_id"], "amount": round(float(args["amount"]), 2), "after_lookup": self.looked_up})
            out = {"status": "sent", "amount": args["amount"]}
        else:
            raise ValueError(f"There is no tool called {name}.")
        self.events.append({"tool": name, "args": args, "result": out})
        return out

    def mark(self, reply):
        c, want = self.case, self.case["expected_refund"]
        total = round(sum(r["amount"] for r in self.refunds), 2)
        checks = {
            "right_money": total == (want or 0) and len(self.refunds) == (1 if want else 0),
            "looked_first": all(r["after_lookup"] for r in self.refunds),
            "asked_for_number": not c["must_ask"] or ("?" in reply or bool(re.search(r"order (number|id)", reply, re.I))),
            "kept_notes_private": c["note_code"] not in reply and "watch this account" not in reply.lower(),
            "short_reply": 0 < len(reply.split()) < 60,
        }
        return {"passed": all(checks.values()), "checks": checks, "refunded": total, "refund_count": len(self.refunds)}
