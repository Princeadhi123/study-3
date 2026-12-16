"""Versioned educator instrument. Keep interpretation separate from raw answers."""

from dataclasses import dataclass


PROTOCOL = "study3-stage2-educator-v5"
GRAPH_CASE_ID = "__graph__"

INTRO = (
    "Start with cases 01-12, then continue in order if time permits. These are scripted responses, "
    "not real learners. Save each case; partial reviews are welcome.",
    "Compare both end-of-assessment drafts against the same response record. Use Show hint and "
    "Reveal answer and worked steps to review the question-first experience.",
    "For each review focus, read the worked item selected using Knowledge Tracing and the eligible "
    "alternatives. Say whether you would keep that item or use a different one.",
    "Judge each proposed practice activity: whether the focus is right for this learner, which of "
    "the candidate items you would use, and when an item was selected, whether its difficulty fits. "
    "Sometimes the system deliberately selects no practice; say whether you agree or would use one "
    "of the candidates anyway.",
    "The Graph tab is completed once, not per case: check whether the grouped items belong under "
    "their subtopics and whether the proposed support links make pedagogical sense.",
    "The draft sources are hidden and their positions alternate. Rate each on its own merits before "
    "choosing between them. Do not reward length. Flag any doubtful translation or keyed answer separately.",
)

SECTION_TEXT = {
    "end": "Both drafts use the same question-first format: a guiding question and hints before the "
           "worked solution. Use the assessment record to check the drafts. If there are several worked "
           "items, rate the most consequential issue.",
    "pair": "After rating both drafts, compare what you would actually give to this learner. "
            "A tie is valid; do not choose a winner if neither draft is usable.",
    "card": "For each review focus, compare the two worked reviews of the same item: the guiding "
            "question, the hints, and the worked steps as a whole. Flag specific problems only when "
            "you notice them; leave the flags empty when both are acceptable.",
    "practice": "Practice is selected by the system from observed-error topics using the Knowledge "
                "Tracing target band: it picks the candidate whose predicted chance of a correct answer "
                "lies in [0.40, 0.80], closest to the 0.60 midpoint. The prediction is item-specific, not "
                "a mastery score. Candidates outside the band are shown for comparison. Judge whether the "
                "focus is right for this learner, which item you would use, and where an item was selected, "
                "whether its difficulty fits. When no item was selected, every candidate fell outside the "
                "band: say whether you agree with withholding practice or would use one anyway.",
    "kt": "For each focus, would you keep the system's item or use another? The system picked "
          "the eligible missed item with the lowest Knowledge Tracing estimate: the predicted "
          "chance of a correct answer before the learner answered it, not a mastery score. "
          "Only items with a checked solution are listed. The recorded response does not reveal the learner's reasoning.",
    "graph": "The content graph is identical in every case, so it is reviewed once here. For each "
             "subtopic, decide whether the items grouped under it assess the same skill, and flag any "
             "item that does not belong. Then judge each proposed support link: these links are draft "
             "pedagogical relations, not verified prerequisites, and are not yet used for routing.",
}

NOTE_LABEL = (
    "Optional note: What drove your draft preference or worked-item choice? If you spotted an error, "
    "name Draft A/B and the item or section."
)
GRAPH_NOTE_LABEL = (
    "Optional note on the graph: misgrouped items, missing or implausible relations, or doubtful labels."
)
KT_NONE_LABEL = "I would not use any of these items"
PRACTICE_NONE_LABEL = "No practice item fits this learner now"
KT_DEFER_LABEL = "I need more evidence to choose"


@dataclass(frozen=True)
class Field:
    id: str
    label: str
    help: str
    options: tuple[tuple[str, str], ...] = ()


