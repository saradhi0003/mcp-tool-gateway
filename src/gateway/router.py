import asyncio
from typing import Dict, List, Optional, Any
from .contracts import (
    ToolCall, ToolResult, ModelTier, GatewayError, 
    IdentityContext, PolicyVerdict
)
from .policy import PolicyEngine
from .resilience import CircuitBreaker, with_retry

class ModelRouter:
    def __init__(self, policy_engine: PolicyEngine):
        self.policy_engine = policy_engine
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.budgets: Dict[str, float] = {} # tenant_id -> USD

    async def route_tool_call(
        self, 
        identity: IdentityContext, 
        tool_call: ToolCall,
        deadline_ms: int = 5000
    ) -> ToolResult:
        # 1. Policy Check
        verdict = self.policy_engine.evaluate(identity, tool_call.tool_name)
        if not verdict.allowed:
            return ToolResult(
                call_id=tool_call.call_id,
                content=GatewayError(code="POLICY_DENIED", message=verdict.reason or "Denied"),
                is_error=True
            )

        # 2. Circuit Breaker
        cb = self.circuit_breakers.setdefault(tool_call.tool_name, CircuitBreaker())
        if not cb.can_execute():
            return ToolResult(
                call_id=tool_call.call_id,
                content=GatewayError(code="CIRCUIT_OPEN", message=f"Circuit for {tool_call.tool_name} is open"),
                is_error=True
            )

        # 3. Execution with Fallback (Fast -> Frontier)
        try:
            return await asyncio.wait_for(
                self._execute_with_fallback(tool_call),
                timeout=deadline_ms / 1000.0
            )
        except asyncio.TimeoutError:
            cb.record_failure()
            return ToolResult(
                call_id=tool_call.call_id,
                content=GatewayError(code="TIMEOUT", message="Execution timed out"),
                is_error=True
            )
        except Exception as e:
            cb.record_failure()
            return ToolResult(
                call_id=tool_call.call_id,
                content=GatewayError(code="INTERNAL_ERROR", message=str(e)),
                is_error=True
            )

    async def _execute_with_fallback(self, tool_call: ToolCall) -> ToolResult:
        # Simulate Fast Model
        try:
            result = await self._mock_model_call(tool_call, ModelTier.FAST)
            return result
        except Exception:
            # Fallback to Frontier
            return await self._mock_model_call(tool_call, ModelTier.FRONTIER)

    async def _mock_model_call(self, tool_call: ToolCall, tier: ModelTier) -> ToolResult:
        # Synthetic mock logic
        await asyncio.sleep(0.1 if tier == ModelTier.FAST else 0.3)
        if tool_call.tool_name == "fail_tool":
            raise Exception("Simulated Failure")
        
        return ToolResult(
            call_id=tool_call.call_id,
            content={"status": "success", "tier": tier, "data": tool_call.arguments},
            metadata={"model_tier": tier}
        )
