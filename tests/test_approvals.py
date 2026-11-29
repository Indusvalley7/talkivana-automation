import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from language_video_automation.approvals import Decision, is_authorized, parse_approval_command
from language_video_automation.config import project_root
from language_video_automation.github_api import Issue, format_issue_body
from language_video_automation.models import ContentPackRecord, build_pack_record
from language_video_automation.pipeline import (
    PipelineError,
    _missing_production_asset_ids,
    _production_gate_for_command,
    authorize_event,
    prepare_production_event,
)


class ApprovalTests(unittest.TestCase):
    def test_content_and_video_approvals_are_distinct(self):
        self.assertEqual(parse_approval_command("APPROVE CONTENT").decision, Decision.APPROVE_CONTENT)
        self.assertEqual(parse_approval_command("APPROVE VIDEO").decision, Decision.APPROVE_VIDEO)

    def test_targeted_retry_and_revision_feedback(self):
        parsed = parse_approval_command("RETRY VOICE: German line 3 is too fast")
        self.assertEqual(parsed.decision, Decision.RETRY_VOICE)
        self.assertEqual(parsed.reason, "German line 3 is too fast")
        revised = parse_approval_command("REVISE CONTENT: Replace the café example")
        self.assertEqual(revised.decision, Decision.REVISE_CONTENT)
        detailed = parse_approval_command(
            "REVISE CONTENT\n- long-1, line 4: change the German\n- short-2: replace word 2"
        )
        self.assertEqual(detailed.decision, Decision.REVISE_CONTENT)
        self.assertIn("long-1, line 4", detailed.reason)
        self.assertIn("short-2", detailed.reason)
        visuals = parse_approval_command("RETRY VISUALS: Move the German line lower")
        self.assertEqual(visuals.decision, Decision.RETRY_SLIDES)
        self.assertEqual(visuals.reason, "Move the German line lower")
        voice = parse_approval_command("RETRY VOICE\n- Speaker B sounds too flat")
        self.assertEqual(voice.decision, Decision.RETRY_VOICE)
        self.assertEqual(voice.reason, "- Speaker B sounds too flat")
        resume = parse_approval_command("RESUME VIDEO: rebuild only missing private files")
        self.assertEqual(resume.decision, Decision.RESUME_VIDEO)
        self.assertEqual(resume.reason, "rebuild only missing private files")

    def test_casual_language_is_not_approval(self):
        for body in ("APPROVE", "looks good", "yes", "approved!", "👍", "> APPROVE VIDEO"):
            self.assertEqual(parse_approval_command(body).decision, Decision.IGNORE)

    def test_safe_resume_selects_only_missing_private_assets(self):
        manifest = {
            "assets": {
                "short-1": {"video_id": "short-one"},
                "short-2": {"video_id": "short-two"},
                "long-1": {"video_id": "long-one"},
            }
        }
        self.assertEqual(_missing_production_asset_ids(manifest), ("long-2",))

    def test_voice_retry_is_allowed_after_failure_before_private_upload(self):
        self.assertEqual(
            _production_gate_for_command(
                Decision.RETRY_VOICE,
                ["talkivana", "pack-failed", "pack-awaiting-content"],
                issue_number=19,
            ),
            "pack-awaiting-content",
        )
        self.assertEqual(
            _production_gate_for_command(
                Decision.RETRY_VOICE,
                ["talkivana", "pack-awaiting-video"],
                issue_number=19,
            ),
            "pack-awaiting-video",
        )

    def test_voice_retry_is_rejected_before_approval_without_a_failure(self):
        with self.assertRaises(PipelineError):
            _production_gate_for_command(
                Decision.RETRY_VOICE,
                ["talkivana", "pack-awaiting-content"],
                issue_number=19,
            )

    def test_only_configured_actor(self):
        self.assertTrue(is_authorized("Indusvalley7", "Indusvalley7", "Indusvalley7"))
        self.assertFalse(is_authorized("attacker", "Indusvalley7", "Indusvalley7"))

    def test_workflow_gate_rejects_an_unconfigured_actor(self):
        with tempfile.TemporaryDirectory() as temporary:
            event_path = Path(temporary) / "event.json"
            event_path.write_text(
                json.dumps({"sender": {"login": "attacker"}}), encoding="utf-8"
            )
            self.assertFalse(authorize_event(event_path, "Indusvalley7/talkivana-automation"))

    def test_automatic_production_freezes_all_assets_before_commenting(self):
        raw = ContentPackRecord.from_dict(
            json.loads(
                (project_root() / "tests" / "fixtures" / "sample_pack.json").read_text(
                    encoding="utf-8"
                )
            )
        )
        record = build_pack_record(
            raw.content,
            revision=raw.revision,
            qa_problems=raw.qa_problems,
            replacement_for=raw.replacement_for,
        )
        issue = Issue(
            number=35,
            title="Automatic pack",
            body=format_issue_body(record),
            state="open",
            labels=("talkivana", "pack-awaiting-content"),
            html_url="https://example.test/issues/35",
        )

        class FakeGitHub:
            def __init__(self):
                self.comments = []
                self.updated_labels = []

            def ensure_labels(self):
                return None

            def get_issue(self, _number):
                return issue

            def list_issues(self, **_kwargs):
                return [issue]

            def comment(self, _number, body):
                self.comments.append(body)

            def update_issue(self, _number, *, labels):
                self.updated_labels.append(labels)

        fake_github = FakeGitHub()
        with tempfile.TemporaryDirectory() as temporary:
            event_path = Path(temporary) / "event.json"
            output_path = Path(temporary) / "production.json"
            event_path.write_text(
                json.dumps(
                    {
                        "comment": {"body": "APPROVE CONTENT"},
                        "issue": {"number": issue.number},
                        "sender": {"login": "Indusvalley7"},
                    }
                ),
                encoding="utf-8",
            )
            with (
                patch("language_video_automation.pipeline.GitHubClient", return_value=fake_github),
                patch("language_video_automation.pipeline._missing_youtube_secrets", return_value=[]),
                patch("language_video_automation.pipeline._existing_topic_history", return_value=[]),
            ):
                prepare_production_event(
                    event_path=event_path,
                    repository="Indusvalley7/talkivana-automation",
                    output_path=output_path,
                    automatic=True,
                )

            descriptor = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(
                descriptor["asset_ids"],
                ["short-1", "short-2", "long-1", "long-2"],
            )
            self.assertTrue(descriptor["automatic"])
            self.assertIn("short-1, short-2, long-1, long-2", fake_github.comments[0])


if __name__ == "__main__":
    unittest.main()
