# Scientific Research Memory and Knowledge Graph

## Purpose

`remetheon.research.research_memory` provides a deterministic, bounded graph
and JSON snapshot format for preserving research-run lineage, agent outputs,
candidate hypotheses, counterclaims, findings, and evidence-reference strings.

## Graph model

Nodes:
- `research_run`: task, run status, governance flags, and unverified disposition.
- `agent_output`: role-attributed structured output.
- `hypothesis`: candidate hypothesis artifact; never accepted automatically.
- `counterclaim`: disagreement, conflict, or counterexample artifact.
- `finding`: other candidate artifact.
- `evidence_reference`: reference identifier with unresolved status by default.
- `research_question`: reserved for explicitly represented research questions.

Edges:
- `contains`, `emitted_by`, `follows`, `derived_from`, `references`,
  `challenges`, and `related_to`.

Every node and edge has a canonical content digest. The complete exported
snapshot has a graph digest. Import verifies schema, record digests, unique IDs,
and edge endpoints. Deterministic IDs make repeated ingestion of the same report
idempotent for existing records.

## Example

```python
from remetheon.research.research_memory import (
    ResearchMemoryGraph, ingest_orchestration_report,
)

memory = ResearchMemoryGraph()
run_id = ingest_orchestration_report(memory, report.__dict__, task)
snapshot = memory.to_dict()
restored = ResearchMemoryGraph.from_dict(snapshot)
print(run_id, restored.query_nodes(kind="hypothesis"))
```

## Epistemic and security limits

- This implementation is an in-memory graph with explicit JSON export/import;
  it is not a persistent database or hosted knowledge service.
- Digests detect accidental or unsophisticated modification relative to a
  trusted snapshot; they are not signatures, provenance attestations, or
  protection against an attacker who can recompute hashes.
- Evidence references are identifiers only. They are unresolved unless an
  external reviewed process resolves them; no source authenticity or quality
  is inferred.
- Ingested model outputs and artifacts remain unverified candidates.
- No promotion to SUPPORTED or REPRODUCED is implemented.
- No semantic deduplication, entity resolution, authenticated authorship,
  access control, encryption, concurrent writers, or database transactions.
- Graph relationships record declared lineage, not proven causality.
- The graph does not decide scientific truth or authorize experiments.

## Tests

```sh
python -m unittest discover -s tests -p "test_research_memory.py" -v
```
