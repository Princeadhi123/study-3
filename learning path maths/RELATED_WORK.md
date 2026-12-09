# Related work leads — papers to cite and position against

This is a working citation list, not a fully verified bibliography. A
publication record confirms existence, not every metadata field, study claim,
or applicability to this project. See RESEARCH_DIRECTION.md for the 2026-10-26
source-linked audit and research recommendations. TODO entries are not
submission-ready.

**Positioning (candidate contribution, not established novelty):** KT, LLM
tutoring, error-matched feedback, teacher-in-the-loop authoring, and masked
feedback evaluation all have precedents. This project can investigate the
incremental value of KT-informed worked-example selection and LLM authoring in
a fixed-assessment educator-review workflow. Its currently synthetic
evaluation does not demonstrate learning benefit or validated safety. In the
active aligned generation path the LLM receives all answered assessment
records and available pre-answer KT estimates and authors explanations; it is
not merely a phrasing layer.

## 1. Closest overall: LLM math feedback with educator involvement

- **Worden et al., L@S '26** — Paper/DOI located; complete author list
  requires publisher-PDF reconciliation. LLM (Qwen-235B) feedback for common
  wrong answers in middle-school math, educator-validated then LLM-as-judge,
  two RCTs with ~21k students. Deployment evidence your synthetic stage
  precedes.

```bibtex
@inproceedings{worden2026llmfeedback,
  title     = {A Large Scale Randomized Control Trial Showing {LLM} Generated
               Feedback Helps Low-Knowledge Middle School Math Students with
               Short-Term Learning},
  author    = {TODO verify complete author list against publisher PDF},
  booktitle = {Proceedings of the Thirteenth ACM Conference on Learning @
               Scale (L@S '26)},
  year      = {2026},
  doi       = {10.1145/3774398.3811594}
}
```

- **Borchers et al., AIED '26** — 117 teachers, 1,349 AI feedback instances;
  ~80% accepted unedited; edits simplify. Directly supports the
  edit-then-approve workflow.

```bibtex
@inproceedings{borchers2026teacherrevisions,
  title     = {Understanding Teacher Revisions of Large Language
               Model-Generated Feedback},
  author    = {Borchers, Conrad and Rodrigues, Luiz and
               da Costa, Newarney Torrez{\~a}o and Xavier, Cleon and
               Mello, Rafael Ferreira},
  booktitle = {Proc. 27th Int. Conf. on Artificial Intelligence in Education
               (AIED 2026)},
  year      = {2026},
  eprint    = {2603.27806},
  archivePrefix = {arXiv}
}
```

- **Woodrow, Piech & Koyejo, EDM '25** — teacher-in-the-loop DPO alignment of
  feedback; TAs pick/edit between AI drafts; includes a blind controlled
  comparison. Closest precedent for the masked A/B protocol.

```bibtex
@inproceedings{woodrow2025dpo,
  title     = {Improving Generative {AI} Student Feedback: Direct Preference
               Optimization with Teachers in the Loop},
  author    = {Woodrow, Juliette and Piech, Chris and Koyejo, Sanmi},
  booktitle = {Proc. 18th Int. Conf. on Educational Data Mining (EDM)},
  pages     = {442--449},
  year      = {2025}
}
```

- **Daheim et al., EMNLP '24** — stepwise verification + remediation of
  student reasoning errors with LLM tutors.

```bibtex
@inproceedings{daheim2024stepwise,
  title     = {Stepwise Verification and Remediation of Student Reasoning
               Errors with Large Language Model Tutors},
  author    = {Daheim, Nico and Macina, Jakub and Kapur, Manu and
               Gurevych, Iryna and Sachan, Mrinmaya},
  booktitle = {Proc. EMNLP},
  year      = {2024},
  url       = {https://aclanthology.org/2024.emnlp-main.478/}
}
```

- **MathEDU, EACL '26** — dataset of student problem-solving processes +
  teacher feedback; LLM feedback still falls short of teacher quality.

```bibtex
@inproceedings{hsu2026mathedu,
  title     = {{MathEDU}: Feedback Generation on Problem-Solving Processes
               for Mathematical Learning Support},
  author    = {Hsu, Wei-Ling and Tang, Yu-Chien and Yen, An-Zi},
  booktitle = {Proc. EACL},
  year      = {2026},
  url       = {https://aclanthology.org/2026.eacl-long.132/}
}
```

## 2. Hallucination / grounding motivation (why the guardrails exist)

- **Steinbach et al., L@S '25** — preregistered RCT (N=252): hallucinated
  math feedback lowers perceived accuracy/usefulness, raises confusion.
  Motivates shape-checking + teacher gate + checked-solution fallback.

