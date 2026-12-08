"""Six-stage TOPOS handoff protocol over REMETHEON research packets.

This is a deterministic orchestration boundary, not an LLM runtime. TOPOS
specialists supply typed artifacts; REMETHEON validates stage order, preserves
an append-only hash-linked transcript, and keeps mathematical replay separate.
"""
from __future__ import annotations

import copy
import hashlib
import json

from mathos.research.topos_adapter import validate_packet

STAGES = (
    "formalizer",
    "hypothesis_builder",
    "evidence_analyst",
    "falsifier",
    "auditor",
    "referee",
)
VERDICTS = {"supported", "refuted", "inconclusive", "abstain"}
CONFIDENCE = {"low", "moderate", "high"}
RELIABILITY = {"high", "medium", "low", "unknown"}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _string(value, field, *, empty=False, limit=4000):
    _require(type(value) is str and len(value) <= limit and
             (empty or bool(value.strip())), f"invalid {field}")


def _strings(value, field, *, maximum=128):
    _require(type(value) is list and len(value) <= maximum, f"invalid {field}")
    for item in value:
        _string(item, field)


def _object(value, keys, field):
    _require(type(value) is dict and set(value) == set(keys), f"invalid {field}")


def validate_artifact(stage, value):
    """Validate a stage's exact TOPOS model-shaped output."""
    if stage == "formalizer":
        _object(value, {"normalized_claim", "scope", "key_terms", "assumptions",
                        "operational_test"}, stage)
        for key in ("normalized_claim", "scope", "operational_test"):
            _string(value[key], key)
        _strings(value["key_terms"], "key term")
        _strings(value["assumptions"], "assumption")
    elif stage == "hypothesis_builder":
        _object(value, {"hypotheses", "missing_alternatives"}, stage)
        _require(type(value["hypotheses"]) is list and
                 len(value["hypotheses"]) <= 64, "invalid hypotheses")
        for item in value["hypotheses"]:
            _object(item, {"name", "explanation", "predictions",
                           "discriminating_observations"}, "hypothesis")
            _string(item["name"], "hypothesis name")
            _string(item["explanation"], "hypothesis explanation")
            _strings(item["predictions"], "prediction")
            _strings(item["discriminating_observations"], "discriminating observation")
        _strings(value["missing_alternatives"], "missing alternative")
    elif stage == "evidence_analyst":
        _object(value, {"evidence", "evidence_gaps", "assessment"}, stage)
        _require(type(value["evidence"]) is list and len(value["evidence"]) <= 256,
                 "invalid assessed evidence")
        for item in value["evidence"]:
            _object(item, {"statement", "source", "source_type", "supports",
                           "challenges", "reliability", "caveats"}, "evidence item")
            _string(item["statement"], "evidence statement")
            _require(item["source"] is None or type(item["source"]) is str,
                     "invalid evidence source")
            _string(item["source_type"], "evidence source type", limit=200)
            _strings(item["supports"], "supported claim")
            _strings(item["challenges"], "challenged claim")
            _require(item["reliability"] in RELIABILITY, "invalid reliability")
            _strings(item["caveats"], "evidence caveat")
        _strings(value["evidence_gaps"], "evidence gap")
        _string(value["assessment"], "evidence assessment")
    elif stage == "falsifier":
        _object(value, {"potential_counterexamples", "failure_modes",
                        "strongest_challenge", "tests_that_could_disconfirm"}, stage)
        for key in ("potential_counterexamples", "failure_modes",
                    "tests_that_could_disconfirm"):
            _strings(value[key], key)
        _string(value["strongest_challenge"], "strongest challenge")
    elif stage == "auditor":
        _object(value, {"unsupported_conclusions", "hidden_assumptions",
                        "reasoning_gaps", "confidence_calibration", "audit_summary"}, stage)
        for key in ("unsupported_conclusions", "hidden_assumptions", "reasoning_gaps"):
            _strings(value[key], key)
        _require(value["confidence_calibration"] in
                 {"overstated", "reasonable", "understated"},
                 "invalid confidence calibration")
        _string(value["audit_summary"], "audit summary")
    elif stage == "referee":
        _object(value, {"status", "confidence", "rationale",
                        "decisive_evidence", "unresolved_questions",
                        "abstention_reason"}, stage)
        _require(value["status"] in VERDICTS, "invalid verdict")
        _require(value["confidence"] in CONFIDENCE, "invalid verdict confidence")
        _string(value["rationale"], "verdict rationale")
        _strings(value["decisive_evidence"], "decisive evidence")
        _strings(value["unresolved_questions"], "unresolved question")
        _require(value["abstention_reason"] is None or
                 type(value["abstention_reason"]) is str,
                 "invalid abstention reason")
        if value["status"] == "abstain":
            _require(bool(value["abstention_reason"]),
                     "abstention requires a reason")
    else:
        raise ValueError("unknown TOPOS stage")
    _json(value)
    return value


