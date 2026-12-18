import click
import asyncio
import json
import uuid
from .contracts import IdentityContext, ToolCall
from .policy import PolicyEngine, DEFAULT_ALLOWLIST
from .router import ModelRouter
from .tracing import OTelJSONLTracer

@click.group()
def cli():
    pass

@cli.command()
@click.option("--tool", default="jira.get_issue")
def demo(tool):
    """Run a demo tool call through the gateway."""
    async def run():
        engine = PolicyEngine(DEFAULT_ALLOWLIST)
        router = ModelRouter(engine)
        tracer = OTelJSONLTracer()
        
        identity = IdentityContext(
            user_id="user_123",
            org_id="org_456",
            oauth_token="synthetic-pkce-token",
            roles=["admin"]
        )
        
        call = ToolCall(
            call_id=str(uuid.uuid4()),
            tool_name=tool,
            arguments={"id": "PROJ-1", "user_email": "dev@example.com"}
        )
        
        click.echo(f"Routing tool call: {tool}...")
        result = await router.route_tool_call(identity, call)
        
        tracer.record_span("tool_call", call.model_dump(), result.model_dump())
        
        click.echo(f"Result: {json.dumps(result.model_dump(), indent=2)}")
        click.echo("Trace recorded to traces.jsonl")

    asyncio.run(run())

@cli.command()
@click.argument("input_trace")
@click.option("--out", default="golden_cases.jsonl")
def export_eval(input_trace, out):
    """Export flagged traces for evaluation."""
    tracer = OTelJSONLTracer()
    tracer.export_eval(input_trace, out)
    click.echo(f"Exported golden cases to {out}")

if __name__ == "__main__":
    cli()
