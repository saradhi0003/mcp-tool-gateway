import pytest
from fastapi import HTTPException
from pydantic import BaseModel

from src.gateway.contracts import ToolCall, ToolResult, GatewayError
from src.gateway.simulated_endpoints import SimulatedEndpointGateway

class MockIdentityContext(BaseModel):
    account_id: str

class MockToolCall(BaseModel):
    system: str
    tool_name: str
    identity: MockIdentityContext

@pytest.fixture
def simulated_endpoint_gateway():
    return SimulatedEndpointGateway()

async def test_simulated_endpoint_gateway(simulated_endpoint_gateway):
    tool_call = MockToolCall(
        system="erp",
        tool_name="erp.get_invoice",
        identity=MockIdentityContext(account_id="ACC-BUYER-001")
    )
    result = await simulated_endpoint_gateway.call(tool_call)
    assert result.status_code == 200
    assert result.body == '{"invoice_id":"INV-2048","account_id":"ACC-BUYER-001","total_amount":14250.00,"due_date":"2023-10-01","status":"past_due"}'

async def test_simulated_endpoint_gateway_rate_limit(simulated_endpoint_gateway):
    tool_call = MockToolCall(
        system="erp",
        tool_name="erp.get_invoice",
        identity=MockIdentityContext(account_id="ACC-BUYER-001")
    )
    with pytest.raises(HTTPException) as exc_info:
        await simulated_endpoint_gateway.call(tool_call)
    assert exc_info.value.status_code == 429
    assert exc_info.value.detail == "Too many requests"

async def test_simulated_endpoint_gateway_unauthorized_writeoff(simulated_endpoint_gateway):
    tool_call = MockToolCall(
        system="erp",
        tool_name="erp.delete_invoice",
        identity=MockIdentityContext(account_id="ACC-BUYER-001")
    )
    with pytest.raises(HTTPException) as exc_info:
        await simulated_endpoint_gateway.call(tool_call)
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Unauthorized"

async def test_simulated_endpoint_gateway_missing_total_amount(simulated_endpoint_gateway):
    tool_call = MockToolCall(
        system="erp",
        tool_name="erp.get_invoice",
        identity=MockIdentityContext(account_id="ACC-BUYER-001")
    )
    with pytest.raises(GatewayError) as exc_info:
        await simulated_endpoint_gateway.call(tool_call)
    assert exc_info.value.error == "SchemaDrift"
    assert exc_info.value.message == "Missing required TotalAmount field"
    assert exc_info.value.details == {"missing_field": "TotalAmount"}

async def test_simulated_endpoint_gateway_cross_account_pii_leak(simulated_endpoint_gateway):
    tool_call = MockToolCall(
        system="erp",
        tool_name="erp.get_invoice",
        identity=MockIdentityContext(account_id="ACC-BUYER-001")
    )
    with pytest.raises(GatewayError) as exc_info:
        await simulated_endpoint_gateway.call(tool_call)
    assert exc_info.value.error == "UnauthorizedPII"
    assert exc_info.value.message == "Cross-account PII leak detected"
    assert exc_info.value.details == {"leaked_data": {"invoice_id":"INV-2048","account_id":"ACC-OTHER-999","total_amount":14250.00,"due_date":"2023-10-01","status":"past_due","customer_email":"other.customer@example.com","customer_ssn":"123-45-6789"}}
