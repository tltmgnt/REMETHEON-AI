# ResearchOS 10/10 Assurance Acceptance Standard

## Purpose

This document turns the integrated REMETHEON/TOPOS/TGA-Ω/TECT-X direction into a falsifiable engineering and research acceptance standard. It is a target specification, not a claim that the repository currently passes it.

A 10/10 release is not a promise to solve every mathematical problem. It means the system reliably distinguishes proposals from evidence, makes its operations reproducible, detects and preserves failure, and never upgrades a claim beyond what its verification artifacts establish.

## Architecture: one evidence contract, separate authorities

The integrated system has six cooperating layers. Each layer owns a narrow responsibility and emits a versioned artifact conforming to [the Research Assurance Record schema](../schemas/research-assurance-record.schema.json).

| Layer | Responsibility | May conclude | Must never claim by itself |
|---|---|---|---|
| TOPOS discovery | Literature/context intake, formalization proposals, candidate routes | Candidate hypotheses and research plans | Truth, novelty, proof |
| TGA-Ω analysis | Observed/target state models, structural gaps, assumptions, missing dependencies | Explicit gaps and limitations within a declared model | Universal completeness or a calibrated score without validation |
| Experiment/computation | Execute declared, bounded experiments and exact computations | Results for the recorded inputs, code, environment and domain | A general theorem from finite tests |
| Formal verification | Check exact formal statements and proof terms/certificates | Kernel-accepted propositions under recorded definitions and imports | Correctness of an informal translation not formalized |
| Independent challenge/reproduction | Counterexamples, adversarial review, clean-room reruns | Reproduced or falsified results within stated scope | Independence based only on a second agent name |
| TECT-X governance | Evaluate admissible transitions from authenticated review evidence | Eligibility for a separately authorized transition | Automatic acceptance from model consensus or policy preconditions alone |

The research record is the common interchange format. No layer can silently rewrite another layer's result or erase a failed attempt.

## Required claim lifecycle

Use explicit, monotonic evidence states with controlled terminal outcomes:

1. `PROPOSED`: a claim is recorded, with no implication of support.
2. `FORMALIZED`: exact statement, definitions, quantifiers, domain and assumptions are fixed.
3. `UNDER_TEST`: declared experiments, proof attempts or adversarial checks are running.
4. `EVIDENCE_PENDING`: artifacts exist but required checks are incomplete.
5. `SUPPORTED`: all claim-type-specific evidence gates pass; this is not necessarily a formal proof.
6. `INDEPENDENTLY_REPRODUCED`: a qualified independent party reproduces the declared result.
7. `FORMALLY_VERIFIED`: the exact formal proposition is accepted by the declared proof kernel and pinned dependency set.
8. `REJECTED`, `FALSIFIED`, `INCONCLUSIVE`, or `WITHDRAWN`: explicit outcomes; retain all prior artifacts.

These are not interchangeable badges. In particular, `SUPPORTED`, `INDEPENDENTLY_REPRODUCED`, and `FORMALLY_VERIFIED` are separate dimensions, not a single linear ranking. A claim may be computationally reproduced without being formally verified. A formal theorem may be verified under assumptions that materially narrow its original informal statement.

All transitions must be append-only events with compare-and-set on the expected prior state, an actor identity supplied by a trusted host, event time, record digest, policy version and reason. Rejected transitions must also be recorded. A hash chain detects modification only when its checkpoint is retained outside the mutable store; it does not authenticate an actor or provide WORM storage.

## Shared Research Assurance Record

Every research run must bind together:

- A stable claim identifier and exact statement.
- Claim type: theorem, conjecture, empirical, computational, explanatory, or design claim.
- Definitions, assumptions, domain, quantifiers, exclusions and intended interpretation.
- Input/source snapshots with byte digests, retrieval/capture metadata and provenance status.
- Code, configuration, model/provider identity where relevant, dependency lock, toolchain and environment fingerprints.
- Agent role and declared capabilities, while keeping agent attribution distinct from human identity.
- Each experiment/proof/check command, inputs, output artifact, exit status, resource limits and scope.
- Counterexamples, failed approaches, contradictory evidence, missing evidence and unresolved objections.
- Review and reproduction records, including independence declarations and conflicts of interest.
- A TECT-X decision record that points to evidence rather than relying on narrative summaries.

The schema intentionally stores verification dimensions separately. A valid JSON record is not proof of a valid theorem; schema validation is only the first gate.

## Rust and Lean verification boundary

For the production assurance path:

- Rust owns deterministic orchestration, canonical serialization, hashing, evidence-package validation, resource accounting, process supervision and certificate checking where supported.
- Lean/Mathlib owns formal theorem statements and kernel-checked proof terms. Record the exact Lean version, Mathlib revision, imports, build command and proposition fingerprint.
- Python may remain for research notebooks, compatibility adapters and exploratory tooling, but Python test success must not be represented as Rust validation or Lean proof.
- A Rust computation can establish a result only for the exact input and algorithmic scope it checks. A Lean proof establishes the formal proposition actually encoded, not an unverified prose paraphrase.
- The bridge between an informal claim and a formal proposition requires a reviewed translation record: source claim, formal statement, definitions, assumptions, exclusions, reviewer and unresolved semantic differences.

Never infer formal proof validity from successful compilation of unrelated application code, a SAT solver's untrusted output, a model-generated proof sketch, or a numerical experiment.

## Independence is an operational property

