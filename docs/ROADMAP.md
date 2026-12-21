# EMBA Cohort Hub | Active roadmap

**Updated: December 19, 2026.** This is an unofficial, student-maintained resource for the Baylor MBA in Dallas Class of 2028. The Hub's shared GitHub catalogs provide academic reference data; each student's private ChatGPT/Claude Project and Google Sheet preserve their own progress.

## AI-first product direction

Canvas and current instructor guidance govern academic requirements. GitHub is the canonical shared catalog of public-safe coursework metadata. Each student uses their own ChatGPT or Claude assistant to retrieve coursework, compare deadlines and grading stakes, prepare for class, and make a study plan.

The website is for AI onboarding, updated instructions, cohort resources and tools, class weekends, and travel logistics. A simple upcoming list may read from the same GitHub catalog. Keep academic maintenance in GitHub and official coursework in Canvas. Keep personal progress, availability, and calendar information in student-owned services.

## Now — Spring 2027 rollover

1. Review the Phase 1 corrections and the trimester import validation. Keep Fall active until the owner authorizes the Spring release.
2. Follow the [manual import runbook](SEMESTER-IMPORT.md) to prepare owner-reviewed course sessions, assignments, prep, grading information, and AI policies. Preserve the Fall IDs and change history.
3. Use the updated [assistant instructions](../cloudflare/public/downloads/EMBA-Agent-Instructions.txt) to answer an inclusive date-range and class question, explain the grading basis, and prepare for the next relevant weekend. The owner will use their existing assistant and private tracker in normal EMBA coursework and report gaps as they arise.

The published design covers five trimesters from Fall 2026 through Spring 2028. The AI-first direction governs the student experience. Active and previous term selection lives in the assistant workflow, with a simple logistics view on the website. The earlier [design decisions](ROLLOVER-IMPLEMENTATION-DECISIONS.md) still govern catalog identity, source review, approval, and history.

## Deferred backlog (do not block rollover)

| Former priority | Initiative | Revisit when |
| --- | --- | --- |
| 2 | Self-service deadline-change approvals and optional cohort Discord alerts | More than owner-maintained corrections are needed or classmates request change submissions. |
| 3 | Cohort Tips & Resources knowledge base | Students show interest in contributing and maintaining reusable study material. |
| 4 | Student Deals & Benefits | There is demonstrated interest and a maintainer for expiring offers. |
| 5 | Website redesign and advanced academic filtering | Revisit only if student use warrants it. |
| — | New Canvas, calendar, and student-data integrations | Defer while the existing assistant and student-owned services meet the need. |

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
