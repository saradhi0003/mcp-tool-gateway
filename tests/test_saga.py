import pytest
from gateway.contracts import IdentityContext, ToolCall
from gateway.policy import PolicyEngine, DEFAULT_ALLOWLIST
from gateway.router import ModelRouter
from gateway.approvals import ApprovalManager, IdempotencyRegistry
from gateway.saga import SagaCoordinator

@pytest.mark.asyncio
async def test_saga_idempotency():
    engine = PolicyEngine(DEFAULT_ALLOWLIST)
    router = ModelRouter(engine)
    approvals = ApprovalManager()
    idempotency = IdempotencyRegistry()
    saga = SagaCoordinator(router, approvals, idempotency)
    
    identity = IdentityContext(user_id="u1", org_id="o1", oauth_token="t1", roles=["admin"])
    steps = [
        ToolCall(call_id="s1", tool_name="jira.get_issue", arguments={"id": "1"}),
        ToolCall(call_id="s2", tool_name="postgres.query", arguments={"q": "SELECT 1"})
    ]
    
    # First execution
    results1 = await saga.execute_saga(identity, steps, "saga123")
    assert len(results1) == 2
    assert results1[0].metadata.get("idempotent") is not True

    # Second execution (should be idempotent)
    results2 = await saga.execute_saga(identity, steps, "saga123")
    assert len(results2) == 2
    assert results2[0].metadata.get("idempotent") is True

@pytest.mark.asyncio
async def test_saga_approval_required():
    engine = PolicyEngine(DEFAULT_ALLOWLIST)
    router = ModelRouter(engine)
    approvals = ApprovalManager()
    idempotency = IdempotencyRegistry()
    saga = SagaCoordinator(router, approvals, idempotency)
    
    identity = IdentityContext(user_id="u1", org_id="o1", oauth_token="t1", roles=["admin"])
    
    # Step requires privileged_write (pagerduty.trigger)
    call = ToolCall(call_id="s1", tool_name="pagerduty.trigger", arguments={"alert": "critical"})
    
    # Fail without token
    results = await saga.execute_saga(identity, [call], "saga456")
    assert results[0].is_error is True
    assert "APPROVAL_REQUIRED" in str(results[0].content)

    # Succeed with token
    token = approvals.generate_token(call)
    call.metadata["approval_token"] = token
    results = await saga.execute_saga(identity, [call], "saga456_retry")
    assert results[0].is_error is False
