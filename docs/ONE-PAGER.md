# MCP Tool Gateway: guardrails for agent tool calls

A control point that every agent tool call passes through, so access, privacy and retries are handled by rules, not by the model.

Built by Raghu Ramaraju · [github.com/saradhi0003](https://github.com/saradhi0003)

Fictional data · personal project

Visual one-pager: [docs/one-pager.png](one-pager.png) · [docs/one-pager.html](one-pager.html)

## 1. What it is

A gateway that sits between AI agents and the tools they call through MCP. It decides what each tool may do, strips personal data from what gets logged, and makes retries safe.

## The idea

Agents that call ticketing, incident, billing, or SQL tools need a hard boundary around what they may do, what leaves the process, and how retries stay safe. This project keeps those decisions in code: allowlists, roles, redaction, and idempotency keys. The runnable demo uses synthetic tools and identities only.

## 2. How it works at a glance

1. **Request.** An agent asks to call a tool.
2. **Policy.** The gateway checks the tool's tier and the caller's role.
3. **Run.** Allowed calls run; unknown tools are denied.
4. **Trace.** Inputs and outputs are logged with personal data removed.

## 3. Key features

- **Policy tiers.** Tools are marked read, propose or privileged write.
- **Role checks.** Privileged writes need an admin or operator role.
- **PII redaction.** Emails, phones and IDs become typed placeholders.
- **Safe retries.** Replayed steps return the saved result, not a second run.
- **Traces.** OpenTelemetry-style traces for every call.
- **Offline demo.** Runs end to end with synthetic data.

## 4. Built with

Python · MCP · OpenTelemetry · pytest · GitHub Actions

## Demo

- Offline CLI: `uv run python -m src.gateway.cli demo --trace-out traces.jsonl`
- Sample trace: [samples/sample-trace.jsonl](../samples/sample-trace.jsonl)
- Static demo page: [docs/demo/index.html](demo/index.html)

## 5. Live vs next

**Live today**

- Gateway with tests
- Sample trace and diagram

**Next**

- More tool adapters
- Hosted demo
