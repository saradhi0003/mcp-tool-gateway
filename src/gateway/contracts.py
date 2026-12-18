from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, RootModel

class ModelTier(str, Enum):
    FAST = "fast"
    FRONTIER = "frontier"

class ToolTier(str, Enum):
    READ = "read"
    PROPOSE = "propose"
    PRIVILEGED_WRITE = "privileged_write"

class ToolCall(BaseModel):
    call_id: str
    tool_name: str
    arguments: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)

class ToolResult(BaseModel):
    call_id: str
    content: Any
    is_error: bool = False
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)

class GatewayError(BaseModel):
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None

class IdentityContext(BaseModel):
    user_id: str
    org_id: str
    oauth_token: str  # Forwarded from Salesforce PKCE boundary
    roles: List[str] = Field(default_factory=list)

class PolicyVerdict(BaseModel):
    allowed: bool
    reason: Optional[str] = None
    required_tier: ToolTier
