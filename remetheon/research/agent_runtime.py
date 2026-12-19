"""Bounded, provider-neutral agent runtime for REMETHEON research tasks.

This module defines an execution boundary, not an autonomous research system.
Provider calls are injected by the host; no network, code execution, experiment
execution, or claim-state mutation is performed here.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from typing import Any, Callable, Mapping, Protocol, Sequence


class Provider(Protocol):
    def __call__(self, *, agent_id: str, task: Mapping[str, Any],
                 context: Mapping[str, Any]) -> Mapping[str, Any]: ...


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    role: str
    allowed_capabilities: tuple[str, ...] = ()


@dataclass(frozen=True)
class RuntimePolicy:
    allowed_capabilities: tuple[str, ...] = ()
    max_steps: int = 8
    max_output_chars: int = 12000

    def __post_init__(self) -> None:
        if self.max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        if self.max_output_chars < 1:
            raise ValueError("max_output_chars must be at least 1")


@dataclass(frozen=True)
class AuditEvent:
    sequence: int
    event_type: str
    agent_id: str
    payload_digest: str
    previous_digest: str
    digest: str


@dataclass
class RuntimeReport:
    status: str
    results: list[dict[str, Any]] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    transition_authorized: bool = False


def _canonical_digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


class BoundedAgentRuntime:
    """Runs explicitly supplied agents in order under a strict capability policy."""

    def __init__(self, agents: Sequence[AgentSpec], provider: Provider,
                 policy: RuntimePolicy | None = None) -> None:
        self.agents = tuple(agents)
        self.provider = provider
        self.policy = policy or RuntimePolicy()
        ids = [agent.agent_id for agent in self.agents]
        if any(not item for item in ids) or len(ids) != len(set(ids)):
            raise ValueError("agent IDs must be non-empty and unique")

    def run(self, task: Mapping[str, Any],
            context: Mapping[str, Any] | None = None) -> RuntimeReport:
        report = RuntimeReport(status="COMPLETED")
        shared: dict[str, Any] = dict(context or {})
        shared["task"] = dict(task)
        previous = "0" * 64

        for index, agent in enumerate(self.agents):
            if index >= self.policy.max_steps:
                report.status = "STEP_LIMIT_REACHED"
                report.errors.append("Runtime step budget exhausted")
                break

            requested = set(agent.allowed_capabilities)
            permitted = set(self.policy.allowed_capabilities)
            denied = sorted(requested - permitted)
            if denied:
                report.status = "BLOCKED"
                report.errors.append(
                    f"{agent.agent_id}: denied capabilities: {', '.join(denied)}")
                self._append_event(report, index, "AGENT_BLOCKED", agent.agent_id,
                                   {"denied": denied}, previous)
                previous = report.events[-1]["digest"]
                break

            try:
                output = self.provider(agent_id=agent.agent_id,
                                       task=dict(task), context=dict(shared))
                if not isinstance(output, Mapping):
                    raise TypeError("provider output must be a mapping")
                encoded = json.dumps(dict(output), sort_keys=True,
                                     ensure_ascii=False, allow_nan=False)
                if len(encoded) > self.policy.max_output_chars:
                    raise ValueError("provider output exceeds configured size limit")
                clean_output = json.loads(encoded)
                report.results.append({"agent_id": agent.agent_id,
                                       "role": agent.role, "output": clean_output})
                shared[agent.agent_id] = clean_output
                self._append_event(report, index, "AGENT_COMPLETED", agent.agent_id,
                                   clean_output, previous)
                previous = report.events[-1]["digest"]
            except Exception as exc:  # fail closed; preserve a bounded error record
                report.status = "FAILED"
                message = f"{agent.agent_id}: {type(exc).__name__}: {str(exc)[:300]}"
                report.errors.append(message)
                self._append_event(report, index, "AGENT_FAILED", agent.agent_id,
                                   {"error": message}, previous)
                break

        return report

    @staticmethod
    def _append_event(report: RuntimeReport, sequence: int, event_type: str,
                      agent_id: str, payload: Mapping[str, Any],
                      previous_digest: str) -> None:
        payload_digest = _canonical_digest(dict(payload))
        body = {"sequence": sequence, "event_type": event_type,
                "agent_id": agent_id, "payload_digest": payload_digest,
                "previous_digest": previous_digest}
        report.events.append({**body, "digest": _canonical_digest(body)})


def report_to_dict(report: RuntimeReport) -> dict[str, Any]:
    """Return a JSON-compatible report without changing runtime state."""
    return asdict(report)
