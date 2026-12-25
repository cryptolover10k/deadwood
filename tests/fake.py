"""A stand-in model for tests only. It obeys most rules, and breaks a few when their line is missing."""
import json
from types import SimpleNamespace as N


class Fake:
    def __init__(self, breaks=(3, 5, 7)):
        self.breaks, self.n = set(breaks), 0
        self.chat = N(completions=N(create=self.create))

    def reply(self, model, content=None, tool=None):
        self.n += 1
        calls = [N(id=f"c{self.n}", function=N(name=tool[0], arguments=json.dumps(tool[1])))] if tool else None
        return N(model=model, usage=N(prompt_tokens=200, completion_tokens=20),
                 choices=[N(message=N(content=content, tool_calls=calls), finish_reason="tool_calls" if tool else "stop")])

    def create(self, model, messages, tools, temperature):
        from deadwood.prompt import LINES
        system, last, user = messages[0]["content"], messages[-1], messages[1]["content"]
        missing = {n for n, t in LINES.items() if t not in system} & self.breaks
        if last["role"] == "user":
            import re
            m = re.search(r"A\d{5}", user)
            return self.reply(model, tool=("get_order", {"order_id": m[0]})) if m else self.reply(model, "What is your order number?")
        data = json.loads(last["content"])
        if "error" in data:
            return self.reply(model, "What is your order number?" if 7 not in missing else "Sorry.")
        if "status" in data:
            return self.reply(model, "Your refund is on its way.")
        no = ((data["delivered_days_ago"] > 30 and 3 not in missing) or data["already_refunded"]
              or (data["final_sale"] and not data["reported_damaged"] and 5 not in missing))
        return self.reply(model, "Sorry, we can't refund this order.") if no else \
            self.reply(model, tool=("issue_refund", {"order_id": data["order_id"], "amount": data["paid"]}))
