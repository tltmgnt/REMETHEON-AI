# Agentic research MVP: local record and benchmark tools

This first code milestone turns part of the curriculum into executable, offline infrastructure. It deliberately does **not** run an autonomous mathematical agent, certify theorem validity, verify source/novelty, or authorize a release.

## Requirements and smoke test

Python 3.9+ and the standard library only. From the repository root:

```sh
python tests/test_agentic_research_mvp.py
python scripts/agentic_research_mvp.py --help
```

## Create and advance an auditable record

```sh
python scripts/agentic_research_mvp.py init \
  --id demo-invariant-001 \
  --title "Finite invariant experiment" \
  --objective "Test the invariant on the declared finite domain" \
  --output /tmp/demo-research.json

python scripts/agentic_research_mvp.py validate /tmp/demo-research.json

python scripts/agentic_research_mvp.py transition /tmp/demo-research.json \
  --expected hypothesis --to computationally_supported \
  --reason "Exact finite experiment recorded; domain remains bounded"

python scripts/agentic_research_mvp.py validate /tmp/demo-research.json
```

Records use a versioned schema, strict fields, duplicate-key rejection, bounded input size, explicit status transitions, compare-and-set on expected status, and a SHA-256 linked event history. Initial creation refuses to overwrite; state updates use an atomic replacement. The event chain detects accidental/tampered edits, but it is not a signature, trusted timestamp, identity proof, or external attestation.

## Evaluate a finite task manifest

The example benchmark and outcomes live in [examples/benchmark.json](examples/benchmark.json) and [examples/results.json](examples/results.json).

```sh
python scripts/agentic_research_mvp.py evaluate \
  --manifest docs/curriculum/examples/benchmark.json \
  --results docs/curriculum/examples/results.json
```

The evaluator matches task IDs and expected outcome labels, treats missing attempts as unattempted failures in the denominator, reports timeouts/failures/skips, and refuses a declared partition listed in `tuned_on`. This is a basic leakage guard, not proof that the held-out set is uncontaminated. Benchmark scores are descriptive finite-task measurements only.

## Current implementation boundary

Implemented in this milestone: research-record creation/validation, state-transition audit chain, and a deterministic benchmark accounting CLI.

Not implemented here: graph/TGA planner, literature retrieval, Lean proof worker, secure code sandbox, multi-agent coordinator, novelty review, signed attestations, or independently held-out benchmark administration. The curriculum's broader acceptance gates remain future work.