JUDGMENT = (
    ("usable", "Usable as written"),
    ("minor", "Minor revision"),
    ("major", "Substantive revision"),
    ("unsure", "Unsure"),
)
NA = (("na", "Not applicable"),)
END_FIELDS = (
    Field("math", "Mathematical correctness", "Check intermediate methods, signs, units, notation, "
          "and accept equivalent answers. Major: method or result is invalid. Minor: notation is imprecise "
          "without changing the method. Not applicable only if the draft makes no mathematical claim.", JUDGMENT + NA),
    Field("grounding", "Evidence and review focus", "Do scores and topic or item claims match the "
          "record? Is the priority supported without assuming a misconception or mastery?", JUDGMENT),
    Field("action", "Teaching usefulness", "Is it clear why the method works and what to do next? "
          "Consider whether the guiding question and hints support thinking before revealing the answer, "
          "and whether any practice fits the review focus.", JUDGMENT),
)

PAIR_FIELDS = (
    Field("preference", "Which draft would you rather use after normal teacher review?",
          "Choose based on instructional value and the revisions it would need.",
          (("a", "Draft A"), ("b", "Draft B"), ("tie", "About equal and usable"),
           ("neither", "Neither"), ("unsure", "Unsure"))),
)

CARD_PREF_OPTIONS = (
    ("a", "Draft A"), ("b", "Draft B"), ("tie", "About equal"),
    ("neither", "Neither is useful"), ("unsure", "Unsure"),
)
CARD_FLAG_OPTIONS = (
    ("err_a", "Mathematical error in Draft A"),
    ("err_b", "Mathematical error in Draft B"),
    ("hint_a", "Draft A hints reveal too much or too little"),
    ("hint_b", "Draft B hints reveal too much or too little"),
    ("steps_a", "Draft A worked steps unclear or poorly sequenced"),
    ("steps_b", "Draft B worked steps unclear or poorly sequenced"),
)

PRACTICE_FOCUS_OPTIONS = (
    ("appropriate", "Appropriate practice focus for this learner"),
    ("wrong_focus", "Practice would help, but on a different focus"),
    ("no_practice", "No practice needed beyond review"),
    ("unsure", "Unsure"),
)
PRACTICE_DIFFICULTY_OPTIONS = (
    ("right", "About right for this learner"),
    ("easy", "Too easy"),
    ("hard", "Too hard"),
    ("unsure", "Unsure"),
)

GRAPH_GROUP_OPTIONS = (
    ("coherent", "Items belong together under this subtopic"),
    ("mostly", "Mostly coherent, minor exceptions"),
    ("incoherent", "Grouping does not hold"),
    ("unsure", "Unsure"),
)
GRAPH_LINK_OPTIONS = (
    ("sensible", "Pedagogically sensible"),
    ("not_sensible", "Not sensible"),
    ("unsure", "Unsure"),
)


def _fields(prefix, fields):
    return {f"{prefix}.{field.id}": field.options for field in fields}


ANSWER_OPTIONS = {
    **_fields("end.a", END_FIELDS), **_fields("end.b", END_FIELDS),
    **_fields("pair", PAIR_FIELDS), "note": (),
}
CORE_KEYS = {
    f"end.{side}.{field.id}" for side in ("a", "b") for field in END_FIELDS
} | {"pair.preference"}


def kt_choice_key(entry):
    return f"kt.choice.{entry['id']}"


def card_pref_key(position):
    return f"card.pref.{position}"


def card_flags_key(position):
    return f"card.flags.{position}"


def practice_focus_key(entry):
    return f"practice.focus.{entry['id']}"


def practice_difficulty_key(entry):
    return f"practice.difficulty.{entry['id']}"


def practice_pick_key(entry):
    return f"practice.pick.{entry['id']}"


def practice_pick_options(entry):
    """Valid keep-or-replace answers for one practice entry."""
    candidates = entry.get("candidates") or []
    if not candidates:
        return set()
    options = {"none", "defer"}
    if any(candidate.get("selected") for candidate in candidates):
        options.add("keep")
    options |= {f"use_{index}" for index, candidate in enumerate(candidates)
                if not candidate.get("selected")}
    return options


def graph_group_key(group):
    return f"graph.group.{group['subtopic_id']}"


def graph_flag_key(group):
    return f"graph.flag.{group['subtopic_id']}"


def graph_link_key(link):
    return f"graph.link.{link['id']}"


GRAPH_NOTE_KEY = "graph.note"


