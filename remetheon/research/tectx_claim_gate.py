"""TECT-X-style human-gated claim workflow adapter for TGA agent reports.

This module evaluates transition requests; it never changes stored claims,
authenticates reviewer identity, or promotes a claim automatically.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

SCHEMA = "remetheon.tectx-claim-gate/1"
STATES = {
    "PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
    "REJECTED", "INCONCLUSIVE", "FURTHER_TESTING_REQUIRED",
}
TERMINAL = {"REJECTED"}
REVIEW_OUTCOMES = {"APPROVE", "REJECT", "INCONCLUSIVE", "REQUEST_MORE_TESTING"}


def digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _valid_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def evaluate_transition(
    claim: dict[str, Any],
    request: dict[str, Any],
    *,
    known_evidence_ids: set[str],
) -> dict[str, Any]:
    """Return a deterministic advisory decision for a proposed claim transition."""
    if not isinstance(claim, dict) or not isinstance(request, dict):
        raise ValueError("claim and request must be objects")
    current = claim.get("state")
    target = request.get("target_state")
    if current not in STATES or target not in STATES:
        raise ValueError("Unknown claim workflow state")
    if not isinstance(known_evidence_ids, set) or any(not isinstance(x, str) for x in known_evidence_ids):
        raise ValueError("known_evidence_ids must be a set of strings")
    base = {
        "schema": SCHEMA,
        "claim_id": claim.get("id"),
        "from_state": current,
        "requested_state": target,
        "transition_authorized": False,
        "claim_mutated": False,
        "identity_authenticated": False,
    }
    if current == target:
        return {**base, "status": "NO_OP", "reasons": ["Requested state equals current state"]}
    if current in TERMINAL:
        return {**base, "status": "BLOCKED", "reasons": ["Terminal rejected claims cannot advance through this adapter"]}
    if target == "PROPOSED":
        return {**base, "status": "BLOCKED", "reasons": ["Workflow cannot return to PROPOSED; create a new versioned claim"]}
    if target == "UNDER_REVIEW" and current == "PROPOSED":
        return {**base, "status": "REVIEW_REQUIRED", "reasons": ["A human review record is required; this adapter does not authenticate identity"]}
    if current not in {"UNDER_REVIEW", "SUPPORTED"}:
        return {**base, "status": "BLOCKED", "reasons": ["Transition is not permitted from the current workflow state"]}
    review = request.get("review")
    if not isinstance(review, dict):
        return {**base, "status": "BLOCKED", "reasons": ["Explicit review record required"]}
    required = ("reviewer_id", "reviewed_at", "scope", "rationale", "decision")
    missing = [key for key in required if not _valid_text(review.get(key))]
    if missing:
        return {**base, "status": "BLOCKED", "reasons": [f"Missing review fields: {', '.join(missing)}"]}
    if review["decision"] not in REVIEW_OUTCOMES:
        return {**base, "status": "BLOCKED", "reasons": ["Unknown review decision"]}
    refs = claim.get("evidence_refs", [])
    if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
        return {**base, "status": "BLOCKED", "reasons": ["Claim evidence_refs must be a list of strings"]}
    unresolved = sorted(set(refs) - known_evidence_ids)
    if unresolved:
        return {**base, "status": "BLOCKED", "reasons": [f"Unresolved evidence references: {unresolved}"]}
    if target in {"SUPPORTED", "REPRODUCED"} and not refs:
        return {**base, "status": "BLOCKED", "reasons": ["Evidence references are required for this transition"]}
    if target == "REPRODUCED":
        reproduction = request.get("reproduction")
        if current != "SUPPORTED" or not isinstance(reproduction, dict):
            return {**base, "status": "BLOCKED", "reasons": ["Reproduction record and prior SUPPORTED state required"]}
        if reproduction.get("outcome") != "REPRODUCED":
            return {**base, "status": "BLOCKED", "reasons": ["Reproduction outcome must explicitly be REPRODUCED"]}
        if not _valid_text(reproduction.get("environment_digest")) or not _valid_text(reproduction.get("independent_reviewer_id")):
            return {**base, "status": "BLOCKED", "reasons": ["Reproduction environment digest and independent reviewer are required"]}
        if reproduction["independent_reviewer_id"] == review["reviewer_id"]:
            return {**base, "status": "BLOCKED", "reasons": ["Reproduction reviewer must differ from the transition reviewer"]}
    decision_for_state = {
        "SUPPORTED": "APPROVE",
        "REPRODUCED": "APPROVE",
        "REJECTED": "REJECT",
        "INCONCLUSIVE": "INCONCLUSIVE",
        "FURTHER_TESTING_REQUIRED": "REQUEST_MORE_TESTING",
    }
    expected = decision_for_state.get(target)
    if expected is None or review["decision"] != expected:
        return {**base, "status": "BLOCKED", "reasons": ["Review decision does not authorize the requested workflow state"]}
    if target == "SUPPORTED" and current != "UNDER_REVIEW":
        return {**base, "status": "BLOCKED", "reasons": ["SUPPORTED requires UNDER_REVIEW as the prior state"]}
    if target == "REPRODUCED" and current != "SUPPORTED":
        return {**base, "status": "BLOCKED", "reasons": ["REPRODUCED requires SUPPORTED as the prior state"]}
    approval_payload = {
        "claim_digest": digest(claim),
        "request_digest": digest(request),
        "reviewer_id": review["reviewer_id"],
        "reviewed_at": review["reviewed_at"],
        "scope": review["scope"],
    }
    return {
        **base,
        "status": "ELIGIBLE_FOR_EXTERNAL_GOVERNANCE",
        "transition_authorized": False,
        "reasons": [
            "Policy preconditions passed only; an external authenticated human/governance service must authorize and persist the transition.",
            "Resolvable evidence references do not establish evidence quality, independence, sufficiency, authenticity or truth.",
        ],
        "review_record_digest": digest(approval_payload),
        "identity_authenticated": False,
        "claim_mutated": False,
    }
