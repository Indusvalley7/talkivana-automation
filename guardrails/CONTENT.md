# Talkivana Content Rules

## Audience-facing title uniqueness

- Every Short and long-video heading must be materially distinct from every uploaded, scheduled,
  or published Talkivana heading.
- Singular/plural changes, punctuation changes, adding `German`, or swapping generic words such as
  `vocabulary`, `lesson`, `Short`, and `video` do not create a new title.
- A title collision must be repaired before rendering or upload. Never use a number suffix as the
  only distinction.
- Treat a collision as automatic self-correction. Replace the whole lesson angle using the
  tracker-filtered tutor recovery plan and continue generation. A collision alone must not be sent
  to the owner as a terminal failure while unused tutor recovery angles and request budget remain.

## Topic-history uniqueness

- Before every primary generation and revision, read the checked-in
  `tracker/publishing_schedule.xlsx` Schedule Matrix and compare the proposed lessons with every
  existing video and Short entry.
- Supplement the workbook entries with current GitHub Issue history so a newly proposed or pending
  pack cannot be repeated before the tracker refresh completes.
- Do not repeat an existing broad lesson family by changing only the setting, wording, objects, or
  title. If all configured starter areas are already represented, choose a genuinely different
  practical A1 domain.
- If the workbook is missing, unreadable, or lacks the expected video-title column, fail closed and
  create no approval Issue.

- Create exactly two vocabulary Shorts and two linked conversation lessons in every pack.
- Every Short contains only Standard German words or verbs, their English meanings, part of speech,
  and simplified English pronunciation. No example sentences belong in a Short.
- Every long video contains complete conversation lines and sentences, not a grammar lecture.
- Each Short's vocabulary must appear verbatim in its linked conversation.
- The Short is normally scheduled one day before the linked conversation.
- If final approval misses an intended same-day slot, use the earliest safe catch-up time instead
  of rolling that asset to the same slot on the next day. Apply the configured API safety delay
  and catch-up separation, and exclude that exceptional timing from slot-performance scoring.
- Use English first, then Standard German, then repeat the same German naturally.
- Keep English above German in the teaching view, with simplified pronunciation below German.
- Never speak or spell out the simplified pronunciation guide. It is a visual aid only.
- End each long lesson with the complete coherent conversation in German only, spoken once in natural order.
- Give every character in the final conversation a distinct fixed approved voice. If there are more
  characters than approved voices, stop before rendering instead of reusing or inventing a voice.
- Never stretch or slow German audio in a way that changes pronunciation.
- Use Standard German used in Germany. Do not use dialect spellings or regional dialect lessons.
- Every long-video YouTube description uses the approved channel template. Only the lesson-topic
  and situation placeholders may change, and both are derived from the approved video heading.
- Every Short description contains only its approved content summary, the sentence
  `Talkivana — Real Conversations.`, and the configured language-learning hashtags. Never expose
  a Pack ID, Asset ID, or synthetic-narration notice in a public Short description.
- Never emit Markdown `**` markers into YouTube descriptions. The automated bold emphasis uses
  API-safe Unicode display characters only for the explicitly approved highlighted phrases.
- Build progressive, original, practical beginner situations within the runtime adaptive
  curriculum gate. Do not introduce A2 until that gate explicitly permits it.
- Make each scenario, objective, wording, and learning progression materially distinct.
- Avoid recent vocabulary unless deliberate review is named and pedagogically useful.
- Do not include URLs, purchases, engagement bait, claims of fluency, or calls to subscribe.
- Avoid generic or interchangeable mass-produced lessons.
