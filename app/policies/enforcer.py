"""Policy enforcement for inputs, outputs, and retrieval parameters."""
from __future__ import annotations

import re
from typing import Any

from app.policies.models import PolicyRule
from app.utils.errors import PolicyBlockedError


class PolicyEnforcer:
    """Apply policy rules deterministically by priority."""

    def __init__(self, rules: list[dict[str, Any]]) -> None:
        self.rules = sorted((PolicyRule.from_dict(rule) for rule in rules), key=lambda r: r.priority)

    def apply_input(self, text: str) -> str:
        """Apply input-targeted policies, returning possibly transformed text."""
        return self._apply(text, target="input")

    def apply_output(self, text: str) -> str:
        return self._apply(text, target="output")

    def apply_retrieval(self, top_k: int) -> int:
        for rule in self._rules_for_target("retrieval"):
            if self._matches(rule):
                if rule.type == "limit":
                    limit = int(rule.action.get("top_k", top_k))
                    top_k = min(top_k, limit)
        return top_k

    def _apply(self, text: str, target: str) -> str:
        for rule in self._rules_for_target(target):
            if not self._matches(rule, text):
                continue

            if rule.type == "deny":
                action_message = rule.action.get("message", "Request blocked by policy")
                raise PolicyBlockedError(rule.id, action_message)
            if rule.type == "mask":
                pattern = rule.match.get("regex")
                replacement = rule.action.get("replacement", "[REDACTED]")
                if pattern:
                    text = re.sub(pattern, replacement, text)
            if rule.type == "limit":
                max_chars = rule.action.get("max_chars")
                if max_chars:
                    text = text[: int(max_chars)]
            if rule.type == "transform":
                prefix = rule.action.get("prepend")
                suffix = rule.action.get("append")
                text = f"{prefix or ''}{text}{suffix or ''}"
        return text

    def _rules_for_target(self, target: str):
        return [rule for rule in self.rules if rule.target == target]

    def _matches(self, rule: PolicyRule, text: str | None = None) -> bool:
        match = rule.match or {}
        if not match:
            return True

        if "regex" in match and text is not None:
            if re.search(match["regex"], text, flags=re.IGNORECASE):
                return True

        if "keywords" in match and text is not None:
            keywords = match["keywords"]
            lowered = text.lower()
            if any(keyword.lower() in lowered for keyword in keywords):
                return True

        if "always" in match:
            return bool(match["always"])

        return False
