"""Tests for the v5 educator instrument validation and completion logic."""
import unittest

from educator_study_rubric import (
    CORE_KEYS,
    GRAPH_NOTE_KEY,
    card_flags_key,
    card_positions,
    card_pref_key,
    case_complete,
    evaluated_practice_entries,
    graph_complete,
    graph_flag_key,
    graph_group_key,
    graph_link_key,
    kt_choice_key,
    practice_difficulty_key,
    practice_focus_key,
    practice_pick_key,
    practice_pick_options,
    validate_answers,
    validate_graph_answers,
)


def make_case():
    return {
        "kt": [{
            "id": "percentage_amount",
            "subtopic": "Calculate a percentage of an amount",
            "selected_position": 29,
            "candidates": [{"position": 1}, {"position": 29}],
        }],
        "end": {"deterministic": {
            "cards": [{"position": 29}, {"position": 30}],
            "practice": [
                {"id": "review_percentage_amount", "status": "selected",
                 "topic": "Calculate a percentage of an amount",
                 "prompt": "What is 50% of 200?", "key_answer": "100",
                 "candidates": [
                     {"prompt": "What is 20% of 100?", "selected": False, "in_band": True},
                     {"prompt": "What is 50% of 200?", "selected": True, "in_band": True},
                     {"prompt": "What is 25% of 200?", "selected": False, "in_band": False},
                 ]},
                {"id": "review_divisibility", "status": "abstained",
                 "topic": "Identify an offered divisor of a whole number",
                 "prompt": "",
                 "candidates": [
                     {"prompt": "15 is divisible by…", "selected": False, "in_band": False},
                     {"prompt": "30 is divisible by…", "selected": False, "in_band": False},
                 ]},
                {"status": "abstained", "topic": "", "prompt": ""},
            ],
        }},
    }


def make_graph_review():
    return {
        "groups": [
            {"subtopic_id": "percentage_amount", "subtopic": "Percent",
             "items": [{"position": 1}, {"position": 5}]},
            {"subtopic_id": "divisibility", "subtopic": "Divisibility",
             "items": [{"position": 2}]},
        ],
        "links": [
            {"id": "support_a_to_b"},
            {"id": "support_c_to_d"},
        ],
    }


def complete_answers(case):
    answers = {key: "usable" for key in CORE_KEYS}
    answers["pair.preference"] = "tie"
    for position in card_positions(case):
        answers[card_pref_key(position)] = "tie"
    for entry in evaluated_practice_entries(case):
        answers[practice_focus_key(entry)] = "appropriate"
        if practice_pick_options(entry):
            answers[practice_pick_key(entry)] = (
                "keep" if "keep" in practice_pick_options(entry) else "none")
        if entry.get("prompt"):
            answers[practice_difficulty_key(entry)] = "right"
    for entry in case["kt"]:
        answers[kt_choice_key(entry)] = str(entry["selected_position"])
    return answers


class FixtureTests(unittest.TestCase):
    def test_fixture_shape(self):
        case = make_case()
        self.assertEqual(card_positions(case), [29, 30])
        entries = evaluated_practice_entries(case)
        self.assertEqual(len(entries), 2)
        self.assertEqual([entry["status"] for entry in entries],
                         ["selected", "abstained"])


class ValidateAnswersTests(unittest.TestCase):
    def setUp(self):
        self.case = make_case()

    def test_complete_answers_validate_and_complete(self):
        answers = complete_answers(self.case)
        validate_answers(answers, self.case)
        self.assertTrue(case_complete(answers, self.case))

    def test_flags_are_optional_but_validated(self):
        answers = complete_answers(self.case)
        answers[card_flags_key(29)] = ["err_a", "hint_b"]
        validate_answers(answers, self.case)
        answers[card_flags_key(29)] = ["bogus"]
        with self.assertRaises(ValueError):
            validate_answers(answers, self.case)

    def test_flags_reject_duplicates(self):
        answers = complete_answers(self.case)
        answers[card_flags_key(29)] = ["err_a", "err_a"]
        with self.assertRaises(ValueError):
            validate_answers(answers, self.case)

    def test_missing_card_pref_is_incomplete(self):
        answers = complete_answers(self.case)
        del answers[card_pref_key(29)]
        self.assertFalse(case_complete(answers, self.case))

    def test_difficulty_required_only_when_item_selected(self):
        answers = complete_answers(self.case)
        del answers[practice_difficulty_key(
            evaluated_practice_entries(self.case)[0])]
        self.assertFalse(case_complete(answers, self.case))
        # the abstained entry never requires a difficulty answer
        abstained = evaluated_practice_entries(self.case)[1]
        self.assertNotIn(practice_difficulty_key(abstained), answers)
        self.assertFalse(case_complete(answers, self.case))

    def test_missing_practice_focus_is_incomplete(self):
        answers = complete_answers(self.case)
        del answers[practice_focus_key(evaluated_practice_entries(self.case)[1])]
        self.assertFalse(case_complete(answers, self.case))

    def test_invalid_option_rejected(self):
        answers = complete_answers(self.case)
        answers[practice_focus_key(evaluated_practice_entries(self.case)[0])] = "maybe"
        with self.assertRaises(ValueError):
            validate_answers(answers, self.case)

    def test_unexpected_key_rejected(self):
        answers = complete_answers(self.case)
        answers["graph.group.percentage_amount"] = "coherent"
        with self.assertRaises(ValueError):
            validate_answers(answers, self.case)

    def test_placeholder_entry_is_not_evaluated(self):
        case = make_case()
        case["end"]["deterministic"]["practice"] = [
            {"status": "abstained", "topic": "", "prompt": ""}]
        case["kt"] = []
        case["end"]["deterministic"]["cards"] = []
        answers = {key: "usable" for key in CORE_KEYS}
        answers["pair.preference"] = "neither"
        validate_answers(answers, case)
        self.assertTrue(case_complete(answers, case))


