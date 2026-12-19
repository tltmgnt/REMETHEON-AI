"""Deterministic, fail-closed TGA-Ω agent pipeline.

This is a rules-based orchestration foundation, not an autonomous scientific solver.
It consumes declarative JSON; imported content is data and is never executed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


SCHEMA = "remetheon.tga-agentic/1"
GAP_TYPES = ("structural", "connectivity", "dynamic", "causal_constraint", "evidence")
CLAIM_STATES = {
    "PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
    "REJECTED", "INCONCLUSIVE", "FURTHER_TESTING_REQUIRED",
}


def canonical_digest(value: Any) -> str:
    """Return a deterministic SHA-256 digest of JSON-compatible data."""
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _unique_strings(value: Any, field: str) -> set[str]:
    if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
        raise ValueError(f"{field} must be a list of non-empty strings")
    if len(value) != len(set(value)):
        raise ValueError(f"{field} must not contain duplicates")
    return set(value)


def validate_input(data: dict[str, Any]) -> dict[str, Any]:
    """Validate the minimum declarative observed/target system contract."""
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object")
    if data.get("schema") != SCHEMA:
        raise ValueError(f"schema must equal {SCHEMA!r}")
    data = dict(data)
    observed = data.get("observed")
    target = data.get("target")
    if not isinstance(observed, dict) or not isinstance(target, dict):
        raise ValueError("observed and target must be objects")
    observed, target = dict(observed), dict(target)
    data["observed"], data["target"] = observed, target
    for label, system in (("observed", observed), ("target", target)):
        nodes = _unique_strings(system.get("nodes", []), f"{label}.nodes")
        edges = system.get("edges", [])
        if not isinstance(edges, list):
            raise ValueError(f"{label}.edges must be a list")
        normalized = []
        for index, edge in enumerate(edges):
            if (not isinstance(edge, list) or len(edge) != 2
                    or any(not isinstance(v, str) or not v for v in edge)):
                raise ValueError(f"{label}.edges[{index}] must be [source, target]")
            normalized.append(tuple(edge))
        unknown = sorted({v for edge in normalized for v in edge} - nodes)
        if unknown:
            raise ValueError(f"{label}.edges reference unknown nodes: {unknown}")
        system["_nodes"] = nodes
        system["_edges"] = set(normalized)
    for field in ("transitions", "constraints", "evidence_requirements"):
        for label, system in (("observed", observed), ("target", target)):
            value = system.get(field, [])
            if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
                raise ValueError(f"{label}.{field} must be a list of non-empty strings")
    evidence = data.get("evidence", [])
    if not isinstance(evidence, list):
        raise ValueError("evidence must be a list")
    evidence_ids = set()
    for i, item in enumerate(evidence):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise ValueError(f"evidence[{i}] requires a non-empty id")
        if item["id"] in evidence_ids:
            raise ValueError("evidence identifiers must be unique")
        evidence_ids.add(item["id"])
    claims = data.get("claims", [])
    if not isinstance(claims, list):
        raise ValueError("claims must be a list")
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict) or not isinstance(claim.get("id"), str) or not claim["id"]:
            raise ValueError(f"claims[{i}] requires a non-empty id")
        if claim.get("state", "PROPOSED") not in CLAIM_STATES:
            raise ValueError(f"claims[{i}] has an unknown workflow state")
        refs = claim.get("evidence_refs", [])
        if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
            raise ValueError(f"claims[{i}].evidence_refs must be a list of strings")
    return data


@dataclass
class AgentResult:
    agent: str
    status: str
    findings: list[dict[str, Any]]


class SystemRepresentationAgent:
    name = "system_representation"

    def run(self, data: dict[str, Any]) -> AgentResult:
        o, t = data["observed"], data["target"]
        return AgentResult(self.name, "COMPLETED", [{
            "observed_nodes": len(o["_nodes"]), "target_nodes": len(t["_nodes"]),
            "observed_edges": len(o["_edges"]), "target_edges": len(t["_edges"]),
            "observed_digest": canonical_digest({"nodes": sorted(o["_nodes"]), "edges": sorted(o["_edges"])}),
            "target_digest": canonical_digest({"nodes": sorted(t["_nodes"]), "edges": sorted(t["_edges"])}),
        }])


class GapDetectionAgent:
    name = "gap_detection"

    def run(self, data: dict[str, Any]) -> AgentResult:
        o, t = data["observed"], data["target"]
        findings = []
        for node in sorted(t["_nodes"] - o["_nodes"]):
            findings.append({"type": "structural", "item": node, "reason": "Target node absent from observed system"})
        for edge in sorted(t["_edges"] - o["_edges"]):
            findings.append({"type": "connectivity", "item": list(edge), "reason": "Target relationship absent from observed system"})
        for field, kind in (("transitions", "dynamic"), ("constraints", "causal_constraint"),
                            ("evidence_requirements", "evidence")):
            missing = sorted(set(t.get(field, [])) - set(o.get(field, [])))
            for item in missing:
                findings.append({"type": kind, "item": item, "reason": f"Target {field} item not represented in observed system"})
        return AgentResult(self.name, "COMPLETED", findings)


class LimitationDetectionAgent:
    name = "limitation_detection"

    def run(self, data: dict[str, Any], gaps: list[dict[str, Any]]) -> AgentResult:
        findings = []
        for assumption in data.get("assumptions", []):
            if isinstance(assumption, dict) and assumption.get("validated") is not True:
                findings.append({"class": "UNVERIFIED_ASSUMPTION", "item": assumption.get("id", "unnamed"),
                                 "detail": "Assumption is not marked as validated"})
        for gap in gaps:
            findings.append({"class": "MODEL_COVERAGE_LIMITATION", "item": gap["item"],
                             "detail": gap["reason"]})
        if not data.get("evidence"):
            findings.append({"class": "NO_EVIDENCE_REGISTERED", "item": None,
                             "detail": "No evidence records were supplied"})
        return AgentResult(self.name, "COMPLETED", findings)


class TraceabilityAgent:
    name = "traceability"

    def run(self, data: dict[str, Any]) -> AgentResult:
        known = {item["id"] for item in data.get("evidence", [])}
        findings = []
        for claim in data.get("claims", []):
            for ref in claim.get("evidence_refs", []):
                findings.append({"claim_id": claim["id"], "evidence_id": ref,
                                 "referential_integrity": ref in known})
        return AgentResult(self.name, "COMPLETED", findings)


class NonClaimEnforcementAgent:
    name = "nonclaim_enforcement"

    def run(self, data: dict[str, Any], trace: list[dict[str, Any]]) -> AgentResult:
        by_claim: dict[str, list[dict[str, Any]]] = {}
        for row in trace:
            by_claim.setdefault(row["claim_id"], []).append(row)
        findings = []
        for claim in data.get("claims", []):
            rows = by_claim.get(claim["id"], [])
            missing = [row["evidence_id"] for row in rows if not row["referential_integrity"]]
            if not rows:
                disposition = "BLOCK_UNSUPPORTED_ACCEPTANCE"
                reason = "No evidence references are attached; claim cannot advance on this record."
            elif missing:
                disposition = "BLOCK_BROKEN_REFERENCES"
                reason = "One or more evidence references do not resolve."
            elif claim.get("state") in {"SUPPORTED", "REPRODUCED"}:
                disposition = "REVIEW_REQUIRED"
                reason = "Resolvable references do not establish relevance, quality, independence, sufficiency, authenticity, or truth."
            else:
                disposition = "NO_AUTOMATIC_PROMOTION"
                reason = "Workflow state is preserved; this engine does not infer scientific acceptance."
            findings.append({"claim_id": claim["id"], "input_state": claim.get("state", "PROPOSED"),
                             "disposition": disposition, "missing_evidence_refs": missing, "reason": reason})
        return AgentResult(self.name, "COMPLETED", findings)


class RedTeamAgent:
    name = "red_team"

    def run(self, data: dict[str, Any], gaps: list[dict[str, Any]]) -> AgentResult:
        findings = []
        o, t = data["observed"], data["target"]
        # Challenge whether absent target nodes/edges are merely unmodeled.
        if gaps:
            findings.append({"challenge": "MODEL_COMPLETENESS",
                             "question": "Could an apparent gap reflect an incomplete observed-system representation rather than a real-world absence?",
                             "requires": "Domain expert review and source-data inspection"})
        if data.get("assumptions"):
            findings.append({"challenge": "ASSUMPTION_SENSITIVITY",
                             "question": "Would the identified gaps change if an unvalidated assumption were false?",
                             "requires": "Sensitivity analysis or counterexample"})
        if len(o["_nodes"]) == 0 or len(t["_nodes"]) == 0:
            findings.append({"challenge": "EMPTY_MODEL", "question": "Is the representation too incomplete for meaningful comparison?",
                             "requires": "A domain-appropriate system specification"})
        return AgentResult(self.name, "COMPLETED", findings)


class VerificationAgent:
    name = "verification"

    def run(self, data: dict[str, Any], trace: list[dict[str, Any]]) -> AgentResult:
        broken = [row for row in trace if not row["referential_integrity"]]
        return AgentResult(self.name, "COMPLETED", [
            {"check": "input_schema", "result": "PASS"},
            {"check": "edge_endpoint_integrity", "result": "PASS"},
            {"check": "evidence_reference_integrity", "result": "FAIL" if broken else "PASS",
             "broken_reference_count": len(broken)},
            {"check": "scientific_validity", "result": "NOT_ASSESSED",
             "reason": "Structural checks do not establish scientific truth or evidentiary sufficiency"},
        ])


class TGAAgentOrchestrator:
    """Run specialist agents in a fixed, auditable order."""
    def run(self, raw: dict[str, Any]) -> dict[str, Any]:
        input_digest = canonical_digest(raw)
        data = validate_input(raw)
        representation = SystemRepresentationAgent().run(data)
        gap = GapDetectionAgent().run(data)
        limitations = LimitationDetectionAgent().run(data, gap.findings)
        trace = TraceabilityAgent().run(data)
        nonclaims = NonClaimEnforcementAgent().run(data, trace.findings)
        redteam = RedTeamAgent().run(data, gap.findings)
        verification = VerificationAgent().run(data, trace.findings)
        agents = [representation, gap, limitations, trace, nonclaims, redteam, verification]
        report = {
            "schema": SCHEMA,
            "run_status": "COMPLETED_WITH_REVIEW_REQUIRED",
            "input_digest": input_digest,
            "gap_count": len(gap.findings),
            "gap_findings": gap.findings,
            "limitation_findings": limitations.findings,
            "traceability_findings": trace.findings,
            "nonclaim_findings": nonclaims.findings,
            "red_team_challenges": redteam.findings,
            "verification": verification.findings,
            "agent_log": [asdict(agent) for agent in agents],
            "governance": {
                "automatic_claim_promotion": False,
                "autonomous_experiment_execution": False,
                "human_review_required": True,
                "scientific_validity": "NOT_ESTABLISHED",
            },
        }
        report["report_digest"] = canonical_digest(report)
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run deterministic TGA-Ω gap/limitation/non-claim agents.")
    parser.add_argument("input", help="Path to a JSON input conforming to remetheon.tga-agentic/1")
    parser.add_argument("--output", help="Output JSON path; defaults to stdout")
    args = parser.parse_args(argv)
    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = TGAAgentOrchestrator().run(data)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
