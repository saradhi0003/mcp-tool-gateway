# MCP Tool Gateway

Cross-System MCP Control Plane & Trace-to-Eval Gateway.

## Architecture

```mermaid
graph TD
    SF[Salesforce Hosted MCP] -- OAuth PKCE --> GW[MCP Tool Gateway]
    GW -- Policy Check --> Tool[External Tools: Jira, PagerDuty, etc.]
    GW -- Redaction --> LLM[External LLMs]
    GW -- Tracing --> JSONL[OTel JSONL Traces]
```

## Boundary vs. Salesforce Hosted MCP

- **Salesforce Hosted MCP:** Enforces CRM CRUD/FLS, sharing rules, and Data 360 permissions. Authenticates users via OAuth 2.0 PKCE.
- **MCP Tool Gateway:** Preserves the user identity boundary. Governs access to *external* systems (Jira, PagerDuty, etc.) with explicit allowlists and model-routing budgets.

## Features

- **Policy-Driven Governance:** `read`, `propose`, `privileged_write` tiers.
- **Resilient Routing:** Automatic fallback from Fast to Frontier models; circuit breakers; jittered backoff.
- **Saga Coordination:** Idempotency for multi-step tool calls.
- **Eval Gateway:** PII redaction and OTel-compatible tracing for "Golden Case" export.

## Quickstart (2 minutes)

1. **Install Dependencies:**
   ```bash
   uv sync
   ```

2. **Run Demo:**
   ```bash
   uv run python -m src.gateway.cli demo
   ```

3. **Run Tests:**
   ```bash
   uv run pytest
   ```

4. **Export Evals:**
   ```bash
   uv run python -m src.gateway.cli export-eval traces.jsonl --out golden.jsonl
   ```