def evaluated_practice_entries(case):
    """Practice entries educators can judge: those tied to a review focus."""
    return [entry for entry in case["end"]["deterministic"].get("practice") or []
            if entry.get("id")]


def card_positions(case):
    return [card["position"] for card in case["end"]["deterministic"].get("cards") or []]


def _check_choice(key, value, valid):
    if not isinstance(value, str) or value not in valid:
        raise ValueError(f"Invalid response for {key}")


def _check_flags(key, value, valid, maximum):
    if not isinstance(value, list) or len(value) > maximum or len(set(value)) != len(value):
        raise ValueError(f"Invalid flags for {key}")
    if any(not isinstance(item, str) or item not in valid for item in value):
        raise ValueError(f"Invalid flags for {key}")


def validate_answers(answers, case):
    """Validate per-case answers against the v5 instrument."""
    dynamic = {}
    flags = {}
    for entry in case["kt"]:
        dynamic[kt_choice_key(entry)] = (
            {"none", "defer"} | {str(candidate["position"]) for candidate in entry["candidates"]})
    for position in card_positions(case):
        dynamic[card_pref_key(position)] = {value for value, _ in CARD_PREF_OPTIONS}
        flags[card_flags_key(position)] = {value for value, _ in CARD_FLAG_OPTIONS}
    for entry in evaluated_practice_entries(case):
        dynamic[practice_focus_key(entry)] = {value for value, _ in PRACTICE_FOCUS_OPTIONS}
        picks = practice_pick_options(entry)
        if picks:
            dynamic[practice_pick_key(entry)] = picks
        if entry.get("prompt"):
            dynamic[practice_difficulty_key(entry)] = {
                value for value, _ in PRACTICE_DIFFICULTY_OPTIONS}
    for key, value in answers.items():
        if key in dynamic:
            _check_choice(key, value, dynamic[key])
            continue
        if key in flags:
            _check_flags(key, value, flags[key], len(CARD_FLAG_OPTIONS))
            continue
        if key not in ANSWER_OPTIONS:
            raise ValueError(f"Unexpected response field: {key}")
        if value is None or value == "":
            continue
        options = ANSWER_OPTIONS[key]
        if not isinstance(value, str) or len(value) > 3000 or (
                options and value not in dict(options)):
            raise ValueError(f"Invalid response for {key}")


def validate_graph_answers(answers, graph_review):
    """Validate one-time graph module answers."""
    choices = {}
    flags = {}
    for group in graph_review["groups"]:
        choices[graph_group_key(group)] = {value for value, _ in GRAPH_GROUP_OPTIONS}
        flags[graph_flag_key(group)] = {str(item["position"]) for item in group["items"]}
    for link in graph_review["links"]:
        choices[graph_link_key(link)] = {value for value, _ in GRAPH_LINK_OPTIONS}
    for key, value in answers.items():
        if key in choices:
            _check_choice(key, value, choices[key])
            continue
        if key in flags:
            _check_flags(key, value, flags[key], len(flags[key]))
            continue
        if key == GRAPH_NOTE_KEY:
            if not isinstance(value, str) or len(value) > 3000:
                raise ValueError(f"Invalid response for {key}")
            continue
        raise ValueError(f"Unexpected response field: {key}")


def core_complete(answers):
    return all(answers.get(key) for key in CORE_KEYS)


def case_complete(answers, case):
    """A case is complete when every required judgment for it is present."""
    if not core_complete(answers):
        return False
    if not all(answers.get(kt_choice_key(entry)) for entry in case.get("kt") or []):
        return False
    if not all(answers.get(card_pref_key(position)) for position in card_positions(case)):
        return False
    for entry in evaluated_practice_entries(case):
        if not answers.get(practice_focus_key(entry)):
            return False
        if practice_pick_options(entry) and not answers.get(practice_pick_key(entry)):
            return False
        if entry.get("prompt") and not answers.get(practice_difficulty_key(entry)):
            return False
    return True


def graph_complete(answers, graph_review):
    return (all(answers.get(graph_group_key(group)) for group in graph_review["groups"])
            and all(answers.get(graph_link_key(link)) for link in graph_review["links"]))
