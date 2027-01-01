import asyncio
import json
import uuid

import click

from .approvals import ApprovalManager, IdempotencyRegistry
from .contracts import IdentityContext, ToolCall
from .policy import DEFAULT_ALLOWLIST, PolicyEngine
from .router import ModelRouter
from .saga import SagaCoordinator
from .tracing import OTelJSONLTracer


@click.group()
def cli():
    pass


def _identity(roles: list[str]) -> IdentityContext:
    return IdentityContext(
        user_id="user_demo",
        org_id="org_demo",
        oauth_token="synthetic-pkce-token",
        roles=roles,
    )


@cli.command()
@click.option("--tool", default="jira.get_issue")
@click.option("--trace-out", default="traces.jsonl", show_default=True)
def demo(tool: str, trace_out: str):
    """Run synthetic tool calls through the gateway and write an OTel JSONL trace."""

    async def run():
        engine = PolicyEngine(DEFAULT_ALLOWLIST)
        router = ModelRouter(engine)
        tracer = OTelJSONLTracer(output_path=trace_out)
        admin = _identity(["admin"])
        reader = _identity(["user"])

        allowed = ToolCall(
            call_id=str(uuid.uuid4()),
            tool_name=tool,
            arguments={
                "id": "PROJ-1",
                "user_email": "alex.reader@example.test",
                "phone": "555-0142",
            },
        )
        click.echo(f"Routing allowed tool call: {tool}...")
        allowed_result = await router.route_tool_call(admin, allowed)
        tracer.record_span(
            "tool_call",
            allowed.model_dump(),
            allowed_result.model_dump(),
            attributes={"policy_tier": "read", "identity_role": "admin"},
        )
        click.echo(f"Allowed result: {json.dumps(allowed_result.model_dump(), indent=2)}")

        denied = ToolCall(
            call_id=str(uuid.uuid4()),
            tool_name="pagerduty.trigger",
            arguments={"alert": "synthetic-disk-full", "owner_email": "oncall@example.test"},
        )
        click.echo("Routing privileged write as a non-admin identity...")
        denied_result = await router.route_tool_call(reader, denied)
        tracer.record_span(
            "tool_call",
            denied.model_dump(),
            denied_result.model_dump(),
            attributes={
                "policy_tier": "privileged_write",
                "identity_role": "user",
                "flagged": True,
            },
        )
        click.echo(f"Denied result: {json.dumps(denied_result.model_dump(), indent=2)}")

        approvals = ApprovalManager()
        saga = SagaCoordinator(router, approvals, IdempotencyRegistry())
        steps = [
            ToolCall(call_id="saga-read-1", tool_name="jira.get_issue", arguments={"id": "PROJ-1"}),
            ToolCall(
                call_id="saga-read-2",
                tool_name="postgres.query",
                arguments={"q": "SELECT invoice_id FROM invoices WHERE account_id = 'ACC-BUYER-001'"},
            ),
        ]
        first = await saga.execute_saga(admin, steps, "demo-saga")
        replay = await saga.execute_saga(admin, steps, "demo-saga")
        tracer.record_span(
            "saga",
            {"idempotency_key_prefix": "demo-saga", "steps": [step.model_dump() for step in steps]},
            {
                "first_run": [result.model_dump() for result in first],
                "replay": [result.model_dump() for result in replay],
            },
            attributes={"idempotent_replay": True},
        )
        click.echo(
            "Saga replay idempotent: "
            + str(all(result.metadata.get("idempotent") for result in replay))
        )
        click.echo(f"Trace recorded to {trace_out}")

    asyncio.run(run())


@cli.command("export-eval")
@click.argument("input_trace")
@click.option("--out", default="golden_cases.jsonl")
def export_eval(input_trace, out):
    """Export flagged traces for evaluation."""
    tracer = OTelJSONLTracer()
    tracer.export_eval(input_trace, out)
    click.echo(f"Exported golden cases to {out}")


if __name__ == "__main__":
    cli()
