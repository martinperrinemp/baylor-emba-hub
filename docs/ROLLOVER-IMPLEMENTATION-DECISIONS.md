# Spring 2027 rollover — owner-approved design decisions

**Decided: December 19, 2026. Status: implementation specification, not yet implemented.**
This document records the enrolled Hub owner's design choices. It does **not** approve any Spring coursework, claim to have checked Canvas, merge a code change, or authorize a production deployment. Implement through small reviewed PRs. Related: [active roadmap](ROADMAP.md), [safe import](SEMESTER-IMPORT.md), [tracker continuity](READING-AND-SEMESTER-ROLLOVER.md).

## 1. Product boundaries

- One existing GitHub/Cloudflare public Hub, with one private Google Sheet and one ChatGPT/Claude Project per student, carried across terms. No automatic Canvas feed and no schoolwork submissions through this Hub.
- The existing website is a **read-only cohort dashboard and course reference**, useful even if a classmate does not use an AI assistant. It is not a Canvas replacement for official assignments, submission, grading or communications.
- Keep its current simple layout; add an obvious **Courses → Active | Previous** distinction. Prefer upcoming current-term course information first; allow earlier-term course and assignment records to remain reachable.
- Spring 2027 rollover is active. More complex community submissions/Discord, Tips & Resources, Deals, homepage redesign stay deferred pending interest.

## 2. Baylor period identity and lifecycle

- Baylor's Dallas EMBA program uses **five trimesters**. The Class of 2028 sequence for this Hub is **Fall 2026 → Spring 2027 → Summer 2027 → Fall 2027 → Spring 2028 (graduation term)**. Internal stable IDs: `2026-fall`, `2027-spring`, `2027-summer`, `2027-fall`, `2028-spring`; user-facing labels retain Baylor's Fall/Spring/Summer names and `period_type: trimester`. The owner listed Fall 2027 twice; the first position is interpreted as the already-completed **Fall 2026**, not a second Fall 2027. The month/date of graduation is not derived from the term label and should be confirmed separately from the actual cohort calendar.
- Introduce a term registry or equivalent validated metadata with a single `active_term_id`, documented start/end boundaries when source-confirmed, an archival/current flag, and dates/source provenance. Do not invent dates or assume the general university semester calendar exactly matches the Dallas cohort's course period.
- **Activation event:** on the next **owner-approved semester import publication**, the system atomically switches `active_term_id` to the newly imported term and makes the former term Previous. This is a publish-triggered rollover, **not** an unsupervised wall-clock date or time-based job.
- Tag existing Fall 2026 assignments/prep with their term without renaming any stable ID or rewriting grades/statuses. Course-offering identity distinguishes the same course code taught in different terms. Only reviewed new items enter the active term.
- Preserve historical records and old deadlines, including superseded and cancelled entries, while keeping cancelled items out of active work lists.

## 3. Assignment knowledge — required fields where available

Per new assignment, capture:
1. **Title, course offering, module, type and due date** with Chicago timezone and separate `submission_due_at`, `presentation_at`, `official_due_at` where relevant; unknown dates remain null.
2. **Instructions:** factual, concise, public-safe paraphrase of the instructor's stated requirements, clearly distinct from interpretations.
3. **Deliverables:** required outputs, length/format, submission mechanism, individual/group requirements, dependencies, and required sections if specified.
4. **Grading criteria:** criterion labels and any explicit point allocations or weights.
5. **Points and course-grade impact:** total points possible **and** explicitly stated percentage of the final course grade when provided. Category weights and individual weights are not interchangeable. If calculating a percentage from documented weighting rules, store it as `derived_estimate` with formula, assumptions and source references; do not calculate when extra credit, drops, unequal items or other rules make it unreliable. Null is better than a guessed percentage. Any high/low-stakes guidance is interpretive and must not override mandatory requirements.
6. **Restrictions:** academic-integrity, allowed resources, collaboration, format, resubmission or other stated limitations.
7. **AI policy:** retrieve assignment-specific guidance first; otherwise consult verified course/syllabus-level guidance. Unknown policy means **no permission inferred**. If assignment and syllabus/instructor evidence disagree, **flag the contradiction**, identify the supporting source/checked date for both, refrain from asserting permission, and direct the student to the current official instructions/instructor. Store policy evidence in `data/ai-policies.json` with appropriate course-offering/assignment scope.

Scope, exclusions and cancellations are part of instructions/restrictions as appropriate, and their amendments must be first-class events. All fields may be partial; absence is reported, never filled by inference.

Do not publish full protected instructions/rubrics verbatim, Canvas tokenized links, private messages, case texts, classmates' data, personal grades, or raw uploaded source documents. Review against both source accuracy and public-safety constraints before publication.

## 4. Source provenance, freshness, and changes

For each independently checkable field group (at least **dates**, **instructions**, **deliverables**, **grading/points/weights**, **restrictions/scope**, and **AI policy**) persist:
- safe source description/type and a stable source reference or reference ID;
- source-issued/updated date **if actually stated/known**;
- `last_checked_at` = the actual human comparison date, not the assistant's reading date, commit date or import date;
- `effective_at` for an announced change when known;
- `verification_status` and `review_basis` (e.g., owner checked supplied source vs student-reported verbal update vs not checked);
- `published_at` / revision on approved publication when useful.

**Owner approval to publish** and **source verification** are different facts. A maintainer's confirmation is an owner-attested Hub publication, not an independent live Canvas audit. Do not advance the checked dates of unrelated fields when updating a date, scope or rubric. If a source is stale or unchecked, show this clearly and direct students to current official instructions.

