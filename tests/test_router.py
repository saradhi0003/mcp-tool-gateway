import pytest
import asyncio
from gateway.contracts import IdentityContext, ToolCall, ModelTier
from gateway.policy import PolicyEngine, DEFAULT_ALLOWLIST
from gateway.router import ModelRouter

@pytest.mark.asyncio
async def test_router_fallback():
    engine = PolicyEngine(DEFAULT_ALLOWLIST)
    router = ModelRouter(engine)
    identity = IdentityContext(user_id="u1", org_id="o1", oauth_token="t1", roles=["admin"])
    
    call = ToolCall(call_id="c1", tool_name="jira.get_issue", arguments={"id": "1"})
    result = await router.route_tool_call(identity, call)
    
    assert result.is_error is False
    assert result.metadata["model_tier"] == ModelTier.FAST

@pytest.mark.asyncio
async def test_router_circuit_breaker():
    engine = PolicyEngine({"fail_tool": "read"})
    router = ModelRouter(engine)
    identity = IdentityContext(user_id="u1", org_id="o1", oauth_token="t1", roles=["admin"])
    call = ToolCall(call_id="c1", tool_name="fail_tool", arguments={})

    # Trigger failure 3 times to open circuit
    for _ in range(3):
        await router.route_tool_call(identity, call)
    
    result = await router.route_tool_call(identity, call)
    assert result.is_error is True
    assert "CIRCUIT_OPEN" in str(result.content)
