import json
from pathlib import Path

from click.testing import CliRunner

from src.gateway.cli import cli


def test_demo_writes_redacted_trace(tmp_path: Path) -> None:
    trace_path = tmp_path / "traces.jsonl"
    result = CliRunner().invoke(cli, ["demo", "--trace-out", str(trace_path)])
    assert result.exit_code == 0, result.output
    assert "Saga replay idempotent: True" in result.output

    spans = [json.loads(line) for line in trace_path.read_text().splitlines()]
    assert len(spans) == 3

    allowed = spans[0]
    assert allowed["input"]["arguments"]["user_email"] == "<EMAIL>"
    assert allowed["input"]["arguments"]["phone"] == "<PHONE>"
    assert allowed["output"]["is_error"] is False

    denied = spans[1]
    assert denied["output"]["is_error"] is True
    assert denied["output"]["content"]["code"] == "POLICY_DENIED"
    assert denied["attributes"]["flagged"] is True

    saga = spans[2]
    assert saga["attributes"]["idempotent_replay"] is True
    assert all(step["metadata"].get("idempotent") for step in saga["output"]["replay"])
