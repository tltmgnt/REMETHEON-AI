"""Deterministic, exportable research-memory graph with integrity checks.

This is a local data structure and JSON interchange format, not a hosted
database, authenticated ledger, or proof that stored statements are true.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any, Mapping


SCHEMA_VERSION = "remetheon.research-memory/1"
NODE_KINDS = {"research_run", "agent_output", "hypothesis", "evidence_reference", "evidence_version",
              "research_question", "counterclaim", "finding"}
EDGE_KINDS = {"contains", "emitted_by", "derived_from", "references",
              "challenges", "related_to", "follows"}
MAX_NODES = 10000
MAX_EDGES = 30000
MAX_RECORD_CHARS = 24000


class MemoryGraphError(ValueError):
    """Raised when graph data violates schema, bounds, or integrity rules."""


def _json_copy(value: Any) -> Any:
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise MemoryGraphError("record must contain strict JSON-compatible data") from exc
    if len(encoded) > MAX_RECORD_CHARS:
        raise MemoryGraphError("record exceeds configured size limit")
    return json.loads(encoded)


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


@dataclass
class ResearchMemoryGraph:
    nodes: dict[str, dict[str, Any]] = field(default_factory=dict)
    edges: dict[str, dict[str, Any]] = field(default_factory=dict)

    def add_node(self, node_id: str, kind: str, payload: Mapping[str, Any],
                 labels: list[str] | None = None) -> dict[str, Any]:
        if not isinstance(node_id, str) or not node_id or len(node_id) > 256:
            raise MemoryGraphError("node_id must be a non-empty bounded string")
        if kind not in NODE_KINDS:
            raise MemoryGraphError("unsupported node kind")
        if node_id in self.nodes:
            raise MemoryGraphError(f"duplicate node: {node_id}")
        if len(self.nodes) >= MAX_NODES:
            raise MemoryGraphError("node limit reached")
        clean_payload = _json_copy(dict(payload))
        clean_labels = labels or []
        if (not isinstance(clean_labels, list) or len(clean_labels) > 64
                or any(not isinstance(item, str) or len(item) > 80 for item in clean_labels)):
            raise MemoryGraphError("labels must be a bounded list of strings")
        node = {"id": node_id, "kind": kind, "payload": clean_payload,
                "labels": list(clean_labels), "content_digest": _digest(clean_payload)}
        self.nodes[node_id] = node
        return _json_copy(node)

    def add_edge(self, edge_id: str, kind: str, source: str, target: str,
                 payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        if not isinstance(edge_id, str) or not edge_id or len(edge_id) > 256:
            raise MemoryGraphError("edge_id must be a non-empty bounded string")
        if kind not in EDGE_KINDS:
            raise MemoryGraphError("unsupported edge kind")
        if edge_id in self.edges:
            raise MemoryGraphError(f"duplicate edge: {edge_id}")
        if source not in self.nodes or target not in self.nodes:
            raise MemoryGraphError("edge endpoints must already exist")
        if len(self.edges) >= MAX_EDGES:
            raise MemoryGraphError("edge limit reached")
        clean_payload = _json_copy(dict(payload or {}))
        edge = {"id": edge_id, "kind": kind, "source": source,
                "target": target, "payload": clean_payload,
                "content_digest": _digest(clean_payload)}
        self.edges[edge_id] = edge
        return _json_copy(edge)

    def query_nodes(self, *, kind: str | None = None,
                    label: str | None = None) -> list[dict[str, Any]]:
        return [_json_copy(node) for node in self.nodes.values()
                if (kind is None or node["kind"] == kind)
                and (label is None or label in node["labels"])]

    def neighbors(self, node_id: str, direction: str = "both") -> list[dict[str, Any]]:
        if node_id not in self.nodes:
            raise MemoryGraphError("unknown node")
        if direction not in {"in", "out", "both"}:
            raise MemoryGraphError("direction must be in, out, or both")
        found = []
        for edge in self.edges.values():
            if ((direction in {"out", "both"} and edge["source"] == node_id)
                    or (direction in {"in", "both"} and edge["target"] == node_id)):
                found.append({"edge": _json_copy(edge),
                              "node": _json_copy(self.nodes[
                                  edge["target"] if edge["source"] == node_id else edge["source"]
                              ])})
        return found

    def to_dict(self) -> dict[str, Any]:
        body = {"schema_version": SCHEMA_VERSION,
                "nodes": list(self.nodes.values()),
                "edges": list(self.edges.values())}
        return {**body, "graph_digest": _digest(body)}

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ResearchMemoryGraph":
        if not isinstance(value, Mapping):
            raise MemoryGraphError("snapshot must be an object")
        if set(value) != {"schema_version", "nodes", "edges", "graph_digest"}:
            raise MemoryGraphError("snapshot keys do not match schema")
        body = {key: value[key] for key in ("schema_version", "nodes", "edges")}
        if body["schema_version"] != SCHEMA_VERSION:
            raise MemoryGraphError("unsupported memory schema")
        if not isinstance(body["nodes"], list) or len(body["nodes"]) > MAX_NODES:
            raise MemoryGraphError("invalid node collection")
        if not isinstance(body["edges"], list) or len(body["edges"]) > MAX_EDGES:
            raise MemoryGraphError("invalid edge collection")
        if value["graph_digest"] != _digest(body):
            raise MemoryGraphError("graph digest mismatch")
        graph = cls()
        for node in body["nodes"]:
            if not isinstance(node, Mapping) or set(node) != {
                "id", "kind", "payload", "labels", "content_digest"
            }:
                raise MemoryGraphError("invalid node record")
            created = graph.add_node(node["id"], node["kind"], node["payload"], node["labels"])
            if created["content_digest"] != node["content_digest"]:
                raise MemoryGraphError("node digest mismatch")
        for edge in body["edges"]:
            if not isinstance(edge, Mapping) or set(edge) != {
                "id", "kind", "source", "target", "payload", "content_digest"
            }:
                raise MemoryGraphError("invalid edge record")
            created = graph.add_edge(edge["id"], edge["kind"], edge["source"],
                                     edge["target"], edge["payload"])
            if created["content_digest"] != edge["content_digest"]:
                raise MemoryGraphError("edge digest mismatch")
        return graph


def ingest_orchestration_report(graph: ResearchMemoryGraph, report: Any,
                                task: Mapping[str, Any]) -> str:
    """Add a completed/partial report without upgrading its epistemic status."""
    if not isinstance(report, Mapping):
        raise MemoryGraphError("report must be a mapping")
    run_material = {"task": dict(task), "report": dict(report)}
    run_id = "run-" + _digest(run_material)[:24]
    run_payload = {
        "task": dict(task), "status": report.get("status", "UNKNOWN"),
        "governance": report.get("governance", {}),
        "epistemic_disposition": "UNVERIFIED_RESEARCH_OUTPUT",
    }
    if run_id not in graph.nodes:
        graph.add_node(run_id, "research_run", run_payload,
                       ["unverified", "human-review-required"])
    elif graph.nodes[run_id]["payload"] != _json_copy(run_payload):
        raise MemoryGraphError("deterministic run ID conflicts with stored content")
    previous_output_id = None
    runtime = report.get("runtime", {})
    results = runtime.get("results", []) if isinstance(runtime, Mapping) else []
    for index, result in enumerate(results):
        agent_id = result.get("agent_id", f"agent-{index}")
        output = result.get("output", {})
        output_id = "output-" + _digest({"run": run_id, "index": index, "output": output})[:24]
        output_payload = {
            "agent_id": agent_id, "output": output,
            "epistemic_disposition": "UNVERIFIED_MODEL_OUTPUT",
        }
        if output_id not in graph.nodes:
            graph.add_node(output_id, "agent_output", output_payload, ["unverified", agent_id])
        elif graph.nodes[output_id]["payload"] != _json_copy(output_payload):
            raise MemoryGraphError("deterministic output ID conflicts with stored content")
        contains_id = "edge-" + _digest([run_id, output_id, "contains"])[:24]
        if contains_id not in graph.edges:
            graph.add_edge(contains_id, "contains", run_id, output_id)
        if previous_output_id:
            follows_id = "edge-" + _digest([previous_output_id, output_id, "follows"])[:24]
            if follows_id not in graph.edges:
                graph.add_edge(follows_id, "follows", previous_output_id, output_id)
        previous_output_id = output_id
        for artifact_index, artifact in enumerate(output.get("artifacts", [])):
            kind_text = artifact.get("kind", "finding")
            normalized = kind_text.lower()
            node_kind = ("hypothesis" if "hypothesis" in normalized else
                         "counterclaim" if any(term in normalized for term in
                                               ("counter", "disagreement", "conflict", "contradiction"))
                         else "finding")
            artifact_id = "artifact-" + _digest(
                {"output": output_id, "index": artifact_index, "artifact": artifact}
            )[:24]
            artifact_payload = {
                "kind": kind_text, "content": artifact.get("content", ""),
                "evidence_refs": artifact.get("evidence_refs", []),
                "epistemic_disposition": "UNVERIFIED_CANDIDATE",
            }
            if artifact_id not in graph.nodes:
                graph.add_node(artifact_id, node_kind, artifact_payload, ["unverified"])
            elif graph.nodes[artifact_id]["payload"] != _json_copy(artifact_payload):
                raise MemoryGraphError("deterministic artifact ID conflicts with stored content")
            emitted_id = "edge-" + _digest([output_id, artifact_id, "emitted_by"])[:24]
            if emitted_id not in graph.edges:
                graph.add_edge(emitted_id, "emitted_by", output_id, artifact_id)
            for ref in artifact.get("evidence_refs", []):
                ref_id = "evidence-ref-" + _digest(ref)[:24]
                if ref_id not in graph.nodes:
                    graph.add_node(ref_id, "evidence_reference", {
                        "reference": ref, "resolution": "UNRESOLVED",
                    }, ["unverified", "unresolved"])
                edge_id = "edge-" + _digest([artifact_id, ref_id, "references"])[:24]
                if edge_id not in graph.edges:
                    graph.add_edge(edge_id, "references", artifact_id, ref_id)
    return run_id
