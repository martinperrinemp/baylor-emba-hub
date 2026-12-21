# Phase 1 — trimester schema and assignment guidance

**Draft on hold for review.** This implements the [rollover design](ROLLOVER-IMPLEMENTATION-DECISIONS.md) on the documentation branch of #19. No Spring publication, Canvas connection, intake change or deployment.

## Catalog and safety checks

- `data/terms.json` lists all five trimesters. The checked-in registry keeps Fall 2026 active. An approved import can advance to the next trimester with a matching activation event. Unknown boundaries stay null. Spring 2028 is the expected graduation term.
- The initial migration adds term and offering IDs to 58 assignments, 104 prep entries and three provisional policies. The PR comparison permits only additive identity tags on those records. Revision 5, cancellations and old dates stay intact. Three superseded aggregates have date-only values. Their exact historical IDs and dates are the only exceptions to Chicago timestamps.
- The validator checks all ten Worker snapshots for sensitive fields, links and the 256,000-byte limit. The Worker also bounds streamed bytes and validates the basic registry shape. Reads always target approved data on main. A missing upstream registry produces a non-cacheable 502 until publication.
- Machine checks cannot establish ownership, copyright, personal context or the meaning of free text. Review public-safe paraphrases **before pushing**. Keep originals, private progress and credentials out of the branch. Existing public prep link forms and the single unchanged, unverified template candidate are the only link exceptions.
- Draft 2020-12 schemas cover the registry and assignment, prep and AI policy records. Python adds cross-record, evidence and safety rules. Use uppercase course codes and the lower-case hyphenated code plus term for each offering. Assignment `prep_ids`, prep `assignment_ids`, replacement and policy links must resolve within the offering. Existing class session links must match the Fall schedule.

## Evidence and changes

Supply separate `field_reviews` for dates, instructions, deliverables, grading, restrictions, scope and linked AI policies when present. An owner's actual comparison against supplied materials is an attestation. It never proves current Canvas content. Unknown dates stay null. A source issue date cannot follow the human check. A future effective date can record a pending change.

An explicit course weight comes from the source. A derived estimate needs `weight_formula`, `weight_assumptions` and checked grading evidence. Review the formula and its applicability manually. Use `not_provided` with null percentage and formula for unreliable or missing weights. Partial criteria are allowed within the known totals.

The PR base comparison protects published IDs and append-only history. Later deadline and guidance edits need old/new events matching the relevant field review. A separate recheck of an unchanged rubric needs a `field_reviews.grading` event. Changes to existing prep, policy and other unmodeled fields remain blocked pending a reviewed amendment model. This phase does not implement an importer or approve records.

## AI permissions

Course policies omit `assignment_id`. Assignment policies require it. Resolve via `resolve_ai_policy` at use time. A stored flag describes one source only. Check the returned `allowed_uses` for the specific activity. Never use it to authorize writing assessed work.

- Use assignment-specific evidence first, with course fallback. Apply all relevant restrictions in either direction and within each scope. Only the intersection of explicitly allowed uses can pass. Missing, stale, unchecked, conflicted or ambiguous evidence calls for human verification.
- A positive flag needs a matching verified `field_review`, source reference, actual check date and an explicit, evidence-backed `valid_through` date inclusive in Chicago. Never invent an expiry or extend it from a deadline change. Absent a supported validity window, leave the flag false. Review expired grants before publication.
- The controlled uses are brainstorming, editing, research, image generation and slide generation. Restrictions also recognize writing assessed papers and all AI use. Unclassified restrictions, narrative policy conditions and unanswered questions cannot confer permission. Keep such evidence with a false flag and ask the instructor. A human must resolve ambiguity before any grant.

## Reproduce

Use Python 3.12 in an isolated environment and Node 22. Replace the example base with the local Git revision under review when needed.

```sh
python -m pip install -r requirements-validation.txt
python scripts/validate.py
python scripts/validate.py --base-ref 4e0bfdf
python -m unittest discover -s tests -v
node --test cloudflare/test/*.test.mjs
node --check cloudflare/src/public.mjs
(cd cloudflare && npm test && npm run check)
```

The fictional fixtures exercise the complete validator. No real Spring content is bundled. The three inherited guide checks are tracked independently in #22. Student assistants select active and historical records from the registry. Course sessions use the existing calendar feed. See the [manual import runbook](SEMESTER-IMPORT.md) for staging, source review and activation.
