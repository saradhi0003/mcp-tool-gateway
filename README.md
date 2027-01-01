# MCP Tool Gateway

[![One-page overview](docs/one-pager.png)](docs/one-pager.png)

A governed control plane for MCP tool calls: policy tiers, PII redaction, saga idempotency, and OpenTelemetry traces, runnable offline with synthetic data.

[![CI](https://github.com/saradhi0003/mcp-tool-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/saradhi0003/mcp-tool-gateway/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)

## Problem

Agents that call Jira, PagerDuty, billing, or SQL through MCP need a hard boundary around *what* they may do, *what* leaves the process, and *how* retries stay safe. Without that boundary, a prompt can escalate a read into a privileged write, leak PII into traces, or double-apply a multi-step change. This gateway keeps those decisions in code: allowlists, roles, redaction, and idempotency keys.

## Architecture

```mermaid
flowchart TD
    Client[MCP client or agent] --> Identity[Forwarded identity and roles]
    Identity --> Policy{Policy tiers}
    Policy -->|read| Router[Model router and circuit breaker]
    Policy -->|propose| Router
    Policy -->|privileged_write| Approval[Admin or operator role plus HMAC approval]
    Approval --> Saga[Saga coordinator]
    Router --> Saga
    Saga --> Idem[Idempotency registry]
    Idem --> Tools[Synthetic external tools]
    Tools --> Redact[PII redaction]
    Redact --> OTel[OpenTelemetry JSONL traces]
    OTel --> Eval[Golden-case eval export]
```

Key decisions:

- **Policy tiers are deterministic.** Tools are allowlisted as `read`, `propose`, or `privileged_write`. Unknown tools are denied. Privileged writes require an `admin` or `operator` role.
- **PII is stripped before traces are stored.** Emails, phone numbers, and SSNs in tool inputs and outputs are replaced with typed placeholders.
- **Sagas are idempotent.** Each step is keyed as `{prefix}:step:{n}`. A replay returns the recorded result instead of executing the tool again.
- **Privileged writes need a bound approval token.** HMAC tokens are tied to the tool name and canonical arguments. The signing secret comes from `APPROVAL_HMAC_SECRET`.
- **Traces are OpenTelemetry-style JSONL.** Failed or flagged spans can be exported as golden eval cases.

Salesforce Hosted MCP, when present, still owns CRM CRUD, field-level security, and sharing. This gateway governs *external* tools and preserves the forwarded user identity.

## Quickstart

Runs offline. No API keys, no live Jira or PagerDuty.

```bash
git clone https://github.com/saradhi0003/mcp-tool-gateway.git
cd mcp-tool-gateway
uv sync
uv run python -m src.gateway.cli demo --trace-out traces.jsonl
uv run python -m src.gateway.cli export-eval traces.jsonl --out golden_cases.jsonl
```

The demo uses synthetic identities (`user_demo`, `@example.test` emails) and writes an OpenTelemetry-style JSONL trace. A committed sample from that path is in [`samples/sample-trace.jsonl`](samples/sample-trace.jsonl).

Optional: copy `.env.example` and set `APPROVAL_HMAC_SECRET` for local approval tokens.

## Tests

```bash
uv run pytest -q
```

CI (`.github/workflows/ci.yml`) runs on pushes and pull requests to `master` and `main`. It installs Python 3.12 with uv and runs the full pytest suite: policy allowlists and role checks, PII redaction, router fallback and circuit breaking, saga idempotency and approval gates, and simulated endpoint guardrails.

## Demo

This is a CLI library, so the demo is the offline command above plus the committed sample trace. The sample shows:

1. An allowed `jira.get_issue` call whose synthetic email and phone are redacted in the span.
2. A denied `pagerduty.trigger` call from a non-admin identity, flagged for eval export.
3. A two-step saga whose replay is marked idempotent.

## Security and guardrails

- Secrets stay out of the repo. Use environment variables; `.env.example` holds placeholders only.
- Policy, redaction, approval checks, and idempotency are deterministic code paths. Model routing in this repo is a synthetic Fast-to-Frontier fallback used for local demos.
- Simulated ERP fixtures cover 429 throttling, schema drift, cross-account PII, stale ledger reads, and unauthorized write-offs. Those fixtures use `@example.com` / `@example.test` addresses and fake identifiers only.
- Do not point the demo at production systems or commit real tokens, org IDs, or customer data.

## License

MIT. See [LICENSE](LICENSE).
