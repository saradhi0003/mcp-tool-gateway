import pytest
from gateway.contracts import IdentityContext, ToolTier
from gateway.policy import PolicyEngine, DEFAULT_ALLOWLIST

def test_policy_allowlist():
    engine = PolicyEngine(DEFAULT_ALLOWLIST)
    identity = IdentityContext(user_id="u1", org_id="o1", oauth_token="t1", roles=["user"])
    
    # Allowed read
    verdict = engine.evaluate(identity, "jira.get_issue")
    assert verdict.allowed is True
    assert verdict.required_tier == ToolTier.READ

    # Denied not in allowlist
    verdict = engine.evaluate(identity, "unknown_tool")
    assert verdict.allowed is False
    assert "not in allowlist" in verdict.reason

def test_privileged_write_restriction():
    engine = PolicyEngine(DEFAULT_ALLOWLIST)
    
    # Regular user denied
    user_identity = IdentityContext(user_id="u1", org_id="o1", oauth_token="t1", roles=["user"])
    verdict = engine.evaluate(user_identity, "pagerduty.trigger")
    assert verdict.allowed is False
    assert "requires admin/operator role" in verdict.reason

    # Admin allowed
    admin_identity = IdentityContext(user_id="u2", org_id="o1", oauth_token="t2", roles=["admin"])
    verdict = engine.evaluate(admin_identity, "pagerduty.trigger")
    assert verdict.allowed is True
