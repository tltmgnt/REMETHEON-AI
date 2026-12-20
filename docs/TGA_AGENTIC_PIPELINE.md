# TGA-Ω agentic gap, limitation and non-claim pipeline

This module adds a deterministic multi-agent orchestration foundation to REMETHEON AI. It is intentionally separate from the existing proof-dependency TGA engine and ATGA-R repair/release-assurance workflow.

## Scope

The pipeline contains specialist agents for system representation, five-class gap detection, limitation detection, evidence-reference traceability, non-claim enforcement, red-team challenges and structural verification. An orchestrator runs them in a fixed order and emits a deterministic JSON report with input and report digests.

The initial implementation is **rules-based orchestration**, not an LLM multi-agent runtime, autonomous scientific solver, causal discovery engine, formal proof checker, or independent evidence validator. It does not call external models, execute imported content, run experiments, edit source files, promote claims, or authorize release.

## Input contract

Use schema `remetheon.tga-agentic/1`:

```json
{
  "schema": "remetheon.tga-agentic/1",
  "observed": {
    "nodes": ["A", "B"],
    "edges": [["A", "B"]],
    "transitions": ["steady"],
    "constraints": ["mass_balance"],
    "evidence_requirements": ["measurement_1"]
  },
  "target": {
    "nodes": ["A", "B", "C"],
    "edges": [["A", "B"], ["B", "C"]],
    "transitions": ["steady", "phase_change"],
    "constraints": ["mass_balance", "energy_balance"],
    "evidence_requirements": ["measurement_1", "replication"]
  },
  "assumptions": [{"id": "ideal_mix", "validated": false}],
  "evidence": [{"id": "ev-1", "source": "synthetic-fixture"}],
  "claims": [{"id": "claim-1", "state": "PROPOSED", "evidence_refs": ["ev-1"]}]
}
```

Edges must reference declared nodes. Evidence IDs must be unique. Claim states are workflow labels, not universal levels of truth.

## Run

From the repository root:

```sh
python -m remetheon.research.tga_agentic examples/tga_agentic_minimal.json --output tga-report.json
python -m unittest discover -s tests -p "test_tga_agentic.py" -v
```

## Interpretation and limitations

- Structural, connectivity, dynamic, constraint/causal-model and evidence gaps are set differences between the supplied observed and target representations.
- The engine cannot determine whether an absent item is absent in reality or merely omitted from the input model.
- A resolvable evidence reference establishes referential integrity only. It does not establish relevance, quality, independence, sufficiency, authenticity or support.
- A supported/reproduced input claim is routed to human review; no automatic promotion or acceptance occurs.
- Red-team findings are prompts for further analysis, not completed counterexample searches.
- The digest detects changes to canonicalized input/report data; it does not authenticate origin or establish truth.
- No calibrated aggregate gap score is emitted. Domain-specific measurement, normalization, weighting and overlap analysis remain future work.

## Extension boundary

Future model-backed agents must be advisory, separately permissioned, logged, and unable to bypass deterministic validation or TECT-X governance. Imported evidence and model output must remain untrusted data. High-impact actions and experiments require explicit human authorization.


## Next milestone: TECT-X human-gated claim workflow

The follow-on module `remetheon.research.tectx_claim_gate` evaluates proposed claim-state transitions against explicit review records, evidence-reference integrity, and reproduction prerequisites.

It is deliberately an **advisory policy evaluator**. Even when preconditions pass, its result is `ELIGIBLE_FOR_EXTERNAL_GOVERNANCE`; `transition_authorized` remains false, the claim is not mutated, and reviewer identity is not authenticated. A production integration must supply an authenticated identity, immutable audit storage, authorization policy, and a separate human approval action.

A transition to `SUPPORTED` requires a prior `UNDER_REVIEW` state, an explicit APPROVE review, and resolvable evidence references. A transition to `REPRODUCED` additionally requires prior `SUPPORTED`, a reproduction outcome explicitly marked REPRODUCED, an environment digest, and a distinct reproduction reviewer. These checks do not establish that the evidence is scientifically sufficient or that the reproduction is valid.

Run the focused tests:

```sh
python -m unittest discover -s tests -p "test_tectx_claim_gate.py" -v
```
