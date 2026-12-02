import unittest

from language_video_automation.lesson_angles import choose_tutor_recovery_angles


class TutorLessonAngleTests(unittest.TestCase):
    def test_selects_two_distinct_tracker_safe_a1_angles(self):
        angles = choose_tutor_recovery_angles(
            existing_topics=[
                "Video 1: Booking a Doctor's Appointment",
                "Video 2: Mailing a Letter at the Post Counter in German",
            ],
            reserved_titles=["Mailing a Letter at the Post Office Counter in German"],
        )

        self.assertEqual(len(angles), 2)
        self.assertNotEqual(angles[0].angle_id, angles[1].angle_id)
        self.assertTrue(all(angle.setting for angle in angles))
        self.assertTrue(all(angle.practical_goal for angle in angles))
        self.assertTrue(all("post" not in angle.history_probe.casefold() for angle in angles))

    def test_rejected_angle_is_removed_before_the_next_attempt(self):
        first = choose_tutor_recovery_angles(
            existing_topics=[],
            reserved_titles=[],
        )
        rejected = [
            {
                "short_topic": first[0].setting,
                "short_title": first[0].title_probe,
                "long_title": first[0].title_probe,
                "scenario": first[0].history_probe,
            }
        ]
        second = choose_tutor_recovery_angles(
            existing_topics=[],
            reserved_titles=[],
            rejected_concepts=rejected,
        )

        self.assertEqual(len(second), 2)
        self.assertNotIn(first[0].angle_id, {angle.angle_id for angle in second})


if __name__ == "__main__":
    unittest.main()
