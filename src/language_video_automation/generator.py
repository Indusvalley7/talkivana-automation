from __future__ import annotations

import json
from datetime import date

from .config import AppConfig, Playlist, load_guardrails
from .curriculum import determine_curriculum_stage
from .gemini import GeminiClient
from .lesson_angles import choose_tutor_recovery_angles
from .models import (
    CONTENT_PACK_JSON_SCHEMA,
    QA_JSON_SCHEMA,
    ContentPackRecord,
    ContentValidationError,
    build_pack_record,
    recent_vocabulary,
    validate_content_pack,
)
from .titles import validate_unique_titles
from .topic_history import validate_unique_topics


class ContentPackGenerator:
    def __init__(self, config: AppConfig, client: GeminiClient) -> None:
        self.config = config
        self.client = client
        self.guardrails = load_guardrails()

    def create(
        self,
        *,
        playlist: Playlist,
        history: list[ContentPackRecord],
        revision: int = 1,
        replacement_for: int | None = None,
        revision_feedback: str = "",
        reserved_titles: list[str] | tuple[str, ...] = (),
        existing_topics: list[str] | tuple[str, ...] = (),
        today: date | None = None,
    ) -> ContentPackRecord:
        channel = self.config.raw["channel"]
        content = self.config.raw["content"]
        source = str(channel["source_language"])
        level = str(channel["level"])
        words = int(content["words_per_short"])
        turns = int(content["dialogue_turns_per_long"])
        curriculum_stage = determine_curriculum_stage(
            history=history,
            target_language=playlist.target_language,
            settings=dict(content["curriculum_progression"]),
        )
        curriculum_instruction = curriculum_stage.prompt_instruction
        print(
            "Adaptive curriculum: "
            f"{curriculum_stage.label} "
            f"({curriculum_stage.completed_long_lessons} distinct long lessons, "
            f"{curriculum_stage.unique_situations} situations).",
            flush=True,
        )
        previously_taught = recent_vocabulary(history, playlist.target_language)
        previous_headings = list(dict.fromkeys(str(title) for title in reserved_titles if title))
        tracked_topics = list(dict.fromkeys(str(topic) for topic in existing_topics if topic))
        feedback = (
            "\nThe owner requested this revision. Apply it exactly when it is safe and compatible "
            f"with the guardrails: {revision_feedback}"
            if revision_feedback
            else ""
        )
        prompt = f"""
Create one Talkivana daily content pack for an approval-gated language channel.

Non-negotiable configuration:
- Explanation language: {source}
- Learning language: {playlist.target_language}
- Variety: {playlist.variety}
- Level: {level}
- General-audience and family-safe; not specifically directed at children
- Exactly two Shorts: asset IDs short-1 and short-2
- Exactly two long videos: asset IDs long-1 and long-2
- Pair short-1 with long-1 and short-2 with long-2
- Exactly {words} useful words or verbs in each Short
- Exactly {turns} alternating A/B conversation turns in each long video
- Curriculum starting areas: {json.dumps(list(playlist.topics), ensure_ascii=False)}
- Existing video and Short topics read from the checked-in Excel tracker:
  {json.dumps(tracked_topics, ensure_ascii=False)}
- Choose two new specific everyday situations that are materially different from every Excel
  tracker entry. Do not make a cosmetic variation of an existing topic. If a curriculum starting
  area is already represented, choose a different practical domain outside that starter list.
- Pronunciation: simplified English spelling, never IPA
- Every linked Short vocabulary item must reappear naturally in its long video's German dialogue.
  Natural article/case changes, noun plurals, and ordinary verb conjugation are allowed; never
  distort German merely to reproduce a dictionary form verbatim.
- Each Short and its linked long video must describe the same setting, speaker roles, and practical
  goal. Never attach a newly named Short topic to an old or unrelated long-video scenario.
- Each dialogue turn is spoken later as English once, German once, then German repeated once
- After the teaching sequence, replay the complete coherent conversation in German only, once
- Each conversation must progress naturally so the final German-only pass works as a single scene
- Apply the Talkivana Language Learning Companion Profile in the repository guardrails to every
  Short, long lesson, tutor-facing line, and conversation
- Build each long conversation around stable speaker roles, one shared practical goal, and a
  complete opening-to-resolution arc; every turn must answer or advance the turn before it
- Use consistent register within each scene (never mix du and Sie), natural German chunks rather
  than word-for-word translation, and obey the adaptive curriculum stage below
- Speaker A must start and the dialogue must alternate A/B exactly
- Shorts contain vocabulary and English meaning only; long videos contain conversations/sentences
- Previously taught German terms available for spaced-repetition recycling:
  {json.dumps(previously_taught, ensure_ascii=False)}
- Titles already used by uploaded, scheduled, or published Talkivana videos:
  {json.dumps(previous_headings, ensure_ascii=False)}
- Do not reuse those terms as the three new Short focus items. Recycle one or two in each long
  conversation only when they fit naturally and do not repeat an old scenario.
- Give all four assets specific, audience-friendly headings. No heading may duplicate or closely
  imitate a previous heading. Changing singular/plural, adding "German", or swapping generic
  words such as "vocabulary", "lesson", or "video" does not make a title distinct.

Tutor-controlled curriculum gate for this pack:
{curriculum_instruction}
{feedback}

Make the two scenarios materially different. Use original examples and practical beginner situations.
Do not add subtitles, grammar lectures, calls to subscribe, or claims of fluency.
Follow every repository guardrail below and return only the requested structured object.

{self.guardrails}
""".strip()
        pack = self.client.generate_json(
            model=str(self.config.raw["models"]["text"]),
            prompt=prompt,
            schema=CONTENT_PACK_JSON_SCHEMA,
            operation="initial content pack",
        )
        self._apply_fixed_fields(pack, playlist)

        qa_prompt = f"""
Act as a strict Standard German bilingual editor and an adaptive A1-to-A2 tutor applying the Talkivana Language
Learning Companion Profile from the guardrails below.
Check every English/German meaning, simplified pronunciation, dialogue, cross-link, spelling,
capitalisation, grammatical gender, verb form, register, originality, family safety, and
beginner-accessible suitability. No dialects are allowed. The Shorts must be vocabulary-only; long videos
must be conversations/sentences. Preserve exactly two of each asset and the configured counts.

For each long video, ignore the English temporarily and read the German dialogue from first to last
as a real scene. Correct it unless it has stable roles, consistent facts and register, adjacent turns
that respond to one another, a practical goal, and a complete opening-to-resolution arc. Reject
isolated textbook lines, unanswered questions, abrupt topic changes, forced vocabulary, and
premature endings. Then verify that every English line exactly matches the corrected German.
Confirm Speaker A starts and A/B alternate exactly. Enforce the curriculum gate below: its A2
allowance is a ceiling, never a quota. Prefer short, idiomatic, high-frequency chunks and simplify
anything beyond the permitted stage. Record every material correction in problems.

Tutor-controlled curriculum gate for this pack:
{curriculum_instruction}

If any item is doubtful, replace it with simpler Standard German. Always return a complete
corrected_pack. approved describes the corrected pack, not the original.

Guardrails:
{self.guardrails}

Pack:
{json.dumps(pack, ensure_ascii=False, indent=2)}
""".strip()
        qa = self.client.generate_json(
            model=str(self.config.raw["models"]["text"]),
            prompt=qa_prompt,
            schema=QA_JSON_SCHEMA,
            operation="bilingual Standard German QA",
        )
        corrected = qa.get("corrected_pack")
        if not isinstance(corrected, dict):
            raise ValueError("QA response did not contain corrected_pack.")
        self._apply_fixed_fields(corrected, playlist)
        qa_problems = [str(item) for item in qa.get("problems", [])]
        corrected, repair_problems = self._repair_validation_errors(
            corrected,
            playlist=playlist,
            reserved_titles=previous_headings,
            existing_topics=tracked_topics,
            maximum_attempts=3,
            allow_fresh_collision_regeneration=True,
            curriculum_instruction=curriculum_instruction,
        )
        qa_problems.extend(repair_problems)
        corrected, audit_problems = self._audit_conversation_naturalness(
            corrected,
            playlist=playlist,
            curriculum_instruction=curriculum_instruction,
        )
        qa_problems.extend(audit_problems)
        corrected, final_repair_problems = self._repair_validation_errors(
            corrected,
            playlist=playlist,
            reserved_titles=previous_headings,
            existing_topics=tracked_topics,
            maximum_attempts=3,
            curriculum_instruction=curriculum_instruction,
        )
        qa_problems.extend(final_repair_problems)
        return build_pack_record(
            corrected,
            revision=revision,
            qa_problems=qa_problems,
            replacement_for=replacement_for,
            today=today,
        )

    def _apply_fixed_fields(self, pack: dict, playlist: Playlist) -> None:
        """Keep channel configuration authoritative over model-written metadata."""
        pack["source_language"] = str(self.config.raw["channel"]["source_language"])
        pack["target_language"] = playlist.target_language
        pack["language_variety"] = playlist.variety
        pack["level"] = str(self.config.raw["channel"]["level"])

    def _repair_validation_errors(
        self,
        pack: dict,
        *,
        playlist: Playlist,
        reserved_titles: list[str] | tuple[str, ...],
        existing_topics: list[str] | tuple[str, ...],
        maximum_attempts: int,
        allow_fresh_collision_regeneration: bool = False,
        curriculum_instruction: str,
    ) -> tuple[dict, list[str]]:
        """Give the tutor reviewer a bounded chance to repair schema-level content defects."""
        corrected = pack
        problems: list[str] = []
        for attempt in range(1, maximum_attempts + 1):
            try:
                self._validate(
                    corrected,
                    playlist,
                    reserved_titles=reserved_titles,
                    existing_topics=existing_topics,
                )
                return corrected, problems
            except ContentValidationError as exc:
                if attempt == maximum_attempts:
                    validation_error = str(exc)
                    if allow_fresh_collision_regeneration and self._is_collision_error(
                        validation_error
                    ):
                        replacement = self._regenerate_after_collision(
                            corrected,
                            playlist=playlist,
                            reserved_titles=reserved_titles,
                            existing_topics=existing_topics,
                            validation_error=validation_error,
                            maximum_attempts=int(
                                self.config.raw["system"][
                                    "max_collision_regenerations_per_run"
                                ]
                            ),
                            curriculum_instruction=curriculum_instruction,
                        )
                        problems.append(
                            "Clean-slate collision regeneration: " + validation_error
                        )
                        return replacement, problems
                    raise
                validation_error = str(exc)

            normalized_validation_error = validation_error.casefold()
            force_full_pair_replacement = (
                attempt == maximum_attempts - 1
                and (
                    "lesson topics must be materially different" in normalized_validation_error
                    or "audience-facing titles" in normalized_validation_error
                )
            )
            replacement_instruction = (
                """
This is the final bounded repair attempt after an earlier repair left a topic/title collision.
Do not rename one field in isolation. For every implicated lesson, replace the complete linked
Short/long pair with a genuinely new everyday situation: Short topic, Short title, all Short
items, long-video title, scenario, learning objective, focus vocabulary, tutor guidance, and the
entire dialogue. The Short and long video must share exactly one setting and practical goal. The
two replacement pairs must also be materially different from each other and from every reserved
title and Excel-history entry below.
""".strip()
                if force_full_pair_replacement
                else ""
            )

            repair_prompt = f"""
Act as the final Talkivana Language Learning Companion repair editor. The otherwise reviewed pack
failed deterministic validation for these exact reasons:

{validation_error}

{replacement_instruction}

Return a complete corrected pack. Fix every listed defect while preserving all valid content,
natural Standard German within the tutor-controlled curriculum gate, stable speaker roles,
consistent du/Sie register, and the complete
opening-to-resolution conversation arc. A linked vocabulary item's `german` value must occur as one
recognisable natural word-family form in its linked dialogue. Article/case changes, noun plurals,
and normal verb conjugation are valid; an unrelated word is not. If a selected item cannot occur
naturally, change it in both the Short and focus_vocabulary and use the replacement in the scene.
Speaker A starts and all 12 turns alternate A/B exactly.
All four titles must also remain distinct from these existing audience-facing titles:
{json.dumps(list(reserved_titles), ensure_ascii=False)}
Both lesson topics must remain materially different from these Excel tracker entries:
{json.dumps(list(existing_topics), ensure_ascii=False)}
Never solve a topic collision by changing only the Short topic/title while keeping the colliding
long-video title, scenario, learning objective, or dialogue. Keep each linked pair semantically
coherent from its heading through its final conversation.
Record each material repair in problems. Do not merely explain the error.

Tutor-controlled curriculum gate for this pack:
{curriculum_instruction}

Guardrails:
{self.guardrails}

Pack to repair:
{json.dumps(corrected, ensure_ascii=False, indent=2)}
""".strip()
            repair = self.client.generate_json(
                model=str(self.config.raw["models"]["text"]),
                prompt=repair_prompt,
                schema=QA_JSON_SCHEMA,
                operation="deterministic validation repair",
            )
            replacement = repair.get("corrected_pack")
            if not isinstance(replacement, dict):
                raise ValueError("Validation-repair response did not contain corrected_pack.")
            corrected = replacement
            self._apply_fixed_fields(corrected, playlist)
            problems.append(f"Deterministic validation repair: {validation_error}")
            problems.extend(str(item) for item in repair.get("problems", []))

        raise AssertionError("Validation repair loop ended unexpectedly.")

    @staticmethod
    def _is_collision_error(validation_error: str) -> bool:
        normalized = validation_error.casefold()
        return (
            "lesson topics must be materially different" in normalized
            or "audience-facing titles must be distinct" in normalized
        )

    def _regenerate_after_collision(
        self,
        failed_pack: dict,
        *,
        playlist: Playlist,
        reserved_titles: list[str] | tuple[str, ...],
        existing_topics: list[str] | tuple[str, ...],
        validation_error: str,
        maximum_attempts: int,
        curriculum_instruction: str,
    ) -> dict:
        """Replace colliding drafts repeatedly without anchoring on rejected content."""
        content = self.config.raw["content"]
        forbidden_failed_concepts: list[dict[str, str]] = []

        def remember_rejected_concepts(pack: dict) -> None:
            longs = {
                str(item.get("linked_short_asset_id", "")): item
                for item in pack.get("long_videos", [])
                if isinstance(item, dict)
            }
            for short in pack.get("shorts", []):
                if not isinstance(short, dict):
                    continue
                long_video = longs.get(str(short.get("asset_id", "")), {})
                concept = {
                    "short_topic": str(short.get("topic", "")),
                    "short_title": str(short.get("title", "")),
                    "long_title": str(long_video.get("title", "")),
                    "scenario": str(long_video.get("scenario", "")),
                }
                if concept not in forbidden_failed_concepts:
                    forbidden_failed_concepts.append(concept)

        remember_rejected_concepts(failed_pack)
        latest_validation_error = validation_error
        for regeneration_attempt in range(1, maximum_attempts + 1):
            tutor_angles = choose_tutor_recovery_angles(
                existing_topics=existing_topics,
                reserved_titles=reserved_titles,
                rejected_concepts=forbidden_failed_concepts,
                count=2,
                offset=(regeneration_attempt - 1) * 2,
            )
            tutor_angle_plan = [
                angle.as_prompt_record(f"short-{index}/long-{index}")
                for index, angle in enumerate(tutor_angles, start=1)
            ]
            angle_instruction = (
                f"""
The local Language Learning Companion has already selected these two tracker-safe A1 teaching
angles. They are mandatory, not suggestions:
{json.dumps(tutor_angle_plan, ensure_ascii=False, indent=2)}

Build short-1/long-1 from the first record and short-2/long-2 from the second. Preserve each
record's setting, speaker roles and practical goal. Choose three central high-frequency German
items from its vocabulary focus, then use them naturally in a coherent input -> guided practice ->
complete role-play progression. Do not substitute a post-office/mail/letter scene or any other
previously rejected domain. Do not rename an old scene. The lesson angle itself must change.
""".strip()
                if len(tutor_angle_plan) == 2
                else """
The local recovery catalogue is exhausted by the tracker history. Infer two genuinely new A1
settings by changing all four dimensions at once: physical setting, speaker roles, practical
outcome, and vocabulary semantic field. Do not reuse any rejected domain below.
""".strip()
            )
            prompt = f"""
Create a completely fresh Talkivana daily content pack from a clean slate. Two earlier focused
repairs ignored a title/topic collision, so do not edit, paraphrase, or retain either rejected
lesson concept. Choose two different practical situations suitable for the curriculum gate below.

The final validation error was:
{latest_validation_error}

This is automatic clean-slate regeneration attempt {regeneration_attempt} of {maximum_attempts}.
Every concept rejected during an earlier attempt is forbidden below. Move to a substantially
different practical domain rather than making another wording variation.

Rejected concepts that are forbidden in this replacement:
{json.dumps(forbidden_failed_concepts, ensure_ascii=False)}

{angle_instruction}

All previously uploaded, scheduled, or proposed audience-facing titles are forbidden:
{json.dumps(list(reserved_titles), ensure_ascii=False)}

All checked-in Excel topic-history entries are forbidden as repeated scenarios:
{json.dumps(list(existing_topics), ensure_ascii=False)}

Requirements:
- Source language: {self.config.raw['channel']['source_language']}
- Target language: {playlist.target_language}
- Variety: {playlist.variety}
- Level: {self.config.raw['channel']['level']}
- Exactly two Shorts (short-1 and short-2) and two linked long videos (long-1 and long-2)
- Pair short-1 with long-1 and short-2 with long-2
- Exactly {int(content['words_per_short'])} vocabulary items per Short
- Exactly {int(content['dialogue_turns_per_long'])} alternating A/B turns per long video
- Each Short and linked long video must share one setting, speaker roles, vocabulary, and goal
- The two pairs must use different setting-and-action combinations from one another
- Standard German only, simplified-English pronunciation, family-safe, beginner-accessible content
- Apply the Language Learning Companion method: comprehensible input, five to eight new words at
  most, useful chunks rather than grammar tables, stable roles, and one complete communicative task.
  Keep the final scene within the learner's optimal challenge zone.
- Speaker A starts; every dialogue has a natural opening, practical resolution, and closing
- Every linked Short vocabulary item appears naturally in its long-video German dialogue
- Titles must be specific and genuinely distinct; adding “German” never makes a reused title new

Tutor-controlled curriculum gate for this replacement:
{curriculum_instruction}

Return only the complete structured content pack.

Guardrails:
{self.guardrails}
""".strip()
            replacement = self.client.generate_json(
                model=str(self.config.raw["models"]["text"]),
                prompt=prompt,
                schema=CONTENT_PACK_JSON_SCHEMA,
                operation="fresh pack after collision",
            )
            self._apply_fixed_fields(replacement, playlist)
            try:
                self._validate(
                    replacement,
                    playlist,
                    reserved_titles=reserved_titles,
                    existing_topics=existing_topics,
                )
                return replacement
            except ContentValidationError as exc:
                latest_validation_error = str(exc)
                if not self._is_collision_error(latest_validation_error):
                    raise
                remember_rejected_concepts(replacement)
                print(
                    "Recoverable content collision remained after clean-slate regeneration "
                    f"{regeneration_attempt}/{maximum_attempts}; discarding that angle and "
                    "selecting another tutor-planned domain.",
                    flush=True,
                )

        raise ContentValidationError(
            "Recoverable content collision remained after "
            f"{maximum_attempts} automatic clean-slate regenerations: "
            f"{latest_validation_error}"
        )

    def _audit_conversation_naturalness(
        self,
        pack: dict,
        *,
        playlist: Playlist,
        curriculum_instruction: str,
    ) -> tuple[dict, list[str]]:
        """Run a separate adversarial audit for pragmatic, role-level naturalness."""
        audit_prompt = f"""
Act as the final adversarial Talkivana conversation auditor. An earlier editor already checked
grammar, so assume it may still have missed artificial textbook dialogue or a phrase inserted only
to satisfy vocabulary matching. Apply the Language Learning Companion Profile rigorously.

For each long lesson:
1. Identify the two roles and their single practical goal.
2. Read only the German turns as one uninterrupted real-world scene.
3. Check that each utterance is something that specific role would naturally say at that moment.
4. Check that questions receive relevant answers, facts remain consistent, and the practical goal
   is resolved before a natural closing.
5. Reject word-for-word English structures, semantic nonsense, weakly related focus vocabulary,
   and German manufactured solely to contain an exact term.

Examples of defects that must be rewritten, not accepted:
- `Was kostet das Zahlen?` is not a natural way to ask a purchase price or request payment. A
  natural scene separates `Was kostet das?` from a line such as `Ich möchte zahlen.`
- A passenger should ask for a departure time or platform; telling station staff to look at a clock
  is not a plausible information request.
- A seller naturally asks `Ist das alles?`, not a literal English-shaped construction when a more
  idiomatic Standard German question is available.

If a focus item causes artificial dialogue, replace it in the Short and focus_vocabulary with a
more central high-frequency item allowed by the curriculum gate, then use its natural word-family
form. Preserve exactly two Shorts,
two long lessons, three linked vocabulary items per pair, and 12 alternating A/B turns beginning
with A. Keep the approved asset IDs and metadata fields. Return the complete corrected pack and
record every material correction in problems. Do not return the pack unchanged unless both German
scenes pass every pragmatic test above.

Tutor-controlled curriculum gate for this pack:
{curriculum_instruction}

Guardrails:
{self.guardrails}

Pack to audit:
{json.dumps(pack, ensure_ascii=False, indent=2)}
""".strip()
        audit = self.client.generate_json(
            model=str(self.config.raw["models"]["text"]),
            prompt=audit_prompt,
            schema=QA_JSON_SCHEMA,
            operation="conversation naturalness audit",
        )
        corrected = audit.get("corrected_pack")
        if not isinstance(corrected, dict):
            raise ValueError("Naturalness-audit response did not contain corrected_pack.")
        self._apply_fixed_fields(corrected, playlist)
        return corrected, [str(item) for item in audit.get("problems", [])]

    def _validate(
        self,
        pack: dict,
        playlist: Playlist,
        *,
        reserved_titles: list[str] | tuple[str, ...] = (),
        existing_topics: list[str] | tuple[str, ...] = (),
    ) -> None:
        validate_content_pack(
            pack,
            source_language=str(self.config.raw["channel"]["source_language"]),
            target_language=playlist.target_language,
            language_variety=playlist.variety,
            words_per_short=int(self.config.raw["content"]["words_per_short"]),
            dialogue_turns_per_long=int(self.config.raw["content"]["dialogue_turns_per_long"]),
        )
        validate_unique_titles(pack, reserved_titles=reserved_titles)
        validate_unique_topics(pack, existing_topics=existing_topics)
