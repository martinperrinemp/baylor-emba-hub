# Manual trimester import

Canvas and the instructor govern official requirements. GitHub stores public-safe summaries for student assistants and supplies the website's class logistics. The owner compares proposed records directly with the authorized materials they provide, then separately approves publication. Record that comparison as `owner_verified_against_supplied_materials` with the actual check date.

## Prepare the first Spring batch

1. Privately collect the current course list, timetable, syllabi, assignment briefs, rubrics or weighting rules, required prep, and any AI restrictions the owner is authorized to see. Start with the next class weekend and the assignments and prep needed for it. Identify missing items or disagreements with their affected fields.
2. Prepare a private human-readable review list by course. Summarize titles, dates, points and weights, prep, and restrictions. Use short, shareable paraphrases. Keep original materials, permissioned links, private messages, grades, progress, personal calendars, and credentials in private services.
3. Stage a public-safe draft after the owner checks that the proposed content can be shared. Append new records with term `2027-spring`, canonical offering IDs such as `fiction-101-2027-spring`, and unique stable record IDs. Keep the Fall catalog, active term, revision and approved history in place during staging.

| Feed | What to record |
| --- | --- |
| `data/program-calendar.json` | Use `class_dates` for the shared class-weekend date ranges. Append exact blocks to `course_sessions`. Each block has `id`, `term_id`, `course_id`, `course_offering_id`, `date`, Chicago-local `start_time` and `end_time` in HH:MM or null, and `field_review`. Preserve `fall_2026_sessions`. |
| `data/assignments.json` | Use separate `submission_due_at`, `official_due_at` and `presentation_at` with the correct Chicago offset. Leave unknowns null. Record possible points and course weight under `guidance.grading`, with an explicit, derived estimate, or unknown basis. Record formula and assumptions only for checked estimates. Keep an independent review for each populated guidance group and dates. |
| `data/prep.json` | Record reading or prep title, module, required/optional status when known, and the preparation or discussion date. Link `class_session_id` when the source identifies the block. Use `assignment_ids` or assignment `prep_ids` where supported. Only include approved public links accepted by validation. |
| `data/ai-policies.json` | Capture course or assignment scope against the same offering. Keep `verified_permission` false for unknown, conflicting, expired, or ambiguous evidence. Preserve restrictions and ask the instructor for unresolved cases. |
| `data/open-alerts.json` | Note material unresolved source conflicts with safe summaries and match the manifest's urgent alert count. |

For each source review, capture its safe type and reference, issue date if known, actual human check date, effective date if known, verification status, and review basis. Review dates and grading independently. Code-ready fictional examples are in [the import tests](../tests/test_import.py) and [assignment fixtures](../tests/test_rollover.py).

## Validate and review

Install the validation requirements, then run the snapshot validator, the base comparison, and the tests. Compare against the actual branch base used for the import PR.

```sh
python -m pip install -r requirements-validation.txt
python scripts/validate.py
python scripts/validate.py --base-ref <base-commit>
python -m unittest discover -s tests
node --test cloudflare/test/*.test.mjs
```

Inspect the staged diff for source review, accidental private content, stable IDs, exact date/offsets, and missing requirements. The validator checks shape, links and snapshot size. The owner confirms source accuracy and public-safe wording. Use the draft feeds or provide them privately for a candidate answer, since the Worker reads the published files on `main`.

## Prepare the release after explicit owner approval

In the release change, set `active_term_id` to the approved next term, set that term to `active`, mark earlier terms `previous`, and leave later terms `planned`. Append one change with `change_type: term_activation`, the previous and next term IDs in `old_value` and `new_value`, the actual publication date, `status: approved_by_enrolled_repository_maintainer`, and the next revision. Include the matching assignments and schedule in the same snapshot. Update manifest revision, last approved change ID, date, and status, and update the registry notes. Preserve any unknown term boundaries. An approval marker in JSON records a decision. Actual publication requires the owner's explicit authorization.

Use separate old/new change events for subsequent material assignment edits. A deadline change retains the prior value and its own review evidence. Grading or scope needs its own event and source check. Keep private status rows by stable ID and add missing IDs with blank statuses only with consent.

After authorized publication, the owner uses their usual ChatGPT or Claude conversation to ask for coursework by class and inclusive dates, explain the importance of tasks from points or course weight, and plan prep for the next class weekend. Check source freshness, history, and private Sheet behavior as part of normal use. Report unsupported sources or incomplete coursework candidly and confirm changes with the instructor.
