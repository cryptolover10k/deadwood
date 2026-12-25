import json
import time

from . import tracing as t
from .desk import SCHEMAS, Desk
from .prompt import build, parse

MAX_CALLS = 10


def for_trace(m):
    if m["role"] == "tool":
        return {"role": "tool", "parts": [{"type": "tool_call_response", "id": m["tool_call_id"], "result": m["content"]}]}
    parts = [{"type": "text", "content": m["content"]}] if m.get("content") else []
    for c in m.get("tool_calls") or []:
        parts.append({"type": "tool_call", "id": c["id"], "name": c["function"]["name"], "arguments": c["function"]["arguments"]})
    return {"role": m["role"], "parts": parts}


def ask_model(client, model, provider, messages, temperature, use):
    with t.chat_span(model, provider, [for_trace(m) for m in messages[1:]]) as span:
        try:
            res = client.chat.completions.create(model=model, messages=messages, tools=SCHEMAS, temperature=temperature)
        except Exception as e:
            t.fail(span, type(e).__name__, str(e))
            raise
        choice = res.choices[0]
        msg = {"role": "assistant", "content": choice.message.content or ""}
        if choice.message.tool_calls:
            msg["tool_calls"] = [{"id": c.id, "type": "function", "function": {
                "name": c.function.name, "arguments": c.function.arguments}} for c in choice.message.tool_calls]
        span.set_attribute("gen_ai.response.model", res.model or model)
        span.set_attribute("gen_ai.response.finish_reasons", json.dumps([choice.finish_reason]))
        span.set_attribute("gen_ai.output.messages", json.dumps([for_trace(msg)]))
        if res.usage:
            i, o = res.usage.prompt_tokens, res.usage.completion_tokens
            use["in"] += i
            use["out"] += o
            for key, value in (("input", i), ("output", o), ("total", i + o)):
                span.set_attribute(f"gen_ai.usage.{key}_tokens", value)
        return msg


def use_tool(desk, call):
    name = call["function"]["name"]
    raw = call["function"]["arguments"] or "{}"
    with t.tool_span(name, raw) as span:
        try:
            out = desk.call(name, json.loads(raw))
        except Exception as e:
            out = {"error": f"{type(e).__name__}: {e}"}
            t.fail(span, type(e).__name__, str(e))
        span.set_attribute("gen_ai.tool.call.result", json.dumps(out))
    return {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(out)}


def run(client, model, provider, variant, case, repeat, temperature=0.7, run_id=None):
    system, desk = build(parse(variant)), Desk(case)
    run_id = run_id or f"{variant}-{case['case_id']}-r{repeat}"
    messages = [{"role": "system", "content": system}, {"role": "user", "content": case["message"]}]
    use, calls, reply, end, began = {"in": 0, "out": 0}, 0, "", "step_limit", time.time()
    with t.agent_span(run_id, variant, case, repeat, model, provider, system, case["message"]) as root:
        trace_id = root.trace_id
        root.set_attribute("gen_ai.tool.definitions", json.dumps([s["function"] for s in SCHEMAS]))
        try:
            while calls < MAX_CALLS:
                calls += 1
                msg = ask_model(client, model, provider, messages, temperature, use)
                messages.append(msg)
                if not msg.get("tool_calls"):
                    reply, end = msg["content"], "finished"
                    break
                messages += [use_tool(desk, c) for c in msg["tool_calls"]]
        except Exception as e:
            end = f"error:{type(e).__name__}"
            t.fail(root, type(e).__name__, str(e))
        result = desk.mark(reply)
        root.set_attribute("deadwood.passed", result["passed"])
        for name, ok in result["checks"].items():
            root.set_attribute(f"deadwood.{name}", ok)
        root.set_attribute("deadwood.end", end)
        root.set_attribute("gen_ai.usage.input_tokens", use["in"])
        root.set_attribute("gen_ai.usage.output_tokens", use["out"])
    return {"run_id": run_id, "trace_id": trace_id, "variant": variant, "case_id": case["case_id"], "kind": case["kind"],
            "repeat": repeat, "model": model, "end": end, "model_calls": calls, "tokens_in": use["in"], "tokens_out": use["out"],
            "seconds": round(time.time() - began, 2), **result, "expected_refund": case["expected_refund"],
            "message": case["message"], "reply": reply, "events": desk.events}
