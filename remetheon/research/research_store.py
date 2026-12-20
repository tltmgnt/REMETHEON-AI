"""Local persistence and append-only evidence-integrity history.

Digests detect accidental or unauthorized changes only when a trusted expected
digest is available. They do not authenticate sources, reviewers, or truth.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

from .research_memory import MemoryGraphError, ResearchMemoryGraph

SCHEMA = "remetheon.research-store/1"
EVENT_TYPES = {"CAPTURED", "INTEGRITY_REVIEWED", "SNAPSHOT_CAPTURED", "ASSESSMENT_RECORDED", "CLAIM_GOVERNANCE_DECIDED"}
DECISIONS = {"MATCH", "MISMATCH", "INDETERMINATE"}


class ResearchStoreError(ValueError):
    """Invalid or corrupt persistent research-store data."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ResearchStoreError("store data must be strict JSON") from exc


def _hash(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()


class EvidenceProvenanceLedger:
    """Append-only event history; supplied identities and timestamps are untrusted."""

    def __init__(self, events: list[dict[str, Any]] | None = None):
        self.events: list[dict[str, Any]] = []
        for event in events or []:
            self._append_validated(event)

    def _append_validated(self, event: Mapping[str, Any]) -> None:
        required = {"sequence", "event_type", "evidence_id", "record",
                    "previous_digest", "event_digest"}
        if not isinstance(event, Mapping) or set(event) != required:
            raise ResearchStoreError("invalid evidence event shape")
        body = {key: event[key] for key in required if key != "event_digest"}
        expected_previous = self.events[-1]["event_digest"] if self.events else "0" * 64
        if body["sequence"] != len(self.events) or body["previous_digest"] != expected_previous:
            raise ResearchStoreError("evidence event sequence or chain mismatch")
        if body["event_type"] not in EVENT_TYPES:
            raise ResearchStoreError("unsupported evidence event type")
        if not isinstance(body["evidence_id"], str) or not body["evidence_id"]:
            raise ResearchStoreError("evidence_id is required")
        if event["event_digest"] != _hash(body):
            raise ResearchStoreError("evidence event digest mismatch")
        self.events.append(json.loads(_canonical(dict(event))))

    def _append(self, event_type: str, evidence_id: str, record: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(evidence_id, str) or not evidence_id or len(evidence_id) > 256:
            raise ResearchStoreError("evidence_id must be a bounded non-empty string")
        body = {"sequence": len(self.events), "event_type": event_type,
                "evidence_id": evidence_id, "record": json.loads(_canonical(dict(record))),
                "previous_digest": self.events[-1]["event_digest"] if self.events else "0" * 64}
        event = {**body, "event_digest": _hash(body)}
        self._append_validated(event)
        return json.loads(_canonical(event))

    def append_governance_decision(self, claim_id: str, record: Mapping[str, Any]) -> dict[str, Any]:
        """Append a bounded, explicit claim-governance decision record."""
        if not isinstance(claim_id, str) or not claim_id.strip() or len(claim_id) > 256:
            raise ResearchStoreError("claim_id must be a bounded non-empty string")
        if not isinstance(record, Mapping):
            raise ResearchStoreError("governance decision must be an object")
        clean = json.loads(_canonical(dict(record)))
        if len(_canonical(clean)) > 24000:
            raise ResearchStoreError("governance decision exceeds size limit")
        required = {"candidate_node_id", "package_digest", "from_state", "requested_state",
                    "reviewer_id", "reviewed_at", "decision", "gate_digest",
                    "policy_status", "transition_applied"}
        if set(clean) != required:
            raise ResearchStoreError("governance decision fields do not match schema")
        if clean["transition_applied"] is not False:
            raise ResearchStoreError("this ledger records decisions but never applies transitions")
        return self._append("CLAIM_GOVERNANCE_DECIDED", claim_id, clean)

    def capture(self, evidence_id: str, *, source_uri: str, captured_at: str,
                source_digest: str, media_type: str = "unknown",
                retrieval_metadata: Mapping[str, Any] | None = None) -> dict[str, Any]:
        if not all(isinstance(v, str) and v.strip() for v in
                   (source_uri, captured_at, source_digest, media_type)):
            raise ResearchStoreError("source URI, capture time, digest and media type are required")
        if len(source_uri) > 4096 or len(captured_at) > 128 or len(source_digest) > 256:
            raise ResearchStoreError("evidence metadata exceeds bounds")
        if any(e["evidence_id"] == evidence_id and e["event_type"] == "CAPTURED"
               for e in self.events):
            raise ResearchStoreError("evidence capture already exists")
        return self._append("CAPTURED", evidence_id, {
            "source_uri": source_uri, "captured_at": captured_at,
            "source_digest": source_digest, "media_type": media_type,
            "retrieval_metadata": dict(retrieval_metadata or {}),
            "integrity_status": "UNREVIEWED",
            "epistemic_status": "NOT_ASSESSED",
        })

    def review_integrity(self, evidence_id: str, *, decision: str,
                         reviewed_at: str, reviewer: str, observed_digest: str,
                         notes: str = "") -> dict[str, Any]:
        captures = [e for e in self.events if e["evidence_id"] == evidence_id
                    and e["event_type"] == "CAPTURED"]
        if not captures:
            raise ResearchStoreError("cannot review unknown evidence")
        if decision not in DECISIONS:
            raise ResearchStoreError("unsupported integrity decision")
        if not all(isinstance(v, str) and v.strip() for v in
                   (reviewed_at, reviewer, observed_digest)):
            raise ResearchStoreError("review time, reviewer and observed digest are required")
        return self._append("INTEGRITY_REVIEWED", evidence_id, {
            "decision": decision, "reviewed_at": reviewed_at,
            "reviewer_supplied": reviewer, "observed_digest": observed_digest,
            "notes": notes[:4000],
            "epistemic_status": "NOT_ASSESSED",
        })

    def to_dict(self) -> dict[str, Any]:
        body = {"schema": "remetheon.evidence-ledger/1", "events": self.events}
        return {**body, "ledger_digest": _hash(body)}

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EvidenceProvenanceLedger":
        if not isinstance(value, Mapping) or set(value) != {"schema", "events", "ledger_digest"}:
            raise ResearchStoreError("invalid evidence ledger snapshot")
        body = {"schema": value["schema"], "events": value["events"]}
        if body["schema"] != "remetheon.evidence-ledger/1" or not isinstance(body["events"], list):
            raise ResearchStoreError("unsupported evidence ledger schema")
        if value["ledger_digest"] != _hash(body):
            raise ResearchStoreError("ledger digest mismatch")
        return cls(body["events"])


class PersistentResearchStore:
    """Single-process local JSON persistence for a graph and evidence ledger."""

    def __init__(self, graph: ResearchMemoryGraph | None = None,
                 ledger: EvidenceProvenanceLedger | None = None):
        self.graph = graph or ResearchMemoryGraph()
        self.ledger = ledger or EvidenceProvenanceLedger()

    def to_dict(self) -> dict[str, Any]:
        body = {"schema": SCHEMA, "graph": self.graph.to_dict(),
                "evidence_ledger": self.ledger.to_dict()}
        return {**body, "store_digest": _hash(body)}

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "PersistentResearchStore":
        if not isinstance(value, Mapping) or set(value) != {
            "schema", "graph", "evidence_ledger", "store_digest"
        }:
            raise ResearchStoreError("invalid research-store snapshot")
        body = {key: value[key] for key in ("schema", "graph", "evidence_ledger")}
        if body["schema"] != SCHEMA or value["store_digest"] != _hash(body):
            raise ResearchStoreError("store schema or digest mismatch")
        try:
            graph = ResearchMemoryGraph.from_dict(body["graph"])
            ledger = EvidenceProvenanceLedger.from_dict(body["evidence_ledger"])
        except (MemoryGraphError, ResearchStoreError) as exc:
            raise ResearchStoreError(str(exc)) from exc
        return cls(graph, ledger)

    def save(self, path: str | os.PathLike[str]) -> None:
        """Atomically replace one local snapshot; concurrent writers are unsupported."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = _canonical(self.to_dict()) + b"\n"
        fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp",
                                         dir=str(target.parent))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
            try:
                directory_fd = os.open(str(target.parent), os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                pass
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @classmethod
    def load(cls, path: str | os.PathLike[str]) -> "PersistentResearchStore":
        try:
            raw = Path(path).read_bytes()
            if len(raw) > 16 * 1024 * 1024:
                raise ResearchStoreError("store snapshot exceeds 16 MiB limit")
            value = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            raise ResearchStoreError("unable to read valid research-store JSON") from exc
        return cls.from_dict(value)
