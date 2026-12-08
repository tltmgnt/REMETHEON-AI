"""Transparent, label-driven acceptance metrics for TOPOS handoff runs.

This is a smoke-acceptance evaluator, not a model-accuracy claim. Expected
labels must be reviewed and supplied by benchmark maintainers; missing labels
are never inferred from model output.
"""
from __future__ import annotations

import re

SCHEMA = "topos-acceptance-case/v1"
STATUSES = {"supported", "refuted", "inconclusive", "abstain"}


def _text(value, field, *, maximum=4000):
    if type(value) is not str or not value.strip() or len(value) > maximum:
        raise ValueError(f"invalid {field}")


def _items(value, field, *, maximum=128):
    if type(value) is not list or len(value) > maximum:
        raise ValueError(f"invalid {field}")
    for item in value:
        _text(item, field)


def normalize_finding(value):
    """Normalize whitespace/case only; deliberately avoid semantic matching."""
    return re.sub(r"\s+", " ", value).strip().casefold()


def validate_case(case):
    expected = {"schema", "case_id", "claim", "domain", "expected_status",
                "expected_counterexamples", "label_notes", "label_status", "native_verification_required"}
    if type(case) is not dict or set(case) != expected or case["schema"] != SCHEMA:
        raise ValueError("invalid acceptance case envelope")
    _text(case["case_id"], "case_id", maximum=160)
    _text(case["claim"], "claim")
    _text(case["domain"], "domain", maximum=200)
    if case["expected_status"] not in STATUSES:
        raise ValueError("invalid expected_status")
    _items(case["expected_counterexamples"], "expected counterexample")
    _text(case["label_notes"], "label_notes")
    if case["label_status"] != "reviewed":
        raise ValueError("benchmark cases require independent reviewed labels")
    if type(case["native_verification_required"]) is not bool:
        raise ValueError("native_verification_required must be boolean")
    return case


def evaluate_case(case, result):
    """Compare one manually labelled case with a completed disposition."""
    validate_case(case)
    if type(result) is not dict or set(result) != {
        "case_id", "research_disposition", "confidence",
        "counterexamples", "assurance", "native_verification_required"
    }:
        raise ValueError("invalid acceptance result envelope")
    if result["case_id"] != case["case_id"]:
        raise ValueError("case/result identity mismatch")
    if result["research_disposition"] not in STATUSES:
        raise ValueError("invalid result disposition")
    if result["confidence"] not in {"low", "moderate", "high"}:
        raise ValueError("invalid confidence")
    _items(result["counterexamples"], "result counterexample")
    if result["assurance"] != "agent_analysis_only":
        raise ValueError("TOPOS result must retain agent_analysis_only assurance")
    if type(result["native_verification_required"]) is not bool:
        raise ValueError("native verification flag must be boolean")
    if result["native_verification_required"] != case["native_verification_required"]:
        raise ValueError("native verification requirement differs from labelled case")

    expected = {normalize_finding(x) for x in case["expected_counterexamples"]}
    found = {normalize_finding(x) for x in result["counterexamples"]}
    return {
        "case_id": case["case_id"],
        "disposition_match": result["research_disposition"] == case["expected_status"],
        "abstained": result["research_disposition"] == "abstain",
        "expected_counterexamples": len(expected),
        "discovered_counterexamples": len(expected & found),
        "counterexample_recall": (len(expected & found) / len(expected)) if expected else None,
        "confidence": result["confidence"],
        "assurance": result["assurance"],
        "native_verification_required": result["native_verification_required"],
    }


def summarize(evaluations):
    """Aggregate explicit case-level measurements; no hidden weighting."""
    if type(evaluations) is not list or not evaluations:
        raise ValueError("at least one evaluated case is required")
    seen = set()
    for item in evaluations:
        if type(item) is not dict or set(item) != {
            "case_id", "disposition_match", "abstained", "expected_counterexamples",
            "discovered_counterexamples", "counterexample_recall", "confidence",
            "assurance", "native_verification_required"
        }:
            raise ValueError("invalid case evaluation")
        _text(item["case_id"], "case_id", maximum=160)
        if item["case_id"] in seen:
            raise ValueError("duplicate case evaluation")
        seen.add(item["case_id"])
        if type(item["disposition_match"]) is not bool or type(item["abstained"]) is not bool:
            raise ValueError("invalid boolean evaluation metric")
        if type(item["expected_counterexamples"]) is not int or type(item["discovered_counterexamples"]) is not int:
            raise ValueError("invalid counterexample counts")
        if not 0 <= item["discovered_counterexamples"] <= item["expected_counterexamples"]:
            raise ValueError("invalid discovered counterexample count")
        if item["confidence"] not in {"low", "moderate", "high"} or item["assurance"] != "agent_analysis_only" or type(item["native_verification_required"]) is not bool:
            raise ValueError("invalid evaluation metadata")
    total = len(evaluations)
    expected = sum(item["expected_counterexamples"] for item in evaluations)
    discovered = sum(item["discovered_counterexamples"] for item in evaluations)
    return {
        "schema": "topos-acceptance-summary/v1",
        "case_count": total,
        "disposition_agreement_rate": sum(bool(x["disposition_match"]) for x in evaluations) / total,
        "abstention_rate": sum(bool(x["abstained"]) for x in evaluations) / total,
        "counterexample_count": expected,
        "counterexample_discovery_recall": discovered / expected if expected else None,
        "confidence_counts": {
            level: sum(x["confidence"] == level for x in evaluations)
            for level in ("low", "moderate", "high")
        },
        "all_agent_only": all(x["assurance"] == "agent_analysis_only" for x in evaluations),
        "all_require_native_verification": all(x["native_verification_required"] for x in evaluations),
        "interpretation": "smoke_acceptance_only_not_validated_accuracy",
    }
