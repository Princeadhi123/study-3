# Research direction: verified literature and the next Phase 3 study

Prepared 2026-10-26. This is a research recommendation, not a preregistration,
completed evaluation, or guarantee of publication. No new inference,
provider calls, learner study, or result analysis was performed for this audit.

## 1. Recommendation

Make the next paper an empirical study of **assessment-grounded mathematics
feedback and educator review**, not another general KT architecture or an
autonomous tutoring agent.

Proposed question:

> When does KT-assisted example selection and LLM-authored explanation add
> value over simpler assessment-grounded feedback, and what errors and review
> effort remain for educators?

The combination of KT, graphs, LLMs and human oversight is not sufficient
novelty by itself. The defensible contribution would be the controlled evidence,
audited artifacts and design lessons for this particular workflow. A negative
result about an unnecessary component can also be useful.

## 2. What the literature actually establishes

Verification here means locating a publisher/proceedings, repository or arXiv
record and checking the available description. It is not an independent
replication or a complete methodological appraisal of every paper. Preprints
are labelled as such unless a proceedings record was located. Export final
citations from publisher PDFs; the older RELATED_WORK.md is not submission-ready.

### Closest comparisons and their implications

| Paper and source | Located record / relevance | Consequence for this project |
| --- | --- | --- |
| [NaviEdu: Dual-Path Knowledge Tracing for Detecting Knowledge Shifts and Driving Targeted Interventions](https://dl.acm.org/doi/full/10.1145/3742413.3789183) | IUI 2026. Neural/graph inference connected to structured LLM feedback and interventions. | Direct comparison for KT-to-feedback architecture; do not claim earlier KT work universally stops at prediction. Predictive gains are not automatically learning gains. |
| [Thinking-KT](https://arxiv.org/html/2601.01708) | Lee et al., 2026 preprint located. Proposes unified prediction, feedback and recommendation using a reasoning model. | Contrast task separation with joint generation, but do not assume separation is empirically superior. |
| [Tutor CoPilot](https://arxiv.org/abs/2410.03017) | Wang et al., original 2024 preprint with later revision. Human-AI support for live tutors; randomized study. | Human involvement is not new. Study what your assessment-specific review workflow adds. Use a version-specific citation for numerical results. |
| [Generating In-Context, Personalized Feedback for Intelligent Tutors with Large Language Models](https://doi.org/10.1007/s40593-025-00505-6) | Reddig, Arora and MacLellan, IJAIED 2025. Error diagnosis and corrective feedback in algebra ITS tasks. | Close journal precedent. Evaluate incorrect, overly general and answer-revealing explanations, not just fluency. |
| [Understanding Teacher Revisions of Large Language Model-Generated Feedback](https://arxiv.org/abs/2603.27806) | Borchers et al., AIED 2026; [published chapter DOI](https://doi.org/10.1007/978-3-032-29763-1_5) located. Studies actual teacher edits. | Editing/approval alone is not a contribution; measure substantive corrections, remaining errors and review effort. Acceptance is not proof of correctness. |
| [Improving Generative AI Student Feedback: Direct Preference Optimization with Teachers in the Loop](https://zenodo.org/records/15870266) | Woodrow et al., EDM 2025. Teacher preference collection and masked expert comparison. | Source-masked comparison has precedent. Your next step is independent judgments, not merely building the interface. |
| [How to Make Computer-Based Feedback More Productive: The Power of Erroneous Solutions](https://journals.sagepub.com/doi/10.1177/07356331241247592) | Wang et al., JECR 2024. Correct and erroneous solutions matched to the student's initial answer. | Own-error-matched feedback already has a close precedent. Your MCQ answer does not reveal actual reasoning steps. |
| [Stepwise Verification and Remediation of Student Reasoning Errors with Large Language Model Tutors](https://aclanthology.org/2024.emnlp-main.478/) | Daheim et al., EMNLP 2024. Verification-grounded response generation, using annotated student reasoning. | Grounding deserves evaluation; shape validation is not semantic verification. Your response data is less informative than written solution traces. |
| [On Assessing the Faithfulness of LLM-generated Feedback on Student Assignments](https://www.educationaldatamining.org/edm2024/proceedings/2024.EDM-short-papers.49/) | Jia et al., EDM **2024**, not 2025. Hallucinations in feedback on project reports. | Separate evidence faithfulness from mathematical correctness. Their reported rates do not estimate your system's error rate. |
| [When LLMs Hallucinate](https://dl.acm.org/doi/10.1145/3698205.3729555) | Steinbach et al., L@S 2025. Studies erroneous math feedback, perceived accuracy, usefulness, confusion and learning. | Motivate error evaluation without claiming this study establishes universal learning harm or validates your safeguards. |

### The five papers supplied in the conversation

| Paper | Verification and appropriate use |
| --- | --- |
| [A Self-Attentive Model for Knowledge Tracing](https://arxiv.org/abs/1907.06837), Pandey and Karypis, 2019 | Real; EDM record also indexed by [ERIC](https://eric.ed.gov/?id=ED599186). Foundational attention-based KT. Your custom causal transformer is related, not necessarily an exact SAKT implementation. It does not establish that your model beats RNN/BKT baselines in your deployment. |
| [Enhancing Knowledge Tracing with Concept Map and Response Disentanglement](https://arxiv.org/abs/2408.12996), Park, Lee and Park, 2024 | Real; [Knowledge-Based Systems DOI](https://doi.org/10.1016/j.knosys.2024.112346). Supports related work on concept relations and answer-choice information, not proof that your descriptive taxonomy is pedagogically superior. |
| [Cognitive Structure Generation: From Educational Priors to Policy Optimization](https://arxiv.org/abs/2508.12647), Gu et al., 2025 | Preprint located. Diffusion-based cognitive-structure generation with RL optimization. The policy is not your feedback-routing policy; this does not validate removing an LLM selector. |
| [Exploiting Generative AI to Scale up Intelligent Tutoring Systems](https://drops.dagstuhl.de/entities/document/10.4230/OASIcs.ICPEC.2026.2), Ferreira and Leal, 2026 | Real ICPEC proceedings paper about Agni/programming, concept extraction and contextual feedback. Useful architectural contrast, not a controlled safety comparison with your system. Do not infer every oversight detail from the abstract. |
| [A Systematic Review of Knowledge Tracing and Large Language Models in Education](https://arxiv.org/abs/2412.09248), Cho et al., 2024 | Preprint located. Landscape source; does not prove a particular protocol, taxonomy, or architecture is necessary or validated. |

### Other located records from the saved list

| Source | Appropriate role / caution |
| --- | --- |
| [MathEDU, EACL 2026](https://aclanthology.org/2026.eacl-long.132/) | Student solution processes and teacher feedback; your selected options are not equivalent to process traces. |
| [ScaffoldLM, ACL 2026](https://aclanthology.org/2026.acl-long.325/) | Li et al.; planning and assessment-driven memory for multi-turn tutoring. Background for scaffolds, not a reason to add a dialogue agent now. |
| [Li et al., JLA 2025](https://learning-analytics.info/index.php/JLA/article/view/8557) and [An et al., AAAI 2022](https://ojs.aaai.org/index.php/AAAI/article/view/20364) | Option-tracing precedents. Your model uses prior selected-answer text to predict correctness; it does not output a distribution over answer choices. |
| [LLMKT, LAK 2025](https://dl.acm.org/doi/full/10.1145/3706468.3706501) | Scarlatos, Baker and Lan; LLM-assisted dialogue annotation and KT. |
| [Knowing When to Defer, PMLR 2026](https://proceedings.mlr.press/v339/mitton26a.html) | Mitton et al.; selective prediction. The older title at arXiv:2509.21514 is a version of this work, not a second independent paper. |
| [UKT, AAAI 2025](https://ojs.aaai.org/index.php/AAAI/article/view/35007) | Uncertainty-aware representation; not validation of your current probabilities or conformal transfer. |
| [ExRec, NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/13707aad517ddd6c09ea02e0f55e1e7a-Abstract-Conference.html) | KT-guided exercise recommendation with semantic content and RL; stronger prior art than an unsupported claim that recommendation is new. |
| [Receding-horizon content sequencing, ECC 2022](https://doi.org/10.23919/ECC55457.2022.9838017) | Model-based sequencing background; does not validate your particular probability band. |
| [Masked Deep Q-Recommender](https://arxiv.org/abs/2112.10125) | Chung et al., 2021 preprint located; simulator-dependent recommendation evaluation. |
| [Finding and fixing errors in worked examples, 2007](https://doi.org/10.1016/j.learninstruc.2007.09.008) | Author is Cornelia S. Grosse (German spelling uses sharp s), not Grobe. Prior-knowledge interaction is context-dependent, not a universal learner rule. |
| [Pardos and Bhandari, 2023](https://arxiv.org/abs/2302.06871) | Algebra hint study using an early ChatGPT model; not evidence all current LLM hints are inferior. |
| [Chen, Mitrovic and Mathews, IEEE TLT](https://doi.org/10.1109/TLT.2019.2896080) | Online publication 2019, issue publication 2020. Adaptive activity selection, not validation of your lowest-probability ranking. |
| [Simulated Students in Tutoring Dialogues, ACL 2026](https://aclanthology.org/2026.acl-long.1960/) | Scarlatos et al.; simulator fidelity limitations. Does not validate scripted patterns as realistic learners. |
| [VisTA, AVI 2024](https://doi.org/10.1145/3656650.3656667) and [Tutti, EC-TEL 2022](https://doi.org/10.1007/978-3-031-16290-9_2) | Teacher dashboard/design-study precedents; your independent educator study remains pending. |
| [ViLLE platform, 2018](https://doi.org/10.1007/s10639-017-9659-1), [business mathematics feedback, 2016](https://doi.org/10.1177/0047239515625887), [first-grade mathematics, 2014](https://doi.org/10.1145/2674683.2674685) | Platform and feedback context; not evidence your new KT/LLM pipeline improves learning. |
| [Worden et al., L@S 2026](https://dl.acm.org/doi/10.1145/3774398.3811594) | Paper and study abstract located. Complete author list differs across returned records; reconcile against publisher PDF before exporting BibTeX. Do not present an unresolved bibliography as fully verified. |

Additional leads were located but are secondary, not pillars of the argument:
[ParaStudent](https://aclanthology.org/2026.emnlp-main.2488/),
[StudentSim](https://arxiv.org/abs/2609.01591),
[DAS2](https://arxiv.org/abs/2609.12331),
[SEFL](https://arxiv.org/abs/2502.12927),
[RAG-CoVe](https://dl.acm.org/doi/full/10.1145/3816713.3818221),
[reliable SRL scaffolding](https://doi.org/10.1016/j.compedu.2025.105448),
[StatusKT](https://aclanthology.org/2026.findings-acl.961/),
[MEGA](https://doi.org/10.1109/MSP.2025.3590807),
[Barbieri and Booth](https://eric.ed.gov/?id=ED566951),
[Learning from Learners workshop](https://www.colorado.edu/lab/shine/publications),
and [teacher-vetted EFL feedback](https://ijhit.info/index.php/ijhit/article/view/118).
These span preprints, workshop papers and different domains; locating a record
does not establish venue quality or transferability. In particular, a
simulation paper is not validation of the 54 scripted assessment scenarios.

## 3. What the current project really supports

Sources inspected: Phase 3 README, demo_service.py, worked_first_context.py,
worked_example_selection.py, research_workspace.py, educator_review_contract.py,
PRACTICE_COMPARISON_PROTOCOL.md, Phase 1 modeling/model.py, and Phase 4
PAPER_READINESS.md. This is static inspection, not a fresh runtime test.

- Phase 1 already has A/B/C/D feature variants. Do not redo the same model
  ablations without a new question and an appropriate evaluation set.
- Its option-aware predictor has a binary correctness output; selected-answer
  text is a historical input, not a validated misconception label.
- Review topics are rules-selected. KT ranks eligible incorrect questions
  within a selected subtopic and supports a separate practice selector.
- Lowest pre-answer probability is neither uncertainty nor post-test mastery,
  and it has no demonstrated pedagogical advantage. The trace is historical:
  later questions have more preceding evidence than earlier questions.
- Both current aligned presentation variants can send all 40 answered records,
  correct/selected answers, descriptive graph and available KT estimates to
  the generation provider. It authors explanations, not merely rephrasing.
- Checked local mathematics is retained separately; provider explanations
  are shape-checked, not independently semantically verified.
- The end package has educator editing/approval, but remains in the educator
  workspace. The hosted midpoint wording can appear without educator approval.
  Restrict an approval-gate study to end packages; do not claim a universal gate.
- The current blind-comparison code compares saved baseline/selected **text**
  from retained packages. It is not yet a four-condition experiment over
  current full packages, hints, example selection and review effort.
- The practice protocol already specifies ten frozen synthetic cases,
  independent source-masked review and an explicitly hypothetical oracle.
  Reuse it as pilot material; do not relabel it a real outcome study.
- Phase 4 is a selected historical reanalysis. Its cold pool influenced
  checkpoint selection; students overlap training/development. It is not an
  untouched final test, fixed-40-item calibration, or learner-outcome evidence.

## 4. Next steps, in order

### Step 1: Freeze the research scope and validate content

Choose one assessment bank and one language for the first study. Obtain
independent educator review of item keys, taxonomy membership, reference
solutions and practice content. Prototype translations need checking before
English-language ratings; use Finnish-competent reviewers for Finnish content.
Record disputed items and resolutions before experimental output generation.

Freeze model/checkpoint, bank/taxonomy, prompts, eligible example pool,
generation settings, rendering variant and source hashes. Keep existing
artifacts immutable. The 54 known cases are development/stress-test material,
not a new untouched cohort merely because they are replayed.

### Step 2: Pilot two focused comparisons before a large factorial study

**Comparison A: value of LLM authoring.**
Compare deterministic wording/explanations against LLM-authored
wording/explanations for the exact same evidence, selected review questions,
answer keys and fixed practice activities. Use the same worked-first layout
and application-owned score table. In this experiment omit KT estimates from
the LLM context, so the contrast is authoring given observed evidence rather
than an inseparable authoring-plus-model-context package.

This is an experimental configuration change from the current hosted path;
it is not obtained just by changing presentation or provider mode. Keep local
reference solutions out of the generation prompt if evaluating the current
solve-from-question authoring approach, and use them for independent auditing.
The effect belongs to the whole LLM authoring package, not narrative alone.

**Comparison B: value of KT-informed example selection.**
Compare earliest eligible incorrect versus lowest-pre-answer-probability
eligible incorrect within identical selected subtopics. Use the same
checked-solution eligibility rule and deterministic explanation style.
Hold practice fixed. Reviewers judge the selected question in assessment
context, not an alleged inferred misconception. Record when policies agree,
tie, have one eligible candidate, lack checked solutions, or lack valid traces.

Include agreement and failure cases in the full reporting. Also report a
separately labelled disagreement subset to understand actual selection
differences; do not silently select only favorable disagreements.

If both contrasts are feasible and reviewer capacity permits, expand them
to the previously proposed 2 x 2 (selection x authoring). Do not build a
large matrix simply to call the work an ablation study.

**Optional later contrast: KT context in the LLM prompt.**
Hold questions, practice and all other evidence fixed and compare LLM
generation with versus without pre-answer KT estimates. This tests a
different causal pathway from example ranking. Never label ranking-only
removal as a complete "without KT" condition while probabilities or
KT-selected practice remain elsewhere.

### Step 3: Obtain independent evidence, not just preferences

Separate unedited-output quality from educator editing. Independently audit
mathematical correctness, evidence consistency, unsupported diagnoses,
actionability, age/language suitability and answer leakage in hints.
Use preference as a secondary outcome, not a correctness proxy.

Pilot instructions with independent mathematics educators. Finalize a
versioned rubric, disagreement handling, primary outcome and recruitment/
precision plan before formal ratings. Do not invent a sample-size guarantee
from the number of outputs alone; cases and reviewers are repeated units.

Use source-masked, counterbalanced assignments; standardize rendering but do
not pretend writing style guarantees blinding. Separate review access from
unmasked dashboards. Use disjoint pilot/formal cases and a balanced assignment
that limits repeated exposure to the same underlying case.

For workflow evaluation, record review time, substantive corrections,
rejection, and errors remaining after approval, using a separate auditor.
Acceptance alone does not demonstrate safety, and lower editing frequency
does not automatically mean lower review effort. This workflow study can
follow the output-quality study if recruitment capacity is limited.

Report invalid replies, abstentions, fallbacks, latency and call cost rather
than retaining only successful generations. Capture outputs before rating;
reuse frozen captures. Cache hits are not independent generations.

This memo deliberately does not set scoring cutoffs, a final rubric, model
sampling settings or an inferential analysis recipe. Those need a separate,
prospectively frozen protocol after feasibility and variance are understood.

### Step 4: Keep practice and predictive validation as separate studies

Use the existing practice comparison as a pilot; obtain independent ratings
before adding simulator worlds. Predictive validation needs suitable real
outcomes and an evaluation set unused for model/prompt/policy selection.
Do not judge practice quality by the same KT probability that selected it.

If claiming calibrated probability bands or independent predictive
generalization, design that validation explicitly. Phase 4's selection reuse,
sparse errors and lack of genuine complete assessment blocks remain
limitations. No amount of synthetic replay repairs them.

### Step 5: Only then study learner outcomes

After content review, ethical/privacy approval and appropriate access
controls, compare question-first with worked-first using the same approved
content, randomly assigned presentation and common independent outcome items.
Measure transfer/retention rather than merely revealing and repeating the
same answer. Do not bundle a change in authoring, selection and presentation
and attribute a result to scaffolding alone.

## 5. What not to prioritize now

- A new agent, diffusion model, prerequisite graph or RL policy just because
  a related paper has one.
- More features or a larger synthetic library as substitutes for educators.
- Removing educator oversight for an ablation delivered to learners.
- Claiming hallucination elimination from schema checks or deterministic routing.
- Claiming the exact probability band is optimal based on ZPD background.
- Broad "first hybrid KT + LLM system" or "pedagogically superior taxonomy" claims.

## 6. Paper and venue direction

Working title: **From Prediction to Review: Evaluating KT-Assisted Example
Selection and LLM-Authored Mathematics Feedback**.

Initial paper: architecture and claim boundaries; reviewed content; controlled
component comparisons; independent educator judgments; errors and review
effort; synthetic-versus-real evidence limitations.

IJAIED and Computers & Education: Artificial Intelligence are plausible
scope candidates for a mature evaluation; AIED/EDM offer conference routes.
This is not a checked current call-for-papers or acceptance prediction.
If the contribution remains prototype-only, investigate demonstrator/short
paper tracks rather than presenting pilot tooling as a completed benchmark.

Immediate deliverable for supervisor discussion: agree on the bank/language,
two focused comparisons and access to independent mathematics educators.
Do that before spending time on more model training or mass generation.
