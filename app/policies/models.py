"""Policy rule structures."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Optional


RuleType = Literal["deny", "mask", "limit", "transform"]
TargetType = Literal["input", "output", "retrieval", "tools"]


@dataclass
class PolicyRule:
    id: str
    description: str
    type: RuleType
    target: TargetType
    match: dict[str, Any]
    action: dict[str, Any]
    priority: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PolicyRule":
        return cls(
            id=data["id"],
            description=data.get("description", ""),
            type=data.get("type", "deny"),
            target=data.get("target", "output"),
            match=data.get("match", {}),
            action=data.get("action", {}),
            priority=int(data.get("priority", 100)),
        )
