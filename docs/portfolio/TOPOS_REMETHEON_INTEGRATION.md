# TOPOS × REMETHEON integration — initial adapter

## Design

TOPOS is the research-intake and adversarial-analysis layer. REMETHEON remains
the verification and evidence-admission system. This first integration adds a
versioned research packet and an adapter into the existing `UnifiedResearch`
queue; it intentionally does not introduce a parallel agent scheduler.

The packet records the natural-language claim, domain, assumptions,
hypotheses, evidence references, counterexamples, proof obligations and current
research disposition. Evidence provenance is explicit and defaults to
`unverified`. A packet SHA-256 identity detects accidental or unauthorized
content changes relative to the presented packet, but is not a signature,
source authentication or independent verification.

## Verification boundary

The adapter accepts only an explicit native MathOS verification target:
- a supported domain request, which follows the existing domain replay path; or
- a `theorem-obligation/v1` request, which follows the existing theorem queue
  and its configured Lean/kernel checking path.

The adapter does not translate arbitrary prose into formal mathematics,
declare hypotheses true, infer a proof from agent consensus, or elevate a
research disposition to a theorem certificate. The queue and its existing
replay/admission logic remain authoritative. A submitted job is reported as
`pending_native_replay` until that backend completes its checks.

## Intended next integration steps

1. Connect TOPOS's six specialist roles to the existing MathOS
   `AgentOrchestrator` as data-only research roles, not a competing runtime.
2. Add reviewed translators from typed TOPOS proof obligations to the existing
   UMIR theorem-obligation contract and domain-router requests.
3. Persist packet references alongside research-session/evidence-chain records.
4. Add adversarial benchmarks, held-out mathematical tasks, replay tests and
   an independent review before changing release disposition.

## Validation

Run:

```sh
python -m unittest discover -s tests -p 'test_topos_adapter.py' -v
```

This initial adapter is an intake and routing foundation. It does not claim
end-to-end TOPOS agent execution, general theorem proving, independent source
authentication, benchmark improvement or release readiness. Existing
REMETHEON release governance and HOLD status are unchanged.

## Six-specialist handoff protocol

`mathos.research.topos_workflow` now defines a strict, ordered handoff for the
six TOPOS specialist outputs:

1. Formalizer — normalized claim, scope, terms, assumptions and operational test.
2. Hypothesis Builder — competing hypotheses, predictions and discriminating observations.
3. Evidence Analyst — evidence assessments, reliability labels, caveats and gaps.
4. Falsifier — counterexamples, failure modes and disconfirming tests.
5. Independent Auditor — unsupported conclusions, hidden assumptions and reasoning gaps.
6. Referee — calibrated supported/refuted/inconclusive/abstain disposition.

The module validates each role's exact output shape, rejects out-of-order stages,
and records a hash-linked transcript. The auditor's input view is assembled
before any referee verdict exists. The final disposition explicitly remains
`agent_analysis_only` and requires native verification. The hash chain is a
tamper-evident consistency check, not a signature or authenticated audit trail.

This is an orchestration contract for specialist outputs, not a model execution
runtime. It deliberately does not add a second model provider or claim that
these six stages have been run against a live model. A TOPOS runner can submit
its typed outputs stage by stage; the next planned step is a narrow runtime
bridge and persistent workflow storage.

## Completed-report bridge

`ingest_topos_report(report)` accepts the structured report produced by
TOPOS's existing six-agent workflow, validates each of its six specialist
outputs through the handoff protocol, and returns a completed REMETHEON
workflow transcript plus the calibrated research disposition. TOPOS evidence
is deliberately imported with `unverified` provenance; source URLs and agent
reliability labels are not treated as source authentication.

If the caller also supplies both a REMETHEON `UnifiedResearch` queue and an
explicit native verification target, the bridge submits that target through
the existing queue. It never derives a theorem graph or domain operation from
the natural-language claim. Supplying only one of queue/target is rejected.

Focused tests are in `tests/test_topos_report_bridge.py`. Run all TOPOS
integration tests with:

```sh
python -m unittest discover -s tests -p 'test_topos_*.py' -v
```

## Persistent TOPOS research sessions

`mathos.research.topos_persistence.ToposWorkflowStore` stores validated
workflow snapshots in an existing REMETHEON SQLite memory connection. Pass
the connection already owned by the application's research/theorem memory;
the adapter creates only a namespaced table in that database and does not open
or manage a second database.

Each snapshot retains the original packet, all specialist artifacts (including
failed hypotheses and counterexamples), the complete hash-linked event
transcript, workflow status and the explicit `agent_analysis_only` assurance
label. Saves are monotonic: an existing workflow may advance by appending
validated stages, but cannot change its packet, rewrite earlier events, or
move backwards. Loads revalidate the workflow schema, event chain, packet
identity and stored snapshot checksum.

Example:

```python
from mathos.research.topos_persistence import ToposWorkflowStore

# memory.db is the existing SQLite connection owned by REMETHEON memory.
store = ToposWorkflowStore(memory.db)
store.save(workflow)
resumed = store.load(workflow["workflow_id"])
```

The store is single-writer and requires an idle connection. Its checksums
provide corruption/tamper detection relative to the stored values, not
cryptographic authentication against a database owner able to rewrite both
content and checksums. TOPOS dispositions remain agent analysis only; native
REMETHEON replay is still required for mathematical assurance. Focused tests:
`python -m unittest tests.test_topos_persistence -v`.

## Live TOPOS SDK handoff

TOPOS remains the owner of live six-specialist execution through its existing
OpenAI Agents SDK orchestrator. Its optional
`topos.integrations.remetheon.investigate_and_persist` adapter calls that
existing workflow, then invokes
`mathos.research.topos_agent_bridge.ingest_and_persist` here. REMETHEON
validates the six typed outputs and stores the resulting transcript through
`ToposWorkflowStore` in the caller's existing memory database.

The integration deliberately does not add a second model runtime to MathOS.
The existing `AgentOrchestrator` remains responsible for its established
domain/theorem worker and independent verifier lanes. If a caller supplies an
existing `UnifiedResearch` queue and an explicit native verification target,
the bridge enqueues that target unchanged; the existing dispatcher and native
replay/admission paths then process it. The bridge does not infer that target
from a TOPOS verdict or natural-language claim.

TOPOS-side usage:

```python
from remetheon.memory.theorem_memory import TheoremMemory
from topos.integrations.remetheon import investigate_and_persist

memory = TheoremMemory("research.sqlite")
try:
    result = await investigate_and_persist(
        "A research claim", memory=memory, domain="mathematics"
    )
finally:
    memory.close()
```

This is an integration seam, not proof that the remote model calls, retrieval,
or native replay have run successfully in a given deployment. TOPOS outputs
remain `agent_analysis_only`; all evidence is imported as unverified, and
Lean/kernel-backed REMETHEON verification remains the mathematical authority.
