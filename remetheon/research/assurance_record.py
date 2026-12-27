"""Strict Research Assurance Record validation and canonical fingerprinting.

This module checks structural consistency and cross-references only. It does not
authenticate producers, prove source provenance, execute experiments, or verify
mathematical truth. Kernel/proof results must be checked by their native tools.
"""
from __future__ import annotations

from datetime import datetime
from hashlib import sha256
import json
import re
from typing import Any, Mapping

SCHEMA_VERSION = "remetheon.research-assurance-record/1"
MAX_RECORD_BYTES = 4 * 1024 * 1024
_HEX_256 = re.compile(r"^[a-f0-9]{64}$")

class ResearchAssuranceError(ValueError):
    """Raised when a Research Assurance Record is malformed or inconsistent."""


def _object(value: Any, name: str, required: set[str], optional: set[str] = frozenset()) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ResearchAssuranceError(f"{name} must be an object")
    keys = set(value)
    if not required <= keys or keys - required - set(optional):
        raise ResearchAssuranceError(f"{name} has missing or unexpected fields")
    return value


def _string(value: Any, name: str, *, max_length: int = 20000, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or len(value) > max_length or (not allow_empty and not value.strip()):
        raise ResearchAssuranceError(f"{name} must be a bounded non-empty string")
    return value


def _string_list(value: Any, name: str, *, max_items: int = 1000) -> list[str]:
    if not isinstance(value, list) or len(value) > max_items:
        raise ResearchAssuranceError(f"{name} must be a bounded array")
    return [_string(item, f"{name}[]", max_length=20000) for item in value]


def _enum(value: Any, allowed: set[str], name: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ResearchAssuranceError(f"{name} has an unsupported value")
    return value


def _timestamp(value: Any, name: str) -> str:
    raw = _string(value, name, max_length=100)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ResearchAssuranceError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ResearchAssuranceError(f"{name} must include a timezone")
    return raw


def canonical_json(value: Any) -> bytes:
    """Return deterministic UTF-8 JSON bytes; reject NaN and non-JSON values."""
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ResearchAssuranceError("record must contain strict JSON values") from exc


def record_digest(value: Mapping[str, Any]) -> str:
    """Fingerprint a validated record; digest is integrity metadata, not identity."""
    clean = validate_record(value)
    return sha256(canonical_json(clean)).hexdigest()


def validate_record(value: Mapping[str, Any]) -> dict[str, Any]:
    """Validate schema shape, bounds, timestamps and artifact cross-references.

    A passing result means only that the record is structurally admissible.
    It is not a verification of the truth of any claim or artifact.
    """
    top = _object(value, "record", {
        "schema_version", "record_id", "created_at", "claim", "scope",
        "artifacts", "verification", "failures", "governance",
    })
    if not isinstance(top["schema_version"], str) or top["schema_version"] != SCHEMA_VERSION:
        raise ResearchAssuranceError("unsupported schema_version")
    _string(top["record_id"], "record_id", max_length=200)
    _timestamp(top["created_at"], "created_at")

    claim = _object(top["claim"], "claim",
                    {"claim_id", "claim_type", "statement", "lifecycle_state"},
                    {"formal_statement"})
    _string(claim["claim_id"], "claim.claim_id", max_length=200)
    _string(claim["statement"], "claim.statement")
    _enum(claim["claim_type"], {"theorem", "conjecture", "empirical", "computational", "explanatory", "design"}, "claim_type")
    states = {"PROPOSED", "FORMALIZED", "UNDER_TEST", "EVIDENCE_PENDING", "SUPPORTED",
              "INDEPENDENTLY_REPRODUCED", "FORMALLY_VERIFIED", "REJECTED", "FALSIFIED",
              "INCONCLUSIVE", "WITHDRAWN"}
    _enum(claim["lifecycle_state"], states, "claim.lifecycle_state")
    if "formal_statement" in claim and claim["formal_statement"] is not None:
        _string(claim["formal_statement"], "claim.formal_statement", max_length=50000)

    scope = _object(top["scope"], "scope", {"domain", "assumptions", "quantifiers", "exclusions"}, {"definitions"})
    _string(scope["domain"], "scope.domain", max_length=10000)
    _string(scope["quantifiers"], "scope.quantifiers", max_length=10000, allow_empty=True)
    _string_list(scope["assumptions"], "scope.assumptions")
    _string_list(scope["exclusions"], "scope.exclusions")
    definitions = scope.get("definitions", [])
    if not isinstance(definitions, list) or len(definitions) > 1000:
        raise ResearchAssuranceError("scope.definitions must be a bounded array")
    for definition in definitions:
        item = _object(definition, "scope.definition", {"symbol", "definition"})
        _string(item["symbol"], "definition.symbol", max_length=500)
        _string(item["definition"], "definition.definition", max_length=10000)

    if not isinstance(top["artifacts"], list) or len(top["artifacts"]) > 10000:
        raise ResearchAssuranceError("artifacts must be a bounded array")
    artifact_ids: set[str] = set()
    artifact_by_id: dict[str, Mapping[str, Any]] = {}
    artifact_statuses = {"UNVERIFIED", "STRUCTURE_VALIDATED", "COMPUTATION_CHECKED",
                         "FORMALLY_VERIFIED", "INDEPENDENTLY_REPRODUCED", "REJECTED", "INCONCLUSIVE"}
    artifact_kinds = {"source_snapshot", "formal_statement", "proof_term", "proof_certificate",
                      "experiment_input", "experiment_output", "counterexample", "computation_report",
                      "lean_build_log", "translation_review", "audit_report", "reproduction_report",
                      "benchmark_report", "failure_record", "other"}
    for raw in top["artifacts"]:
        art = _object(raw, "artifact",
                      {"artifact_id", "kind", "sha256", "media_type", "verification_status", "producer"},
                      {"locator", "depends_on", "metadata"})
        aid = _string(art["artifact_id"], "artifact.artifact_id", max_length=200)
        if aid in artifact_ids:
            raise ResearchAssuranceError("artifact_id values must be unique")
        artifact_ids.add(aid)
        artifact_by_id[aid] = art
        _enum(art["kind"], artifact_kinds, "artifact.kind")
        if not isinstance(art["sha256"], str) or not _HEX_256.fullmatch(art["sha256"]):
            raise ResearchAssuranceError("artifact sha256 must be lowercase SHA-256 hex")
        _string(art["media_type"], "artifact.media_type", max_length=200)
        _enum(art["verification_status"], artifact_statuses, "artifact.verification_status")
        if art.get("locator") is not None:
            _string(art["locator"], "artifact.locator", max_length=4000)
        producer = _object(art["producer"], "artifact.producer", {"kind", "id"}, {"version"})
        _enum(producer["kind"], {"agent", "human", "tool", "service"}, "artifact.producer.kind")
        _string(producer["id"], "artifact.producer.id", max_length=200)
        if producer.get("version") is not None:
            _string(producer["version"], "artifact.producer.version", max_length=200)
        if "depends_on" in art:
            deps = _string_list(art["depends_on"], "artifact.depends_on")
            if len(deps) != len(set(deps)):
                raise ResearchAssuranceError("artifact dependencies must be unique")
        if "metadata" in art and not isinstance(art["metadata"], Mapping):
            raise ResearchAssuranceError("artifact.metadata must be an object")

    for aid, art in artifact_by_id.items():
        for dep in art.get("depends_on", []):
            if dep not in artifact_ids:
                raise ResearchAssuranceError(f"artifact {aid} has unresolved dependency {dep}")

    if not isinstance(top["verification"], list) or len(top["verification"]) > 10000:
        raise ResearchAssuranceError("verification must be a bounded array")
    checks: list[Mapping[str, Any]] = []
    check_ids: set[str] = set()
    check_types = {"schema", "hash_integrity", "computation", "formal_kernel",
                   "semantic_translation", "adversarial", "reproduction", "benchmark",
                   "security", "human_review"}
    for raw in top["verification"]:
        check = _object(raw, "verification",
                        {"check_id", "check_type", "tool", "tool_version", "scope", "result",
                         "input_artifacts", "output_artifacts"},
                        {"environment_digest", "command", "exit_code", "resource_limits"})
        check_id = _string(check["check_id"], "verification.check_id", max_length=200)
        if check_id in check_ids:
            raise ResearchAssuranceError("verification check_id values must be unique")
        check_ids.add(check_id)
        _enum(check["check_type"], check_types, "verification.check_type")
        for field in ("tool", "tool_version", "scope"):
            _string(check[field], f"verification.{field}", max_length=10000)
        _enum(check["result"], {"PASS", "FAIL", "INCONCLUSIVE", "NOT_RUN", "NOT_APPLICABLE"}, "verification.result")
        for field in ("input_artifacts", "output_artifacts"):
            refs = _string_list(check[field], f"verification.{field}")
            if any(ref not in artifact_ids for ref in refs):
                raise ResearchAssuranceError(f"verification.{field} contains an unresolved artifact")
        if check.get("environment_digest") is not None:
            digest = check["environment_digest"]
            if not isinstance(digest, str) or not _HEX_256.fullmatch(digest):
                raise ResearchAssuranceError("environment_digest must be SHA-256 hex or null")
        if check.get("command") is not None:
            _string(check["command"], "verification.command", max_length=10000, allow_empty=True)
        if check.get("exit_code") is not None and (isinstance(check["exit_code"], bool) or not isinstance(check["exit_code"], int)):
            raise ResearchAssuranceError("verification.exit_code must be an integer or null")
        if "resource_limits" in check:
            if not isinstance(check["resource_limits"], Mapping):
                raise ResearchAssuranceError("verification.resource_limits must be an object")
            if any(not (item is None or isinstance(item, (str, int, float, bool)))
                   for item in check["resource_limits"].values()):
                raise ResearchAssuranceError("resource limit values must be JSON scalars")
        checks.append(check)

    if not isinstance(top["failures"], list) or len(top["failures"]) > 10000:
        raise ResearchAssuranceError("failures must be a bounded array")
    failure_ids: set[str] = set()
    failure_classes = {"counterexample", "invalid_inference", "missing_premise", "timeout",
                       "resource_exhaustion", "unsupported_tool", "incomplete_evidence", "inconclusive", "other"}
    for raw in top["failures"]:
        failure = _object(raw, "failure",
                          {"failure_id", "class", "attempted_route", "scope_ruled_out", "reproducible", "next_action"},
                          {"artifact_refs", "regression_test_ref"})
        failure_id = _string(failure["failure_id"], "failure.failure_id", max_length=200)
        if failure_id in failure_ids:
            raise ResearchAssuranceError("failure_id values must be unique")
        failure_ids.add(failure_id)
        _enum(failure["class"], failure_classes, "failure.class")
        for field in ("attempted_route", "scope_ruled_out", "next_action"):
            _string(failure[field], f"failure.{field}", max_length=10000)
        if not isinstance(failure["reproducible"], bool):
            raise ResearchAssuranceError("failure.reproducible must be boolean")
        refs = _string_list(failure.get("artifact_refs", []), "failure.artifact_refs")
        if any(ref not in artifact_ids for ref in refs):
            raise ResearchAssuranceError("failure contains an unresolved artifact reference")
        if failure.get("regression_test_ref") is not None:
            _string(failure["regression_test_ref"], "failure.regression_test_ref", max_length=1000)

    governance = _object(top["governance"], "governance",
                         {"decision", "policy_version", "review_refs", "transition_authorized"},
                         {"external_decision_ref"})
    _enum(governance["decision"], {"HOLD", "ELIGIBLE_FOR_REVIEW", "APPROVED", "REJECTED", "WITHDRAWN"}, "governance.decision")
    _string(governance["policy_version"], "governance.policy_version", max_length=200)
    _string_list(governance["review_refs"], "governance.review_refs")
    if governance["transition_authorized"] is not False:
        raise ResearchAssuranceError("record cannot authorize or apply a claim transition")
    if governance.get("external_decision_ref") is not None:
        _string(governance["external_decision_ref"], "governance.external_decision_ref", max_length=1000)

    # Lifecycle labels must have corresponding artifact/check records. This is a
    # consistency check, not independent execution of Lean or a reproduction.
    if claim["lifecycle_state"] == "FORMALLY_VERIFIED":
        formal_checks = [c for c in checks if c["check_type"] == "formal_kernel" and c["result"] == "PASS"]
        formal_artifacts = [aid for aid, a in artifact_by_id.items()
                            if a["kind"] in {"proof_term", "proof_certificate"}
                            and a["verification_status"] == "FORMALLY_VERIFIED"]
        if not formal_checks or not formal_artifacts:
            raise ResearchAssuranceError("FORMALLY_VERIFIED requires a passing formal-kernel check and verified proof artifact")
        if not any(set(c["output_artifacts"]) & set(formal_artifacts) for c in formal_checks):
            raise ResearchAssuranceError("formal-kernel check must reference a verified proof artifact")
    if claim["lifecycle_state"] == "INDEPENDENTLY_REPRODUCED":
        repro_checks = [c for c in checks if c["check_type"] == "reproduction" and c["result"] == "PASS"]
        repro_artifacts = [aid for aid, a in artifact_by_id.items()
                           if a["kind"] == "reproduction_report"
                           and a["verification_status"] == "INDEPENDENTLY_REPRODUCED"]
        if not repro_checks or not repro_artifacts:
            raise ResearchAssuranceError("INDEPENDENTLY_REPRODUCED requires a passing reproduction check and report artifact")
        if not any(set(c["output_artifacts"]) & set(repro_artifacts) for c in repro_checks):
            raise ResearchAssuranceError("reproduction check must reference an independently reproduced report artifact")

    clean = json.loads(canonical_json(dict(top)))
    if len(canonical_json(clean)) > MAX_RECORD_BYTES:
        raise ResearchAssuranceError("record exceeds 4 MiB")
    return clean
