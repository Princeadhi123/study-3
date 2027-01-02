# Stage 2: educator review

Use the separate Streamlit app rather than a page on the assessment website.
The app shows private assessment items, keys, draft feedback and reviewer
judgments. It does not use the assessment service or publish feedback.
This is the end-only v5 instrument with the v7 presentation packet. Do not pool its responses with the earlier
eight-draft HTML pilot or with v1/v2/v3/v4 of the Streamlit study. In particular,
v2 asked for an item choice before showing the KT choice; v3 onward asks for an
informed keep-or-replace judgment after showing it. v4 adds per-card worked
review comparisons, practice-selection judgments, and a one-time content graph
review. v5 extends practice review: every candidate the band policy scored is
shown with its prediction and band status, and reviewers say which item they
would use (keep the selection, use a specific candidate, none, or defer).

## Run locally

From `learning path maths/kt_phase3_feedback`, with Python 3.13 or a compatible
environment:

```sh
python -m pip install -r requirements-educator-study.txt
python educator_study_packet.py
python -m streamlit run educator_study_app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

The build reads the retained Stage 1 replay and captures under `artifacts/`
and writes `artifacts/stage2_educator_packet_v7.json`. The app needs only that
packet, the rubric and the app code, not `.env`, provider credentials,
historical capture files, or model weights. For an approved private transfer,
the recipient can use `STUDY3_EDUCATOR_PACKET` to point at the frozen packet.
The packet is research material containing original item content and keys:
do not add it to Git or open it to public access.

## Share privately with reviewers

Use separate local copies for Antti and Jo. The ready-to-send package is
`artifacts/stage2_educator_reviewer_package_v7.zip`; it contains only:

```text
educator_study_app.py
educator_study_rubric.py
educator_study_store.py
requirements-educator-study.txt
artifacts/stage2_educator_packet_v7.json
REVIEWER_GUIDE.md   (reviewer-facing instructions)
```

Note the zip deliberately ships `REVIEWER_GUIDE.md`, not this document: this
file names the comparison (GPT-5.4-authored versus deterministic) and the
research questions, and handing it to reviewers would prime them to unmask
the drafts instead of judging quality on merit. The reviewer guide uses
neutral framing. Do **not** include `.env`, provider credentials, provider
captures, replay outputs, the response database, exported responses, or Git
internals. Send the package only through an approved private institutional
channel because the packet contains original assessment items and keyed
answers.

On Windows, each reviewer can unpack the copy, open PowerShell in that
folder, and run:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-educator-study.txt
.\.venv\Scripts\python.exe -m streamlit run educator_study_app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

If `py -3.13` is unavailable, another compatible Python 3.10+ installation
can be used for the first command. The reviewer then opens the shown local
address, selects their own name, reviews the cases, and uses **Download
responses JSON**. Return the JSON through the same kind of approved private
channel; do not place it in Git.

Give Antti and Jo separate local copies/instances. Each reviewer selects his
own name in the sidebar. `Antti` and `Jo` put the drafts in opposite orders
on each case. `Prince` is also available for researcher testing and uses the
same starting order as Antti. The selected name identifies a response set;
**it is not a password**.
Do not expose this app publicly or share one unauthenticated server among
reviewers. Use institutional access controls and reviewer isolation if moving
to hosted access. Ask reviewers to work independently, start at tab 01,
complete 01-12 first, then proceed in order as time permits. Each tab opens
the full case without a questionnaire gate. Use the hint and solution
disclosures, rate both drafts, compare the two worked reviews per focus,
judge each practice decision, and say whether you would keep or replace
the KT-selected item for each focus. The final **Graph** tab is completed
once per reviewer, not per case. Press **Save responses and keep
progress** before changing tabs or closing the browser; unsubmitted tab
changes are discarded. To resume, reopen the app and select the same reviewer
name. Partial reviews are legitimate; download the JSON and return it through
an approved private channel.

The SQLite file defaults to `~/.study3-educator/responses.sqlite3` outside
the repository. Use `STUDY3_EDUCATOR_DB` for a separate private database
path. **Do not put raw judgments, notes, reviewer identifiers, response
databases or response exports in Git**, even a private repository. Git is
for the app and versioned protocol. Keep researcher exports in controlled
storage and record the packet ID when analysing them. The packet ID binds the
review representations, source hashes and rubric. Do not regenerate or
change the instrument mid-collection without starting a new version.

## Research questions and instrument coverage

The literature memo (`../RESEARCH_DIRECTION.md`, Step 2) proposed two controlled
comparisons. This review answers narrower versions using the frozen replay,
plus descriptive evidence on the practice-selection pathway and the content
graph:

| Research question | What the app asks | What the evidence supports |
| --- | --- | --- |
| **RQ1. What does the full GPT-5.4-authored end draft add or get wrong compared with deterministic feedback?** | Three ratings per draft: mathematical correctness, evidence and review focus, and teaching usefulness. One A/B preference. Per worked card pair, one comparison of which draft's guiding question, hints and worked steps are more useful, with optional problem flags. | On these cases, where the saved question-first drafts differ in quality and which educators would use, overall and per worked example. This is not a pure estimate of LLM authoring without KT context. |
| **RQ2. Would educators keep the Knowledge Tracing selection or use another worked item?** | One keep-or-replace response per focus, after reading the selected question and the other eligible missed questions with checked solutions and their recorded answers. KT estimate numbers are not shown for worked items. Reviewers can choose none, defer, or leave it unanswered. | Informed acceptance and specific alternatives. Seeing the recommended item can influence the choice, so this is not independent agreement, a calibration check or evidence of learning gains. |
| **RQ3 (descriptive). Is the KT-informed practice selection appropriate?** | Per practice decision: is the focus appropriate for this learner (appropriate, wrong focus, no practice needed, unsure); which item would you use (keep the selection, use a specific candidate, no item fits, defer); and, when an item was selected, does its difficulty fit (about right, too easy, too hard, unsure). Every candidate the policy scored is shown with its predicted chance of a correct answer, whether it falls in the [0.40, 0.80] target band, its keyed answer (highlighted; learners never see it), and its subtopic. Abstentions are shown as deliberate system decisions: every candidate fell outside the band, and reviewers can still choose one or agree. | Educator acceptance of the observed-error-topic plus probability-band practice policy on these cases, including which specific items educators prefer over the band's choice and disagreement with abstentions. Seeing the selection and predictions first means this is informed acceptance, not independent agreement; it is not evidence that practice improves learning or that the band is calibrated. |
| **RQ4 (descriptive). Is the draft content graph valid?** | A one-time module (the graph is identical in all 54 cases): per subtopic, whether the grouped items belong together, with optional flags for misplaced items; plus a sensibility judgment for each proposed support link. | Case-independent educator review of the item-to-subtopic mappings and support links, both of which the graph itself marks as pending educator review. Reviewer agreement does not turn the links into verified prerequisites. |

One optional note per case covers the draft and selection questions; the
graph module has its own optional note. There are no midpoint or workflow
ratings.

Both end drafts are the archived **question-first** previews: same assessment
record, selected examples and practice, with guiding questions and hints
presented before the worked solution. Each card mirrors the main website's
interaction: Think first, progressively disclosed hints, and a separate
solution reveal. The results block is shared above the pair because both
drafts use identical results. Worked-review and practice headings follow the
main website, while author badges and author-specific reveal labels are
omitted to preserve source masking. The full hosted preview includes the
GPT-5.4-authored narrative, steps and scaffolding. Its historical generation
context was not modified to remove KT. Drafts are labelled A/B; style may
still reveal the source. Finnish source prompts, curriculum labels and
quoted prompt fragments are translated for display; the mathematical
content and surrounding pedagogy are not rewritten. Have a Finnish-competent
reviewer confirm the display translation before formal collection.

In RQ2, the historical KT policy ranks eligible incorrect items within the
given subtopic and selects the one with the lowest estimated pre-answer
chance of correctness. The packet also records the earliest eligible
position as provenance, but it is not shown as a separate recommendation.
No alternative draft is shown. When analysing results, report whether the
reviewer kept the KT item or named a different one, with counts for none,
defer and unanswered separately. Distinguish cases with one versus several
eligible items, and explain that the KT choice was visible at rating time.
Do not present a comparison with earliest-eligible as an unbiased
head-to-head test. Neither the KT estimate nor educator approval is a
learner outcome.

In RQ3, practice is selected by the `observed_error_topic_then_explicit_
probability_band_v1` policy: a topic with recorded errors is chosen, then the
practice item whose predicted chance of a correct answer lies in [0.40, 0.80]
closest to the 0.60 midpoint, or no item when none is in band (shown as an
abstention). The practice activity is identical in
both drafts, so it is not part of the authoring contrast. Report focus,
keep-or-replace, and difficulty judgments separately for selections and
abstentions, and treat them as descriptive acceptance of the policy on these
cases. Because reviewers see the system's selection and the predictions,
keep-or-replace measures informed acceptance rather than independent
agreement, exactly as in RQ2.

In RQ4, the graph module binds the review to the same fixed content graph
the cases use. The graph file itself records every item mapping as
`content_mapping_draft_pending_educator_review` and every support link as
`review_status: pending`; this module is that review. Report grouping
verdicts, flagged items, and link judgments per reviewer. Agreement between
two educators is still only expert judgment about a small authored graph,
not validation against learner data.

The tab order is a purposive priority order, not an empirical ranking of
case difficulty. **01-12** are the core cases (boundaries, sibling algebra
subtopics, fractions, divisibility, ties, paired distractors, contrasting
response patterns); **13-30** extend coverage; **31-54** are additional seed
variants. This is the same synthetic suite, not a newly sampled learner
cohort. With two educators, report case-level findings and descriptive
paired results without generalizing to a population.

## Paper language

Stage 1 can end with the selection rationale:

> We froze GPT-5.4 for Stage 2 because it tied the strongest alternatives
> on observed end-feedback coverage and worked-answer agreement on the
> saved replays, and had lower latency and no retries. These checks did not
> establish superiority in independent mathematical problem-solving or
> instructional quality.

Report the Stage 2 educator comparison separately. It contrasts the frozen
GPT-5.4-assisted output with deterministic feedback, not with other LLMs.
Educator evidence may support claims about error types, observed preferences
and revisions on these cases; it cannot show improved learning, that the
graph or KT caused differences, or that the app is ready for learner release.
Worked-example comparisons, KT keep-or-replace judgments, practice-selection
judgments and the graph review are descriptive educator evidence on frozen
synthetic cases; none of them isolate causal effects or measure learning.
