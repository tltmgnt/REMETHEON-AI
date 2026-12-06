# REMETHEON-AI Curriculum: Agentic Mathematical Research

## Purpose

This curriculum develops a reproducible research agent that can formalize an objective, map proof dependencies, review literature, generate conjectures, test counterexamples, attempt formal proofs, and retain auditable evidence.

It is an implementation roadmap and learning sequence—not a claim that the repository already provides unrestricted autonomous theorem discovery or solves open problems.

## Learning outcomes

By completion, a learner or engineering team should be able to:

1. Encode mathematical statements and assumptions precisely.
2. Use exact symbolic and finite computational methods responsibly.
3. Formalize supported propositions in Lean 4 and replay proofs with a pinned Mathlib.
4. Represent research as a dependency graph and identify unresolved obligations.
5. Search literature and compare theorem statements, assumptions, and prior results.
6. Coordinate specialized agents through explicit state and typed interfaces.
7. Run generated experiments in a resource-limited, isolated environment.
8. Separate proof validity, semantic fidelity, novelty, and scientific significance.
9. Persist reproducible research records and resume interrupted work.

## Sequence and exit criteria

### Phase 1 — Mathematical foundations

**Modules:** logic and proof; algebraic structures; discrete mathematics; topology and analysis.

Study propositions, quantifiers, induction, contradiction, construction, groups, rings, vector spaces, graphs, Boolean algebra, metric spaces, continuity, compactness, and convergence.

**Exit criterion:** independently write and explain 25 elementary proofs, with assumptions and quantifiers explicit.

### Phase 2 — Computational mathematics

**Modules:** Python for research; symbolic algebra; SAT/SMT; exact linear algebra and GF(2).

Use Python, SymPy, exact rational arithmetic, property-based tests, DPLL/unit propagation, SAT evidence, Gaussian elimination, and bitsets. Distinguish numerical evidence from exact derivation.

**Exit criterion:** a finite conjecture tester emits a reproducible report containing the tested domain, assumptions, counterexamples, and computation manifest.

### Phase 3 — Formal proof engineering

**Modules:** Lean 4; type theory and Curry–Howard; Mathlib; proof certificates and dependency analysis.

Practice propositions-as-types, theorem declarations, tactic proofs, namespaces, library search, kernel replay, dependency inspection, and axiom reporting.

**Exit criterion:** formalize and replay a curated set of theorems; include computationally discovered statements and document any mismatch between informal and formal claims.

### Phase 4 — Topological Gap Analysis (TGA)

**Modules:** proof dependency graphs; order theory and lattices; computational topology; gap prioritization.

Represent assumptions, definitions, lemmas, target claims, and proof obligations as typed nodes and justified edges. Detect unresolved dependencies, minimal completion sets, blockers, alternative routes, and reusable subproofs.

Persistent homology or other topological machinery should be used only when the underlying research object supports a meaningful topological construction. A dependency DAG is not, by itself, a topological space.

**Exit criterion:** given a theorem and its known dependency graph, the analyzer identifies unresolved obligations and explains a ranked next-step plan. Validate graph reasoning against held-out hand-curated cases.

### Phase 5 — Literature and novelty research

**Modules:** source retrieval; theorem extraction; citation/knowledge graphs; novelty assessment.

Use public scholarly metadata and paper sources where access permits. Preserve DOI/arXiv identifiers, version, retrieval date, source passages, theorem location, assumptions, and extraction confidence. Normalize candidate statements and compare equivalence, generalization, specialization, and stronger prior results.

Novelty is a separate assessment from proof checking. Similarity scores or a finite search cannot certify that a theorem is new.

**Exit criterion:** produce a literature dossier for a formal theorem candidate, including relevant prior work, statement comparisons, unresolved coverage, and a clearly qualified novelty disposition.

### Phase 6 — Agentic research architecture

**Modules:** orchestration and state machines; specialized agents; persistent memory; safe tool execution.

Suggested roles: research director, literature researcher, gap analyst, conjecture proposer, proof planner, proof worker, counterexample searcher, and evidence reviewer. Define typed input/output contracts, budgets, retry limits, termination conditions, provenance, and explicit handoff.

