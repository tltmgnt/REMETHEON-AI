"""Strict structured-output contract for model-assisted REMETHEON agents.

The contract validates shape and bounds only. It does not establish factual
correctness, evidence quality, proof validity, or authorization.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Callable, Mapping, Protocol


class Provider(Protocol):
    def __call__(self, *, agent_id: str, task: Mapping[str, Any],
                 context: Mapping[str, Any]) -> Mapping[str, Any]: ...


class ContractError(ValueError):
    """Raised when an agent response violates the structured-output contract."""


@dataclass(frozen=True)
class ContractLimits:
    max_summary_chars: int = 4000
    max_artifacts: int = 32
    max_artifact_chars: int = 12000
    max_refs_per_artifact: int = 64
    max_limitations: int = 64
    max_total_chars: int = 24000

    def __post_init__(self) -> None:
        if any(value < 1 for value in (
            self.max_summary_chars, self.max_artifacts,
            self.max_artifact_chars, self.max_refs_per_artifact,
            self.max_limitations, self.max_total_chars
        )):
            raise ValueError("all contract limits must be positive")


_TOP_KEYS = {
    "schema_version", "agent_id", "status", "summary",
    "artifacts", "limitations", "requires_human_review",
}
_ARTIFACT_KEYS = {"kind", "content", "evidence_refs"}
_STATUSES = {"COMPLETED", "PARTIAL", "INCONCLUSIVE", "BLOCKED"}


def validate_agent_output(value: Mapping[str, Any], expected_agent_id: str,
                          limits: ContractLimits | None = None) -> dict[str, Any]:
    """Validate and return a detached JSON-compatible agent response."""
    bounds = limits or ContractLimits()
    if not isinstance(value, Mapping):
        raise ContractError("output must be an object")
    if set(value) != _TOP_KEYS:
        raise ContractError("output keys do not match the required contract")
    if value.get("schema_version") != "remetheon.agent-output/1":
        raise ContractError("unsupported schema_version")
    if value.get("agent_id") != expected_agent_id:
        raise ContractError("agent_id does not match the registered agent")
    if value.get("status") not in _STATUSES:
        raise ContractError("status is not an allowed value")
    summary = value.get("summary")
    if not isinstance(summary, str) or len(summary) > bounds.max_summary_chars:
        raise ContractError("summary must be a bounded string")
    if not isinstance(value.get("requires_human_review"), bool):
        raise ContractError("requires_human_review must be boolean")

    artifacts = value.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) > bounds.max_artifacts:
        raise ContractError("artifacts must be a bounded array")
    clean_artifacts = []
    for artifact in artifacts:
        if not isinstance(artifact, Mapping) or set(artifact) != _ARTIFACT_KEYS:
            raise ContractError("each artifact must contain exactly kind, content, evidence_refs")
        kind, content, refs = (artifact.get("kind"), artifact.get("content"),
                               artifact.get("evidence_refs"))
        if not isinstance(kind, str) or not kind or len(kind) > 80:
            raise ContractError("artifact kind must be a non-empty short string")
        if not isinstance(content, str) or len(content) > bounds.max_artifact_chars:
            raise ContractError("artifact content must be a bounded string")
        if (not isinstance(refs, list) or len(refs) > bounds.max_refs_per_artifact
                or any(not isinstance(ref, str) or not ref or len(ref) > 256 for ref in refs)):
            raise ContractError("evidence_refs must be a bounded array of non-empty strings")
        clean_artifacts.append({"kind": kind, "content": content,
                                "evidence_refs": list(refs)})

    limitations = value.get("limitations")
    if (not isinstance(limitations, list) or len(limitations) > bounds.max_limitations
            or any(not isinstance(item, str) or len(item) > 1000 for item in limitations)):
        raise ContractError("limitations must be a bounded array of strings")

    clean = {
        "schema_version": "remetheon.agent-output/1",
        "agent_id": expected_agent_id,
        "status": value["status"],
        "summary": summary,
        "artifacts": clean_artifacts,
        "limitations": list(limitations),
        "requires_human_review": value["requires_human_review"],
    }
    try:
        encoded = json.dumps(clean, sort_keys=True, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ContractError("output is not strict JSON-compatible data") from exc
    if len(encoded) > bounds.max_total_chars:
        raise ContractError("serialized output exceeds total size limit")
    return json.loads(encoded)


class ContractEnforcingProvider:
    """Wrap an injected provider and reject malformed or misattributed outputs."""

    def __init__(self, provider: Provider,
                 limits: ContractLimits | None = None) -> None:
        self.provider = provider
        self.limits = limits or ContractLimits()

    def __call__(self, *, agent_id: str, task: Mapping[str, Any],
                 context: Mapping[str, Any]) -> Mapping[str, Any]:
        raw = self.provider(agent_id=agent_id, task=task, context=context)
        return validate_agent_output(raw, agent_id, self.limits)
