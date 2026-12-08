"""Bridge completed TOPOS SDK investigations into REMETHEON research memory.

TOPOS owns live specialist execution. This module accepts its completed,
typed report, persists the validated transcript in the existing memory DB,
and optionally submits an explicitly supplied native MathOS target. It does
not create another agent runtime or infer proof obligations from prose.
"""
from __future__ import annotations

from mathos.research.topos_adapter import ingest_topos_report
from mathos.research.topos_persistence import ToposWorkflowStore


def ingest_and_persist(report, *, memory, queue=None, verification_target=None):
    """Validate, persist, and optionally route a completed TOPOS investigation.

    memory must be the existing REMETHEON memory owner exposing db.
    Queue and target are an all-or-nothing pair; target is passed unchanged to
    the existing UnifiedResearch queue. No verification is implied by saving.
    """
    if memory is None or not hasattr(memory, "db"):
        raise ValueError("existing REMETHEON memory instance is required")
    if (queue is None) != (verification_target is None):
        raise ValueError("queue and explicit verification_target must be supplied together")
    imported = ingest_topos_report(
        report, queue=queue, verification_target=verification_target,
    )
    store = ToposWorkflowStore(memory.db)
    persistence = store.save(imported["workflow"])
    return {
        **imported,
        "persistence": persistence,
        "assurance": "agent_analysis_only",
        "native_verification_required": True,
    }
