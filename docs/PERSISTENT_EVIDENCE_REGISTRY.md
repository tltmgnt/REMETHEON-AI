# Persistent evidence registry and research lineage

Example:

    from remetheon.research.evidence_engine import EvidenceSnapshot
    from remetheon.research.evidence_registry import PersistentEvidenceRegistry

    registry = PersistentEvidenceRegistry(store_path="research-memory.json")
    snapshot = EvidenceSnapshot(
        "paper-v1", "https://example.org/paper", "text/plain",
        b"caller-supplied source bytes", "2026-12-19T12:00:00Z",
    )
    registry.capture(snapshot, linked_node_ids=["existing-hypothesis-node-id"])
    restored = PersistentEvidenceRegistry(store_path="research-memory.json")
    original_bytes = restored.get("paper-v1").content

The registry persists exact caller-supplied bytes (base64 encoded) in the
append-only evidence ledger, with a SHA-256 digest and metadata. It adds a
typed evidence-version node to the research graph and can link that version to
existing hypothesis, finding, counterclaim, or research-question nodes.
Callers can retrieve stored bytes, compare versions, and record reviewer-
supplied relevance, scope, limitations, and conflicting evidence IDs.

## Important boundaries

- No network retrieval or local-file access is performed. The caller supplies
  bytes after separately reviewing acquisition and source-handling safety.
- The existing 16 MiB store limit applies; a 4 MiB source expands when encoded.
- Evidence version IDs must be unique. Use a new ID for each captured version.
- Link targets must already exist in the graph. Pass the exact existing node ID.
- SHA-256 identifies stored bytes; it does not authenticate publisher, URI,
  capture time, reviewer, or scientific content.
- Reviewer assessments remain epistemically NOT_ASSESSED. Conflicts are
  preserved, not adjudicated.
- The registry does not promote claims or authorize experiments.
- Local storage has no encryption, access control, signatures, or multi-writer
  coordination. Do not store confidential material here.

Run focused tests:

    python -m unittest discover -s tests -p "test_evidence_registry.py" -v