def start_run(packet):
    """Start a fresh, in-memory TOPOS six-stage handoff."""
    validate_packet(packet)
    return {
        "schema": "topos-workflow/v1",
        "workflow_id": packet["packet_id"],
        "packet": copy.deepcopy(packet),
        "artifacts": {},
        "events": [],
        "next_stage": STAGES[0],
        "status": "in_progress",
        "assurance": "agent_analysis_only",
    }


def _validate_run(run):
    _object(run, {"schema", "workflow_id", "packet", "artifacts", "events",
                  "next_stage", "status", "assurance"}, "workflow")
    _require(run["schema"] == "topos-workflow/v1" and
             run["assurance"] == "agent_analysis_only", "unsupported workflow")
    validate_packet(run["packet"])
    _require(run["workflow_id"] == run["packet"]["packet_id"],
             "workflow packet mismatch")
    _require(type(run["events"]) is list and type(run["artifacts"]) is dict,
             "invalid workflow transcript")
    _require(len(run["events"]) <= len(STAGES), "too many workflow events")
    previous = "0" * 64
    rebuilt = {}
    for index, event in enumerate(run["events"]):
        _object(event, {"stage", "artifact", "previous", "event_id"}, "workflow event")
        stage = STAGES[index]
        _require(event["stage"] == stage and event["previous"] == previous,
                 "workflow stage order or chain mismatch")
        validate_artifact(stage, event["artifact"])
        body = {"stage": stage, "artifact": event["artifact"], "previous": previous}
        _require(event["event_id"] == _digest(body), "workflow event identity mismatch")
        previous = event["event_id"]
        rebuilt[stage] = event["artifact"]
    _require(run["artifacts"] == rebuilt, "workflow artifacts differ from transcript")
    expected = STAGES[len(run["events"])] if len(run["events"]) < len(STAGES) else None
    _require(run["next_stage"] == expected, "workflow cursor mismatch")
    _require(run["status"] == ("complete" if expected is None else "in_progress"),
             "workflow status mismatch")
    return run


def stage_input(run):
    """Return the exact input view for the next specialist.

    The auditor receives the original packet and all pre-audit artifacts but
    no referee verdict. The referee receives the full completed analysis.
    """
    _validate_run(run)
    stage = run["next_stage"]
    if stage is None:
        raise ValueError("workflow is complete")
    context = {"workflow_id": run["workflow_id"], "packet": copy.deepcopy(run["packet"]),
               "artifacts": copy.deepcopy(run["artifacts"])}
    if stage == "auditor":
        context["audit_mode"] = "independent_review_before_referee"
    elif stage == "referee":
        context["review_mode"] = "calibrated_disposition_not_proof"
    return {"stage": stage, "context": context}


def advance(run, stage, artifact):
    """Append one validated specialist result; never infer missing outputs."""
    _validate_run(run)
    _require(run["status"] == "in_progress" and stage == run["next_stage"],
             "unexpected TOPOS stage")
    checked = validate_artifact(stage, artifact)
    result = copy.deepcopy(run)
    previous = result["events"][-1]["event_id"] if result["events"] else "0" * 64
    body = {"stage": stage, "artifact": copy.deepcopy(checked), "previous": previous}
    result["events"].append({**body, "event_id": _digest(body)})
    result["artifacts"][stage] = copy.deepcopy(checked)
    index = len(result["events"])
    result["next_stage"] = STAGES[index] if index < len(STAGES) else None
    result["status"] = "complete" if result["next_stage"] is None else "in_progress"
    _validate_run(result)
    return result


def disposition(run):
    """Expose agent conclusion without upgrading it to REMETHEON assurance."""
    _validate_run(run)
    _require(run["status"] == "complete", "workflow is not complete")
    verdict = run["artifacts"]["referee"]
    return {
        "workflow_id": run["workflow_id"],
        "verdict": copy.deepcopy(verdict),
        "research_disposition": verdict["status"],
        "assurance": "agent_analysis_only",
        "native_verification_required": True,
    }
