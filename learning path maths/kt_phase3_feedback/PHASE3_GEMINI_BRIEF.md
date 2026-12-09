# Phase 3 summary — for literature search and journal fit

> For the current source-linked literature audit, implementation caveats and
> proposed study, see [RESEARCH_DIRECTION.md](../RESEARCH_DIRECTION.md).

Use this as a prompt for finding (a) similar/related papers and (b) suitable
journals.

## One-line description

An evidence-grounded, teacher-in-the-loop prototype that combines a frozen
deep knowledge-tracing model with an LLM to generate reviewed formative
feedback (review topics, worked examples, practice recommendations) after a
fixed 40-item mathematics assessment.

## System pipeline (what phase 3 does)

1. **Assessment**: a fixed-order 40-question multiple-choice math assessment
   (grades ~6-7 level; skills: Arithmetic, Prices, Fractions, Percentages; 15
   descriptive subtopics). Student answers on a web page; scoring is
   deterministic; student assessment-question payloads omit answer keys;
   selected/correct answered-assessment options are available to the hosted
   feedback provider in the current aligned path.
2. **Observed evidence**: per-skill/per-subtopic observed counts plus a
   descriptive content graph (part-of groupings only — explicitly *not* a
   prerequisite or mastery model).
3. **Review-focus selection**: deterministic rules pick up to two "error
   focus" topics from *different* broad skills — no model call for selection.
4. **Worked review cards**: for each selected focus, the system revisits the
   student's *own incorrectly answered assessment question* in that subtopic,
   showing the recorded wrong answer, the correct answer, and a checked
   worked solution. The checked application solution is a separate
   reference/fallback; provider-authored displayed steps may overlay it and
   are not verified against the checked solution version. Card choice uses
   an experimental ranking: the incorrect
   question with the lowest pre-answer KT probability among candidates with
   a checked solution (fallback: earliest incorrect).
5. **Aligned practice recommendation**: the frozen KT model predicts
   next-item correctness to recommend 0-2 practice questions — at most one
   per selected review skill, inside an experimental difficulty band —
   never an unrelated skill.
6. **LLM feedback draft** (hosted open-source model, "Aitta" /
   gpt-oss-120b): one shared four-section student-facing narrative plus
   provider-authored worked-example explanations, reasoning questions,
   Socratic prompts and progressive hints. In the current aligned
   question-first and worked-first paths, the provider receives all 40
   answered assessment records with selected/correct options, a descriptive
   concept graph, selected review/practice context, and available
   experimental pre-answer KT estimates. It authors explanations rather than
   merely rephrasing checked solutions. Deterministic baseline wording stays
   local for comparison/fallback. Provider prose is shape-checked, not
   independently mathematically verified; malformed replies fall back
   to a deterministic draft.
7. **Human-in-the-loop gate**: a teacher edits the narrative in a private
   dashboard (with provenance, baseline-vs-provider comparison, and the
   ability to swap the worked example), then one approval releases the
   package. The approval gate covers the END package: approved content
   remains in the educator workspace rather than the student assessment
   page, and a midpoint hosted draft may appear without educator approval.
8. **Two feedback-presentation variants** recorded per session:
   *worked-first* (explanation shown directly) vs *question-first* (the
   student is asked to think first, with provider-authored Socratic prompt +
   two progressive hints before reveal).

## Model heritage (phases 1-2, already done)

- Item-level, option-aware deep knowledge tracing; the pipeline processes
  ~13.9M source rows of student interactions from the ViLLE e-learning
  platform (Finnish mathematics). Transformer, ~5.85M parameters; deployed
  frozen checkpoint
  ("variant D": skill + item + content + option inputs).
- Reported generalisation honestly across 3 seeds: test cold-item AUC
  ~0.911. This cold-item pool influenced checkpoint/model selection; it is
  not an untouched final-test estimate.
- Phase 2 built the inference machinery: frozen-model serving, conformal
  gating experiments (later removed from the live path), a descriptive skill
  knowledge graph, and the approved 40-question bank with per-option text
  embeddings.

## Evaluation methodology so far

- **Synthetic scenario library**: 54 recorded answer-pattern cases (e.g.
  "errors in Fractions only") replayable through the live pipeline.
- **Replay infrastructure**: resubmit saved answers through the current
  pipeline version, compare original vs replayed outputs.
- **Source-masked blind A/B educator review**: server-side randomized,
  balanced presentation of deterministic-baseline vs provider-drafted
  feedback; immutable judgments (preference, evidence support, confidence);
  export only after all judgments complete. This is a pilot protocol —
  independent educator recruitment is still pending.

## Honest scope/limitations (state these when asking Gemini)

- All phase 3 sessions are synthetic; no real students yet.
- KT estimates are uncalibrated for a fixed 40-question feed; treated as
  historical pre-answer estimates, not mastery.
- LLM teaching text is shape-checked, not mathematically verified.
- Not yet evaluated with independent educators; no learning-outcome claims.

## Design aspects to compare with prior work (not established novelty)

- Combining a *frozen* KT model with an LLM: the application selects review
  topics and owns scoring/answer records, while the LLM authors explanations
  from supplied assessment evidence and available KT estimates.
- Worked examples grounded in the student's *own actual wrong answers* on
  the same assessment (not generic examples).
- KT used for *ranking review examples* and *practice recommendation within
  a band*, explicitly not for mastery claims.
- End-package teacher-approval gate with provenance tracking and
  deterministic fallback (midpoint hosted drafts may appear unreviewed).
- Source-masked randomized A/B protocol for educator preference between
  deterministic vs LLM-drafted feedback.

## Keywords for literature search

knowledge tracing; deep knowledge tracing (DKT/AKT/SAKT); option-aware /
distractor-aware KT; LLM-generated feedback; automated formative feedback;
AI in mathematics education; teacher-in-the-loop / human-in-the-loop AI;
worked examples; self-explanation prompts; scaffolding and hint sequencing;
adaptive practice recommendation; next-item prediction; evidence-centered
assessment design; synthetic student simulation; LLM guardrails /
hallucination control in education; educator review of AI feedback;
ViLLE / intelligent tutoring systems; assessment feedback dashboards.

## Candidate journals to evaluate

- International Journal of Artificial Intelligence in Education (IJAIED)
- Computers & Education: Artificial Intelligence
- Computers & Education
- Journal of Educational Data Mining (JEDM)
- IEEE Transactions on Learning Technologies (TLT)
- British Journal of Educational Technology (BJET)
- Journal of Computer Assisted Learning
- Interactive Learning Environments
- Education and Information Technologies
- International Journal of Educational Technology in Higher Education

(Also relevant conferences if a paper route is preferred: AIED, EDM, LAK,
L@S, ITS, EC-TEL.)

## Question to give Gemini

> Given this system description, find (1) the closest published papers —
> especially work combining knowledge tracing with LLM-generated feedback,
> teacher-in-the-loop review of AI feedback, worked examples grounded in a
> student's own errors, and masked A/B educator comparison of feedback
> drafts — and (2) which of the listed journals best fit a paper about a
> working prototype system whose current evaluation is synthetic +
> educator-review protocols, with honest limitations and no learner-outcome
> claims yet.
