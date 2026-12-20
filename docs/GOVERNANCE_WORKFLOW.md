# Human-controlled TECT-X governance workflow

`HumanGovernanceWorkflow` accepts a digest-checked evidence review package,
evaluates a requested transition with the existing TECT-X policy gate, checks
the supplied reviewer ID against a configured allowlist, and appends an
`CLAIM_GOVERNANCE_DECIDED` event to the persistent research ledger.

Example:

```python
from remetheon.research.governance_workflow import HumanGovernanceWorkflow

workflow = HumanGovernanceWorkflow(store, authorized_reviewer_ids={"reviewer-01"})
result = workflow.record_decision(
    package, current_state="UNDER_REVIEW", target_state="SUPPORTED",
    reviewer_id="reviewer-01", reviewed_at="2026-12-19T12:00:00Z",
    scope="candidate and attached evidence",
    rationale="Reviewed within the stated scope",
    decision="APPROVE",
)
```

## Decision outcomes

- `AUTHORIZED_FOR_EXTERNAL_APPLY`: TECT-X preconditions passed and the supplied
  reviewer ID appears in the configured allowlist. This is not an applied transition.
- `DENIED_UNAUTHORIZED_REVIEWER`: reviewer ID is not in the configured allowlist.
- `BLOCKED_BY_TECTX_POLICY`: TECT-X preconditions did not pass.

Both approved and denied decisions are appended to the hash-linked ledger. Each
record binds the candidate node, evidence-package digest, requested state change,
reviewer-supplied ID/time, decision, and digest of the TECT-X gate result.

## Critical security boundary

The allowlist is a local policy check over a caller-supplied reviewer ID. It does
not authenticate a person, session, organization, role, or signing key. A
production deployment must obtain an authenticated principal from a trusted
identity provider and enforce authorization outside this local library. Ledger
hashes are not digital signatures and can be recomputed by an attacker with
write access. The local store has no encryption, access control, concurrency
control, or tamper-resistant remote anchoring.

This module never mutates claim state, executes experiments, or automatically
applies a transition. `AUTHORIZED_FOR_EXTERNAL_APPLY` means only that a
separate authenticated governance service may consider applying the transition.
Scientific truth, evidence quality, sufficiency, and independent reproduction
remain separate determinations.

Run focused tests:

    python -m unittest discover -s tests -p "test_governance_workflow.py" -v
