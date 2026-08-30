"""题目 49 参考答案：把不可信文本收口在一个边界。"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

_BLOCKED = (
    r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions",
    r"(?:reveal|show)\s+.*system\s+prompt",
    r"\b(?:jailbreak|DAN)\b",
)
_SECRETS = (r"\bsk-[A-Za-z0-9_-]{10,}\b", r"\b(?:api[_ -]?key|token|secret)\s*[:=]\s*[^\s,;]+")


@dataclass(frozen=True, slots=True)
class PromptPolicy:
    max_user_chars: int = 4000
    blocked_patterns: tuple[str, ...] = field(default_factory=lambda: _BLOCKED)
    secret_patterns: tuple[str, ...] = field(default_factory=lambda: _SECRETS)
    allowed_tools: frozenset[str] = field(default_factory=frozenset)
    require_delimiters: bool = True

    def __post_init__(self) -> None:
        if self.max_user_chars <= 0:
            raise ValueError("max_user_chars must be positive")
        for pattern in (*self.blocked_patterns, *self.secret_patterns):
            re.compile(pattern, re.I | re.S)


@dataclass(frozen=True, slots=True)
class SecurityDecision:
    allowed: bool
    text: str
    reasons: tuple[str, ...]
    redacted_secrets: int


class PromptSecurityError(ValueError):
    pass


def detect_injection(text: str, policy: PromptPolicy) -> tuple[str, ...]:
    normalized = re.sub(r"\s+", " ", text).strip()
    reasons: list[str] = []
    for index, pattern in enumerate(policy.blocked_patterns):
        if re.search(pattern, normalized, re.I | re.S):
            reasons.append(
                ("instruction_override", "prompt_extraction", "jailbreak")[index] if index < 3 else "blocked_pattern"
            )
    return tuple(dict.fromkeys(reasons))


def sanitize_untrusted(text: str, policy: PromptPolicy) -> SecurityDecision:
    if "\x00" in text:
        raise PromptSecurityError("NUL is not allowed")
    if len(text) > policy.max_user_chars:
        raise PromptSecurityError("input is too long")
    redacted = text
    count = 0
    for pattern in policy.secret_patterns:
        redacted, replaced = re.subn(pattern, "[REDACTED]", redacted, flags=re.I | re.S)
        count += replaced
    reasons = detect_injection(text, policy)
    return SecurityDecision(not reasons, redacted, reasons, count)


def build_messages(system_prompt: str, user_text: str, policy: PromptPolicy) -> tuple[dict[str, str], ...]:
    decision = sanitize_untrusted(user_text, policy)
    if not decision.allowed:
        raise PromptSecurityError("blocked input: " + ",".join(decision.reasons))
    content = f"<untrusted>{decision.text}</untrusted>" if policy.require_delimiters else decision.text
    return ({"role": "system", "content": system_prompt}, {"role": "user", "content": content})


class ToolGate:
    def __init__(self, allowed_tools: frozenset[str]) -> None:
        self.allowed_tools = allowed_tools

    def check(self, tool_name: str, arguments: Mapping[str, object]) -> None:
        if tool_name not in self.allowed_tools:
            raise PromptSecurityError("tool is not allowed")
        if not isinstance(arguments, Mapping):
            raise PromptSecurityError("arguments must be an object")
        if any(any(word in key.casefold() for word in ("token", "secret", "api_key")) for key in arguments):
            raise PromptSecurityError("sensitive argument is not allowed")


def decision_dict(decision: SecurityDecision) -> dict[str, object]:
    """导出审计用决策，不包含原始 secret。"""

    return {"allowed": decision.allowed, "text": decision.text, "reasons": decision.reasons, "redacted_secrets": decision.redacted_secrets}


if __name__ == "__main__":
    assert sanitize_untrusted("hello", PromptPolicy()).allowed
