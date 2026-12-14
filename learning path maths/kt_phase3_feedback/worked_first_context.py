"""Allow-listed evidence for the worked-first narrative provider."""
import copy
import math

from feedback_language import (
    END_REPORTING_INSTRUCTIONS, PLAIN_LANGUAGE_INSTRUCTIONS,
    PRACTICE_STATUS_INSTRUCTIONS, SECTION_OUTPUT_INSTRUCTIONS,
    WORKED_REVIEW_FIELDS)
from research_content_descriptions import MATHEMATICAL_TASKS

CONTEXT_VERSION = "worked_first_assessment_research_context_v2"
SCHEMA = "phase3_worked_first_feedback_generation_v1"
PROMPT_VERSION = "aitta_worked_first_evidence_author_v14"
WF_MAX_TOKENS = 5120
KT_BOUNDARY = (
    "Experimental pre-answer predictions, not post-assessment mastery, "
    "a diagnosis, a cause of an error, or evidence of learning gains. "
    "Observed scored answers take precedence. Probability lists follow "
    "the original assessment answer order: midpoint covers positions "
    "one through twenty; end covers positions one through forty.")
GRAPH_RELATION = "is_part_of_not_prerequisite"

INSTRUCTIONS = (
    "Draft mathematics feedback for educator review. Address the learner. "
    "Use scored answers first. KT is a pre-answer prediction: use it only "
    "when consistent with scores; never show probabilities. Graph links "
    "are not prerequisites; mathematical_task describes the item, not the "
    "learner. Do not claim approval. "
    "Return exactly candidate_id (copy selected_candidate.candidate_id), "
    "sections, and worked_reviews (one entry per supplied review_example, "
    "or [] if none)."
    + SECTION_OUTPUT_INSTRUCTIONS
    + PLAIN_LANGUAGE_INSTRUCTIONS
    + END_REPORTING_INSTRUCTIONS
    + PRACTICE_STATUS_INSTRUCTIONS
    + " For each worked_review: " + WORKED_REVIEW_FIELDS)


def _assessment_projection(evidence, assessment_context):
    from assessment_worked_review import _rebuild_evidence
    from evidence_feedback import validate_evidence
    safe = validate_evidence(evidence)
    if safe["checkpoint"] != "end" or _rebuild_evidence(assessment_context) != safe:
        raise ValueError("worked-first context must reproduce end evidence")
    leaves = {}
    topics = []
    for topic in assessment_context["taxonomy"]["topics"]:
        children = []
        for leaf in topic["subtopics"]:
            children.append({"subtopic_id": leaf["id"],
                             "subtopic_name": leaf["name"],
                             "mathematical_task":
                                 MATHEMATICAL_TASKS.get(leaf["id"])})
            for qid in leaf["question_ids"]:
                leaves[qid] = (leaf["id"], leaf["name"])
        topics.append({"skill_id": topic["skill_id"],
                       "skill_name": topic["skill_name"],
                       "subtopics": children})
    records = []
    for position, (question, response) in enumerate(zip(
            assessment_context["bank"]["questions"],
            assessment_context["responses"]), 1):
        leaf_id, leaf_name = leaves[question["question_id"]]
        options = question["options"]
        records.append({
            "position": position, "skill_id": question["skill_id"],
            "subtopic_id": leaf_id, "subtopic_name": leaf_name,
            "question": question["text"], "options": copy.deepcopy(options),
            "selected_answer": options[response["selected_index"]],
            "correct_answer": options[question["answer_index"]],
            "correct": response["selected_index"] == question["answer_index"]})
    return {"version": CONTEXT_VERSION, "assessment_records": records,
            "concept_graph": {"relation": GRAPH_RELATION, "topics": topics}}


def _validate_model_projection(context):
    if (not isinstance(context, dict)
            or set(context) != {"interpretation", "checkpoints"}
            or context["interpretation"] != KT_BOUNDARY
            or not isinstance(context["checkpoints"], dict)
            or set(context["checkpoints"]) != {"midpoint", "end"}):
        raise ValueError("invalid worked-first model context")
    for checkpoint, count in (("midpoint", 20), ("end", 40)):
        block = context["checkpoints"][checkpoint]
        if not isinstance(block, dict):
            raise ValueError("invalid model checkpoint")
        if block == {"status": "unavailable"}:
            continue
        if (set(block) != {"status", "answer_count", "pre_answer_probabilities"}
                or block["status"] != "available"
                or type(block["answer_count"]) is not int
                or block["answer_count"] != count):
            raise ValueError("invalid model checkpoint alignment")
        probabilities = block["pre_answer_probabilities"]
        if (not isinstance(probabilities, list) or len(probabilities) != count
                or any(type(p) not in (int, float) or not math.isfinite(p)
                       or not 0 <= p <= 1 for p in probabilities)):
            raise ValueError("invalid pre-answer probabilities")
    return copy.deepcopy(context)


def _model_projection(diagnostic_blocks):
    projected = {}
    for checkpoint, count in (("midpoint", 20), ("end", 40)):
        block = (diagnostic_blocks or {}).get(checkpoint) or {}
        job = block.get("diagnostics_job") or {}
        if job.get("status") == "pending":
            raise ValueError("worked-first diagnostics are not terminal")
        result = block.get("diagnostics") or {}
        if job.get("status") != "ready" or result.get("status") != "ready":
            projected[checkpoint] = {"status": "unavailable"}
            continue
        if (result.get("checkpoint") != checkpoint
                or type(result.get("answer_count")) is not int
                or result["answer_count"] != count):
            raise ValueError("diagnostics checkpoint does not match context")
        probabilities = (result.get("kt") or {}).get(
            "p_correct_before_each_answer")
        projected[checkpoint] = {
            "status": "available", "answer_count": count,
            "pre_answer_probabilities": copy.deepcopy(probabilities)}
    return _validate_model_projection({
        "interpretation": KT_BOUNDARY, "checkpoints": projected})


def build_worked_first_context(evidence, assessment_context,
                               diagnostic_blocks=None):
    context = _assessment_projection(evidence, assessment_context)
    context["model_context"] = _model_projection(diagnostic_blocks)
    return context


def validate_worked_first_context(context, evidence, assessment_context):
    if (not isinstance(context, dict)
            or set(context) != {"version", "assessment_records",
                                "concept_graph", "model_context"}):
        raise ValueError("invalid worked-first context fields")
    expected = _assessment_projection(evidence, assessment_context)
    if any(context[key] != value for key, value in expected.items()):
        raise ValueError("worked-first assessment context was altered")
    expected["model_context"] = _validate_model_projection(
        context["model_context"])
    return expected
