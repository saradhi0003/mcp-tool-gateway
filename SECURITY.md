# Security Policy

## Supported versions

Security fixes are applied to the default branch of this repository.

## Reporting a vulnerability

Please report suspected vulnerabilities privately through GitHub Security Advisories for this repository, or by opening a GitHub issue that omits exploit details and secrets.

Do not include real tokens, customer data, or production identifiers in a report.

## Scope and data handling

This project is an offline prototype. The demo, tests, sample trace, and Postman fixtures use synthetic identities and fictional data only.

- Demo identities are `user_demo` and `org_demo`.
- Fixture addresses use `@example.test` or `@example.com`.
- `.env.example` contains a synthetic HMAC placeholder, not a production secret.
- `APPROVAL_HMAC_SECRET` should be set from the environment for any non-demo use.

Do not point the CLI demo at production systems.

## What this prototype does and does not do

The gateway enforces allowlists, role checks, trace redaction, saga idempotency, and HMAC approval tokens for privileged saga steps. It is not a hosted multi-tenant control plane, and the CLI demo does not call live external tools.
