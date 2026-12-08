# TOPOS acceptance benchmark contract

The first acceptance milestone is deliberately a **label-driven smoke evaluator**,
not a claim about model accuracy or research quality. It provides a strict case
schema and transparent aggregate metrics. It does not run TOPOS agents, create
ground-truth labels, or invoke Lean/MathOS verification.

## Case contract

```json
{
  "schema": "topos-acceptance-case/v1",
  "case_id": "finite-prime-count-001",
  "claim": "There are four primes below ten.",
  "domain": "number_theory",
  "expected_status": "supported",
  "expected_counterexamples": [],
  "label_notes": "Finite claim; no generalization implied.",
  "label_status": "reviewed",
  "native_verification_required": true
}
```

Expected dispositions and counterexamples must be independently reviewed
before inclusion in a benchmark set. The case schema requires
`label_status: "reviewed"`; provisional or draft labels are rejected by the
evaluator rather than silently counted as ground truth. A case ID identifies a fixed labelled
claim; changing its wording or labels should be treated as a new reviewed case.
The evaluator normalizes case and whitespace only for counterexample matching.
It does not attempt semantic equivalence.

## Metrics

`mathos.research.topos_benchmark.evaluate_case` reports per-case disposition
agreement, abstention, exact normalized counterexample recall, confidence
category, and assurance flags. `summarize` reports aggregate agreement,
abstention, counterexample recall and confidence counts. Counterexample recall
is omitted (`null`) when no counterexamples were labelled.

No calibration score is computed: confidence labels are ordinal categories,
and a meaningful calibration analysis requires a larger, pre-registered
labelled set and repeated model runs. No accuracy claim should be made from
a handful of smoke cases. The output is explicitly marked
`smoke_acceptance_only_not_validated_accuracy`.

All TOPOS outputs must remain `agent_analysis_only`; the evaluator rejects
assurance upgrades and retains `native_verification_required`. Benchmark
agreement never substitutes for native REMETHEON verification or human review.

## Focused test

```sh
python -m unittest tests.test_topos_benchmark -v
```

This milestone defines the measurement contract only. It does not claim the
benchmark has been run or that any model has passed it.


## Initial mathematical case review queue

A starter set is stored at
`benchmarks/topos_acceptance/cases.review_queue.json`. It contains five
bounded elementary mathematics cases: two supported claims, three refuted
claims, and concrete counterexamples for the two universal false statements.
Every case is marked `label_status: "draft"` deliberately. These are proposed
reference labels with explanatory notes, **not independently approved ground
truth**. A reviewer who did not produce the TOPOS run must verify the exact
wording, assumptions, expected disposition, and counterexample before changing
a case to `reviewed`. Until then, the cases must not be counted in benchmark
scores. Native verification remains required for every case.
