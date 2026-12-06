# Proctor Trainer Playbook — MathOS TGA Research Proctoring

**Status:** proposed instructor resource; curriculum planning only  
**Audience:** instructors, assessors, research supervisors and proctor mentors  
**Companion courses:** [TGA-PROCTOR-501](TGA-PROCTOR-501.md) and [TGA-PROCTOR-601](TGA-PROCTOR-601.md)

> **Meaning of proctor in this curriculum:** a human who supervises mathematical research workflows, evaluates learner evidence and protects assessment integrity. This is not a guide to biometric or automated remote-exam surveillance.

## Purpose and scope

This playbook helps instructors deliver the existing 501 foundation and 601 advanced extension consistently. It adds a trainer-facing sequence, observable competency map, session design, calibration and moderation routines. It does not replace either syllabus, change their scoring standards, add an accreditation claim, or authorize an automated grade.

The course trains proctors to:
- distinguish a stated mathematical target from a modeled route, finite computation, conjecture, formal proof and externally reviewed result;
- reproduce bounded experiments and inspect source, inputs, outputs and failure controls;
- audit AI role handoffs without treating agreement or fluent explanation as verification;
- maintain a safe, reproducible research dossier and fail closed on tampered checkpoints;
- assess fairly, record evidence-based feedback, and handle revision and appeal;
- protect learners, research records, credentials and secrets.

## Program map

Deliver as a 20-week sequence: 501 (weeks 1–12, 96–120 hours) followed by 601 (weeks 13–20, 64–80 hours). Preserve the source syllabi's weekly workloads and module assessments. The trainer may compress calendar spacing only when contact, practice and independent-work hours remain equivalent and the competency evidence is unchanged.

| Stage | Weeks | Trainer emphasis | Required learner artifact |
|---|---:|---|---|
| Foundation: scope and graph | 1–2 | Exact targets, assumptions, AND/OR semantics | Target cards; route and blocking sets |
| Foundation: proof critique | 3–4 | Quantifiers, missing hypotheses, adversarial controls | Dependency outline; counterexample and scope |
| Foundation: agent and tools | 5–6 | Role independence; typed, bounded replay | Role trace; input/output and rejection controls |
| Foundation: provenance and operations | 7–8 | Checkpoint integrity, budgets, safe recovery | Pinned run dossier; mutation/recovery record |
| Foundation: specialist and formal | 9–10 | Track-specific scope; kernel and axiom boundaries | Specialist audit; actual or NOT_PERFORMED formal record |
| Foundation: dossier and capstone | 11–12 | Reproducibility, moderation, oral defense | Final dossier and human-scored capstone |
| Advanced: formal kernel | 13 | Propositions, proof terms, assumptions, toolchain | Checked small theorem plus negative control |
| Advanced: route graph | 14 | Versioned hypothetical routes; cycle rejection | Before/after graph and explanation |
| Advanced: adaptive proctor | 15 | Remediation decisions; rubric integrity | Practice moderation case and written rationale |
| Advanced: specialist labs | 16 | Exact finite results and limits | Hand derivation plus machine replay |
| Advanced: integrity | 17 | HMAC chain, key custody, anchoring limits | Tamper matrix and trust-boundary note |
| Advanced: deployment | 18 | Bounded operations, incidents, proposal vs acceptance | Runbook and incident record |
| Advanced: educational measurement | 19 | Pilot design, fairness, learner-level analysis | Preregistered study plan; blank results template |
| Advanced: final defense | 20 | Integrated supervised research audit | Reviewed dossier, defense and remediation plan |

## Trainer preparation

Before the cohort:
1. Pin the repository commit and record the exact course versions.
2. Run the published offline checks and retain actual command, environment, exit status and output. If a command was not run, mark it **NOT_PERFORMED**.
3. Inspect every practice answer and confirm its assumptions and intended scope. Do not use the public practice guide as a secure summative item bank.
4. Prepare equivalent unseen assessment variants and a versioned rubric. Keep protected prompts, answer keys and learner records out of the public repository.
5. Test accessible written/oral alternatives, extra-time arrangements and a supervised accessible workstation.
6. Declare assessor conflicts and appoint a second accountable assessor for moderation or appeal.

Trainer qualification is an instructor-controlled prerequisite, not a repository-issued credential. The trainer should have proof-analysis literacy, familiarity with Python and the relevant research track, and the ability to distinguish formal kernel output from mathematical truth and novelty.

## Standard teaching session (90–120 minutes)

- **Brief (10 min):** state the competency, evidence type, assumptions and non-goals.
- **Predict (10 min):** learners write expected behavior before seeing the tool output or key.
- **Demonstrate (15 min):** instructor models one reproducible example and labels each inference.
- **Practice (30–45 min):** learner works independently or in a disclosed pair; AI use follows the frozen task rules.
- **Adversarial check (15 min):** introduce one changed assumption, malformed input, counterexample or tampered copy.
- **Evidence review (10–15 min):** compare prediction, actual result and explanation; record remaining gap.
- **Exit ticket (5 min):** learner states what the result establishes and what it does not.

