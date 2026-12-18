from typing import List, Optional, Any
from .contracts import ToolCall, ToolResult, IdentityContext, ToolTier
from .router import ModelRouter
from .approvals import ApprovalManager, IdempotencyRegistry

class SagaCoordinator:
    """
    Coordinates multi-step tool calls with partial-failure tracking and idempotency.
    """
    def __init__(
        self, 
        router: ModelRouter, 
        approval_manager: ApprovalManager,
        idempotency_registry: IdempotencyRegistry
    ):
        self.router = router
        self.approval_manager = approval_manager
        self.idempotency_registry = idempotency_registry

    async def execute_saga(
        self, 
        identity: IdentityContext, 
        steps: List[ToolCall],
        idempotency_key_prefix: str
    ) -> List[ToolResult]:
        results = []
        for i, step in enumerate(steps):
            step_key = f"{idempotency_key_prefix}:step:{i}"
            
            # Check idempotency
            if self.idempotency_registry.is_duplicate(step_key):
                results.append(ToolResult(
                    call_id=step.call_id,
                    content=self.idempotency_registry.get_result(step_key),
                    metadata={"idempotent": True}
                ))
                continue

            # Check Policy for Privileged Write
            verdict = self.router.policy_engine.evaluate(identity, step.tool_name)
            if verdict.required_tier == ToolTier.PRIVILEGED_WRITE:
                token = step.metadata.get("approval_token")
                if not token or not self.approval_manager.verify_token(step, token):
                    results.append(ToolResult(
                        call_id=step.call_id,
                        content={"error": "APPROVAL_REQUIRED", "message": "Missing or invalid approval token"},
                        is_error=True
                    ))
                    break # Stop saga on failure

            # Execute step
            result = await self.router.route_tool_call(identity, step)
            results.append(result)
            
            if result.is_error:
                break # Stop saga on failure
            
            # Record success for idempotency
            self.idempotency_registry.record_success(step_key, result.content)
            
        return results
