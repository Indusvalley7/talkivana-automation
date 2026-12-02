import unittest

from language_video_automation.config import load_config
from language_video_automation.curriculum import determine_curriculum_stage
from language_video_automation.models import ContentPackRecord


def _record(index: int, *, title: str | None = None, scenario: str | None = None):
    return ContentPackRecord(
        pack_id=f"pack-{index}",
        created_date="2026-12-01",
        revision=1,
        content={
            "target_language": "German",
            "long_videos": [
                {
                    "title": title or f"German lesson {index}",
                    "scenario": scenario or f"Everyday situation {index}",
                }
            ],
        },
    )


class CurriculumProgressionTests(unittest.TestCase):
    def setUp(self):
        self.settings = load_config().raw["content"]["curriculum_progression"]

    def _stage(self, history):
        return determine_curriculum_stage(
            history=history,
            target_language="German",
            settings=self.settings,
        )

    def test_a2_is_not_allowed_before_the_a1_library_gate(self):
        stage = self._stage([_record(index) for index in range(99)])

        self.assertEqual(stage.key, "a1_foundation")
        self.assertEqual(stage.maximum_a2_features_per_long, 0)
        self.assertIn("A2 is not permitted yet", stage.prompt_instruction)

    def test_tutor_gets_an_optional_single_feature_a1_plus_bridge(self):
        stage = self._stage([_record(index) for index in range(100)])

        self.assertEqual(stage.key, "a1_plus_bridge")
        self.assertEqual(stage.maximum_a2_features_per_pack, 1)
        self.assertEqual(stage.maximum_a2_features_per_long, 1)
        self.assertEqual(stage.minimum_a1_share_percent, 85)
        self.assertIn("zero or one A2 stretch feature", stage.prompt_instruction)
        self.assertIn("Never force", stage.prompt_instruction)

    def test_early_a2_remains_bounded_and_does_not_become_full_a2(self):
        stage = self._stage([_record(index) for index in range(180)])

        self.assertEqual(stage.key, "early_a2")
        self.assertEqual(stage.maximum_a2_features_per_pack, 2)
        self.assertEqual(stage.maximum_a2_features_per_long, 1)
        self.assertEqual(stage.minimum_a1_share_percent, 70)
        self.assertIn("Do not advance to full A2 automatically", stage.prompt_instruction)

    def test_revisions_with_the_same_title_do_not_advance_the_lesson_count(self):
        history = [
            _record(index, title="The same lesson", scenario=f"Revision {index}")
            for index in range(80)
        ]

        stage = self._stage(history)

        self.assertEqual(stage.key, "a1_foundation")
        self.assertEqual(stage.completed_long_lessons, 1)

    def test_other_languages_do_not_advance_the_german_curriculum(self):
        french = _record(1)
        french.content["target_language"] = "French"

        stage = self._stage([french])

        self.assertEqual(stage.completed_long_lessons, 0)


if __name__ == "__main__":
    unittest.main()
