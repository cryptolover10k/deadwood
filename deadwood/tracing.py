"""All Sentry code lives here. Written for sentry-sdk 3.x."""
import json
import time
from contextlib import contextmanager

import sentry_sdk
from sentry_sdk.integrations.openai import OpenAIIntegration

AGENT = "deadwood-refund-agent"


def init(dsn, release):
    sentry_sdk.init(
        dsn=dsn,
        release=release,
        environment="experiment",
        traces_sample_rate=1.0,
        data_collection={"gen_ai": {"inputs": True, "outputs": True}},
        # We write our own chat spans. Leaving this on would count every model call twice.
        disabled_integrations=[OpenAIIntegration()],
    )


def text(role, content):
    return {"role": role, "parts": [{"type": "text", "content": content}]}


def _span(name, op, attrs, root=False):
    attributes = {"sentry.op": f"gen_ai.{op}", "gen_ai.operation.name": op,
                  "gen_ai.agent.name": AGENT, **attrs}
    kw = {"parent_span": None} if root else {}
    return sentry_sdk.start_span(name=name, attributes=attributes, **kw)


@contextmanager
def agent_span(run_id, variant, case, repeat, model, provider, system, user):
    with sentry_sdk.new_scope() as scope:
        # Without this, every run in one process shares a single trace.
        sentry_sdk.traces.new_trace()
        for k, v in {"gen_ai.conversation.id": run_id, "deadwood.run_id": run_id, "deadwood.variant": variant,
                     "deadwood.kind": case["kind"], "deadwood.case": case["case_id"], "deadwood.repeat": repeat}.items():
            scope.set_attribute(k, v)
        with _span(f"invoke_agent {AGENT}", "invoke_agent", {
            "gen_ai.request.model": model, "gen_ai.provider.name": provider,
            "gen_ai.system_instructions": system,
            "gen_ai.input.messages": json.dumps([text("user", user)]),
        }, root=True) as span:
            yield span


def chat_span(model, provider, messages):
    return _span(f"chat {model}", "chat", {
        "gen_ai.request.model": model, "gen_ai.provider.name": provider,
        "gen_ai.input.messages": json.dumps(messages)})


def tool_span(name, args):
    return _span(f"execute_tool {name}", "execute_tool", {
        "gen_ai.tool.name": name, "gen_ai.tool.call.arguments": args})


def fail(span, kind, message=""):
    span.status = "error"
    span.set_attribute("error.type", kind)
    if message:
        span.set_attribute("sentry.status.message", message[:200])


def drain(seconds=1.0):
    """Let the background sender finish, then flush. Call after every run and before exit."""
    time.sleep(seconds)
    sentry_sdk.flush(timeout=15)
