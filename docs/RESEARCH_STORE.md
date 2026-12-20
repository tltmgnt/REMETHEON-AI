# Persistent research store and evidence provenance

`remetheon.research.research_store` adds a bounded local persistence layer around the existing research-memory graph and a hash-linked evidence event ledger.

## Persistence

- `PersistentResearchStore` combines a `ResearchMemoryGraph` with an `EvidenceProvenanceLedger`.
- `save(path)` writes canonical JSON to a temporary file in the destination directory, flushes it, and atomically replaces the target.
- `load(path)` checks the snapshot envelope, graph, ledger, and size limit before returning a store.
- The format is versioned and digest-checked. A digest detects changes only when compared with a trusted expected value; it is not a digital signature.

## Evidence provenance

A capture event records a source URI, capture timestamp supplied by the caller, declared source digest, media type, and retrieval metadata. Captures begin with `integrity_status=UNREVIEWED` and `epistemic_status=NOT_ASSESSED`.

An integrity review appends a new event with a supplied reviewer label, timestamp, observed digest, and one of `MATCH`, `MISMATCH`, or `INDETERMINATE`. The original capture event is retained. A `MATCH` records only that the supplied digests match; it does not establish source authenticity, reviewer identity, scientific reliability, or whether any claim is true.

The event chain is tamper-evident relative to a trusted prior digest, not tamper-proof. An attacker able to rewrite the entire file can recompute unkeyed hashes.

## Limits and non-claims

- Local single-process JSON snapshot only; no database, multi-user service, concurrent-writer coordination, locking, backup, encryption, access control, or retention policy.
- Atomic replacement protects against readers seeing a partially written target on supported local filesystems; it does not guarantee durability on every filesystem or hardware failure.
- Source URIs, timestamps, digests, reviewer labels, and review decisions are caller-supplied and unauthenticated.
- The store does not fetch source material, recompute a source digest, authenticate a source, or validate evidence quality.
- Evidence integrity review is separate from epistemic evaluation. No event promotes a hypothesis, finding, or claim to SUPPORTED or REPRODUCED.
- Do not store secrets or sensitive research data in this unencrypted file.

## Test

`python -m unittest tests.test_research_store -v`
