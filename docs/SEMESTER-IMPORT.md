# Manual semester import

> **December 19, 2026 owner design decisions:** see [Spring rollover implementation decisions](ROLLOVER-IMPLEMENTATION-DECISIONS.md). That document now governs the desired assignment fields, grading weights, AI-policy fallback/conflict handling, source-dated history, student note separation, and explicit owner sign-off before publishing. The structure below remains an **illustrative design**, not an implemented importer.

**Updated: December 19, 2026.** No Canvas integration or personalized calendar feed is used. A designated volunteer prepares a reviewable, public-safe summary from current, **authorized** student-visible syllabi, assignments and instructor guidance. Fall 2026 import is already in the Hub; Spring 2027 rollover is now the active build.

## Current capability versus the intended Spring enhancement

**Implemented today:** `data/assignments.json` stores course/assignment IDs, titles, module, date fields, verification status, a source description, and a general `last_verified_at`. The original procedure allowed broad rubric and AI-use notes where redistribution was permitted.

**Not yet implemented:** a reliable structured import of full assignment instructions, grading/rubric criteria, point weights, exam scope/exclusions, and **separately dated evidence for each kind of guidance**. Uploading a syllabus or assignment description into chat does not automatically save those details into the Hub, and the current GitHub assignment schema does not define those guidance fields. The following is the approved *design target*, not a description of a working feature.

## Safe import procedure

1. **Acquire the sources through authorized access**: Spring syllabi, class-session timetable, Canvas assignment metadata/descriptions visible to the enrolled student, and shareable instructor updates. Do not automate Canvas login, scraping, APIs, feeds, Duo workarounds or private file links.
2. **Extract course and timing metadata**: `term_id`, course offering, stable new assignment ID, title, type, module, due date/time with America/Chicago offset, distinct presentation/submission dates, prerequisites, and linked prep/class-session needs. Do not rename or reuse Fall IDs; store an unknown date as `null`.
3. **Prepare a publishable assignment brief** when supported by source material:
   - Purpose and what the student is expected to do, paraphrased concisely.
   - Deliverables, allowed format/length, individual-versus-team requirements, submission method and relevant dependencies.
   - **Grading**: total possible points, course weight, and a concise criterion-by-criterion rubric/points/weights summary **only when explicitly supported and safe to share**. Do not store students' grades, submissions or scores.
   - **Scope**: topics, chapters, sections, requirements and exclusions; cancellations/waivers must be identified as subsequent changes, not silently folded into the initial description.
   - Applicable AI-use restrictions **with separate source confirmation** in `data/ai-policies.json`; never infer that AI drafting or other use is allowed.
4. **Attach provenance and freshness to the specific content**. For each meaningful group—`instructions`, `grading`, `scope`, `dates`, `ai_use`—record the source type and safe source reference, the source's issue/last-update date **if known**, the date a person actually checked it, and the verification status. Import/commit date is not a substitute for source date or checked date. If a subsection was not checked, leave its date `null` and mark it unverified even when another subsection was updated.
5. **Review for public safety and accuracy**. Summarize rather than copy full professor-authored instructions, detailed proprietary rubrics, restricted slides/cases, Canvas files, assignment screenshots, private instructor emails, tokens, names or any student-specific data. A reviewer can inspect authorized originals privately without posting them publicly. If sufficient shareable detail is unavailable, publish only the safe summary and clearly label the gap.
   - **Owner's confirmed review basis:** after receiving the proposed public-safe records here and as a GitHub draft PR, the owner compares the result with the original **materials they supplied**, requests corrections where necessary, and explicitly approves. This constitutes `owner_verified_against_supplied_materials` on the actual date of comparison, **not** independently validated/current Canvas data. A missing or disputed field remains unverified. Do not label the entire import verified solely because a preview was generated or a PR opened.
6. **Apply reviewed changes** to the canonical catalog using a scoped PR, preserve stable IDs and source notes, and log material changes to instructions, grading, exam coverage, cancellation and due dates with old/new values in `data/changes.json`. Advance `knowledge_revision` and update `data/manifest.json` only with an approved publication. Preserve relevant unresolved conflicts in `data/open-alerts.json`.
7. **Publish and check consumption**. Confirm the public Hub/API and student AI prompts can retrieve the source-aware guidance, label missing/stale fields, and distinguish active-term information from archived terms. Confirm old private Google Sheet statuses stay untouched, and current source instructions take precedence.

## Freshness and change example (hypothetical, not QBA course data)

Imagine an exam was originally described as covering Units 1–6. Later, a shareable instructor update removes two units:

- **Original exam scope**: Units 1–6; record the original source's date when known.
- **Updated exam scope**: Units 1–4; the excluded Units 5–6 are explicitly identified. Only publish this if a reviewer verifies the actual change against an authorized source.
- **Checked on**: the *actual day* the scope update was reviewed. An exam deadline might have a separate, older review date; refreshing one does not refresh the other.
- **Change history**: `data/changes.json` preserves the former scope, replacement scope, effective date if known, source, reviewer decision and revision.

An AI answering "What is on the final?" should report the reviewed scope, the scope's own checked date and source type, and warn when this is based on a student-maintained snapshot rather than a fresh Canvas check.

## Proposed record structure (documentation only; requires schema/import and UI work)

Keep the current assignment record intact, adding future fields under a namespaced object rather than changing established IDs. Illustrative—not actual Baylor work:

```json
{
  "id": "SAMPLE101-2027-spring-final",
  "term_id": "2027-spring",
  "course_offering_id": "SAMPLE101-2027-spring",
  "course_id": "SAMPLE101",
  "title": "Illustrative final assignment",
  "submission_due_at": "2027-03-05T23:59:00-06:00",
  "presentation_at": null,
  "official_due_at": null,
  "verification_status": "needs_verification",
  "source_type": "other",
  "source_reference": "Authorized source summarized privately; publishable reference only",
  "last_verified_at": null,
  "guidance": {
    "instructions_summary": "Brief, shareable paraphrase of what must be submitted.",
    "deliverables": ["One written report"],
    "grading": {
      "total_points": null,
      "course_weight_percent": null,
      "criteria": []
    },
    "scope": {
      "included": [],
      "excluded": []
    },
    "field_reviews": {
      "instructions": {
        "source_type": "syllabus",
        "source_reference": "Syllabus assignment listing; no restricted URL",
        "source_issued_at": null,
        "last_checked_at": null,
        "verification_status": "needs_verification"
      },
      "grading": {
        "source_type": null,
        "source_reference": null,
        "source_issued_at": null,
        "last_checked_at": null,
        "verification_status": "needs_verification"
      },
      "scope": {
        "source_type": null,
        "source_reference": null,
        "source_issued_at": null,
        "last_checked_at": null,
        "verification_status": "needs_verification"
      }
    }
  }
}
```

This example illustrates the target data semantics, **not an active public record or currently validated schema**. Implementation must decide and validate the exact names/types, cover per-field dates for deadlines and AI restrictions, and ensure human-readable and AI clients actually consume the new fields.

## Separation of concerns

The public Hub publishes only cohort-wide shareable assignment metadata and source-aware guidance. Each student's private tracker keeps their personal statuses and timestamps; there is no public gradebook. The Hub cannot guarantee up-to-the-minute Canvas accuracy. A user's AI may help interpret their own authorized course document privately, but that does not authorize republishing its text into public GitHub.
