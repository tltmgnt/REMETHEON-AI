"""Persistent evidence-version registry with explicit research-graph lineage."""
from __future__ import annotations
import base64
from hashlib import sha256
from pathlib import Path
from typing import Any
from .evidence_engine import EvidenceEngineError, EvidenceSnapshot
from .research_memory import MemoryGraphError
from .research_store import PersistentResearchStore, ResearchStoreError

class EvidenceRegistryError(ValueError):
    """Invalid evidence registry operation."""

class PersistentEvidenceRegistry:
    """Persist caller-supplied evidence bytes and link versions to research nodes."""
    def __init__(self, store: PersistentResearchStore | None = None,
                 store_path: str | Path | None = None):
        if store is not None and store_path is not None:
            raise EvidenceRegistryError("provide store or store_path, not both")
        self.store_path = Path(store_path) if store_path is not None else None
        if self.store_path is not None and self.store_path.exists():
            self.store = PersistentResearchStore.load(self.store_path)
        else:
            self.store = store or PersistentResearchStore()

    def _save(self) -> None:
        if self.store_path is not None:
            self.store.save(self.store_path)

    def capture(self, snapshot: EvidenceSnapshot,
                linked_node_ids: list[str] | None = None) -> dict[str, Any]:
        if not isinstance(snapshot, EvidenceSnapshot):
            raise EvidenceRegistryError("capture requires EvidenceSnapshot")
        links = linked_node_ids or []
        if not isinstance(links, list) or len(links) > 128:
            raise EvidenceRegistryError("linked_node_ids must be a bounded list")
        graph = self.store.graph
        for node_id in links:
            if node_id not in graph.nodes or graph.nodes[node_id]["kind"] not in {
                "hypothesis", "finding", "counterclaim", "research_question"
            }:
                raise EvidenceRegistryError("lineage links must target existing research artifacts")
        if any(event["evidence_id"] == snapshot.evidence_id and
               event["event_type"] == "SNAPSHOT_CAPTURED"
               for event in self.store.ledger.events):
            raise EvidenceRegistryError("evidence version ID already exists")
        encoded = base64.b64encode(snapshot.content).decode("ascii")
        try:
            event = self.store.ledger._append("SNAPSHOT_CAPTURED", snapshot.evidence_id, {
                "source_uri": snapshot.source_uri, "captured_at": snapshot.captured_at,
                "media_type": snapshot.media_type, "metadata": dict(snapshot.metadata),
                "content_b64": encoded, "sha256": snapshot.digest,
                "byte_length": snapshot.byte_length, "epistemic_status": "NOT_ASSESSED",
            })
            version_node_id = "evidence-version-" + sha256(snapshot.evidence_id.encode()).hexdigest()[:24]
            graph.add_node(version_node_id, "evidence_version", {
                "evidence_id": snapshot.evidence_id, "source_uri": snapshot.source_uri,
                "sha256": snapshot.digest, "byte_length": snapshot.byte_length,
                "epistemic_status": "NOT_ASSESSED",
            }, ["unverified", "evidence"])
            for source_id in links:
                edge_id = "edge-" + sha256((source_id + "|" + version_node_id).encode()).hexdigest()[:24]
                graph.add_edge(edge_id, "references", source_id, version_node_id,
                               {"relationship": "cited_evidence_version"})
            self._save()
            return {"event_sequence": event["sequence"], "version_node_id": version_node_id,
                    "evidence_id": snapshot.evidence_id, "sha256": snapshot.digest,
                    "linked_node_ids": list(links), "epistemic_status": "NOT_ASSESSED"}
        except (ResearchStoreError, MemoryGraphError) as exc:
            raise EvidenceRegistryError(str(exc)) from exc

    def get(self, evidence_id: str) -> EvidenceSnapshot:
        events = [e for e in self.store.ledger.events
                  if e["evidence_id"] == evidence_id and e["event_type"] == "SNAPSHOT_CAPTURED"]
        if not events:
            raise EvidenceRegistryError("unknown evidence version")
        record = events[-1]["record"]
        try:
            content = base64.b64decode(record["content_b64"], validate=True)
            snapshot = EvidenceSnapshot(evidence_id, record["source_uri"], record["media_type"],
                                        content, record["captured_at"], record["metadata"])
        except (KeyError, ValueError, EvidenceEngineError) as exc:
            raise EvidenceRegistryError("stored evidence snapshot is invalid") from exc
        if snapshot.digest != record["sha256"] or snapshot.byte_length != record["byte_length"]:
            raise EvidenceRegistryError("stored evidence content digest mismatch")
        return snapshot

    def compare(self, first_id: str, second_id: str) -> dict[str, Any]:
        first, second = self.get(first_id), self.get(second_id)
        return {"first_id": first_id, "second_id": second_id,
                "same_source_uri": first.source_uri == second.source_uri,
                "same_content": first.digest == second.digest,
                "first_sha256": first.digest, "second_sha256": second.digest,
                "byte_length_delta": second.byte_length - first.byte_length}

    def assess(self, evidence_id: str, *, reviewer: str, reviewed_at: str,
               relevance: str, scope: str, limitations: str,
               conflicting_evidence_ids: list[str] | None = None,
               notes: str = "") -> dict[str, Any]:
        self.get(evidence_id)
        if relevance not in {"RELEVANT", "PARTIALLY_RELEVANT", "NOT_RELEVANT", "INDETERMINATE"}:
            raise EvidenceRegistryError("unsupported relevance decision")
        conflicts = conflicting_evidence_ids or []
        if not isinstance(conflicts, list) or len(conflicts) > 128:
            raise EvidenceRegistryError("conflicting evidence IDs must be a bounded list")
        for conflict_id in conflicts:
            self.get(conflict_id)
        for value, name, limit in ((reviewer, "reviewer", 256), (reviewed_at, "reviewed_at", 128),
                                   (scope, "scope", 4000), (limitations, "limitations", 4000),
                                   (notes, "notes", 4000)):
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise EvidenceRegistryError(name + " must be a bounded non-empty string")
        record = {"reviewer_supplied": reviewer, "reviewed_at": reviewed_at,
                  "relevance": relevance, "scope": scope, "limitations": limitations,
                  "conflicting_evidence_ids": list(conflicts), "notes": notes,
                  "epistemic_status": "NOT_ASSESSED"}
        try:
            event = self.store.ledger._append("ASSESSMENT_RECORDED", evidence_id, record)
            self._save()
        except ResearchStoreError as exc:
            raise EvidenceRegistryError(str(exc)) from exc
        return {"event_sequence": event["sequence"], **record}

    def lineage(self, evidence_id: str) -> list[dict[str, Any]]:
        version_id = "evidence-version-" + sha256(evidence_id.encode()).hexdigest()[:24]
        if version_id not in self.store.graph.nodes:
            raise EvidenceRegistryError("evidence version is not linked in research memory")
        return self.store.graph.neighbors(version_id, "in")
