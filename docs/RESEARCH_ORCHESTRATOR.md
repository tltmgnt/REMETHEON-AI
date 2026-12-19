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

## Example

```python
from remetheon.research.research_orchestrator import ScientificResearchOrchestrator
from remetheon.research.model_provider import OpenAICompatibleProvider, config_from_env

orchestrator = ScientificResearchOrchestrator(OpenAICompatibleProvider(config_from_env()))
report = orchestrator.run({"question": "Formalize and assess the supplied hypothesis"})
print(report.status)
print(report.disagreement_register)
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
