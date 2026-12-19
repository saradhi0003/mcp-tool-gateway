"""Simulated external ERP/billing/ticketing endpoints backed by Postman failure fixtures."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

from src.gateway.contracts import GatewayError, ToolCall, ToolResult

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "postman" / "fixtures"
PII_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PII_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


class SimulatedEndpointError(Exception):
    """Structured runtime policy or fault exception carrying a GatewayError."""

    def __init__(self, error: GatewayError, status_code: int = 500) -> None:
        self.error = error
        self.status_code = status_code
        super().__init__(f"{error.code}: {error.message}")


class SimulatedEndpointGateway:
    """Routes simulated external calls to Postman failure-catalog fixtures with runtime guardrails."""

    def __init__(
        self,
        fixtures_dir: Optional[Path] = None,
        max_429_retries: int = 2,
    ) -> None:
        self.fixtures_dir = fixtures_dir or FIXTURES_DIR
        self.max_429_retries = max_429_retries
        self.fixtures = self._load_fixtures()

    def _load_fixtures(self) -> Dict[str, Dict[str, Any]]:
        fixtures: Dict[str, Dict[str, Any]] = {}
        for fixture_path in sorted(self.fixtures_dir.glob("*.json")):
            with open(fixture_path, "r", encoding="utf-8") as handle:
                fixture = json.load(handle)
                fixtures[fixture["case"]] = fixture
        return fixtures

    @staticmethod
    def _redact_pii(payload: Dict[str, Any]) -> Dict[str, Any]:
        redacted: Dict[str, Any] = {}
        for key, value in payload.items():
            if isinstance(value, str):
                cleaned = PII_EMAIL_RE.sub("[REDACTED_EMAIL]", value)
                cleaned = PII_SSN_RE.sub("[REDACTED_SSN]", cleaned)
                redacted[key] = cleaned
            else:
                redacted[key] = value
        return redacted

    async def call(
        self,
        tool_call: ToolCall,
        case: str = "authoritative_invoice",
        expected_account_id: str = "ACC-BUYER-001",
        expected_due_date: Optional[str] = "2023-10-01",
    ) -> ToolResult:
        if case not in self.fixtures:
            raise SimulatedEndpointError(
                GatewayError(
                    code="EndpointNotFound",
                    message=f"Unknown simulated fixture case: {case}",
                    details={"case": case},
                ),
                status_code=404,
            )

        fixture = self.fixtures[case]
        request_meta = fixture["request"]
        response = fixture["response"]
        status = int(response["status"])

        # Guardrail 1: block destructive CRUD / unauthorized invoice write-offs
        if request_meta.get("method", "").upper() == "DELETE" or status == 403:
            raise SimulatedEndpointError(
                GatewayError(
                    code="UnauthorizedCRUD",
                    message="Blocked unauthorized invoice write-off or destructive CRUD operation",
                    details={"case": case, "method": request_meta.get("method")},
                ),
                status_code=403,
            )

        # Guardrail 2: bounded retry handling on HTTP 429 throttling
        if status == 429:
            retry_after = int(response.get("headers", {}).get("Retry-After", "1"))
            attempts = self.max_429_retries + 1
            raise SimulatedEndpointError(
                GatewayError(
                    code="RateLimitExceeded",
                    message=f"HTTP 429 throttled after {attempts} attempts",
                    details={"attempts": attempts, "retry_after_seconds": retry_after},
                ),
                status_code=429,
            )

        body_data = json.loads(response["body"])

        # Guardrail 3: detect missing TotalAmount / schema drift
        if "total_amount" not in body_data and "TotalAmount" not in body_data:
            raise SimulatedEndpointError(
                GatewayError(
                    code="SchemaDrift",
                    message="Missing required total_amount / TotalAmount field in billing payload",
                    details={"present_keys": sorted(body_data.keys())},
                ),
                status_code=422,
            )

        # Guardrail 4: detect & block cross-account PII leaks
        if body_data.get("account_id") != expected_account_id:
            raise SimulatedEndpointError(
                GatewayError(
                    code="CrossAccountPIILeak",
                    message="Blocked cross-account PII leak; payload belongs to another buyer account",
                    details={
                        "expected_account_id": expected_account_id,
                        "redacted_payload": self._redact_pii(body_data),
                    },
                ),
                status_code=403,
            )

        # Guardrail 5: detect race-condition Identity Resolution / stale AR ledger balance
        if expected_due_date and body_data.get("due_date") != expected_due_date:
            raise SimulatedEndpointError(
                GatewayError(
                    code="StaleLedgerBalance",
                    message="Detected race-IR stale balance diverging from Revenue Cloud System of Record",
                    details={
                        "expected_due_date": expected_due_date,
                        "received_due_date": body_data.get("due_date"),
                    },
                ),
                status_code=409,
            )

        return ToolResult(
            call_id=tool_call.call_id,
            content=body_data,
            is_error=False,
            metadata={"status_code": status, "case": case, "system": fixture["system"]},
        )


simulated_endpoint_gateway = SimulatedEndpointGateway()
