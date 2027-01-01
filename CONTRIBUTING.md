# Contributing

Thanks for helping improve MCP Tool Gateway.

## Setup

Python 3.12+ and [uv](https://docs.astral.sh/uv/) are required.

```bash
git clone https://github.com/saradhi0003/mcp-tool-gateway.git
cd mcp-tool-gateway
uv sync
uv run pytest -q
```

## Making a change

1. Create a branch from `master`.
2. Keep demo data synthetic. Use `@example.test` or `@example.com` addresses and fake identifiers only.
3. Do not commit `.env` files, real tokens, or production traces.
4. Add or update tests for behavior changes.
5. Run `uv run pytest -q` before opening a pull request.
6. Open a pull request against `master` and fill in the pull request template.

## Demo commands

```bash
uv run python -m src.gateway.cli demo --trace-out traces.jsonl
uv run python -m src.gateway.cli export-eval traces.jsonl --out golden_cases.jsonl
```

`traces.jsonl` and `golden_cases.jsonl` are gitignored. The committed sample lives at `samples/sample-trace.jsonl`.

## Code of conduct

Be precise, keep claims aligned with the code, and treat security reports according to [SECURITY.md](SECURITY.md).
