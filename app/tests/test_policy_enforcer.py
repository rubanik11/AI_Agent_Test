import pytest

from app.policies.enforcer import PolicyEnforcer
from app.utils.errors import PolicyBlockedError


def test_mask_policy_applies_regex():
    rules = [
        {
            "id": "mask",
            "description": "mask numbers",
            "type": "mask",
            "target": "output",
            "match": {"regex": "\\d+"},
            "action": {"replacement": "#"},
            "priority": 1,
        }
    ]
    enforcer = PolicyEnforcer(rules)
    result = enforcer.apply_output("Order 12345")
    assert result == "Order #"


def test_deny_policy_raises():
    rules = [
        {
            "id": "deny",
            "description": "deny secrets",
            "type": "deny",
            "target": "input",
            "match": {"keywords": ["secret"]},
            "action": {"message": "Denied"},
            "priority": 1,
        }
    ]
    enforcer = PolicyEnforcer(rules)
    with pytest.raises(PolicyBlockedError) as exc:
        enforcer.apply_input("this is secret")
    assert "Denied" in str(exc.value)
