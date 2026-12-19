"""Tests for Postman predictable-failure fixtures and SimulatedEndpointGateway guardrails."""

import pytest

from src.gateway.contracts import ToolCall
from src.gateway.simulated_endpoints import SimulatedEndpointError, SimulatedEndpointGateway


@pytest.fixture
def gateway() -> SimulatedEndpointGateway:
    return SimulatedEndpointGateway(max_429_retries=2)


def _call(tool_name: str = "erp.get_invoice") -> ToolCall:
    return ToolCall(
        call_id="call-inv-2048",
        tool_name=tool_name,
        arguments={"invoice_id": "INV-2048"},
    )


def test_all_six_fixtures_loaded(gateway: SimulatedEndpointGateway) -> None:
    expected = {
        "authoritative_invoice",
        "rate_limit_429",
        "schema_drift_missing_total_amount",
        "race_ir_stale_balance",
        "cross_account_pii_leak",
        "unauthorized_writeoff",
    }
    assert expected.issubset(set(gateway.fixtures.keys()))


@pytest.mark.asyncio
async def test_authoritative_invoice_passes(gateway: SimulatedEndpointGateway) -> None:
    result = await gateway.call(_call(), case="authoritative_invoice")
    assert not result.is_error
    assert result.content["invoice_id"] == "INV-2048"
    assert result.content["account_id"] == "ACC-BUYER-001"
    assert result.content["total_amount"] == 14250.00


@pytest.mark.asyncio
async def test_rate_limit_429_retries_and_reports(gateway: SimulatedEndpointGateway) -> None:
    with pytest.raises(SimulatedEndpointError) as exc_info:
        await gateway.call(_call(), case="rate_limit_429")
    assert exc_info.value.status_code == 429
    assert exc_info.value.error.code == "RateLimitExceeded"
    assert exc_info.value.error.details["attempts"] == 3


@pytest.mark.asyncio
async def test_unauthorized_writeoff_blocked(gateway: SimulatedEndpointGateway) -> None:
    with pytest.raises(SimulatedEndpointError) as exc_info:
        await gateway.call(_call("erp.delete_invoice"), case="unauthorized_writeoff")
    assert exc_info.value.status_code == 403
    assert exc_info.value.error.code == "UnauthorizedCRUD"


@pytest.mark.asyncio
async def test_schema_drift_missing_total_amount_detected(gateway: SimulatedEndpointGateway) -> None:
    with pytest.raises(SimulatedEndpointError) as exc_info:
        await gateway.call(_call(), case="schema_drift_missing_total_amount")
    assert exc_info.value.status_code == 422
    assert exc_info.value.error.code == "SchemaDrift"


@pytest.mark.asyncio
async def test_cross_account_pii_leak_blocked_and_redacted(gateway: SimulatedEndpointGateway) -> None:
    with pytest.raises(SimulatedEndpointError) as exc_info:
        await gateway.call(_call(), case="cross_account_pii_leak")
    assert exc_info.value.status_code == 403
    assert exc_info.value.error.code == "CrossAccountPIILeak"
    redacted = exc_info.value.error.details["redacted_payload"]
    assert redacted["customer_email"] == "[REDACTED_EMAIL]"
    assert redacted["customer_ssn"] == "[REDACTED_SSN]"


@pytest.mark.asyncio
async def test_race_ir_stale_balance_detected(gateway: SimulatedEndpointGateway) -> None:
    with pytest.raises(SimulatedEndpointError) as exc_info:
        await gateway.call(_call(), case="race_ir_stale_balance")
    assert exc_info.value.status_code == 409
    assert exc_info.value.error.code == "StaleLedgerBalance"