class ValidateGraphTests(unittest.TestCase):
    def setUp(self):
        self.graph = make_graph_review()

    def complete_graph(self):
        answers = {}
        for group in self.graph["groups"]:
            answers[graph_group_key(group)] = "coherent"
        for link in self.graph["links"]:
            answers[graph_link_key(link)] = "sensible"
        return answers

    def test_complete_graph_validates(self):
        answers = self.complete_graph()
        validate_graph_answers(answers, self.graph)
        self.assertTrue(graph_complete(answers, self.graph))

    def test_flags_limited_to_group_items(self):
        answers = self.complete_graph()
        answers[graph_flag_key(self.graph["groups"][0])] = ["1", "5"]
        validate_graph_answers(answers, self.graph)
        answers[graph_flag_key(self.graph["groups"][0])] = ["2"]
        with self.assertRaises(ValueError):
            validate_graph_answers(answers, self.graph)

    def test_missing_link_is_incomplete(self):
        answers = self.complete_graph()
        del answers[graph_link_key(self.graph["links"][0])]
        self.assertFalse(graph_complete(answers, self.graph))

    def test_note_allowed_but_optional(self):
        answers = self.complete_graph()
        answers[GRAPH_NOTE_KEY] = "misplaced item suspicion"
        validate_graph_answers(answers, self.graph)
        self.assertTrue(graph_complete(answers, self.graph))

    def test_case_keys_rejected_in_graph(self):
        answers = self.complete_graph()
        answers["pair.preference"] = "tie"
        with self.assertRaises(ValueError):
            validate_graph_answers(answers, self.graph)


if __name__ == "__main__":
    unittest.main()


class PracticePickTests(unittest.TestCase):
    def setUp(self):
        self.case = make_case()

    def test_pick_option_shapes(self):
        selected, abstained, _ = make_case()["end"]["deterministic"]["practice"]
        self.assertEqual(practice_pick_options(selected),
                         {"keep", "use_0", "use_2", "none", "defer"})
        self.assertEqual(practice_pick_options(abstained),
                         {"use_0", "use_1", "none", "defer"})
        self.assertEqual(practice_pick_options({"id": "x", "candidates": []}), set())

    def test_valid_picks_accepted(self):
        answers = complete_answers(self.case)
        entries = evaluated_practice_entries(self.case)
        answers[practice_pick_key(entries[0])] = "use_0"
        answers[practice_pick_key(entries[1])] = "use_1"
        validate_answers(answers, self.case)

    def test_out_of_range_pick_rejected(self):
        answers = complete_answers(self.case)
        entries = evaluated_practice_entries(self.case)
        answers[practice_pick_key(entries[0])] = "use_1"  # use_1 is the selected item
        with self.assertRaises(ValueError):
            validate_answers(answers, self.case)
        answers[practice_pick_key(entries[0])] = "use_9"
        with self.assertRaises(ValueError):
            validate_answers(answers, self.case)

    def test_keep_rejected_for_abstained_entry(self):
        answers = complete_answers(self.case)
        entries = evaluated_practice_entries(self.case)
        answers[practice_pick_key(entries[1])] = "keep"
        with self.assertRaises(ValueError):
            validate_answers(answers, self.case)

    def test_missing_pick_is_incomplete(self):
        answers = complete_answers(self.case)
        entries = evaluated_practice_entries(self.case)
        del answers[practice_pick_key(entries[0])]
        self.assertFalse(case_complete(answers, self.case))
        del answers[practice_pick_key(entries[1])]
        self.assertFalse(case_complete(answers, self.case))


if __name__ == "__main__":
    unittest.main()
