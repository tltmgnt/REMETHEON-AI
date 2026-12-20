"""Trusted-adapter boundary and dual-control TECT-X governance."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Callable, Mapping
from .governance_workflow import HumanGovernanceWorkflow

class AuthenticatedGovernanceError(ValueError):
    """Invalid identity assertion, role, or dual-control approval."""

def _utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AuthenticatedGovernanceError(field + " must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AuthenticatedGovernanceError(field + " must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise AuthenticatedGovernanceError(field + " must include a timezone")
    return parsed.astimezone(timezone.utc)

class AuthenticatedGovernanceService:
    """Use a trusted external verifier; enforce issuer, roles, freshness and two-person control."""
    def __init__(self, workflow: HumanGovernanceWorkflow, *,
                 verifier: Callable[[Any], Mapping[str, Any]],
                 trusted_issuers: set[str],
                 reviewer_role: str = "research_reviewer",
                 approver_role: str = "governance_approver",
                 max_assertion_age_seconds: int = 900):
        if not isinstance(workflow, HumanGovernanceWorkflow) or not callable(verifier):
            raise AuthenticatedGovernanceError("workflow and trusted verifier are required")
        if not trusted_issuers or any(not isinstance(x, str) or not x.strip() for x in trusted_issuers):
            raise AuthenticatedGovernanceError("trusted issuer allowlist is required")
        if not reviewer_role or not approver_role or reviewer_role == approver_role:
            raise AuthenticatedGovernanceError("reviewer and approver roles must be distinct")
        if not isinstance(max_assertion_age_seconds, int) or not 1 <= max_assertion_age_seconds <= 86400:
            raise AuthenticatedGovernanceError("assertion age limit must be between 1 and 86400 seconds")
        self.workflow, self.verifier = workflow, verifier
        self.trusted_issuers = frozenset(trusted_issuers)
        self.reviewer_role, self.approver_role = reviewer_role, approver_role
        self.max_assertion_age_seconds = max_assertion_age_seconds

    def _principal(self, assertion: Any, role: str, now: datetime) -> dict[str, Any]:
        try:
            p = self.verifier(assertion)
        except Exception as exc:
            raise AuthenticatedGovernanceError("identity assertion verification failed") from exc
        required = {"issuer", "subject", "roles", "issued_at", "expires_at", "assertion_digest"}
        if not isinstance(p, Mapping) or not required.issubset(p):
            raise AuthenticatedGovernanceError("identity verifier returned an incomplete principal")
        if p["issuer"] not in self.trusted_issuers:
            raise AuthenticatedGovernanceError("principal issuer is not trusted")
        if not isinstance(p["subject"], str) or not p["subject"].strip() or len(p["subject"]) > 256:
            raise AuthenticatedGovernanceError("principal subject is invalid")
        if not isinstance(p["roles"], (list, tuple, set, frozenset)) or role not in p["roles"]:
            raise AuthenticatedGovernanceError("principal lacks required role: " + role)
        digest = p["assertion_digest"]
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise AuthenticatedGovernanceError("verifier must provide a lowercase SHA-256 assertion digest")
        issued, expires = _utc(p["issued_at"], "issued_at"), _utc(p["expires_at"], "expires_at")
        if issued > now or expires <= now or expires <= issued:
            raise AuthenticatedGovernanceError("principal assertion is not currently valid")
        if (now - issued).total_seconds() > self.max_assertion_age_seconds:
            raise AuthenticatedGovernanceError("principal assertion exceeds maximum age")
        return {"issuer": p["issuer"], "subject": p["subject"], "roles": sorted(p["roles"]),
                "assertion_digest": digest, "issued_at": issued.isoformat(),
                "expires_at": expires.isoformat()}

    def authorize_dual_control(self, package: dict[str, Any], *, current_state: str,
            target_state: str, reviewer_assertion: Any, approver_assertion: Any,
            reviewed_at: str, scope: str, rationale: str, decision: str,
            reproduction: dict[str, Any] | None = None) -> dict[str, Any]:
        now = _utc(reviewed_at, "reviewed_at")
        reviewer = self._principal(reviewer_assertion, self.reviewer_role, now)
        approver = self._principal(approver_assertion, self.approver_role, now)
        if reviewer["subject"] == approver["subject"]:
            raise AuthenticatedGovernanceError("dual control requires two distinct subjects")
        if reviewer["issuer"] != approver["issuer"]:
            raise AuthenticatedGovernanceError("dual-control principals must share a trusted issuer")
        # Identity and role checks complete before either ledger append.
        first = self.workflow.record_decision(package, current_state=current_state,
            target_state=target_state, reviewer_id=reviewer["subject"], reviewed_at=reviewed_at,
            scope=scope, rationale=rationale, decision=decision, reproduction=reproduction)
        second = self.workflow.record_decision(package, current_state=current_state,
            target_state=target_state, reviewer_id=approver["subject"], reviewed_at=reviewed_at,
            scope=scope, rationale="Independent governance approval: " + rationale,
            decision=decision, reproduction=reproduction)
        ok = (first["status"] == "AUTHORIZED_FOR_EXTERNAL_APPLY" and
              second["status"] == "AUTHORIZED_FOR_EXTERNAL_APPLY")
        return {"status": "DUAL_CONTROL_RECORDED" if ok else "DUAL_CONTROL_BLOCKED",
                "reviewer": reviewer, "approver": approver,
                "reviewer_decision": first, "approver_decision": second,
                "identity_authenticated": True, "transition_applied": False,
                "identity_validation_boundary": "injected trusted verifier",
                "atomicity": "not guaranteed; ledger writes are sequential"}
