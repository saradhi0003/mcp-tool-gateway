import hashlib
import json
import hmac
from typing import Dict, Optional, Any
from .contracts import ToolCall

class ApprovalManager:
    """
    Manages short-lived HMAC-signed approval tokens for privileged writes.
    """
    def __init__(self, secret: str = "synthetic-dev-secret"):
        self.secret = secret.encode()

    def generate_token(self, tool_call: ToolCall) -> str:
        # Bind token to tool name + canonical argument hash
        canonical_args = json.dumps(tool_call.arguments, sort_keys=True)
        payload = f"{tool_call.tool_name}:{canonical_args}"
        signature = hmac.new(self.secret, payload.encode(), hashlib.sha256).hexdigest()
        return signature

    def verify_token(self, tool_call: ToolCall, token: str) -> bool:
        expected = self.generate_token(tool_call)
        return hmac.compare_digest(expected, token)

class IdempotencyRegistry:
    """
    Tracks cross-system idempotency keys to prevent duplicate execution.
    """
    def __init__(self):
        self.registry: Dict[str, Any] = {}

    def is_duplicate(self, key: str) -> bool:
        return key in self.registry

    def record_success(self, key: str, result: Any):
        self.registry[key] = result

    def get_result(self, key: str) -> Optional[Any]:
        return self.registry.get(key)