Maintain the active current record and **append-only revision history** in `data/changes.json`. Preserve each material change's assignment ID, precise field path, prior/new values (or concise public-safe diff), source/review basis, changed/effective/published dates when known, and revision. This supports a UI/AI phrase such as **"Updated from the original assignment: scope changed; grading not rechecked"**. The original public-safe baseline must remain reconstructible; an amendment must not silently replace history.

**Example:** if the original exam summary covers Sections 1–6 and a verified instructor update removes 5–6, store a scope amendment with original/current scope and dated evidence; leave unrelated rubric freshness as it was. If classmates disagree about whether a deliverable was cancelled, treat it as a **conflict** until a confirmed review, not a majority vote.

## 5. Provenance hierarchy and personal notes

Every assistant response about an assignment must distinguish:
- **Hub source-backed requirements / rubric:** public, structured, verified or explicitly provisional, with source/checked date.
- **Owner-reviewed amendments:** shareable, dated revisions to the Hub; approval status is explicit.
- **A student's own notes / memories / class recollection:** private to that student by default and **never silently promoted** to public authority. For example, "the professor said Part 1 is most important" can inform the student's private planning but is not a rubric or official weighting without source verification.
- **Assistant suggestions:** optional interpretation and planning advice, labeled separately from the assignment requirements.

Source ranking uses current, confirmed instructor/Canvas directions above older course/assignment descriptions, but **recency alone does not prove authority**. When sources clash, surface the conflict and avoid guessing. Never imply a private note came from a verified Hub record.

## 6. Academic integrity and optional assignment help

- The project's default is **inform, plan, clarify, explain expectations, and optionally review a student's own reasoning**. Do not proactively offer to write papers, produce submitted assignments, or complete assessed work.
- Only offer **assignment guidance when the student asks or opts in**. Show applicable assignment AI policy, then course/syllabus fallback, and unknown/conflicted status before advising on permitted forms of help. Do not treat a permissive general syllabus as overriding a narrower assignment restriction.
- Do not author assessed papers or other substantive assessed submissions through the Hub's agent workflow. Label distinctions between the professor's requirements, user notes and AI interpretations. Keep private help and student notes out of public GitHub.
- The Hub can govern **its own project instructions and public records**; it cannot control what a classmate does in a separate AI chat or guarantee compliance on every platform. Do not imply institutional endorsement or prove a negative about behavior outside this project.

## 7. Manual import and two-stage owner review

1. The owner supplies authorized Spring material together in chat, course by course, with the class schedule, syllabus, Canvas-visible assignment metadata and later amendments where known. No automated Canvas access or independent Canvas connector.
2. Extract **public-safe metadata only**, split into assignments/prep/course sessions/course-level rules, normalize stable IDs and term/offering, surface source conflicts and missing information. Extracted information is **proposed**, not verified.
3. Return a **human-readable preview here**, including title/due date, instructions, deliverables, grading/points/weights, restrictions/AI policy, freshness by group, and material gaps. Include a completeness report and differences from prior Hub content.
4. Stage only public-safe candidate structured records **on a review branch/pull request** in GitHub and provide the direct link. **A GitHub PR in a public repository is publicly visible even before merge**—never put raw/restricted originals or personally identifying details in the PR. The owner can compare the proposed records with their authorized originals privately.
5. Wait for the owner's explicit **"approved"** or requested corrections. **Owner-approved workflow decision (December 19, 2026):** the owner compares each extracted draft with the very materials they supplied; their approval means **"verified against the supplied materials and approved for Hub publication"**, subject to any explicitly flagged exceptions. Record both the check basis and its actual date as `owner_verified_against_supplied_materials`; no independent live Canvas verification occurred. The AI must first show the draft and link to the public-safe GitHub PR; the owner can reject or correct individual items. A PR is not auto-published. No publication simply from uploading files.
6. On approval, merge/publish only the reviewed public-safe data, increment `knowledge_revision`, append relevant source-aware changes, update term active/previous state and deploy/verify the public Hub. Preserve any unknowns and owner-attested (not independently Canvas-verified) status.
7. Refresh the downloadable starter for new students; existing students' AI retrieves current public IDs, asks before appending missing private rows, and verifies read-back. Never reset or automatically mark prior work completed.

**Validation has distinct levels:**
- *Machine validation:* schema, unique IDs, date-zone consistency, term links, required source labels, sane grading percentages, permissions and no private-data leakage.
- *Human content review:* the owner explicitly confirms that the published summaries **match the supplied materials** and approves the release; mark approved fields as owner-verified against supplied materials, with the actual comparison date. An unchecked/unclear field stays unverified even if the batch is otherwise approved.
- *External currency:* no direct Canvas connection, so current Canvas/instructor status **is not independently guaranteed** and must never be presented as such.

## 8. Minimum acceptance tests before Spring release

- The active Courses view shows Spring 2027 and Previous shows Fall 2026; no early term switch before owner-approved import.
- A returning student can reconcile Spring IDs without duplicate rows or losing historical statuses; cancelled assignments stay historical.
- An assignment's instructions, deliverables, points, course-weight status, restrictions and AI policy are visible to AI clients via public data, with missing data openly identified.
- A scope change demonstrates an original-to-current diff; due-date change leaves rubric freshness unchanged.
- A private student note claiming an unofficial priority cannot override rubric weights or enter public Hub.
- A course-level AI policy is used only as a documented fallback; conflicts and unknown permissions are flagged, with no offer to author assessed work.
- The assignment dashboard remains usable without AI and does not imply Canvas replacement.
- GitHub branch/PR holds **only public-safe** information, and release occurs only after explicit owner sign-off; check the deployment and data feed afterward.

**Next engineering deliverable:** a small reviewable PR implementing term-aware records, the above provenance/guidance schema, and tests; then a second PR implementing Active/Previous course presentation and AI-readable guidance. Import Spring assignments **after** the schema and review workflow have been tested.
