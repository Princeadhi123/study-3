# Learning path maths — knowledge tracing and feedback research

> For the current source-linked literature audit, implementation caveats and
> proposed study, see [RESEARCH_DIRECTION.md](RESEARCH_DIRECTION.md).

A multi-phase research project working toward **evidence-grounded,
educator-reviewed feedback** for a fixed mathematics assessment. It combines
a deep knowledge-tracing (KT) model trained on real student interactions
with an LLM-assisted feedback pipeline where selection, scoring, and
grounding stay application-owned and generated end-package text is a draft
requiring educator review.

This is **research software, not a product**. All demo sessions are
synthetic; no real students use the system, and nothing here is approved
for learner delivery.

## Data

- `mp_grade_6th_2025_7th_2026_spring.csv.gz` — raw ~13.9M-row export of
  student interactions from the ViLLE e-learning platform (Finnish grades
  6-7 mathematics, spring terms 2025/2026).
- `mp_grade_6th_2025_7th_2026_spring_sample.csv` — small sample for
  inspection.
- Question banks and answer keys under `kt_phase2_inference/artifacts/` are
  **private**: never copied into student payloads or public artifacts.

## Phases

### `kt_phase1/` — data pipeline and KT model training (closed)

Re-extracts the raw export so every row keeps the question text, offered
options, and the student's actual answer (v1 dropped these). Streams the
full dataset through cleaning, chronological sorting, and item-level ID
assignment with a distractor catalog.

Trains an item-level, option-aware deep KT transformer. Development closed
after four multi-seed tuning rounds; the deployed artifact is a single
frozen checkpoint — **variant D** (`skill_item_content_option`, ~5.85M
params, d_model=192, 3 layers). Mean test cold-item AUC ~0.911 across seeds
42-44. This cold-item pool influenced checkpoint/model selection; it is not
an untouched final-test estimate. See `kt_phase1/README_v2.md` and
`kt_phase1/modeling/README.md`.

### `kt_phase2_inference/` — inference machinery and the assessment bank

Everything needed to serve the frozen model without retraining:

- frozen-model inference over ordered answer histories;
- conformal gating experiments (removed from the live path in phase 3);
- a descriptive skill knowledge graph (`is_part_of_not_prerequisite` —
  content groupings, not prerequisites);
- the approved 40-question text-only MCQ bank
  (`artifacts/test_question_bank_text_only_approved_v2.json`): four skills
  (Arithmetic, Prices, Fractions, Percentages), ten questions each,
  compatible with per-option text embeddings;
- warm/cold 40-question research banks used by phases 3 and 4 (not
  educator-approved).

See `kt_phase2_inference/README.md`.

### `kt_phase3_feedback/` — "Evidence Lab" interactive prototype (current)

A localhost web app (`demo_api.py` + `demo_service.py` + `web_demo/`) with
a student assessment page and a private teacher dashboard. The pipeline:

1. student answers the fixed 40-question assessment; deterministic scoring
   and observed evidence at midpoint (20) and end (40);
2. deterministic rules select up to two error-focus topics from different
   broad skills (no model call for selection);
3. **worked review cards** revisit the student's own incorrectly answered
   questions in each selected subtopic — recorded answer, correct answer,
   checked solution; card choice ranked by lowest pre-answer KT probability;
4. **aligned practice**: the frozen KT model recommends 0-2 practice
   questions, at most one per selected skill, inside an experimental
   difficulty band;
5. a hosted open-source LLM ("Aitta", gpt-oss-120b) drafts one four-section
   student-facing narrative plus worked-example explanations, reasoning
   questions, Socratic prompts and progressive hints — shape-validated only,
   never fact-verified, with deterministic fallback;
6. the teacher edits and approves the end package before release; the
   approval gate covers the END package only — approved content stays in the
   educator workspace rather than the student assessment page, and a
   midpoint hosted draft may appear without educator approval; stale-hash
   edits and post-release overrides are rejected.

Two feedback-presentation variants per session: `worked_first` (explanation
shown directly) vs `question_first` (think-first scaffold + two progressive
hints before reveal).

Research tooling: a 54-case synthetic Scenario Library, asynchronous replay
of saved answers through the current pipeline, and a source-masked
randomized A/B educator-comparison protocol (deterministic baseline vs
provider draft; immutable judgments).

Quick start (rules mode, no provider calls):

```powershell
cd kt_phase3_feedback
python demo_api.py --host 127.0.0.1 --port 8766 --providers rules
# student: http://127.0.0.1:8766/   teacher: http://127.0.0.1:8766/teacher
```

Docs: `README.md` (runbook), `FEEDBACK_AND_PRACTICE.md` (pipeline
contracts), `README_STATUS_ARCHITECTURE_ROADMAP.md` (status/roadmap),
`PHASE3_GEMINI_BRIEF.md` (short summary for literature/journal search).

### `kt_phase4_evaluation/` — selected-bank historical evaluation

Separate research workspace evaluating the frozen KT model on the final
Phase 2 warm/cold banks on selected historical response targets: 1,012
eligible targets from 531 students. Per `PAPER_READINESS` this is not an
independent unseen-student or selection-independent validation. Current
completed study is CPU-reference qualified. Headline result: warm-history
KT improves AUC (0.830 vs 0.661) and log loss over a no-history baseline; cold-history benefit is
inconclusive; conformal threshold transfer is **not** validated by overall
coverage alone. Read `PROTOCOL.md` before running anything;
`artifacts/selected_bank_v3_20261005/` holds the retained results.

## Status

| Component | Status |
|---|---|
| Data pipeline + frozen KT model | Complete (phase 1 closed) |
| Inference machinery + approved bank | Complete |
| Interactive assessment + teacher review prototype | Working, synthetic only |
| Blind A/B educator-comparison protocol | Pilot tooling implemented; recruitment pending |
| Historical KT evaluation | Complete (CPU-qualified) |
| Reviewed practice/worked-solution bank | Pending |
| Calibrated KT validity on the fixed assessment | Pending |
| Real-student study (privacy, auth, deployment) | Pending |

## Boundaries

- KT estimates are uncalibrated for the fixed 40-question feed; they are
  historical pre-answer estimates, never mastery claims.
- LLM teaching text is shape-checked, not mathematically verified;
  educator review applies to the released end package (a midpoint hosted
  draft may appear unreviewed).
- The system never redirects or enforces a study path; feedback is
  informational and non-binding.
- Teacher PINs, API keys, and answer keys are local secrets — never
  committed.
