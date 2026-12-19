# Evidence-to-claim verification pipeline

`EvidenceClaimPipeline` builds a deterministic, digest-bearing review package
for a candidate `hypothesis`, `finding`, or `counterclaim` node. It resolves
the candidate's exact `evidence_refs` against the persistent evidence registry,
checks that each resolved evidence version is linked from that candidate in the
research graph, includes source fingerprints and event-sequence references, and
preserves reviewer-entered conflicts and assessments.

Example:

```python
from remetheon.research.evidence_registry import PersistentEvidenceRegistry
from remetheon.research.evidence_claim_pipeline import EvidenceClaimPipeline

registry = PersistentEvidenceRegistry(store_path="research-memory.json")
package = EvidenceClaimPipeline(registry).build_review_package("hypothesis-node-id")
print(package["status"], package["package_digest"])
```

## Package statuses

- `NO_EVIDENCE`: candidate has no evidence references.
- `INCOMPLETE_EVIDENCE`: one or more requested references cannot be resolved.
- `CONFLICTING_EVIDENCE`: all references resolve, but a latest recorded assessment
  identifies conflicting evidence.
- `UNASSESSED_EVIDENCE`: all references resolve without recorded conflicts, but
  at least one item lacks a relevance assessment or is indeterminate.
- `READY_FOR_HUMAN_REVIEW`: references resolve and each has a non-indeterminate
  relevance assessment with no recorded conflicts. This is not evidence sufficiency.

Missing references take precedence over conflict status; conflicts take precedence
over unassessed status. Conflicts are never adjudicated or removed. The package
includes the latest assessment event for each evidence version.

## Boundaries

The pipeline does not fetch sources, verify source authenticity, score evidence,
decide scientific truth, prove a claim, or determine evidence sufficiency. A
reviewer-entered relevance label is reported as supplied, not endorsed. The
package is an organizational aid for human review. It does not mutate candidate
nodes, alter TECT-X claim states, authorize experiments, or request transitions.
SHA-256 provides content-integrity fingerprints, not authenticated provenance.
