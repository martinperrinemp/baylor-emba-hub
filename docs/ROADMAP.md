# EMBA Cohort Hub | Active roadmap

**Updated: December 19, 2026.** This is an unofficial, student-maintained resource for the Baylor MBA in Dallas Class of 2028. The Hub's shared GitHub catalogs provide academic reference data; each student's private ChatGPT/Claude Project and Google Sheet preserve their own progress.

## December 2026 owner decision

- **Pilot: closed for roadmap sequencing.** The owner reports successful independent end-to-end testing. Do not interpret this as measured classmate adoption or proof that every account/plan supports Sheets writes.
- **Active priority: Spring 2027 semester rollover** (previously priority 6). Reuse the existing Hub, student Projects, and private Sheets; preserve historical records.
- **Deferred until evidence of further classmate interest:** (previously priorities 2–5) self-service deadline-change approvals and Discord alerts, Cohort Tips & Resources, Student Deals & Benefits, and homepage reorganization. The owner has been able to publish verified corrections independently; continue that manual process in the meantime.
- Do not enable Cloudflare intake, launch new notifications, or create public student accounts to complete rollover.

## Now: Spring 2027 rollover

**Owner-approved implementation details:** [Spring rollover decisions](ROLLOVER-IMPLEMENTATION-DECISIONS.md). Five trimesters: **Fall 2026 → Spring 2027 → Summer 2027 → Fall 2027 → Spring 2028 (graduation term)**. The owner confirms that final approval of imported records will mean **verified against the materials they supplied**, not independently checked against live Canvas. The term-aware import and assignment knowledge extensions are still **pending implementation**. Existing website is a read-only academic dashboard; the requested Courses → Active / Previous presentation is a scoped rollover change.

| Sequence | Workstream | Acceptance criterion |
| --- | --- | --- |
| **1. Source intake** | Collect current, student-authorized Spring syllabi, course schedules, assignments and prep instructions. | All new course offerings and the first upcoming class weekend are mapped; unknown or conflicting details explicitly flagged. No automated Canvas access. |
| **2. Term-aware catalog** | Introduce stable `term_id` and course-offering identity where necessary; tag Fall records without changing IDs. | Active Spring term can be selected while older semesters, history, and private progress stay intact. |
| **3. Assignment guidance and freshness** | Extend the import model for shareable summaries of assignment purpose/instructions, deliverables, grading criteria/weights, scope/exclusions, and source-specific dates. | AI can answer a grounded assignment question, distinguish absent from outdated information, and explain which sections were later removed. **Not implemented yet.** See [Semester Import](SEMESTER-IMPORT.md). |
| **4. Calendar and public view** | Import Spring assignment/prep records and course-session mapping; add current-term/default filters, preserve history, and refresh any downloadable academic materials. | Upcoming and past views agree with the canonical JSON and the next class weekend's course-specific preparation. |
| **5. Student tracker continuity** | Refresh the blank starter for new students; existing students approve a per-conversation missing-ID reconciliation. | Existing private statuses are not overwritten, no historical IDs are removed, and missing rows are appended with blank statuses only after authorization. No background sync claim. |
| **6. QA and publication** | Check against current course guidance, run data/app tests, review changes, advance manifest revision, publish, and verify the live Hub. | Multiple test cases cover old/new term filtering, cancelled assignments, a revised grading/scope note, provenance dates, and one returning student's non-destructive private-sheet reconciliation. |

**First useful milestone:** correctly show the courses and preparation for the scheduled January 8–9, 2027 class weekend, with current sources and any unverified details clearly identified. That weekend's date is already in `data/program-calendar.json`; Spring course-session and assignment details still require import.

## Deferred backlog (do not block rollover)

| Former priority | Initiative | Revisit when |
| --- | --- | --- |
| 2 | Self-service deadline-change approvals and optional cohort Discord alerts | More than owner-maintained corrections are needed or classmates request change submissions. |
| 3 | Cohort Tips & Resources knowledge base | Students show interest in contributing and maintaining reusable study material. |
| 4 | Student Deals & Benefits | There is demonstrated interest and a maintainer for expiring offers. |
| 5 | Resource-first homepage reorganization | Classmate usage and feedback justify added navigation/content. |

Maintain the existing GitHub Issue correction path and manual owner updates; reports never auto-publish. Keep `INTAKE_ENABLED=false`.

## Assignment information policy for rollover

The public catalog can contain **brief, factual, shareable** summaries of instructions, requirements, assessment/rubric criteria, point totals or weights, and scope changes. It must not mirror copyrighted/proprietary Canvas assignment text, reproduce restricted case content, expose instructor-private correspondence, or store anyone's personal grades. An assistant should be able to say **when each information category was last checked, against which safe source description, and what remains unverified**. The import/check process must distinguish an original source publication date from the date a human last reviewed that source; neither should be inferred from the Git commit date. See [Semester Import](SEMESTER-IMPORT.md).

Changed due dates, assessment scope, directions, and grading criteria should retain old/new values and review provenance in `data/changes.json`, with `knowledge_revision` advanced after approved publication. Do not assume the latest posted date implies other fields were rechecked. Academic integrity/AI-use restrictions remain governed by separate, source-checked `data/ai-policies.json`; missing information is unknown, not permission.

## Operating and coding principles

- `data/assignments.json`, `data/prep.json`, `data/program-calendar.json`, `data/changes.json`, and `data/manifest.json` remain the canonical public sources. Existing private `EMBA Personal Progress` Google Sheets hold student-confirmed status only.
- Current Canvas, syllabus, and instructor instructions always supersede the unofficial Hub. Manually import metadata from materials a student is authorized to view; never scrape Canvas, publish tokens, or copy restricted originals to public GitHub.
- Use [Reading & Semester Rollover](READING-AND-SEMESTER-ROLLOVER.md) for stable-ID reconciliation and [Semester Import](SEMESTER-IMPORT.md) for safe source extraction.
- For coding, prefer small scoped PRs with validation and owner review. Do not automatically merge, deploy, enable intake, configure Discord secrets, or publish course requirements without owner authorization.
- The prior platform decision remains: ChatGPT and Claude supported through tested workflows; Gemini not recommended. Students' actual connector permissions can vary. This roadmap's pilot closure does not mean all classmates use the Hub.

## Historical reference

[Archived roadmap](ROADMAP-HISTORY-2026-10-17.md) · [Operational handoff](PROJECT-HANDOFF.md) · [Change process](CHANGE-PROCESS.md) · [Architecture](ARCHITECTURE.md).