Do not reward polished prose in place of an exact calculation, a cited source, a checker run or an independently explained inference.

## Competency and observable evidence

| Competency | Observable pass evidence | Common invalid shortcut |
|---|---|---|
| Scope control | Exact claim, quantifiers, assumptions and source locator | “The agent solved it” without a theorem statement |
| Dependency reasoning | Correct minimal completion/blocking sets for the supplied graph | Treating graph edges as mathematical implications |
| Mathematical critique | Valid derivation or counterexample, with boundary stated | Finite examples presented as universal proof |
| Computational reproducibility | Exact input, command, version, output, status and independent replay | Screenshot or hash alone; omitted failed run |
| AI oversight | Role-level critique and verification independent of model consensus | Agreement, confidence or “no obvious flaw” as proof |
| Formal verification | Theorem, assumptions, toolchain and actual kernel result; negative control | sorry/admit, invented axiom or unrun checker |
| Evidence integrity | Source pin, digest, call accounting and rejected mutation | Hash treated as authorship or truth authentication |
| Proctor conduct | Fair accommodations, privacy, disclosed AI use, written rationale and appeal | Invasive monitoring or automatic pass/fail |

## Assessment and moderation

Use the exact point allocations and critical gates in the 501 and 601 source syllabi. The trainer must not silently adjust thresholds. In particular:

- 501 uses six 10-point module assessments and a 40-point capstone, with the published local mastery criteria.
- 601 uses its published 100-point matrix, minimum dimension gates and human assessment.
- A missing actual kernel execution is incomplete formal evidence, not an inferred pass.
- A failed research attempt, correctly scoped and honestly documented, is not an integrity violation.
- Any critical integrity gate failure pauses progression, preserves evidence safely, documents remediation and triggers reassessment.
- Record criterion-level points and rationale. Aggregate scores alone are insufficient.

### Calibration exercise

Before scoring real work, all assessors independently score one anonymized sample. Compare criterion-level judgments, identify rubric ambiguity, and document a resolution before learner grading begins. If assessors disagree on mathematical correctness or proof scope, refer the item to a qualified subject-matter reviewer; do not average away a substantive disagreement.

### Feedback and reassessment

Feedback must identify (a) the criterion, (b) the observed evidence, (c) the specific gap, (d) a feasible next action, and (e) the evidence required on reassessment. Preserve the original submission and feedback. Reassess only affected competencies using an equivalent, not memorized, task. Offer an appeal to a different accountable assessor.

## Safety, privacy and integrity rules

- Never execute arbitrary model-authored shell commands or code as part of a learner assessment.
- Use read-only audits and mutate copies, not canonical evidence or public proof registers.
- Keep API keys, HMAC secrets, personal data, grades and protected assessment materials out of Git and public logs.
- Collect only session data necessary for the learning objective; do not use covert or invasive surveillance.
- Explain the assessment format, permitted tools, AI-use disclosure and retention policy in advance.
- A digest demonstrates byte integrity only. It does not establish authorship, source authenticity, truth, timestamping or independent review.
- A passing software test is not learner attainment, educational effectiveness, accreditation or proof of a Millennium problem.

## Instructor observation record (private)

Use a permission-controlled record, not a public commit:

- course/version and pinned source commit;
- learner pseudonym, assessor and conflict declaration;
- date, duration, accommodations and permitted materials;
- artifact references and hashes (no unnecessary personal data);
- criterion scores with evidence and rationale;
- AI contribution disclosure and actual verification status;
- critical-gate findings, feedback and reassessment;
- PASS / REVISE / NOT_ASSESSED recommendation and human sign-off;
- appeal, moderation and retention disposition.

## Educational validation boundary

The course and this playbook are proposed instructional materials. The repository does not establish independent educational effectiveness, accreditation or external certification. For a pilot, follow [601-PILOT.md](601-PILOT.md): freeze the intervention and unseen assessment, specify learner-level outcomes and analysis before recruitment, use accountable blinded scoring where feasible, document accessibility and attrition, and report uncertainty and negative findings. Do not populate the blank reporting template with simulated or invented outcomes.

## Source of truth and implementation checks

This playbook is an instructor overlay. The canonical learner content, labs, point allocations and technical commands remain in:
- [TGA-PROCTOR-501.md](TGA-PROCTOR-501.md)
- [TGA-PROCTOR-601.md](TGA-PROCTOR-601.md)
- [PROCTOR-PRACTICE-GUIDE.md](PROCTOR-PRACTICE-GUIDE.md) — public practice, not a secure exam
- [601-PILOT.md](601-PILOT.md) — validation protocol, not completed research
- [MathOS Curriculum Academy](../README.md)

Run the source course's documented checks at the pinned commit. Record actual results; do not infer them from this document. The playbook itself adds no executable curriculum validator and makes no claim that tests were run.
