# Multi-Role Scientific Research Orchestrator

## Purpose

`remetheon.research.research_orchestrator` coordinates seven bounded roles:
Research Discovery, Mathematical Formalization, Hypothesis Generation,
Evidence Analysis, Counterexample / Red Team, Independent Verification, and
Scientific Memory. It uses the existing provider-neutral runtime and validates
every role response with `remetheon.agent-output/1`.

## Execution flow

1. Host supplies a task, optional context, and provider callable.
2. Roles run sequentially in a fixed order.
3. Each role receives the original task plus its fixed role instruction and a
   context snapshot containing prior role outputs.
4. Outputs must satisfy the strict agent contract.
5. Runtime events are hash-linked; the report preserves all role outputs.
6. Disagreement, counterclaim, conflict, and contradiction artifacts are copied
   into a separate disagreement register without adjudication.
7. Every run is ingested into a PersistentResearchStore memory graph. Pass
   store_path="research-memory.json" to reload and atomically persist the
   graph between process runs; omit it for an in-memory store.

## Example

```python
from remetheon.research.research_orchestrator import ScientificResearchOrchestrator
from remetheon.research.model_provider import OpenAICompatibleProvider, config_from_env

orchestrator = ScientificResearchOrchestrator(OpenAICompatibleProvider(config_from_env()))
report = orchestrator.run({"question": "Formalize and assess the supplied hypothesis"})
print(report.status)
print(report.disagreement_register)
print(report.memory)  # run ID, persistence mode, graph digest, unverified disposition
```

The host must explicitly configure credentials and invoke the orchestrator.
No model call occurs at import time.

## Governance and non-claims

- Role order is fixed and the runtime step budget is bounded.
- Model output structure is validated; factual correctness is not established.
- Model agreement is not independent verification or scientific acceptance.
- Disagreements are preserved, not automatically reconciled.
- No source code or experiment is executed.
- No claim state is mutated or promoted.
- No external governance authorization is issued.
- Evidence references are carried as strings; evidence authenticity, relevance,
  independence, quality, and sufficiency are not established.
- The runtime's capability allowlist is policy metadata, not an OS sandbox.

## Focused tests

```sh
python -m unittest discover -s tests -p "test_research_orchestrator.py" -v
```


## Automatic scientific-memory integration

The orchestrator creates or accepts a PersistentResearchStore and ingests each run's task, role outputs, artifacts, disagreements, evidence-reference strings, and governance disposition. Its report.memory field returns the deterministic run ID, persistence mode, graph digest, evidence-ledger digest, and explicit UNVERIFIED_RESEARCH_OUTPUT disposition.

For persistence across process restarts:

```python
orchestrator = ScientificResearchOrchestrator(
    provider, store_path="research-memory.json"
)
report = orchestrator.run({"question": "Evaluate candidate mechanism M"})
```

If the path exists, the store is loaded before the run; after ingestion, the snapshot is atomically replaced. This is a single-process local JSON workflow, not a concurrent database. Repeated identical reports are idempotent at the graph ingestion layer. Distinct runs remain separate. A failed or partial run is also recorded with its actual runtime status.

Memory ingestion does not resolve evidence references, authenticate sources, verify agent statements, adjudicate disagreements, or promote claims. Stored outputs remain unverified candidates and TECT-X transition authorization remains false.
