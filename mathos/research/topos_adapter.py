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


def ingest_topos_report(report, *, queue=None, verification_target=None):
    """Convert one completed TOPOS report into REMETHEON's six-stage handoff.

    The report's model outputs are schema-checked by the workflow state
    machine. Evidence remains unverified and no native verification target is
    inferred from natural language. If queue/target are supplied together,
    only that explicit native target is enqueued.
    """
    if type(report) is not dict:
        raise ValueError("TOPOS report must be an object")
    required = {"claim", "domain", "formalization", "hypotheses",
                "evidence_assessment", "falsification", "independent_audit", "verdict"}
    if not required <= set(report):
        raise ValueError("TOPOS report is missing specialist outputs")
    formal = report["formalization"]
    hypotheses = report["hypotheses"]
    assessment = report["evidence_assessment"]
    falsification = report["falsification"]
    if type(formal) is not dict or type(hypotheses) is not dict or type(assessment) is not dict:
        raise ValueError("invalid TOPOS specialist output")
    evidence = []
    for index, item in enumerate(assessment.get("evidence", [])):
        if type(item) is not dict:
            raise ValueError("invalid TOPOS evidence item")
        evidence.append({
            "locator": item.get("source") or f"topos-report://evidence/{index}",
            "description": item.get("statement", ""),
            "provenance": "unverified",
            "sha256": None,
        })
    hypothesis_summaries = [
        f'{item.get("name", "unnamed")}: {item.get("explanation", "")}'
        for item in hypotheses.get("hypotheses", [])
        if type(item) is dict
    ]
    packet = create_packet(
        claim=report["claim"],
        domain=report["domain"],
        assumptions=formal.get("assumptions", []),
        hypotheses=hypothesis_summaries,
        evidence=evidence,
        counterexamples=falsification.get("potential_counterexamples", []),
        proof_obligations=[formal.get("operational_test", "")]
        if formal.get("operational_test") else [],
    )

    # Import lazily so packet validation remains usable without workflow imports.
    from mathos.research.topos_workflow import (
        STAGES, advance, disposition, start_run,
    )
    artifacts = [
        formal, hypotheses, assessment, falsification,
        report["independent_audit"], report["verdict"],
    ]
    run = start_run(packet)
    for stage, artifact in zip(STAGES, artifacts):
        run = advance(run, stage, artifact)
    result = {
        "packet": packet,
        "workflow": run,
        "disposition": disposition(run),
        "verification": None,
    }
    if (queue is None) != (verification_target is None):
        raise ValueError("queue and explicit verification_target must be supplied together")
    if queue is not None:
        result["verification"] = submit_verification(queue, packet, verification_target)
    return result