Persist objectives, graph versions, attempts, failed conjectures, proof artifacts, source manifests, and next actions. Generated code is untrusted and must run in a separately hardened sandbox with CPU, memory, filesystem, network, and time controls. Never expose production credentials to research workers.

**Exit criterion:** a restartable agent pipeline completes one bounded research cycle and produces the same evidence report from a clean replay.

### Phase 7 — Autonomous theorem discovery

**Modules:** conjecture generation; counterexample-driven refinement; proof strategy search; evidence admission.

Generate candidates from patterns, invariants, theorem analogies, and parameterized families. Falsify early with finite models or symbolic constraints. Strengthen hypotheses only with explicit justification. Attempt proof decomposition and tactic portfolios; accept formal claims only after independent replay.

**Exit criterion:** demonstrate a bounded end-to-end loop: candidate → counterexample search → refinement or rejection → Lean proof attempt → independent replay → evidence record.

### Phase 8 — Advanced specialization

**Modules:** invariant discovery; structural generalization; distributed scheduling; independent scientific evaluation.

Choose a tractable domain such as combinatorics, finite algebra, graph theory, formal algorithms, or computational topology. Expand to larger domains only after held-out evaluation and reproducibility.

**Exit criterion:** publish a preregistered evaluation with matched baselines, complete trial accounting, negative results, resource measurements, and external reproduction.

## Canonical research lifecycle

1. Select a bounded objective and define its formal statement.
2. Retrieve and record relevant literature.
3. Build or update the dependency graph.
4. Select a gap with explicit rationale.
5. Generate candidate lemmas or conjectures.
6. Search for counterexamples and run exact/bounded experiments.
7. Attempt proof decomposition and formalization.
8. Replay the proof using a pinned trusted toolchain.
9. Review semantic correspondence to the original objective.
10. Assess novelty independently and retain uncertainty.
11. Admit evidence with immutable source and experiment identifiers.
12. Update memory and schedule the next research action.

## Evidence states

Use distinct states; never collapse them into a generic `success` flag:

- `hypothesis`
- `computationally_supported`
- `counterexample_found`
- `formalized`
- `formally_verified`
- `semantic_review_pending`
- `novelty_under_review`
- `independently_reviewed`
- `rejected`
- `open`

A formally verified result is a theorem of its formal statement and assumptions. It is not automatically a faithful translation, novel result, important discovery, or solution to an open problem.

## Research record minimum

Every admitted research item should bind:

- stable objective and candidate identifiers;
- exact statement, definitions, and assumptions;
- source citations and retrieval metadata;
- graph and dependency version;
- conjecture/proof attempts and counterexamples;
- experiment code, inputs, outputs, and resource limits;
- Lean and Mathlib revisions and proof artifact;
- verification outcome and dependency/axiom report;
- semantic and novelty review states;
- content digests and reproducibility instructions;
- next action and responsible review role.

Hashes identify bytes; they do not establish truth, authorship, or trustworthy execution.

## Suggested implementation milestones

**M1 — Reproducible research records:** schema, CLI, persistence, source/evidence manifest, restartable task state.

**M2 — TGA research planner:** typed dependency graph, gap extraction, ranking with explainable criteria, curated tests.

**M3 — Proof and experiment workers:** safe execution interface, exact symbolic tools, Lean adapter, independent replay.

**M4 — Literature pipeline:** provider adapters, metadata normalization, theorem/assumption extraction with source provenance.

**M5 — Agent coordinator:** specialized agents, deterministic workflow state, budget and retry policy, failure handling.

**M6 — Evaluation and review:** held-out theorem corpus, baseline comparison, external replication, security review, and acceptance gates.

## Repository alignment and limitations

This curriculum aligns with the existing research areas documented in the repository: TGA, theorem memory, Lean/Mathlib bridges, scoped Boolean/GF(2) research, proof discovery, and ATGA-R assurance.

It does not imply that the curriculum modules are all implemented, integrated, independently validated, or release-approved. In particular, broad autonomous theorem discovery, general semantic refinement, independently certified novelty, unrestricted code execution, and Millennium Prize problem solving are not established capabilities.

For implementation status, consult the repository's competitive-gap and security-assurance registers. Keep the release disposition and external acceptance gates authoritative.
