from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

from .models import ContentPackRecord


def _normalise(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).casefold()).strip()


@dataclass(frozen=True)
class CurriculumStage:
    """A conservative tutor gate for gradual A1-to-A2 curriculum progression."""

    key: str
    label: str
    completed_long_lessons: int
    unique_situations: int
    maximum_a2_features_per_pack: int
    maximum_a2_features_per_long: int
    minimum_a1_share_percent: int

    @property
    def prompt_instruction(self) -> str:
        progress = (
            f"The checked lesson history contains {self.completed_long_lessons} distinct long "
            f"lessons across {self.unique_situations} distinct situations."
        )
        if self.key == "a1_foundation":
            return f"""
Adaptive curriculum stage: A1 FOUNDATION.
{progress}
- A2 is not permitted yet. Keep both linked lessons fully CEFR A1.
- Prioritise the first 500 high-frequency words, present tense, basic questions, modal chunks,
  nominative/accusative patterns, and common fixed phrases.
- The tutor may create an i+1 stretch only by recombining familiar A1 language or adding one
  immediately comprehensible A1 item. Do not introduce Perfekt, weil/dass subordinate clauses,
  or a deliberate A2 grammar target.
""".strip()
        if self.key == "a1_plus_bridge":
            return f"""
Adaptive curriculum stage: A1+ BRIDGE (A2 may begin gradually).
{progress}
- Keep at least {self.minimum_a1_share_percent}% of each long lesson familiar, high-frequency A1.
- Across the complete daily pack, the tutor may choose zero or one A2 stretch feature and place it
  in only one long lesson. Never force an A2 item merely because the stage permits it.
- A permitted stretch is one useful chunk or one small pattern, such as a simple Perfekt example,
  a basic time connector, a common separable verb, or one short weil-clause. Explain its meaning
  through context and repeat it; do not stack two new grammar ideas.
- Shorts remain foundation vocabulary. Put the stretch in the long lesson and surround it with
  comprehensible A1 language.
""".strip()
        return f"""
Adaptive curriculum stage: EARLY A2, still accessible to established A1 learners.
{progress}
- Keep at least {self.minimum_a1_share_percent}% of each long lesson familiar A1 and recycle prior
  vocabulary before adding new language.
- Across the complete daily pack, the tutor may choose zero, one, or at most
  {self.maximum_a2_features_per_pack} A2 stretch features, with no more than
  {self.maximum_a2_features_per_long} in either long lesson. Use only high-frequency A2 language
  needed for the scene.
- Prefer routine past events, basic connectors, descriptions, simple reasons, modal/separable
  verbs, and short social exchanges. Introduce one feature at a time with contextual repetition.
- Do not advance to full A2 automatically. Full-A2 lessons require an explicit owner decision.
""".strip()


def _lesson_history(
    history: Iterable[ContentPackRecord], target_language: str
) -> tuple[set[str], set[str]]:
    lessons: set[str] = set()
    situations: set[str] = set()
    target = target_language.casefold().strip()
    for record in history:
        content = record.content
        if str(content.get("target_language", "")).casefold().strip() != target:
            continue
        for long_video in content.get("long_videos", []):
            if not isinstance(long_video, dict):
                continue
            title = _normalise(long_video.get("title", ""))
            scenario = _normalise(long_video.get("scenario", ""))
            if title or scenario:
                lessons.add(title or scenario)
            if scenario:
                situations.add(scenario)
    return lessons, situations


def determine_curriculum_stage(
    *,
    history: Iterable[ContentPackRecord],
    target_language: str,
    settings: dict[str, Any],
) -> CurriculumStage:
    """Return the highest stage whose conservative library-coverage gate is satisfied."""

    lessons, situations = _lesson_history(history, target_language)
    lesson_count = len(lessons)
    situation_count = len(situations)
    bridge_lessons = int(settings["a1_bridge_min_long_lessons"])
    bridge_situations = int(settings["a1_bridge_min_unique_situations"])
    early_a2_lessons = int(settings["early_a2_min_long_lessons"])
    early_a2_situations = int(settings["early_a2_min_unique_situations"])

    if lesson_count >= early_a2_lessons and situation_count >= early_a2_situations:
        return CurriculumStage(
            key="early_a2",
            label="early A2 bridge",
            completed_long_lessons=lesson_count,
            unique_situations=situation_count,
            maximum_a2_features_per_pack=int(
                settings["early_a2_max_features_per_pack"]
            ),
            maximum_a2_features_per_long=int(
                settings["early_a2_max_features_per_long"]
            ),
            minimum_a1_share_percent=int(settings["early_a2_minimum_a1_share_percent"]),
        )
    if lesson_count >= bridge_lessons and situation_count >= bridge_situations:
        return CurriculumStage(
            key="a1_plus_bridge",
            label="A1+ bridge",
            completed_long_lessons=lesson_count,
            unique_situations=situation_count,
            maximum_a2_features_per_pack=int(
                settings["a1_bridge_max_features_per_pack"]
            ),
            maximum_a2_features_per_long=1,
            minimum_a1_share_percent=int(settings["a1_bridge_minimum_a1_share_percent"]),
        )
    return CurriculumStage(
        key="a1_foundation",
        label="A1 foundation",
        completed_long_lessons=lesson_count,
        unique_situations=situation_count,
        maximum_a2_features_per_pack=0,
        maximum_a2_features_per_long=0,
        minimum_a1_share_percent=100,
    )
