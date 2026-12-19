"""Human-controlled TECT-X governance decision recording.

The configured reviewer allowlist is a policy check, not identity authentication.
This module records decisions and never mutates claim state.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any, Iterable

from .research_store import PersistentResearchStore, ResearchStoreError
from .tectx_claim_gate import evaluate_transition


class GovernanceWorkflowError(ValueError):
    """Invalid governance package, reviewer policy, or decision request."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


class HumanGovernanceWorkflow:
    """Evaluate and append explicit reviewer decisions for candidate claims."""

    def __init__(self, store: PersistentResearchStore, authorized_reviewer_ids: Iterable[str]):
        if not isinstance(store, PersistentResearchStore):
            raise GovernanceWorkflowError("store must be PersistentResearchStore")
        reviewers = list(authorized_reviewer_ids)
        if (not reviewers or len(reviewers) > 256 or
                any(not isinstance(item, str) or not item.strip() or len(item) > 256
                    for item in reviewers)):
            raise GovernanceWorkflowError("authorized reviewer IDs must be a bounded non-empty list")
        if len(set(reviewers)) != len(reviewers):
            raise GovernanceWorkflowError("authorized reviewer IDs must be unique")
        self.store = store
        self.authorized_reviewer_ids = frozenset(reviewers)

    def record_decision(self, package: dict[str, Any], *, current_state: str,
                        target_state: str, reviewer_id: str, reviewed_at: str,
                        scope: str, rationale: str, decision: str,
                        reproduction: dict[str, Any] | None = None) -> dict[str, Any]:
        if not isinstance(package, dict) or package.get("schema") != "remetheon.evidence-claim-review/1":
            raise GovernanceWorkflowError("unsupported evidence review package")
        supplied_digest = package.get("package_digest")
        unsigned = {key: value for key, value in package.items() if key != "package_digest"}
        if not isinstance(supplied_digest, str) or supplied_digest != _digest(unsigned):
            raise GovernanceWorkflowError("review package digest mismatch")
        if package.get("status") != "READY_FOR_HUMAN_REVIEW":
            raise GovernanceWorkflowError("only complete, conflict-free packages can enter governance")
        candidate = package.get("candidate")
        if not isinstance(candidate, dict) or candidate.get("kind") not in {
            "hypothesis", "finding", "counterclaim"
        }:
            raise GovernanceWorkflowError("unsupported candidate record")
        for value, name, limit in ((reviewer_id, "reviewer_id", 256),
                                   (reviewed_at, "reviewed_at", 128),
                                   (scope, "scope", 4000),
                                   (rationale, "rationale", 4000),
                                   (decision, "decision", 64)):
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise GovernanceWorkflowError(name + " must be a bounded non-empty string")

        claim = {"id": candidate["node_id"], "state": current_state,
                 "evidence_refs": list(package.get("requested_evidence_refs", []))}
        request = {"target_state": target_state, "review": {
            "reviewer_id": reviewer_id, "reviewed_at": reviewed_at,
            "scope": scope, "rationale": rationale, "decision": decision,
        }}
        if reproduction is not None:
            request["reproduction"] = reproduction
        known = {item["evidence_id"] for item in package.get("resolved_evidence", [])}
        gate = evaluate_transition(claim, request, known_evidence_ids=known)
        authorized = reviewer_id in self.authorized_reviewer_ids
        eligible = gate["status"] == "ELIGIBLE_FOR_EXTERNAL_GOVERNANCE" and authorized
        policy_status = ("AUTHORIZED_FOR_EXTERNAL_APPLY" if eligible else
                         "DENIED_UNAUTHORIZED_REVIEWER" if not authorized else "BLOCKED_BY_TECTX_POLICY")
        record = {
            "candidate_node_id": candidate["node_id"],
            "package_digest": supplied_digest,
            "from_state": current_state,
            "requested_state": target_state,
            "reviewer_id": reviewer_id,
            "reviewed_at": reviewed_at,
            "decision": decision,
            "gate_digest": _digest(gate),
            "policy_status": policy_status,
            "transition_applied": False,
        }
        try:
            event = self.store.ledger.append_governance_decision(candidate["node_id"], record)
        except ResearchStoreError as exc:
            raise GovernanceWorkflowError(str(exc)) from exc
        return {
            "status": policy_status,
            "event_sequence": event["sequence"],
            "event_digest": event["event_digest"],
            "gate_result": gate,
            "reviewer_allowlist_match": authorized,
            "identity_authenticated": False,
            "transition_applied": False,
            "human_or_external_governance_action_required": True,
        }
