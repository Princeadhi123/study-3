"""Offline contracts for the audit-driven prompt safeguards."""
import copy
import unittest

from feedback_language import (
    ASSESSMENT_FACT_INSTRUCTIONS, END_REPORTING_INSTRUCTIONS,
    FINAL_SECTION_OUTPUT_INSTRUCTIONS, MATH_NOTATION_INSTRUCTIONS,
    MIDPOINT_REPORTING_INSTRUCTIONS,
    PLAIN_LANGUAGE_INSTRUCTIONS, PRACTICE_STATUS_INSTRUCTIONS,
    PRE_REVEAL_BOUNDARY_INSTRUCTIONS,
    SECTION_OUTPUT_INSTRUCTIONS, WORKED_REVIEW_FIELDS,
    provider_math_context)
from full_feedback import (
    FULL_FEEDBACK_INSTRUCTIONS, FULL_FEEDBACK_PROMPT_VERSION,
    GROUNDED_WORKED_REVIEW_OUTPUT_INSTRUCTIONS,
    MULTI_FULL_FEEDBACK_INSTRUCTIONS, MULTI_FULL_FEEDBACK_PROMPT_VERSION,
    UNGROUNDED_WORKED_REVIEW_OUTPUT_INSTRUCTIONS, validate_full_reply)
from midpoint_feedback import INSTRUCTIONS as MIDPOINT_INSTRUCTIONS
from midpoint_feedback import PROMPT_VERSION as MIDPOINT_PROMPT_VERSION
from worked_example_generation import INSTRUCTIONS as SCOPED_INSTRUCTIONS
from worked_example_generation import PROMPT_VERSION as SCOPED_PROMPT_VERSION
from worked_example_generation import (
    validate_reply as validate_scoped_reply)
from worked_first_context import INSTRUCTIONS as WORKED_FIRST_INSTRUCTIONS
from worked_first_context import PROMPT_VERSION as WORKED_FIRST_PROMPT_VERSION