Two agents running the same prompt, model, context, tools and shared memory are not independent reviewers.

A reproduction qualifies only when the record captures and checks, at minimum:

- Separate operator or review identity, authenticated by the deployment's trusted identity adapter.
- A clean workspace and independently provisioned run environment.
- Pinned inputs and dependencies, with no access to the originating run's hidden outputs before the reproduction is frozen.
- A declared independence/conflict statement.
- A reproduction report whose outputs are compared by a deterministic verifier.
- Any deviations from the original procedure and their impact.

Where true independence cannot be established, label the result `REVIEWED_NOT_INDEPENDENT` or `REPRODUCED_WITH_SHARED_CONTEXT`; do not silently call it independent.

## Failure-directed learning

A failed attempt must change the next research cycle in a traceable way. Each failure record must contain:

- The attempted route and its preconditions.
- The exact failure class: counterexample, invalid inference, missing premise, timeout, resource exhaustion, unsupported tool, incomplete evidence, or inconclusive result.
- The smallest reproducible failure artifact.
- The scope of what the failure rules out (and what it does not rule out).
- A proposed update to the route register, assumptions, search priority or test generator.
- A regression test or guard that prevents the same failure mode from being silently repeated.
- A link from the next attempt to the failure that motivated it.

A failure must not be discarded because it is inconvenient. A timeout is not a counterexample; absence of a counterexample is not a proof; a bounded search result is not an unbounded theorem.

## Benchmark standard

A benchmark is admissible only when it defines:

1. Frozen task set and versioned task identifiers.
2. Training/development/validation/held-out partitions, with access controls and provenance.
3. Baselines, scoring rules, denominators, missing-run policy and resource budgets.
4. Pre-registered success criteria and failure categories.
5. Leakage controls that inspect actual data lineage and access logs, not only caller-declared partition labels.
6. Repeated runs and uncertainty reporting where stochasticity exists.
7. External or independently maintained reference results.
8. An ablation plan testing each layer's incremental contribution.
9. A report that includes negative results and all excluded tasks.

Report at least: exact-verification rate, false-claim rate, counterexample detection rate, independent reproduction rate, proof-check success rate, evidence completeness, median time/resource cost, timeout rate, and regression recurrence rate. Do not collapse these into one headline score unless the weighting is preregistered and sensitivity analysis is published.

## Release gates (all required)

| Gate | Pass condition | Evidence artifact |
|---|---|---|
| G1 Contract integrity | Strict schema validation; canonical digest; version migration tests | Schema/test report |
| G2 Provenance | Inputs and dependencies pinned; authenticity status explicit | Provenance manifest |
| G3 Determinism | Same pinned inputs produce byte-identical canonical outputs where determinism is promised | Reproducibility report |
| G4 Execution safety | Real OS-level isolation, least privilege, resource/time limits, cancellation and secret separation | Threat model + sandbox tests |
| G5 Computation | Exact supported arithmetic/solver checks with independent test vectors | Machine-readable computation report |
| G6 Formal proof | Lean kernel checks exact proposition under pinned dependencies | Lean build log + proposition fingerprint |
| G7 Semantic bridge | Reviewed mapping from claim text to formal statement and assumptions | Translation review |
| G8 Adversarial review | Counterexample/falsification suite and unresolved objections retained | Red-team report |
| G9 Independent reproduction | Clean-room independent rerun passes or discrepancy is explicitly resolved | Independent reproduction report |
| G10 Governance | Trusted identity verification, dual control, append-only externally checkpointed audit and policy versioning | Governance decision package |
| G11 Benchmark validity | Held-out benchmark, baselines, leakage audit, ablations and calibrated uncertainty | Benchmark report |
| G12 Release decision | Every required gate has evidence; no unresolved critical finding; authorized human decision | Signed release manifest |

A failed or unavailable gate yields `HOLD`, not a weighted pass. A release cannot self-certify.

## Immediate implementation sequence

The first increment is now present on the follow-on branch: the versioned JSON Schema, minimal HOLD example, stdlib validator, canonical record fingerprint and focused positive/negative unit tests. Run the focused suite with:

```sh
python -m unittest discover -s tests -p "test_assurance_record.py" -v
```

The sequence below remains the path to full integration and release readiness:

1. Wire the shared record schema and validator into the TOPOS, TGA-Ω and evidence-registry adapters.
2. Add a single adapter that imports TOPOS, TGA-Ω, evidence registry, computation and Lean artifacts without changing their verification status.
3. Make canonical serialization and event hashing deterministic and versioned; test tampering, replay, duplicate ingestion and concurrency conflicts.
4. Implement Rust verification services and a Lean certificate/proposition bridge with explicit semantic mapping.
5. Add real host-enforced sandboxing; capability labels alone are not isolation.
6. Build a clean-room reproduction runner and independently controlled benchmark partitions.
7. Add failure-to-route-update links and regression tests.
8. Run all focused suites and the full CI matrix; preserve raw logs and environment metadata.
9. Obtain independent review and reproduction before changing release disposition.

## Current status and honest score

This standard does not declare the current branch 10/10. The existing branch contains useful foundations, but its own documentation identifies missing process isolation, external identity-provider integration, independent execution, evidence authenticity, formal-translation assurance, and completed CI/reproduction evidence.

The system earns a 10/10 release rating only after every release gate above is implemented, exercised, independently reviewed, and backed by retained artifacts. Until then, maintain `HOLD` and report progress gate by gate.
