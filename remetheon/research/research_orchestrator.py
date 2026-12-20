"""Bounded multi-role scientific research orchestration.

The orchestrator coordinates specialist model roles through the existing
runtime and strict output contract. It preserves conflicting artifacts and
never executes experiments, verifies scientific truth, or promotes claims.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .agent_contracts import ContractEnforcingProvider
from .agent_runtime import AgentSpec, BoundedAgentRuntime, RuntimePolicy, RuntimeReport
from .research_memory import ingest_orchestration_report
from .research_store import PersistentResearchStore


ROLE_INSTRUCTIONS = {
    "research_discovery": (
        "Identify relevant research directions, terminology, and missing information. "
        "Separate supplied facts from suggestions; cite only evidence references present in context."
    ),
    "mathematical_formalization": (
        "Translate the task into explicit definitions, variables, assumptions, and candidate formal relations. "
        "Flag undefined terms and do not claim a proof unless a proof is supplied and independently checked."
    ),
    "hypothesis_generation": (
        "Generate falsifiable candidate hypotheses from the available context. State assumptions, predictions, "
        "and what observation could disconfirm each hypothesis."
    ),
    "evidence_analysis": (
        "Assess the supplied evidence register for relevance, traceability, and limitations. "
        "Do not infer authenticity, sufficiency, independence, or truth from a reference alone."
    ),
    "counterexample_red_team": (
        "Seek counterexamples, alternative explanations, boundary cases, confounders, and failure modes. "
        "Record disagreements with earlier outputs rather than silently reconciling them."
    ),
    "independent_verification": (
        "Independently inspect prior outputs for internal consistency, unsupported steps, and reproducibility gaps. "
        "Do not treat model agreement as independent scientific verification."
    ),
    "scientific_memory": (
        "Produce a concise traceable synthesis of the run, preserving unresolved questions, contradictions, "
        "limitations, and evidence references. Do not turn candidate statements into accepted knowledge."
    ),
}

ROLE_ORDER = tuple(ROLE_INSTRUCTIONS)


@dataclass
class ResearchOrchestrationReport:
    status: str
    runtime: dict[str, Any]
    disagreement_register: list[dict[str, str]]
    governance: dict[str, Any]
    memory: dict[str, Any]


class RoleTaskProvider:
    """Adds a fixed role instruction while delegating to an injected provider."""

    def __init__(self, provider: Any) -> None:
        self.provider = provider

    def __call__(self, *, agent_id: str, task: Mapping[str, Any],
                 context: Mapping[str, Any]) -> Mapping[str, Any]:
        if agent_id not in ROLE_INSTRUCTIONS:
            raise ValueError(f"Unregistered research role: {agent_id}")
        role_task = {
            "task": dict(task),
            "role": agent_id,
            "instruction": ROLE_INSTRUCTIONS[agent_id],
        }
        return self.provider(agent_id=agent_id, task=role_task, context=dict(context))


class ScientificResearchOrchestrator:
    """Run seven specialist roles in a fixed order with bounded, validated outputs."""

    def __init__(self, provider: Any, policy: RuntimePolicy | None = None,
                 memory_store: PersistentResearchStore | None = None,
                 store_path: str | Path | None = None) -> None:
        if memory_store is not None and store_path is not None:
            raise ValueError("provide memory_store or store_path, not both")
        self.store_path = Path(store_path) if store_path is not None else None
        if self.store_path is not None and self.store_path.exists():
            self.memory_store = PersistentResearchStore.load(self.store_path)
        else:
            self.memory_store = memory_store or PersistentResearchStore()
        self.policy = policy or RuntimePolicy(max_steps=len(ROLE_ORDER))
        if self.policy.max_steps > len(ROLE_ORDER):
            # Keep this workflow's budget explicit and predictable.
            self.policy = RuntimePolicy(
                allowed_capabilities=self.policy.allowed_capabilities,
                max_steps=len(ROLE_ORDER),
                max_output_chars=self.policy.max_output_chars,
            )
        agents = [AgentSpec(role, role.replace("_", " ").title())
                  for role in ROLE_ORDER]
        guarded = ContractEnforcingProvider(RoleTaskProvider(provider))
        self.runtime = BoundedAgentRuntime(agents, guarded, self.policy)

    def run(self, task: Mapping[str, Any],
            context: Mapping[str, Any] | None = None) -> ResearchOrchestrationReport:
        runtime_report: RuntimeReport = self.runtime.run(task, context)
        disagreements: list[dict[str, str]] = []
        for result in runtime_report.results:
            output = result["output"]
            for artifact in output.get("artifacts", []):
                if artifact.get("kind", "").lower() in {
                    "disagreement", "counterclaim", "conflict", "contradiction"
                }:
                    disagreements.append({
                        "agent_id": result["agent_id"],
                        "kind": artifact["kind"],
                        "content": artifact["content"],
                    })
        report_data = {
            "status": runtime_report.status,
            "runtime": {
                "results": runtime_report.results,
                "events": runtime_report.events,
                "errors": runtime_report.errors,
            },
            "disagreement_register": disagreements,
            "governance": {
                "automatic_claim_promotion": False,
                "experiment_execution": False,
                "transition_authorized": False,
                "human_review_required": True,
                "model_consensus_is_acceptance": False,
                "scientific_validity": "NOT_ESTABLISHED",
            },
        }
        run_id = ingest_orchestration_report(self.memory_store.graph, report_data, task)
        if self.store_path is not None:
            self.memory_store.save(self.store_path)
        return ResearchOrchestrationReport(
            status=runtime_report.status,
            runtime=report_data["runtime"],
            disagreement_register=disagreements,
            governance=report_data["governance"],
            memory={
                "run_id": run_id,
                "stored": True,
                "persistence": "LOCAL_JSON" if self.store_path is not None else "IN_MEMORY",
                "graph_digest": self.memory_store.graph.to_dict()["graph_digest"],
                "evidence_ledger_digest": self.memory_store.ledger.to_dict()["ledger_digest"],
                "epistemic_disposition": "UNVERIFIED_RESEARCH_OUTPUT",
            },
        )


def run_scientific_research(task: Mapping[str, Any], provider: Any,
                            context: Mapping[str, Any] | None = None,
                            policy: RuntimePolicy | None = None,
                            memory_store: PersistentResearchStore | None = None,
                            store_path: str | Path | None = None) -> ResearchOrchestrationReport:
    """Convenience entry point; provider calls occur only when this is invoked."""
    return ScientificResearchOrchestrator(
        provider, policy, memory_store=memory_store, store_path=store_path
    ).run(task, context)