class FeedbackPromptGuardrailTests(unittest.TestCase):
    def test_new_versions_isolate_previous_requests(self):
        self.assertEqual(FULL_FEEDBACK_PROMPT_VERSION, "aitta_feedback_with_practice_v16")
        self.assertEqual(MULTI_FULL_FEEDBACK_PROMPT_VERSION, "aitta_assessment_grounded_two_topic_feedback_v22")
        self.assertEqual(WORKED_FIRST_PROMPT_VERSION, "aitta_worked_first_evidence_author_v20")
        self.assertEqual(MIDPOINT_PROMPT_VERSION, "aitta_midpoint_check_in_v11")
        self.assertEqual(SCOPED_PROMPT_VERSION, "aitta_selected_worked_example_v12")

    def test_math_fidelity_reaches_every_generation_path(self):
        for instructions in (GROUNDED_WORKED_REVIEW_OUTPUT_INSTRUCTIONS,
                             WORKED_FIRST_INSTRUCTIONS,
                             SCOPED_INSTRUCTIONS):
            with self.subTest(instructions=instructions[:40]):
                self.assertIn(MATH_NOTATION_INSTRUCTIONS, instructions)
                self.assertIn(PRE_REVEAL_BOUNDARY_INSTRUCTIONS,
                              instructions)
        for instructions in (FULL_FEEDBACK_INSTRUCTIONS,
                             MULTI_FULL_FEEDBACK_INSTRUCTIONS,
                             MIDPOINT_INSTRUCTIONS):
            self.assertNotIn(MATH_NOTATION_INSTRUCTIONS, instructions)

    def test_count_reconciliation_reaches_all_narratives(self):
        self.assertIn(ASSESSMENT_FACT_INSTRUCTIONS, PLAIN_LANGUAGE_INSTRUCTIONS)
        for instructions in (FULL_FEEDBACK_INSTRUCTIONS,
                             MULTI_FULL_FEEDBACK_INSTRUCTIONS,
                             WORKED_FIRST_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS):
            self.assertIn(ASSESSMENT_FACT_INSTRUCTIONS, instructions)
        self.assertNotIn(ASSESSMENT_FACT_INSTRUCTIONS, SCOPED_INSTRUCTIONS)

    def test_practice_rules_are_limited_to_end_feedback(self):
        for instructions in (FULL_FEEDBACK_INSTRUCTIONS,
                             MULTI_FULL_FEEDBACK_INSTRUCTIONS,
                             WORKED_FIRST_INSTRUCTIONS):
            self.assertIn(PRACTICE_STATUS_INSTRUCTIONS, instructions)
        self.assertNotIn(PRACTICE_STATUS_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS)
        self.assertNotIn(PRACTICE_STATUS_INSTRUCTIONS, SCOPED_INSTRUCTIONS)

    def test_section_contracts_are_scoped_and_final(self):
        for instructions in (FULL_FEEDBACK_INSTRUCTIONS,
                             MULTI_FULL_FEEDBACK_INSTRUCTIONS,
                             WORKED_FIRST_INSTRUCTIONS):
            self.assertIn(END_REPORTING_INSTRUCTIONS, instructions)
            self.assertNotIn(MIDPOINT_REPORTING_INSTRUCTIONS, instructions)
        self.assertIn(MIDPOINT_REPORTING_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS)
        self.assertNotIn(END_REPORTING_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS)
        self.assertNotIn(END_REPORTING_INSTRUCTIONS, SCOPED_INSTRUCTIONS)
        self.assertNotIn(MIDPOINT_REPORTING_INSTRUCTIONS, SCOPED_INSTRUCTIONS)

    def test_system_prompts_are_compact_and_keep_their_output_contracts(self):
        narratives = (FULL_FEEDBACK_INSTRUCTIONS, MULTI_FULL_FEEDBACK_INSTRUCTIONS + GROUNDED_WORKED_REVIEW_OUTPUT_INSTRUCTIONS, WORKED_FIRST_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS)
        for prompt in (*narratives, SCOPED_INSTRUCTIONS):
            self.assertLessEqual(len(prompt.split()), 320)
        for prompt in narratives[:-1]:
            self.assertIn(FINAL_SECTION_OUTPUT_INSTRUCTIONS, prompt)
            self.assertNotIn(SECTION_OUTPUT_INSTRUCTIONS, prompt)
        self.assertIn(SECTION_OUTPUT_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS)
        self.assertNotIn(FINAL_SECTION_OUTPUT_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS)
        for prompt in (narratives[1], WORKED_FIRST_INSTRUCTIONS, SCOPED_INSTRUCTIONS):
            self.assertIn(WORKED_REVIEW_FIELDS, prompt)
        for prompt in (FULL_FEEDBACK_INSTRUCTIONS, MULTI_FULL_FEEDBACK_INSTRUCTIONS + UNGROUNDED_WORKED_REVIEW_OUTPUT_INSTRUCTIONS, MIDPOINT_INSTRUCTIONS):
            self.assertNotIn(WORKED_REVIEW_FIELDS, prompt)

    def test_teacher_check_marker_cannot_be_accepted_as_a_worked_solution(self):
        card = {"question_id": "q1", "status": "ready", "prompt": "What is 2 + 2?",
                "options": ["3", "4"], "selected_answer": "3", "correct_answer": "4",
                "subtopic_id": "arithmetic_order_of_operations"}
        entry = {"question_id": "q1", "steps": ["2 + 2 = 4."],
                 "reasoning_question": "Why does addition apply?",
                 "socratic_prompt": "What operation is shown?",
                 "progressive_hints": ["Look at the symbol.", "Think about joining groups."]}
        reply = {"candidate_id": "case", "sections": {
            "assessment_summary": "Assessment complete.", "observed_strengths": "Some answers were correct.",
            "review_focus": "Revisit the incorrect answer.", "next_steps": "Review the example."},
            "worked_reviews": [entry]}
        self.assertIsNotNone(validate_full_reply(reply, "case", [card]))
        self.assertIsNotNone(validate_scoped_reply(entry, card))
        entry["steps"] = ["TEACHER_CHECK_REQUIRED"]
        self.assertIsNone(validate_full_reply(reply, "case", [card]))
        self.assertIsNone(validate_scoped_reply(entry, card))


class ProviderMathContextTests(unittest.TestCase):
    def test_nested_math_fields_are_ascii_without_mutating_source(self):
        record = {
            "question_id": "id\u2044unchanged", "prompt": "3\u20446 * 10\u20441",
            "text": "1\u20442 * 2\u20443",
            "question": "2\u20443 * 1\u20442",
            "options": ["30\u20446", "6\u204424"],
            "selected_answer": "6\u204424", "correct_answer": "30\u20446",
            "label": "label\u2044unchanged", "p_correct": .6,
            "correct": False, "out_of": 10,
        }
        source = {"review_examples": [record],
                  "worked_first_context": {"assessment_records": [copy.deepcopy(record)]}}
        before = copy.deepcopy(source)
        result = provider_math_context(source)
        for actual in (result["review_examples"][0],
                       result["worked_first_context"]["assessment_records"][0]):
            self.assertEqual(actual["prompt"], "3/6 * 10/1")
            self.assertEqual(actual["text"], "1/2 * 2/3")
            self.assertEqual(actual["question"], "2/3 * 1/2")
            self.assertEqual(actual["options"], ["30/6", "6/24"])
            self.assertEqual(actual["selected_answer"], "6/24")
            self.assertEqual(actual["correct_answer"], "30/6")
            for key in ("question_id", "label", "p_correct", "correct", "out_of"):
                self.assertEqual(actual[key], record[key])
        result["review_examples"][0]["options"].append("new")
        self.assertEqual(source, before)
        self.assertEqual(len(result["worked_first_context"]["assessment_records"][0]["options"]), 2)

    def test_no_fraction_or_mixed_number_is_reinterpreted(self):
        for text in ("10/1", "10/41", "1 1/2", "-2/3", "2/3 * 1/2"):
            with self.subTest(text=text):
                self.assertEqual(provider_math_context({"prompt": text})["prompt"], text)