```bibtex
@inproceedings{steinbach2025hallucinate,
  title     = {When {LLMs} Hallucinate: Examining the Effects of Erroneous
               Feedback in Math Tutoring Systems},
  author    = {Steinbach, Marlene and Bhandari, Shreya and Meyer, Jennifer
               and Pardos, Zachary A.},
  booktitle = {Proc. Twelfth ACM Conf. on Learning @ Scale (L@S '25)},
  pages     = {139--150},
  year      = {2025},
  doi       = {10.1145/3698205.3729555}
}
```

- **Jia et al., EDM '24** — "On Assessing the Faithfulness of LLM-generated
  Feedback" (ERIC ED675643) — >23% hallucinated content in LLM feedback on
  student artifacts in the systems and project-report sample studied, not a
  universal LLM error rate.

```bibtex
@inproceedings{jia2024faithfulness,
  title     = {On Assessing the Faithfulness of {LLM}-generated Feedback on
               Student Assignments},
  author    = {Jia, Qinjin and Cui, Jialin and Xi, Ruijie and Liu, Chengyuan
               and Rashid, Parvez and Li, Ruochi and Gehringer, Edward},
  booktitle = {Proceedings of the 17th International Conference on Educational
               Data Mining},
  year      = {2024},
  url       = {https://www.educationaldatamining.org/edm2024/proceedings/2024.EDM-short-papers.49/}
}
```

## 3. Worked / erroneous examples and adaptive activity selection

- **Grosse & Renkl 2007** — In these experiments, benefits of mixing correct
  and incorrect examples depended on prior knowledge; this is not a universal
  rule about which learners benefit.

```bibtex
@article{grosse2007errors,
  title   = {Finding and Fixing Errors in Worked Examples: Can This Foster
             Learning Outcomes?},
  author  = {Gro{\ss}e, Cornelia S. and Renkl, Alexander},
  journal = {Learning and Instruction},
  volume  = {17}, number = {6}, pages = {612--634}, year = {2007},
  doi     = {10.1016/j.learninstruc.2007.09.008}
}
```

