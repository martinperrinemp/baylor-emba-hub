# Phase 1 — Trimester schema and source-aware assignment guidance

**Status:** Draft PR only. No new Spring coursework, merge, or deployment.

## Built

- data/terms.json lists all five Class of 2028 trimesters. Fall 2026 remains the active **catalog** until a later owner-approved Spring import. Start/end dates are null until supplied and verified; Spring 2028 is the expected graduation term, not a confirmed ceremony date.
- **Additive metadata only**: term_id and course_offering_id tag the existing 58 Fall assignments, 104 prep entries, and 3 historical AI policies. All original assignment IDs, dates, text, cancellations and revision 5 remain unchanged. No student-specific progress is stored.
- The assignment schema defines optional public-safe instructions, deliverables, grading criteria/points, percentage of course grade (explicit/derived estimate/not provided), restrictions, and exam scope. Each independently changeable category has its own source issue date, human check date, effective date, verification status and review basis.
- scripts/rollover.py validates term/offering links, privacy, individual source checks and weights; it also provides a **conservative** course-level AI policy fallback and exact structured permission/prohibition conflict detection. It cannot resolve free-text policy ambiguity without human review.
- The read-only public API allowlist includes terms.json for future use. The current web dashboard is unchanged in this phase.
- tests/test_rollover.py covers regression behavior and hypothetical Spring assignments, never real Spring coursework.

## Intentionally pending

- Courses Active/Previous interface and new-student starter regeneration.
- Spring 2027 academic materials; owner review **against supplied sources**, not live Canvas.
- Change-history publication for future revised rubrics/scope; existing change history is preserved.
- Any activation of Spring, merge, or Cloudflare deployment.

## Check locally

    python scripts/validate.py
    python -m unittest discover -s tests -v
    node --test cloudflare/test/*.test.mjs
    node --check cloudflare/src/public.mjs

Existing GitHub Actions PR validation runs the Python and Node tests. Changes in this stacked draft PR are relative to the documentation branch from PR #19, not yet merged into main. No knowledge revision is advanced merely by staging code.
