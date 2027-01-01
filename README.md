# MCP Tool Gateway

Policy-tiered tool gateway that redacts PII in traces and makes saga retries idempotent, runnable offline with synthetic data.

[![CI](https://github.com/saradhi0003/mcp-tool-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/saradhi0003/mcp-tool-gateway/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Live demo](https://img.shields.io/badge/demo-sample%20trace-blue.svg)](docs/demo/index.html)

**Live demo:** [static sample-trace page](docs/demo/index.html) · [CLI demo GIF](docs/demo/cli-demo.gif)

![Offline CLI demo showing an allowed read, a denied privileged write, and an idempotent saga replay](docs/demo/cli-demo.gif)

<!-- walkthrough: pending real-app recording -->

## The idea / problem

Agents that call ticketing, incident, billing, or SQL tools need a hard boundary around *what* they may do, *what* leaves the process, and *how* retries stay safe. Without that boundary, a prompt can escalate a read into a privileged write, leak PII into traces, or double-apply a multi-step change. This gateway keeps those decisions in code: allowlists, roles, redaction, and idempotency keys.

The current demo does not speak the MCP wire protocol and does not call live Jira, PagerDuty, billing, or Postgres. The CLI routes named tools through a synthetic Fast-to-Frontier mock and writes a redacted JSONL trace.

## Architecture

```mermaid
flowchart TD
    Caller[CLI demo or caller] --> Identity[IdentityContext: user, org, roles]
    Identity --> Policy{PolicyEngine allowlist}
    Policy -->|unknown tool| Deny[POLICY_DENIED]
    Policy -->|read or propose| Router[ModelRouter]
    Policy -->|privileged_write without admin or operator| Deny
    Policy -->|privileged_write with admin or operator| Router
    Router --> Breaker{Circuit breaker}
    Breaker -->|open| Open[CIRCUIT_OPEN]
    Breaker -->|closed or half-open| Mock[Synthetic Fast then Frontier mock]
    Saga[SagaCoordinator] --> Idem{IdempotencyRegistry}
    Idem -->|seen step key| Replay[Return stored result]
    Idem -->|new privileged_write| HMAC{HMAC approval token}
    HMAC -->|missing or invalid| NeedApproval[APPROVAL_REQUIRED]
    HMAC -->|valid| Router
    Idem -->|new read or propose| Router
    Mock --> Trace[OTelJSONLTracer redacts PII]
    Deny --> Trace
    Open --> Trace
    NeedApproval --> Trace
    Trace --> JSONL[JSONL trace file]
    JSONL --> Eval[export-eval golden cases]
    Fixtures[Postman JSON fixtures] --> Sim[SimulatedEndpointGateway]
```

Key decisions, matching the code:

- **Policy tiers are deterministic.** `DEFAULT_ALLOWLIST` marks tools as `read`, `propose`, or `privileged_write`. Unknown tools are denied. Privileged writes require an `admin` or `operator` role.
- **The router is a local mock.** Allowed calls go through a per-tool circuit breaker, then a synthetic Fast call that falls back to Frontier on failure. Successful mock results echo the tool arguments.
- **PII is stripped when traces are stored.** `OTelJSONLTracer` replaces emails, phone numbers, and SSNs in span inputs and outputs with `<EMAIL>`, `<PHONE>`, and `<SSN>`. CLI stdout still prints the synthetic demo values.
- **Sagas are idempotent.** Each step is keyed as `{prefix}:step:{n}`. A replay returns the recorded result instead of executing the tool again.
- **Privileged saga steps need a bound approval token.** HMAC tokens are tied to the tool name and canonical arguments. The signing secret comes from `APPROVAL_HMAC_SECRET`, or a synthetic default when that variable is unset.
- **Simulated ERP fixtures are a separate path.** `SimulatedEndpointGateway` loads the Postman failure catalog and enforces fixture guardrails. The CLI demo does not call that gateway.
- **Traces are OpenTelemetry-style JSONL.** Failed or flagged spans can be exported as golden eval cases. The tracer writes JSONL directly; it does not start the OpenTelemetry SDK.

## Features

- Allowlist policy with `read`, `propose`, and `privileged_write` tiers
- Role checks for privileged writes (`admin` or `operator`)
- HMAC approval tokens for privileged saga steps
- In-memory saga idempotency keyed by `{prefix}:step:{n}`
- Per-tool circuit breaker with a synthetic Fast-to-Frontier fallback
- PII redaction of emails, phones, and SSNs before JSONL traces are written
- Offline CLI demo with synthetic identities (`user_demo`, `org_demo`)
- Eval export of flagged or failed spans
- Postman predictable-failure catalog and simulated ERP guardrails for 429 throttling, schema drift, cross-account PII, stale ledger reads, and unauthorized write-offs

## Quickstart

Runs offline. No API keys, no live Jira or PagerDuty.

```bash
git clone https://github.com/saradhi0003/mcp-tool-gateway.git
cd mcp-tool-gateway
uv sync
uv run python -m src.gateway.cli demo --trace-out traces.jsonl
uv run python -m src.gateway.cli export-eval traces.jsonl --out golden_cases.jsonl
```

The demo uses synthetic identities and writes an OpenTelemetry-style JSONL trace. A committed sample from that path is in [`samples/sample-trace.jsonl`](samples/sample-trace.jsonl). The static page [`docs/demo/index.html`](docs/demo/index.html) renders that sample.

Optional: copy `.env.example` and set `APPROVAL_HMAC_SECRET` for local approval tokens.

## Tech stack

- Python 3.12+
- Click CLI (`python -m src.gateway.cli`)
- Pydantic contracts for identity, tool calls, and results
- pytest and pytest-asyncio
- uv for install and lockfile
- GitHub Actions CI
- Postman collection plus JSON fixtures for simulated ERP failures

## Testing

```bash
uv run pytest -q
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs on pushes and pull requests to `master` and `main`. It installs Python 3.12 with uv and runs the full pytest suite: policy allowlists and role checks, PII redaction, router fallback and circuit breaking, saga idempotency and approval gates, CLI trace redaction, and simulated endpoint guardrails. No linter is configured in this repo.

## Security & privacy

This repository uses sample and synthetic data only: `@example.test` / `@example.com` addresses, fake account IDs, and placeholder tokens. Do not point the demo at production systems or commit real tokens, org IDs, or customer data.

- Secrets stay out of the repo. Use environment variables; `.env.example` holds placeholders only.
- Policy, redaction, approval checks, and idempotency are deterministic code paths.
- Simulated ERP fixtures cover 429 throttling, schema drift, cross-account PII, stale ledger reads, and unauthorized write-offs.
- See [SECURITY.md](SECURITY.md) for reporting.

## Roadmap

- Hosted demo of the static sample-trace page
- More tool adapters beyond the synthetic allowlist
- MCP wire-protocol server in front of the gateway
- Durable idempotency storage beyond the in-memory registry
- HMAC approval checks on privileged writes that skip the saga coordinator

## One-pager

- Markdown: [docs/ONE-PAGER.md](docs/ONE-PAGER.md)
- Visual: [docs/one-pager.png](docs/one-pager.png)
- HTML: [docs/one-pager.html](docs/one-pager.html)

## License

MIT. See [LICENSE](LICENSE).
