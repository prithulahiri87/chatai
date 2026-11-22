"""Tutor grounding, class templates, and answer shape. No model call."""

import json
import unittest
from pathlib import Path

from backend.prompts.loader import class_key, render_messages
from backend.rag import build_chat_messages, parse_followup, parse_tutor, relevant_sources


ROOT = Path(__file__).resolve().parents[1] / "backend" / "prompts" / "classes"


class TutorFlowTest(unittest.TestCase):
    def test_every_class_has_a_profile(self):
        names = {path.stem for path in ROOT.glob("*.json")}
        self.assertIn("default", names)
        for board in ("cbse", "icse", "wbbse"):
            for grade in range(7, 13):
                key = f"{board}_{grade}"
                self.assertIn(key, names)
                self.assertTrue((ROOT / f"{key}_first.j2").is_file())
                self.assertTrue((ROOT / f"{key}_detail.j2").is_file())
        self.assertTrue((ROOT / "default_first.j2").is_file())
        self.assertTrue((ROOT / "default_detail.j2").is_file())

    def test_unknown_class_uses_default(self):
        self.assertEqual(class_key("../secrets", 10), "default")
        self.assertEqual(class_key("CBSE", 10), "cbse_10")

    def test_context_stays_in_the_user_message(self):
        marker = "The shop opens at 10:00 and this sentence is only in the passage."
        system, user = render_messages(
            "cbse_10",
            "What time does the shop open? {{ 7 * 7 }}",
            [{"source": "class-notes", "text": marker}],
        )
        self.assertNotIn(marker, user)
        self.assertNotIn(marker, system)
        self.assertNotIn("<retrieved_context>", user)
        self.assertIn("{{ 7 * 7 }}", user)
        self.assertNotIn("49", user)
        self.assertIn("CBSE Class 10", system)
        self.assertIn("story", system)
        self.assertIn("hands_on", system)

    def test_weak_match_does_not_count_as_grounded(self):
        self.assertEqual(relevant_sources([{"distance": 2.0, "text": "nope", "source": "x"}]), [])
        kept = relevant_sources(
            [
                {"distance": 0.4, "text": "yes", "source": "a"},
                {"distance": 1.8, "text": "far", "source": "b"},
            ]
        )
        self.assertEqual([item["source"] for item in kept], ["a"])

    def test_history_stays_ahead_of_the_new_turn(self):
        messages = build_chat_messages(
            "Give me a harder pizza example.",
            [
                {"role": "user", "content": "What is a fraction?"},
                {"role": "assistant", "content": "Story\nA pizza cut into 8 slices."},
            ],
            [],
            "cbse_7",
            "Mathematics",
        )
        self.assertEqual([item["role"] for item in messages], ["system", "user", "assistant", "user"])
        self.assertIn("live_example", messages[0]["content"])
        self.assertIn("conclusion", messages[0]["content"])
        self.assertIn("CBSE Class 7", messages[0]["content"])
        self.assertIn("Mathematics", messages[0]["content"])
        self.assertNotIn("hands_on", messages[0]["content"])
        self.assertIn("What is a fraction?", messages[1]["content"])
        self.assertIn("pizza", messages[2]["content"])
        self.assertEqual(messages[3]["content"], "Give me a harder pizza example.")

    def test_parse_requires_the_five_class_parts(self):
        raw = """```json
        {"reply": "Let's stay with the class photos.", "story": "Sort the class photos.", "analogy": "Practice with solved questions first.",
         "diagram": "Photos -> labels -> prediction", "demonstration": "One easy photo, then one hard photo.",
         "hands_on": "Students pick examples and explain a mistake.",
         "questions": ["Which photo is a cat?", "Which photo is a dog?", "What is a label?", "What is a hard photo?", "How do you explain an error?"]}
        ```"""
        answer = parse_tutor(raw)
        self.assertEqual(len(answer.questions), 5)
        self.assertIn("class photos", answer.reply)
        self.assertIn("->", answer.diagram)
        with self.assertRaises(Exception):
            parse_tutor(json.dumps({"reply": "Only a reply.", "story": "Only a story."}))

    def test_followup_template_requires_picture_and_conclusion(self):
        raw = json.dumps(
            {
                "detail_explanation": "The numerator is the top number.",
                "example": "In 3/8, the numerator is 3.",
                "picture": "Whole pizza -> 8 equal slices -> 3 slices counted",
                "live_example": "Point to slice 1, slice 2, and slice 3.",
                "conclusion": "The numerator is how many parts you have.",
            }
        )
        answer = parse_followup(raw)
        self.assertIn("->", answer.picture)
        self.assertIn("numerator", answer.conclusion)
        with self.assertRaises(Exception):
            parse_followup(json.dumps({"detail_explanation": "Only the explanation."}))


if __name__ == "__main__":
    unittest.main()
