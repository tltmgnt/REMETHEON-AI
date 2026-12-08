"""TOPOS research-intake adapter for REMETHEON's existing verification lanes.

This module adds a typed, content-addressed research packet boundary. It does
not implement a second agent runtime and does not grant mathematical assurance.
Only an explicit native MathOS verification target may be submitted to the
existing UnifiedResearch queue.
"""
from __future__ import annotations

import hashlib
import json
import re

SCHEMA = "topos-research-packet/v1"
_DISPOSITIONS = {"intake", "under_review", "inconclusive", "rejected", "verified_within_scope"}
_PROVENANCE = {"unverified", "retrieved", "locally_recorded"}
_HEX = re.compile(r"^[0-9a-f]{64}$")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def _identity(body):
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _text(value, field, *, maximum=4000, allow_empty=False):
    if type(value) is not str or len(value) > maximum or (not allow_empty and not value.strip()):
        raise ValueError(f"invalid {field}")
    return value


def create_packet(*, claim, domain, assumptions=(), hypotheses=(), evidence=(),
                  counterexamples=(), proof_obligations=(), disposition="intake"):
    """Create a bounded TOPOS packet; evidence remains explicitly unverified."""
    body = {
        "schema": SCHEMA,
        "claim": _text(claim, "claim"),
        "domain": _text(domain, "domain", maximum=200),
        "assumptions": list(assumptions),
        "hypotheses": list(hypotheses),
        "evidence": list(evidence),
        "counterexamples": list(counterexamples),
        "proof_obligations": list(proof_obligations),
        "disposition": disposition,
    }
    _validate_body(body)
    return {**body, "packet_id": _identity(body)}


def _validate_body(body):
    expected = {"schema", "claim", "domain", "assumptions", "hypotheses",
                "evidence", "counterexamples", "proof_obligations", "disposition"}
    if type(body) is not dict or set(body) != expected or body["schema"] != SCHEMA:
        raise ValueError("invalid TOPOS packet envelope")
    _text(body["claim"], "claim")
    _text(body["domain"], "domain", maximum=200)
    if body["disposition"] not in _DISPOSITIONS:
        raise ValueError("invalid research disposition")
    for key in ("assumptions", "hypotheses", "counterexamples", "proof_obligations"):
        values = body[key]
        if type(values) is not list or len(values) > 128:
            raise ValueError(f"invalid {key}")
        for value in values:
            _text(value, key[:-1], maximum=4000)
    evidence = body["evidence"]
    if type(evidence) is not list or len(evidence) > 256:
        raise ValueError("invalid evidence list")
    for item in evidence:
        if type(item) is not dict or set(item) != {"locator", "description", "provenance", "sha256"}:
            raise ValueError("invalid evidence record")
        _text(item["locator"], "evidence locator", maximum=2000)
        _text(item["description"], "evidence description", maximum=2000, allow_empty=True)
        if item["provenance"] not in _PROVENANCE:
            raise ValueError("invalid evidence provenance")
        if item["sha256"] is not None and (
            type(item["sha256"]) is not str or not _HEX.fullmatch(item["sha256"])
        ):
            raise ValueError("invalid evidence digest")
    # Ensure the complete envelope is JSON-safe and deterministic.
    _canonical(body)


def validate_packet(packet):
    """Validate exact fields and content identity; this is not authentication."""
    if type(packet) is not dict or set(packet) != {
        "schema", "claim", "domain", "assumptions", "hypotheses", "evidence",
        "counterexamples", "proof_obligations", "disposition", "packet_id"
    }:
        raise ValueError("invalid TOPOS packet fields")
    body = {key: value for key, value in packet.items() if key != "packet_id"}
    _validate_body(body)
    if type(packet["packet_id"]) is not str or not _HEX.fullmatch(packet["packet_id"]):
        raise ValueError("invalid packet identity")
    if _identity(body) != packet["packet_id"]:
        raise ValueError("TOPOS packet identity mismatch")
    return packet


def submit_verification(queue, packet, target):
    """Submit an explicit native MathOS target; never infer proofs from prose.

    target must already be a supported UnifiedResearch domain request or a
    theorem-obligation/v1 envelope. The queue retains all verification authority.
    """
    validate_packet(packet)
    if type(target) is not dict:
        raise ValueError("an explicit native verification target is required")
    queued = queue.enqueue(target)
    return {"packet_id": packet["packet_id"], "verification_job": queued,
            "assurance": "pending_native_replay",
            "research_disposition": packet["disposition"]}
