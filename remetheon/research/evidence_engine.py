"""Caller-supplied evidence snapshots and human-reviewed assessments.

No network or filesystem retrieval is performed. Byte integrity is distinct
from source authenticity, relevance, reliability, and scientific truth.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any, Mapping
from urllib.parse import urlsplit

MAX_CONTENT_BYTES = 4 * 1024 * 1024
MAX_TEXT = 4000
ASSESSMENTS = {"RELEVANT", "PARTIALLY_RELEVANT", "NOT_RELEVANT", "INDETERMINATE"}

class EvidenceEngineError(ValueError):
    """Invalid evidence input or review."""

def _text(value: str, name: str, limit: int = 4096) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise EvidenceEngineError(f"{name} must be a bounded non-empty string")
    return value.strip()

@dataclass
class EvidenceSnapshot:
    evidence_id: str
    source_uri: str
    media_type: str
    content: bytes
    captured_at: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text(self.evidence_id, "evidence_id", 256)
        _text(self.source_uri, "source_uri")
        parsed = urlsplit(self.source_uri)
        if parsed.scheme not in {"https", "http", "urn", "doi"}:
            raise EvidenceEngineError("source URI scheme must be https, http, urn, or doi")
        if parsed.scheme in {"http", "https"} and not parsed.netloc:
            raise EvidenceEngineError("HTTP(S) source URI requires a host")
        _text(self.media_type, "media_type", 256)
        _text(self.captured_at, "captured_at", 128)
        if not isinstance(self.content, bytes) or len(self.content) > MAX_CONTENT_BYTES:
            raise EvidenceEngineError("content must be bytes no larger than 4 MiB")
        if not isinstance(self.metadata, Mapping):
            raise EvidenceEngineError("metadata must be a mapping")

    @property
    def digest(self) -> str:
        return sha256(self.content).hexdigest()

    @property
    def byte_length(self) -> int:
        return len(self.content)

    def record(self) -> dict[str, Any]:
        return {"evidence_id": self.evidence_id, "source_uri": self.source_uri,
                "media_type": self.media_type, "captured_at": self.captured_at,
                "sha256": self.digest, "byte_length": self.byte_length,
                "metadata": dict(self.metadata)}

class EvidenceVerificationEngine:
    """In-memory version registry; callers supply bytes and human assessments."""
    def __init__(self) -> None:
        self._versions: dict[str, EvidenceSnapshot] = {}
        self._assessments: list[dict[str, Any]] = []

    def capture(self, snapshot: EvidenceSnapshot) -> dict[str, Any]:
        if not isinstance(snapshot, EvidenceSnapshot):
            raise EvidenceEngineError("capture requires an EvidenceSnapshot")
        if snapshot.evidence_id in self._versions:
            raise EvidenceEngineError("evidence version ID already exists")
        self._versions[snapshot.evidence_id] = snapshot
        return snapshot.record()

    def compare(self, first_id: str, second_id: str) -> dict[str, Any]:
        try:
            first, second = self._versions[first_id], self._versions[second_id]
        except KeyError as exc:
            raise EvidenceEngineError("unknown evidence version") from exc
        return {"first_id": first_id, "second_id": second_id,
                "same_source_uri": first.source_uri == second.source_uri,
                "same_content": first.digest == second.digest,
                "first_sha256": first.digest, "second_sha256": second.digest,
                "byte_length_delta": second.byte_length - first.byte_length}

    def assess(self, evidence_id: str, *, reviewer: str, reviewed_at: str,
               relevance: str, scope: str, limitations: str,
               conflicting_evidence_ids: list[str] | None = None,
               notes: str = "") -> dict[str, Any]:
        if evidence_id not in self._versions:
            raise EvidenceEngineError("cannot assess unknown evidence")
        if relevance not in ASSESSMENTS:
            raise EvidenceEngineError("unsupported relevance decision")
        reviewer = _text(reviewer, "reviewer", 256)
        reviewed_at = _text(reviewed_at, "reviewed_at", 128)
        scope = _text(scope, "scope", MAX_TEXT)
        if not isinstance(limitations, str) or len(limitations) > MAX_TEXT:
            raise EvidenceEngineError("limitations exceed bounds")
        if not isinstance(notes, str) or len(notes) > MAX_TEXT:
            raise EvidenceEngineError("notes exceed bounds")
        conflicts = conflicting_evidence_ids or []
        if (not isinstance(conflicts, list) or len(conflicts) > 128
                or any(item not in self._versions for item in conflicts)):
            raise EvidenceEngineError("conflicting evidence IDs must refer to captured versions")
        record = {"evidence_id": evidence_id, "reviewer_supplied": reviewer,
                  "reviewed_at": reviewed_at, "relevance": relevance, "scope": scope,
                  "limitations": limitations, "conflicting_evidence_ids": list(conflicts),
                  "notes": notes, "epistemic_status": "NOT_ASSESSED"}
        self._assessments.append(record)
        return dict(record)

    def get_version(self, evidence_id: str) -> dict[str, Any]:
        try:
            return self._versions[evidence_id].record()
        except KeyError as exc:
            raise EvidenceEngineError("unknown evidence version") from exc

    @property
    def assessments(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self._assessments]

    @property
    def version_ids(self) -> tuple[str, ...]:
        return tuple(self._versions)
