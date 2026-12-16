"""Build the private, end-only Stage 2 packet from the fixed GPT-5.4 replay."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

from educator_study_rubric import PROTOCOL


HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE / "artifacts" / "recovery_runtime_20261024" / "live_runtime"
DEFAULT_PACKET = HERE / "artifacts" / "stage2_educator_packet_v7.json"
DEFAULT_POOL = HERE / "artifacts" / "recovery_runtime_20261024" / "practice_pool_v2_private.json"
DEFAULT_CONTENT_GRAPH = (HERE / "artifacts" / "recovery_runtime_20261024"
                         / "content_graph_v3" / "content_graph_private.json")
RUN_ID = "96df0bc7be83b83e80cba813de2c9a37"
BANK_SHA256 = "de82d23afcc65bedab4e8f17975b4cbf04828bcc8cca7e76f745612e240d6778"
MODEL = "openai-gpt-5.4"

# Purposive first pass: floor/ceiling, closely related algebra, fractions,
# ties, paired distractors, reversed halves, declining pattern and divisibility.
CORE = (
    "all_correct", "all_incorrect", "errors_in_combine_like_terms",
    "errors_in_retain_unlike_terms", "weak_fractions_s11", "tied_weakest",
    "wrong_option_1", "wrong_option_2", "second_half_strong",
    "first_half_strong", "fatigue_s11", "only_skill_8aaddb61bde0_weak",
)
SIMULATIONS = {
    "stable_strong": "Synthetic pattern A",
    "stable_weak": "Synthetic pattern B",
    "guessing": "Synthetic pattern C",
    "learning": "Synthetic pattern D",
    "fatigue": "Synthetic pattern E",
    "weak_fractions": "Synthetic pattern F",
}

LABELS = {
    "Prosenttilaskuja": "Percentages",
    "Jaollisuus, tekij\u00e4t, alkuluvut": "Divisibility, factors and primes",
    "Samanmuotoisten termien yhdist\u00e4minen": "Combining like terms",
    "Murtolukujen kerto- ja jakolasku": "Fraction multiplication and division",
}
# Match the main app's topic descriptions for this frozen assessment bank.
TOPIC_DESCRIPTIONS = {
    "Percentages": "Working with percentages and amounts",
    "Divisibility, factors and primes": "Number factors, divisibility and prime numbers",
    "Combining like terms": "Simplifying algebraic expressions by combining matching terms",
    "Fraction multiplication and division": "Multiplying and dividing fractions",
}
DRAGON_FI = (
    "Norjalaiset lohik\u00e4\u00e4rmeet harrastavat silmukoiden tekemist\u00e4 ilmassa. "
    "Nuoremmat lohik\u00e4\u00e4rmeet osaavat tehd\u00e4 per\u00e4kk\u00e4isi\u00e4 silmukoita "
    "luonnollisesti vanhempia enemm\u00e4n. Suurin per\u00e4kk\u00e4isten silmukoiden "
    "m\u00e4\u00e4r\u00e4 on 28. Vanhimmat lohik\u00e4\u00e4rmeet tekev\u00e4t silmukoita "
    "parhaimmillaan vain nelj\u00e4sosan parhaasta tuloksesta. Kuinka monta silmukkaa "
    "vanhat lohik\u00e4\u00e4rmeet tekev\u00e4t per\u00e4kk\u00e4in parhaimmillaan?"
)
DRAGON_EN = (
    "Norwegian dragons practise making loops in the air. Younger dragons can naturally make "
    "more consecutive loops than older dragons. The highest number of consecutive loops is 28. "
    "At their best, the oldest dragons make only one quarter of that record. What is the "
    "greatest number of consecutive loops the old dragons can make?"
)


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    packed = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(packed.encode("utf-8")).hexdigest()


def label_text(text):
    for finnish, english in LABELS.items():
        text = text.replace(finnish, english)
    return text


def draft_text(text):
    # Translate quoted fragments of the source item, not the reasoning around them.
    return (label_text(text).replace(DRAGON_FI, DRAGON_EN)
            .replace("on jaollinen luvulla", "is divisible by")
            .replace("jaollinen luvulla", "divisible by")
            .replace("jaollinen", "divisible")
            .replace("luvusta", "of")
            .replace("Sievenn\u00e4 lauseke:", "Simplify the expression:")
            .replace("Sievenn\u00e4", "Simplify")
            .replace("Alkuluku?", "Which is a prime number?"))


def normalize_item_text(text):
    text = (str(text).replace("\\r\\n", " ").replace("\\r", " ")
            .replace("\\n", " ").replace("\u2044", "/"))
    return re.sub(r"\s+", " ", text).strip()


def option_text(text):
    return re.sub(r"(\d),(\d)", r"\1.\2", normalize_item_text(text)).replace("\u20ac", "EUR")


def item_text(text):
    text = normalize_item_text(text)
    if text == DRAGON_FI:
        return DRAGON_EN
    if text == "Alkuluku?":
        return "Which is a prime number?"
    if match := re.fullmatch(r"(\d+) % luvusta (\d+)", text):
        return f"What is {match[1]}% of {match[2]}?"
    if match := re.fullmatch(r"(\d+) on jaollinen luvulla\.\.\.", text):
        return f"{match[1]} is divisible by\u2026"
    for prefix in ("Sievenn\u00e4 lauseke:", "Sievenna lauseke:"):
        if text.startswith(prefix):
            return f"Simplify: {text[len(prefix):].strip()}"
    for prefix in ("Sievenn\u00e4", "Sievenna"):
        if text.startswith(prefix):
            return f"Simplify: {text[len(prefix):].strip()}"
    if re.fullmatch(r"[\d\s/\u2044\u00b7\u2212+*-]+", text):
        return text
    raise ValueError(f"Unreviewed item translation: {text!r}")


def ordered_cases(cases):
    by_name = {case["name"]: case for case in cases}
    ensure(len(cases) == len(by_name) == 54, "Expected 54 distinct scenarios")
    rest = [case for case in cases if case["name"] not in CORE]
    expanded = [case for case in rest if not re.search(r"_s\d+$", case["name"])
                or case["name"].endswith("_s11")]
    repeated = [case for case in rest if case not in expanded]
    return ([(by_name[name], "Core review") for name in CORE]
            + [(case, "Extended coverage") for case in expanded]
            + [(case, "Additional pattern variants") for case in repeated])


def case_label(case):
    if match := re.fullmatch(r"(.+)_s(11|23|37|41|53)", case["name"]):
        variant = ("11", "23", "37", "41", "53").index(match[2]) + 1
        return f"{SIMULATIONS[match[1]]} - Variant {variant}"
    return label_text(case["display_name"])


def capture(root, execution, session_id, stage):
    record = read(root / "provider_captures" / execution["capture_file"])
    ensure(execution["metadata"]["model_version"] == MODEL
           and record["request"]["body"]["model"] == MODEL and record["ok"]
           and record["call_context"] == {"session_id": session_id, "replay_id": RUN_ID},
           f"Capture binding failed for {stage}")
    return record["reply"]


def response(row, labels):
    options = [option_text(option) for option in row["options"]]
    return {
        "position": row["position"], "prompt": item_text(row["text"]), "options": options,
        "selected": options[row["selected_index"]], "correct_answer": options[row["answer_index"]],
        "correct": row["correct"], "topic": labels[row["skill_id"]], "subtopic": row["subtopic_name"],
    }


def evidence_groups(groups, rows, key, name_key):
    view = []
    for group in groups:
        matched = [row for row in rows if row[key] == group[key]]
        ensure((sum(row["correct"] for row in matched), len(matched)) ==
               (group["correct"], group["out_of"]), "Group counts disagree with responses")
        view.append({"label": label_text(group[name_key]),
                     "correct": group["correct"], "out_of": group["out_of"]})
    return view


def practice_heading(topic, concept, relationship_kind):
    if relationship_kind == "same_topic_different_content":
        return f"Related practice \u2014 {concept or topic or 'related content'}"
    if relationship_kind == "different_content":
        return f"Separate practice \u2014 {concept or 'other content'}"
    return f"Practice for {topic}" if topic else "Practice activity"


def _project_card(card, responses):
    row, view = responses[card["question_id"]]
    card_options = [option_text(option) for option in card["options"]]
    ensure(not view["correct"] and option_text(card["correct_answer"]) == view["correct_answer"]
           and option_text(card["selected_answer"]) == view["selected"]
           and card["prompt"] == row["text"] and card_options == view["options"],
           "Worked example disagrees with assessment record")
    title = label_text(card.get("title") or "Worked review example")
    subtopic = label_text(card.get("for_subtopic_name") or "")
    heading = f"{title} \u2014 {subtopic}" if subtopic else title
    return {"heading": heading,
            **{k: view[k] for k in ("position", "prompt", "options", "selected",
                                   "correct_answer")},
            **{k: [draft_text(text) for text in card[k]] if isinstance(card[k], list)
                   else draft_text(card[k]) for k in ("steps", "socratic_prompt", "progressive_hints",
                                                    "reasoning_question", "option_contrast", "status")}}


def _project_practice(activity):
    question = activity.get("question")
    topic = label_text(activity.get("topic_label") or "")
    concept = label_text((question or {}).get("concept_name") or "")
    relationship = activity.get("relationship") or {}
    return {
        "heading": practice_heading(topic, concept, relationship.get("kind")),
        "skill": label_text((question or {}).get("skill_name") or ""),
        "topic": topic,
        "status": activity["status"], "message": label_text(activity["message"]),
        "instruction": label_text(activity.get("instruction") or ""),
        "relationship": label_text(relationship.get("message", "")),
        "prompt": item_text(question["text"]) if question else "",
        "options": [option_text(option) for option in question["options"]] if question else [],
    }


def project_preview(preview, responses):
    activities = preview.get("practice_activities", []) or (
        [preview["practice"]] if "practice" in preview else []
    )
    return {
        "sections": [{"title": draft_text(s["title"]), "text": draft_text(s["text"])}
                     for s in preview["sections"]],
        "cards": [_project_card(card, responses) for card in preview.get("review_examples", [])],
        "practice": [_project_practice(activity) for activity in activities],
    }


def _end_pair(root, detail, evidence, total, responses, sid):
    delivery = detail["feedback_delivery"]
    baseline, hosted = (delivery[k] for k in ("deterministic_preview", "preview"))
    ensure(delivery["status"] == "awaiting_teacher_review"
           and delivery["preview_source"] == "injected_generator_full_sections"
           and all(p["total"] == total and p["review_presentation_version"] ==
                   "question_first_full_feedback_v2" for p in (baseline, hosted))
           and all(evidence["total"][key] == count for key, count in total.items())
           and digest(hosted) == delivery["preview_sha256"],
           "End preview is missing, altered or mismatched")
    raw = capture(root, detail["provider_job"]["executions"]["student"]["generator"], sid, "end")
    examples = {c["question_id"]: c for c in raw["worked_reviews"]}
    ids = [c["question_id"] for c in hosted["review_examples"]]
    ensure(ids == [c["question_id"] for c in baseline["review_examples"]]
           and len(ids) == len(set(ids)) == len(raw["worked_reviews"]) and set(ids) == set(examples),
           "End drafts do not use the same worked examples")
    for section in hosted["sections"]:
        source_text = raw["sections"][section["kind"]]
        displayed = section["text"]
        ensure(displayed == source_text or (section["kind"] == "review_focus"
               and displayed == source_text + "\n\nThese results describe answers on this assessment, "
               "not overall mastery. The suggested review step is a draft, not a diagnosis."),
               "Saved end wording does not match accepted capture plus fixed application caveat")
    for base_card, hosted_card in zip(baseline["review_examples"], hosted["review_examples"]):
        ensure(base_card["explanation_source"] == "application"
               and hosted_card["explanation_source"] == "provider"
               and base_card["steps"] == hosted_card["checked_steps"]
               and all(hosted_card[key] == examples[hosted_card["question_id"]][key] for key in
                       ("steps", "socratic_prompt", "progressive_hints", "reasoning_question")),
               "Worked explanation source mismatch")
    end_pair = {"deterministic": project_preview(baseline, responses),
                "hosted": project_preview(hosted, responses)}
    ensure(end_pair["deterministic"]["practice"] == end_pair["hosted"]["practice"],
           "The end practice activities differ")
    return end_pair, baseline, hosted, ids


def _raw_activities(preview):
    return preview.get("practice_activities", []) or (
        [preview["practice"]] if "practice" in preview else [])


def pool_candidate(row, by_id, inband, selected_qid, subtopic_labels):
    """Educator view of one practice candidate the system scored."""
    question = by_id[row["question_id"]]
    return {
        "question_id": row["question_id"],
        "prompt": item_text(question["text"]),
        "options": [option_text(option) for option in question["options"]],
        "key_answer": option_text(question["options"][question["answer_index"]]),
        "estimate": row["p_correct"],
        "in_band": row["question_id"] in inband,
        "selected": row["question_id"] == selected_qid,
        "subtopic": subtopic_labels.get(row["question_id"], ""),
    }


def annotate_practice(end_pair, hosted, contexts, pool, recommendation, subtopic_labels):
    """Bind each practice entry to its selection context, keyed answer and
    the full candidate set the difficulty band was applied to.

    Entries without a selection context (the placeholder in the all-correct
    case) get no id and are excluded from evaluation.
    """
    entries = end_pair["deterministic"]["practice"]
    hosted_entries = end_pair["hosted"]["practice"]
    raw = _raw_activities(hosted)
    ensure(len(raw) == len(entries) == len(hosted_entries), "Practice projection count mismatch")
    ensure(len(entries) - len(contexts) in (0, 1), "Practice entries do not align with selection contexts")
    by_id = {question["question_id"]: question for question in pool["questions"]}
    pool_sha = digest(pool)
    seen = set()
    for index, entry in enumerate(entries):
        if index >= len(contexts):
            ensure(not entry.get("prompt"), "Uncontextualised practice entry must be empty")
            continue
        context = contexts[index]
        candidate = context["candidate_id"]
        inner = context["context"]
        ensure(candidate not in seen
               and inner["status"] == entry["status"] == raw[index]["status"],
               "Practice context disagrees with the displayed activity")
        seen.add(candidate)
        key_answer = ""
        if inner["status"] == "selected":
            ensure(inner["pool_sha256"] == pool_sha, "Practice item comes from a different pool")
            question = by_id.get(inner.get("selected_question_id"))
            raw_question = raw[index].get("question") or {}
            ensure(question is not None and raw_question
                   and normalize_item_text(question["text"]) == normalize_item_text(raw_question.get("text", ""))
                   and [normalize_item_text(o) for o in question["options"]] ==
                       [normalize_item_text(o) for o in raw_question.get("options", [])],
                   "Practice item does not match the keyed private pool")
            key_answer = option_text(question["options"][question["answer_index"]])
        inverse = {subtopic: skill for skill, subtopic in
                   (recommendation.get("review_subtopic_ids") or {}).items()}
        subtopic_id = candidate[len("review_"):] if candidate.startswith("review_") else None
        skill = inverse.get(subtopic_id)
        predictions = recommendation.get("candidate_predictions") or []
        if skill is None and inner.get("selected_question_id"):
            row = next((c for c in predictions
                        if c["question_id"] == inner["selected_question_id"]), None)
            skill = row["skill_id"] if row else None
        ensure(skill is not None, f"Cannot link practice entry {candidate} to its review skill")
        selected_qid = inner.get("selected_question_id") if inner["status"] == "selected" else None
        inband = set(recommendation.get("in_band_question_ids") or [])
        rows = sorted((c for c in predictions if c["skill_id"] == skill),
                      key=lambda c: (-c["p_correct"], c["question_id"]))
        ensure(all(c["question_id"] in by_id for c in rows),
               "Practice candidate missing from the keyed pool")
        if selected_qid is not None:
            chosen = [c for c in rows if c["question_id"] == selected_qid]
            ensure(len(chosen) == 1 and selected_qid in inband,
                   "Selected practice item is not an in-band candidate")
        candidates = [pool_candidate(c, by_id, inband, selected_qid, subtopic_labels)
                      for c in rows]
        for target in (entry, hosted_entries[index]):
            target["id"] = candidate
            if key_answer:
                target["key_answer"] = key_answer
            target["candidates"] = candidates


def build_graph_review(content_graph, case):
    """One-time reviewer module: the fixed item groupings and support links."""
    nodes = {node["id"]: node for node in content_graph["nodes"]}
    by_position = {row["position"]: row for row in case["responses"]}
    groups = []
    for mapping in case["graph"]:
        rows = [by_position[position] for position in sorted(mapping["positions"])]
        groups.append({
            "topic": mapping["topic"], "subtopic": mapping["subtopic"],
            "subtopic_id": mapping["subtopic_id"],
            "items": [{"position": row["position"], "prompt": row["prompt"],
                       "options": row["options"], "correct_answer": row["correct_answer"]}
                      for row in rows],
        })
    links = []
    for annotation in content_graph.get("pedagogical_annotations") or []:
        if annotation.get("kind") != "proposed_support_link":
            continue
        source, target = annotation.get("source"), annotation.get("target")
        ensure(source in nodes and target in nodes and annotation.get("rationale")
               and annotation.get("review_status") == "pending",
               "Unexpected support-link annotation")
        links.append({"id": annotation["id"], "source": source, "target": target,
                      "source_label": label_text(nodes[source]["label"]),
                      "target_label": label_text(nodes[target]["label"]),
                      "rationale": annotation["rationale"]})
    ensure(len(groups) == 7 and len(links) == 7, "Unexpected graph review content")
    return {"groups": groups, "links": links}


def _kt_view(end, delivery, ids, responses):
    trace = end["worked_example_selection"]
    ensure(trace["score_source"] == "historical_pre_answer_trace" and not trace["overrides"]
           and len(trace["probabilities"]) == 40, "Unexpected KT trace")
    kt = []
    ensure([c["selected_question_id"] for c in delivery["worked_example_choices"]] == ids,
           "KT review does not match the displayed examples")
    for choice in delivery["worked_example_choices"]:
        picked, _ = responses[choice["selected_question_id"]]
        candidates = []
        for candidate in choice["candidates"]:
            row, _ = responses[candidate["question_id"]]
            pos = row["position"]
            probability = candidate["p_correct_before_answer"]
            ensure(row["subtopic_id"] == picked["subtopic_id"] and not row["correct"]
                   and pos == candidate["position"] and probability == trace["probabilities"][pos - 1],
                   "KT candidate disagrees with trace or response record")
            if candidate["checked_solution_available"]:
                candidates.append({"position": pos, "probability": probability})
        selected = next(c for c in candidates if c["position"] == picked["position"])
        ensure(selected["probability"] == min(c["probability"] for c in candidates)
               and choice["source"] == "kt_recommendation", "Selection is not lowest eligible KT estimate")
        kt.append({"id": picked["subtopic_id"], "subtopic": choice["subtopic_name"],
                   "selected_position": picked["position"], "source": choice["source"],
                   "earliest_eligible_position": min(c["position"] for c in candidates),
                   "candidates": candidates})
    return kt


def build_case(root, case, priority, tier, pool, subtopic_labels):
    sid = case["session_id"]
    detail = read(root / "replay_runs" / "results" / f"{sid}.json")
    end = detail["checkpoints"]["end"]
    evidence = end["evidence"]
    ensure(case["status"] == detail["status"] == "complete" and detail["session_id"] == sid
           and detail["replay"]["run_id"] == RUN_ID
           and detail["replay"]["scenario_name"] == case["name"]
           and detail["bank_mode"] == "warm" and evidence["bank_sha256"] == BANK_SHA256
           and evidence["data_origin"] == "synthetic", f"Wrong replay case: {case['name']}")
    rows = detail["question_responses"]
    ensure([r["position"] for r in rows] == list(range(1, 41))
           and len({r["question_id"] for r in rows}) == 40
           and all(r["correct"] == (r["selected_index"] == r["answer_index"]) for r in rows),
           "Invalid assessment records")
    labels = {t["skill_id"]: label_text(t["skill_name"]) for t in evidence["skills"]}
    views = [response(row, labels) for row in rows]
    responses = {r["question_id"]: (r, view) for r, view in zip(rows, views)}
    total = {"correct": sum(r["correct"] for r in rows), "out_of": 40}

    end_pair, baseline, hosted, ids = _end_pair(root, detail, evidence, total, responses, sid)
    annotate_practice(end_pair, hosted, end.get("practice_contexts") or [], pool,
                      end.get("recommendation") or {}, subtopic_labels)

    graph = end["graph"]
    ensure(graph["relation"] == "is_part_of_not_prerequisite", "Unexpected graph relation")
    mapping = []
    for parent in graph["topics"]:
        for child in parent["subtopics"]:
            positions = [r["position"] for r in rows if r["skill_id"] == parent["skill_id"]
                         and r["subtopic_id"] == child["subtopic_id"]]
            mapping.append({"topic": label_text(parent["skill_name"]),
                            "subtopic": child["subtopic_name"],
                            "subtopic_id": child["subtopic_id"], "positions": positions})
    ensure(sorted(p for group in mapping for p in group["positions"]) == list(range(1, 41)),
           "Graph does not cover the assessment exactly once")

    kt = _kt_view(end, detail["feedback_delivery"], ids, responses)
    topics = evidence_groups(evidence["skills"], rows, "skill_id", "skill_name")
    return {
        "id": case["scenario_id"], "priority": priority, "tier": tier, "label": case_label(case),
        "total": total,
        "topics": [{**topic, "description": TOPIC_DESCRIPTIONS[topic["label"]]} for topic in topics],
        "subtopics": evidence_groups(evidence["subtopics"], rows, "subtopic_id", "subtopic_name"),
        "responses": views, "graph": mapping, "kt": kt, "end": end_pair,
        "practice_band": (end.get("recommendation") or {}).get("target_band"),
        "provenance": {"scenario": case["name"], "session_id": sid,
                       "end_hosted_sha256": digest(hosted), "end_deterministic_sha256": digest(baseline)},
    }


def build(root):
    root = root.resolve()
    if sys.platform == "win32":
        root = Path("\\\\?\\" + str(root))
    run = read(root / "replay_runs" / f"{RUN_ID}.json")
    ensure(run["status"] == "complete" and run["id"] == RUN_ID
           and run["bank_mode"] == "warm" and run["provider_mode"] == "hosted"
           and run["feedback_variant"] == "question_first", "Unexpected Stage 1 replay")
    pool = read(DEFAULT_POOL)
    ensure(pool.get("schema") == "phase3_shadow_practice_pool_v1"
           and len(pool.get("questions") or []) == 24
           and all("answer_index" in question for question in pool["questions"]),
           "Unexpected practice pool")
    content_graph = read(DEFAULT_CONTENT_GRAPH)
    ensure(content_graph.get("claim_boundary") ==
           "descriptive_content_map_not_mastery_or_misconception_diagnosis",
           "Unexpected content graph")
    node_labels = {node["id"]: label_text(node["label"]) for node in content_graph["nodes"]}
    subtopic_labels = {edge["source"]: node_labels.get(edge["target"], "")
                       for edge in content_graph.get("content_edges") or []
                       if edge.get("relation") == "assesses"}
    ensure(all(question["question_id"] in subtopic_labels
               for question in pool["questions"]),
           "Practice pool items missing from the content graph")
    cases = [build_case(root, case, i, tier, pool, subtopic_labels)
             for i, (case, tier) in enumerate(ordered_cases(run["cases"]), 1)]
    ensure(len({case["id"] for case in cases}) == 54, "Duplicate scenario identifiers")
    ensure(all(case["graph"] == cases[0]["graph"] for case in cases),
           "Graph review module must be identical across cases")
    by_position = defaultdict(set)
    for case in cases:
        for response_row in case["responses"]:
            by_position[response_row["position"]].add(digest({
                key: response_row[key] for key in ("prompt", "options", "correct_answer", "topic", "subtopic")
            }))
    ensure(all(len(items) == 1 for items in by_position.values()), "Replay cases use different banks")
    packet = {
        "protocol": PROTOCOL, "run_id": RUN_ID, "model": MODEL, "bank_sha256": BANK_SHA256,
        "rubric_sha256": hashlib.sha256((HERE / "educator_study_rubric.py").read_text(
            encoding="utf-8").encode("utf-8")).hexdigest(),
        "graph_review": build_graph_review(content_graph, cases[0]),
        "cases": cases,
    }
    return {"packet_id": digest(packet), **packet}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_PACKET)
    args = parser.parse_args()
    packet = build(args.root)
    with args.output.open("w", encoding="utf-8") as output:
        json.dump(packet, output, ensure_ascii=True, indent=2)
        output.write("\n")
    print(f"Built {len(packet['cases'])} cases ({packet['packet_id']}) at {args.output}")


if __name__ == "__main__":
    main()
