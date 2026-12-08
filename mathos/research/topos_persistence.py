"""Durable TOPOS workflow snapshots on REMETHEON's existing SQLite memory DB.

This store deliberately accepts an existing connection; it never creates or
owns a separate database. Snapshot hashes detect content changes, not actor
identity or malicious database-owner rewrites.
"""
from __future__ import annotations

import hashlib
import json

from mathos.research.topos_workflow import _validate_run


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class ToposWorkflowStore:
    """Persist monotonic workflow snapshots in an existing REMETHEON DB."""

    def __init__(self, db):
        if not hasattr(db, "execute") or not hasattr(db, "in_transaction"):
            raise ValueError("an existing SQLite connection is required")
        if db.in_transaction:
            raise ValueError("TOPOS store requires an idle single-writer memory DB")
        self.db = db
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS topos_research_workflow (
                workflow_id TEXT PRIMARY KEY,
                packet_id TEXT NOT NULL,
                snapshot TEXT NOT NULL,
                snapshot_sha256 TEXT NOT NULL,
                event_count INTEGER NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

    def save(self, run):
        """Save a valid snapshot; only append-only stage progress is accepted."""
        if self.db.in_transaction:
            raise ValueError("TOPOS store requires an idle single-writer memory DB")
        _validate_run(run)
        snapshot = _canonical(run)
        digest = hashlib.sha256(snapshot.encode("utf-8")).hexdigest()
        workflow_id = run["workflow_id"]
        packet_id = run["packet"]["packet_id"]
        events = run["events"]
        row = self.db.execute(
            "SELECT packet_id,snapshot,snapshot_sha256,event_count "
            "FROM topos_research_workflow WHERE workflow_id=?",
            (workflow_id,),
        ).fetchone()
        if row is not None:
            old_packet, old_raw, old_digest, old_count = row
            if hashlib.sha256(old_raw.encode("utf-8")).hexdigest() != old_digest:
                raise ValueError("stored TOPOS snapshot checksum mismatch")
            old = json.loads(old_raw)
            _validate_run(old)
            if old_packet != packet_id or old["packet"]["packet_id"] != packet_id:
                raise ValueError("workflow packet identity cannot change")
            old_events = old["events"]
            if len(events) < old_count or events[:old_count] != old_events:
                raise ValueError("workflow history is not append-only")
            if len(events) == old_count and snapshot != old_raw:
                raise ValueError("same-stage workflow rewrite rejected")
        with self.db:
            self.db.execute(
                "INSERT INTO topos_research_workflow "
                "(workflow_id,packet_id,snapshot,snapshot_sha256,event_count) "
                "VALUES (?,?,?,?,?) ON CONFLICT(workflow_id) DO UPDATE SET "
                "snapshot=excluded.snapshot,snapshot_sha256=excluded.snapshot_sha256,"
                "event_count=excluded.event_count,updated_at=CURRENT_TIMESTAMP",
                (workflow_id, packet_id, snapshot, digest, len(events)),
            )
        return {"workflow_id": workflow_id, "packet_id": packet_id,
                "event_count": len(events), "snapshot_sha256": digest,
                "status": run["status"], "assurance": "agent_analysis_only"}

    def load(self, workflow_id):
        """Load and fully validate the stored packet, artifacts and event chain."""
        if type(workflow_id) is not str or not workflow_id:
            raise ValueError("invalid workflow id")
        if self.db.in_transaction:
            raise ValueError("TOPOS store requires an idle single-writer memory DB")
        row = self.db.execute(
            "SELECT packet_id,snapshot,snapshot_sha256,event_count "
            "FROM topos_research_workflow WHERE workflow_id=?",
            (workflow_id,),
        ).fetchone()
        if row is None:
            raise KeyError(workflow_id)
        packet_id, raw, digest, event_count = row
        if hashlib.sha256(raw.encode("utf-8")).hexdigest() != digest:
            raise ValueError("stored TOPOS snapshot checksum mismatch")
        run = json.loads(raw)
        _validate_run(run)
        if (run["workflow_id"] != workflow_id
                or run["packet"]["packet_id"] != packet_id
                or len(run["events"]) != event_count):
            raise ValueError("stored TOPOS index mismatch")
        return run
