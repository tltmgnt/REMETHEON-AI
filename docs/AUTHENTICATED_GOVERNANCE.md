# Authenticated identity boundary and dual-control governance

This milestone adds an `AuthenticatedGovernanceService` around the existing TECT-X decision recorder. It accepts assertions only through an injected identity-verification adapter, then applies issuer allowlisting, role checks, assertion expiry/freshness checks, and two-person approval.

## Trusted identity adapter

The service does not validate JWT, OAuth, SAML, signatures, MFA, sessions, or revocation itself. The injected `verifier(assertion)` must use a trusted identity-provider SDK or equivalent validation and return `issuer`, stable `subject`, `roles`, timezone-aware `issued_at` and `expires_at`, and a lowercase SHA-256 `assertion_digest`.

The adapter must validate signature, issuer, audience, nonce/session binding, revocation, and required authentication strength before returning a principal. The service trusts that adapter. A caller-controlled or fake verifier defeats the identity boundary. No identity provider is integrated or configured in this repository.

## Dual control

A reviewer with `research_reviewer` and a distinct approver with `governance_approver` are required. Both must come from the same trusted issuer. One subject cannot fill both roles. Two decisions are appended to the existing hash-linked ledger.

## Limitations

- This records two decisions; it does not mutate claim state or apply transitions.
- Ledger writes are sequential, not transactional. A failure on the second append can leave one decision recorded.
- The current ledger record stores subject IDs, but does not yet bind each event to the principal assertion digest or role. A subsequent ledger schema migration should add that binding.
- The local hash chain is not a digital signature, WORM store, or tamper-proof remote audit service.
- No live identity provider, MFA, role directory, revocation endpoint, or production deployment is configured.

Run focused tests:

    python -m unittest discover -s tests -p "test_authenticated_governance.py" -v