- **Chen, Mitrovi{\'c} & Mathews, IEEE TLT 2020** — adaptive selection between
  worked/erroneous examples and problem solving in an ITS. Closest precedent
  for model-ranked example selection.

```bibtex
@article{chen2020adaptive,
  title   = {Learning From Worked Examples, Erroneous Examples, and Problem
             Solving: Toward Adaptive Selection of Learning Activities},
  author  = {Chen, Xingliang and Mitrovi{\'c}, Antonija and Mathews, Moffat},
  journal = {IEEE Transactions on Learning Technologies},
  volume  = {13}, number = {1}, pages = {135--149}, year = {2020},
  doi     = {10.1109/TLT.2019.2896080}
}
```

- **Wang et al., J. Educational Computing Research 2024** — feedback pairing
  the correct solution with *the erroneous solution matching the student's
  own initial answer* improved transfer. Strongest support for your
  own-error-grounded cards. This is a close precedent, not evidence that
  own-error feedback is novel here; an MCQ selection does not reveal the
  learner's actual solution steps.

```bibtex
@article{wang2024erroneous,
  title   = {How to Make Computer-Based Feedback More Productive: The Power
             of Erroneous Solutions},
  author  = {Wang, Zhen and Pei, Xinrui and Zhu, Hejie and Gong, Shaoying and
             Wang, Enguo},
  journal = {Journal of Educational Computing Research},
  volume  = {62}, number = {6}, year = {2024},
  doi     = {10.1177/07356331241247592}
}
```

## 4. Question-first scaffolds / LLM hint generation

- **Pardos & Bhandari** — in the 2023 study/model, human-authored algebra
  hints beat ChatGPT hints on learning gains; this does not generalize to
  current LLMs generally. Supports keeping an application-authored fallback.

```bibtex
@misc{pardos2023hints,
  title   = {Learning gain differences between {ChatGPT} and human tutor
             generated algebra hints},
  author  = {Pardos, Zachary A. and Bhandari, Shreya},
  year    = {2023},
  eprint  = {2302.06871},
  archivePrefix = {arXiv}
}
```

- **Shridhar et al., EMNLP '22** — LLM-generated Socratic subquestions for
  math word problems; direct precedent for `socratic_prompt` + hints.

```bibtex
@inproceedings{shridhar2022socratic,
  title     = {Automatic Generation of {S}ocratic Subquestions for Teaching
               Math Word Problems},
  author    = {Shridhar, Kumar and Macina, Jakub and El-Assady, Mennatallah
               and Sinha, Tanmay and Kapur, Manu and Sachan, Mrinmaya},
  booktitle = {Proc. EMNLP}, pages = {4136--4149}, year = {2022},
  doi       = {10.18653/v1/2022.emnlp-main.277}
}
```

- **ScaffoldLM, ACL '26** — plan-guided explicit stepwise scaffolding with an
  assessment-driven memory loop in math dialogue tutoring.

```bibtex
@inproceedings{scaffoldlm2026,
  title     = {Planning-Guided Tutoring with Assessment-Driven Memory for
               Pedagogical {LLM} Tutors},
  author    = {TODO verify},
  booktitle = {Proc. ACL},
  year      = {2026},
  url       = {https://aclanthology.org/2026.acl-long.325/}
}
```

## 5. Option-aware / item-level KT (phase 1 positioning)

This project predicts binary correctness using prior selected-answer text.
That is related to, but not itself an option-tracing output task or validated
misconception diagnosis.

- **Li et al., JLA 2025** — deep option tracing on million-level K-12 math
  MCQ records; closest single KT citation.

```bibtex
@article{li2025optiontracing,
  title   = {Integrating Option Tracing into Knowledge Tracing: Enhancing
             Learning Analytics for Mathematics Multiple-Choice Questions},
  author  = {Li, Hai and Xing, Wanli and Li, Chenglu and Zhu, Wangda and
             Woodhead, Simon},
  journal = {Journal of Learning Analytics},
  volume  = {12}, number = {1}, pages = {322--337}, year = {2025},
  doi     = {10.18608/jla.2025.8557}
}
```

- **An et al., AAAI '22** — DP-MTL multi-task KT + option tracing.

```bibtex
@inproceedings{an2022dpmtl,
  title     = {No Task Left Behind: Multi-Task Learning of Knowledge Tracing
               and Option Tracing for Better Student Assessment},
  author    = {An, Suyeong and Kim, Junghoon and Kim, Minsam and
               Park, Juneyoung},
  booktitle = {Proc. AAAI}, volume = {36}, number = {4}, year = {2022},
  doi       = {10.1609/aaai.v36i4.20364}
}
```

- **Scarlatos, Baker & Lan, LAK '25** — LLMKT: LLM does the tracing in
  dialogue data; contrast with a separately frozen predictor plus LLM-authored
  feedback (the current LLM can also receive KT estimates).

```bibtex
@inproceedings{scarlatos2025llmkt,
  title     = {Exploring Knowledge Tracing in Tutor-Student Dialogues using
               {LLMs}},
  author    = {Scarlatos, Alexander and Baker, Ryan S. and Lan, Andrew},
  booktitle = {Proc. 15th Int. Learning Analytics and Knowledge Conf. (LAK)},
  year      = {2025},
  eprint    = {2409.16490},
  archivePrefix = {arXiv}
}
```

- **Uncertainty / honest-calibration citations** — Mitton et al. (selective
  prediction / deferral) and UKT (stochastic embeddings). Useful when
  arguing why uncalibrated estimates stay teacher-private.

```bibtex
@inproceedings{mitton2026defer,
  title     = {Knowing When to Defer: Selective Prediction for Responsible
               Knowledge Tracing},
  author    = {Mitton, Joshua and Bhattacharyya, Prarthana and
               Abboud, Ralph and Woodhead, Simon},
  booktitle = {Proc. Machine Learning Research (PMLR) vol. 339, IRAISE 2026},
  year      = {2026},
  eprint    = {2509.21514},
  archivePrefix = {arXiv}
}

@inproceedings{ukt2025,
  title     = {Uncertainty-aware Knowledge Tracing},
  author    = {TODO verify},
  booktitle = {Proc. AAAI}, volume = {39}, year = {2025},
  doi       = {10.1609/aaai.v39i27.35007}
}
```

## 6. KT-guided practice recommendation

- **{"O}zyurt et al., NeurIPS '25 (ExRec)** — KT + RL exercise recommendation
  with semantic KCs; generalizes to unseen questions.

```bibtex
@inproceedings{ozyurt2025exrec,
  title     = {Personalized Exercise Recommendation with Semantically-Grounded
               Knowledge Tracing},
  author    = {{\"O}zyurt, Yilmazcan and Almaci, Tunaberk and
               Feuerriegel, Stefan and Sachan, Mrinmaya},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2025},
  eprint    = {2507.11060},
  archivePrefix = {arXiv}
}
```

- **Receding-horizon content sequencing, ECC '22** — Background on
  model-based content sequencing and hypothesized challenge fit; it does not
  validate this project's particular 0.40-0.80 band.

```bibtex
@inproceedings{receding2022zpd,
  title     = {A receding-horizon estimation and control framework for the
               content sequencing problem},
  author    = {TODO verify},
  booktitle = {European Control Conference (ECC)}, year = {2022},
  doi       = {10.23919/ECC55457.2022.9838017}
}
```

- **Chung et al.** — masked deep Q-recommender: KT + RL question scheduling
  evaluated with a student simulator.

```bibtex
@misc{chung2021masked,
  title   = {Masked Deep {Q}-Recommender for Effective Question Scheduling},
  author  = {Chung, Keunhyung and Kim, Daehan and Lee, Sangheon and
             Jung, Guik},
  year    = {2021}, eprint = {2112.10125}, archivePrefix = {arXiv}
}
```

## 7. Simulated-student / synthetic evaluation

- **Scarlatos et al., ACL '26** — Finds limitations in the simulated tutoring
  dialogues studied; does not validate this project's scripted response
  patterns as realistic students.

```bibtex
@inproceedings{scarlatos2026simstudents,
  title     = {Simulated Students in Tutoring Dialogues: Substance or
               Illusion?},
  author    = {Scarlatos, Alexander and Lee, Jaewook and Woodhead, Simon and
               Lan, Andrew},
  booktitle = {Proc. ACL}, year = {2026},
  eprint    = {2601.04025}, archivePrefix = {arXiv}
}
```

- Additional simulator leads (verify before citing):
  - **StudentSim** — Microsoft Research personalized student simulators for
    pre-deployment tutor evaluation (blog/paper, 2026).
  - **ParaStudent** — EMNLP '26, aclanthology.org/2026.emnlp-main.2488/ —
    sim2real gap in tutor evaluation.
  - **DAS²** — Meng & Lin, arXiv:2609.12331 — disengagement-aware simulators
    for evaluating LLM tutors.
  - **SEFL** — arXiv:2502.12927 — synthetic teacher-student feedback data.

## 8. Teacher dashboards / provenance

- **Guo et al., VisTA (AVI '24)** — visual analytics so teachers can read ITS
  interaction data + provenance; a precedent for a teacher design study; this
  project has not yet completed an equivalent independent teacher evaluation.

```bibtex
@inproceedings{guo2024vista,
  title     = {Visualizing Intelligent Tutor Interactions for Responsive
               Pedagogy},
  author    = {Guo, Grace and Kumar, Aishwarya Mudgal Sunil and Gupta, Adit
               and Coscia, Adam and MacLellan, Chris and Endert, Alex},
  booktitle = {Proc. ACM Int. Conf. on Advanced Visual Interfaces (AVI)},
  year      = {2024},
  doi       = {10.1145/3656650.3656667}
}
```

- **Aleven et al., Tutti** — real-time teacher dashboard for AI-supported
  problem-solving practice (USU Digital Commons; verify venue).

## 9. Data platform (must cite — ViLLE)

```bibtex
@article{laakso2018ville,
  title   = {{ViLLE} -- collaborative education tool: Designing and utilizing
             an exercise-based learning environment},
  author  = {Laakso, Mikko-Jussi and Kaila, Erkki and Rajala, Teemu},
  journal = {Education and Information Technologies},
  volume  = {23}, pages = {1665--1687}, year = {2018},
  doi     = {10.1007/s10639-017-9659-1}
}

@article{kuikka2016ville,
  title   = {The Effect of the Immediate Feedback by the Collaborative
             Education Tool {ViLLE} on Learning for Business Mathematics in
             Higher Education},
  author  = {Kuikka, Matti and Laakso, Mikko-Jussi and Joshi, Marjo},
  journal = {Journal of Educational Technology Systems},
  volume  = {45}, number = {1}, pages = {34--49}, year = {2016},
  doi     = {10.1177/0047239515625887}
}

@inproceedings{kurvinen2014ville,
  title     = {Automatic assessment and immediate feedback in first grade
               mathematics},
  author    = {Kurvinen, Einari and Lind{\'e}n, Rolf and Rajala, Teemu and
               Kaila, Erkki and Laakso, Mikko-Jussi and Salakoski, Tapio},
  booktitle = {Proc. 14th Koli Calling Int. Conf. on Computing Education
               Research}, year = {2014},
  doi       = {10.1145/2674683.2674685}
}
```

## 10. Also worth checking (lower priority, unverified)

- Teacher-Vetted AI Feedback EFL cross-over study — DOI 10.21590/ijhit.07.04.01
- RAG-CoVe curriculum-grounded feedback — DOI 10.1145/3816713.3818221
- GenAI SRL scaffold reliability — arXiv:2508.05929
- StatusKT / KT-PSP — aclanthology.org/2026.findings-acl.961/
- MEGA Socratic math explanations — arXiv:2507.12079
- Incorrect worked examples middle-school algebra RCT — ERIC ED566951
- "Learning from Learners" HITL tutor evaluation — HEAL @ CHI '26 workshop
