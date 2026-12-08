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
