from typing import Dict, Set, Optional
from .contracts import IdentityContext, PolicyVerdict, ToolTier

class PolicyEngine:
    """
    Governs external MCP tool access.
    Salesforce Hosted MCP handles CRM CRUD/FLS; this gateway governs:
    - Jira, PagerDuty, Billing, Postgres
    """
    
    def __init__(self, allowlist: Dict[str, ToolTier]):
        self.allowlist = allowlist

    def evaluate(self, identity: IdentityContext, tool_name: str) -> PolicyVerdict:
        if tool_name not in self.allowlist:
            return PolicyVerdict(
                allowed=False, 
                reason=f"Tool '{tool_name}' not in allowlist", 
                required_tier=ToolTier.READ
            )
        
        required_tier = self.allowlist[tool_name]
        
        # Identity logic: privileged_write requires 'admin' or 'operator' role
        if required_tier == ToolTier.PRIVILEGED_WRITE:
            if not any(role in ["admin", "operator"] for role in identity.roles):
                return PolicyVerdict(
                    allowed=False,
                    reason=f"Privileged write to '{tool_name}' requires admin/operator role",
                    required_tier=required_tier
                )
        
        return PolicyVerdict(allowed=True, required_tier=required_tier)

# Default synthetic policy for demo/testing
DEFAULT_ALLOWLIST = {
    "jira.get_issue": ToolTier.READ,
    "jira.create_issue": ToolTier.PROPOSE,
    "pagerduty.trigger": ToolTier.PRIVILEGED_WRITE,
    "billing.update_subscription": ToolTier.PRIVILEGED_WRITE,
    "postgres.query": ToolTier.READ,
}
