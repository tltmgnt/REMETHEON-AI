"""Deterministic evidence-to-candidate-claim review-package builder.

Packages organize traceability for human review; they do not assess scientific truth.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any

from .evidence_registry import PersistentEvidenceRegistry, EvidenceRegistryError
from .research_memory import MemoryGraphError

MAX_REFS = 128
MAX_PACKAGE_CHARS = 200_000
CANDIDATE_KINDS = {"hypothesis", "finding", "counterclaim"}


class EvidenceClaimPipelineError(ValueError):
    """Invalid candidate or inconsistent evidence lineage."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


class EvidenceClaimPipeline:
    """Resolve candidate evidence references against a persistent evidence registry."""

    def __init__(self, registry: PersistentEvidenceRegistry):
        if not isinstance(registry, PersistentEvidenceRegistry):
            raise EvidenceClaimPipelineError("registry must be PersistentEvidenceRegistry")
        self.registry = registry

    def build_review_package(self, candidate_node_id: str) -> dict[str, Any]:
        graph = self.registry.store.graph
        candidate = graph.nodes.get(candidate_node_id)
        if candidate is None or candidate["kind"] not in CANDIDATE_KINDS:
            raise EvidenceClaimPipelineError("unknown or unsupported candidate node")
        payload = candidate["payload"]
        refs = payload.get("evidence_refs", [])
        if not isinstance(refs, list) or len(refs) > MAX_REFS:
            raise EvidenceClaimPipelineError("candidate evidence_refs must be a bounded list")
        if any(not isinstance(ref, str) or not ref.strip() or len(ref) > 512 for ref in refs):
            raise EvidenceClaimPipelineError("evidence references must be bounded non-empty strings")

        resolved, missing, conflicts, unassessed = [], [], [], []
        linked_version_ids = set()
        for item in graph.neighbors(candidate_node_id, "out"):
            edge, node = item["edge"], item["node"]
            if edge["kind"] == "references" and node["kind"] == "evidence_version":
                linked_version_ids.add(node["payload"].get("evidence_id"))

        for ref in sorted(set(refs)):
            events = [event for event in self.registry.store.ledger.events
                      if event["event_type"] == "SNAPSHOT_CAPTURED"
                      and event["evidence_id"] == ref]
            if not events:
                missing.append(ref)
                continue
            try:
                snapshot = self.registry.get(ref)
            except EvidenceRegistryError as exc:
                raise EvidenceClaimPipelineError("stored evidence failed integrity reconstruction") from exc
            if ref not in linked_version_ids:
                raise EvidenceClaimPipelineError("evidence registry and graph lineage disagree")
            assessments = [event for event in self.registry.store.ledger.events
                           if event["event_type"] == "ASSESSMENT_RECORDED"
                           and event["evidence_id"] == ref]
            latest = assessments[-1] if assessments else None
            assessment = latest["record"] if latest else None
            conflict_ids = sorted(set(assessment.get("conflicting_evidence_ids", []))) if assessment else []
            if conflict_ids:
                conflicts.append({"evidence_id": ref, "conflicting_evidence_ids": conflict_ids,
                                  "assessment_event_sequence": latest["sequence"]})
            if assessment is None or assessment.get("relevance") == "INDETERMINATE":
                unassessed.append(ref)
            version_id = "evidence-version-" + sha256(ref.encode()).hexdigest()[:24]
            resolved.append({
                "evidence_id": ref, "version_node_id": version_id,
                "source_uri": snapshot.source_uri, "captured_at": snapshot.captured_at,
                "media_type": snapshot.media_type, "sha256": snapshot.digest,
                "byte_length": snapshot.byte_length,
                "capture_event_sequences": [event["sequence"] for event in events],
                "assessment": assessment,
                "assessment_event_sequence": latest["sequence"] if latest else None,
                "epistemic_status": "NOT_ASSESSED",
            })

        if not refs:
            status = "NO_EVIDENCE"
        elif missing:
            status = "INCOMPLETE_EVIDENCE"
        elif conflicts:
            status = "CONFLICTING_EVIDENCE"
        elif unassessed:
            status = "UNASSESSED_EVIDENCE"
        else:
            status = "READY_FOR_HUMAN_REVIEW"

        package = {
            "schema": "remetheon.evidence-claim-review/1",
            "candidate": {"node_id": candidate_node_id, "kind": candidate["kind"],
                          "content": payload.get("content", ""),
                          "epistemic_disposition": "UNVERIFIED_CANDIDATE"},
            "requested_evidence_refs": sorted(set(refs)),
            "resolved_evidence": resolved,
            "missing_evidence_refs": sorted(set(missing)),
            "conflicts": conflicts,
            "unassessed_evidence_ids": sorted(set(unassessed)),
            "status": status,
            "governance": {
                "human_review_required": True,
                "claim_state_mutated": False,
                "tectx_transition_requested": False,
                "scientific_truth_determined": False,
                "evidence_sufficiency_determined": False,
            },
        }
        encoded = _canonical(package)
        if len(encoded) > MAX_PACKAGE_CHARS:
            raise EvidenceClaimPipelineError("review package exceeds size limit")
        package["package_digest"] = sha256(encoded.encode("utf-8")).hexdigest()
        return package
