"""Published revisions must explain edits without refreshing unrelated evidence."""
from copy import deepcopy
import unittest

from catalog_fixture import catalog, validate_catalog
from history import check_history, check_transition
from test_rollover import row


class HistoryTests(unittest.TestCase):
    def test_manifest_and_historical_references(self):
        for edit in (
            lambda d: d["changes"]["changes"].pop(),
            lambda d: d["manifest"].update(last_approved_change_id="missing"),
            lambda d: d["changes"]["changes"][1].update(knowledge_revision=1),
            lambda d: d["changes"]["changes"][0]["prep_ids"].pop(),
            lambda d: d["changes"]["changes"][2].update(assignment_id="missing"),
            lambda d: d["changes"]["changes"][4]["related_field_changes"][0].update(
                new_value="2026-12-11T23:59:00-06:00"),
        ):
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                validate_catalog(edit)

    def test_preserve_catalog_through_additive_tagging(self):
        tagged = catalog()
        original = deepcopy(tagged)
        for name, key in (("assignments", "records"), ("prep", "records"), ("ai-policies", "policies")):
            original[name][key] = [record for record in original[name][key] if record["term_id"] == "2026-fall"]
            for record in original[name][key]:
                del record["term_id"], record["course_offering_id"]
        check_transition(original, tagged)
        for edit in (
            lambda d: d["assignments"]["records"][0].update(id="renamed"),
            lambda d: d["assignments"]["records"][0].update(record_status="cancelled"),
            lambda d: d["prep"]["records"][0].update(term_id="2027-spring"),
            lambda d: d["prep"]["records"][0].update(verification_status="conflicted"),
            lambda d: d["changes"]["changes"][0].update(summary="rewritten"),
        ):
            changed = deepcopy(tagged)
            edit(changed)
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                check_transition(original, changed)

    def test_deadline_event_cannot_also_refresh_grading(self):
        before = catalog()
        before["assignments"]["records"].append(row())
        after = deepcopy(before)
        item = after["assignments"]["records"][-1]
        old = item["submission_due_at"]
        item["submission_due_at"] = "2027-03-06T23:59:00-06:00"
        review = item["field_reviews"]["dates"]
        review["last_checked_at"] = "2027-02-01"
        with self.assertRaises(AssertionError):
            check_transition(before, after)
        revision = before["manifest"]["knowledge_revision"] + 1
        event = dict(status="approved_by_enrolled_repository_maintainer", id="fiction-extension", knowledge_revision=revision, date="2027-02-01",
                     assignment_id=item["id"], field="submission_due_at",
                     old_value=old, new_value=item["submission_due_at"], **review)
        after["changes"]["changes"].append(event)
        after["manifest"].update(knowledge_revision=revision, last_approved_change_id=event["id"])
        check_history(after)
        check_transition(before, after)
        event["old_value"] = None
        with self.assertRaises(AssertionError):
            check_transition(before, after)
        event["old_value"] = old
        item["field_reviews"]["grading"]["last_checked_at"] = "2027-02-01"
        with self.assertRaises(AssertionError):
            check_transition(before, after)

    def test_scope_amendment_preserves_original_and_independent_evidence(self):
        before = catalog()
        before["assignments"]["records"].append(row())
        after = deepcopy(before)
        item = after["assignments"]["records"][-1]
        review = item["field_reviews"]["scope"]
        review["last_checked_at"] = "2027-02-01"
        old = item["guidance"]["scope"]
        item["guidance"]["scope"] = {"included": [], "excluded": ["Unit 1", "Unit 2"]}
        revision = before["manifest"]["knowledge_revision"] + 1
        event = dict(status="approved_by_enrolled_repository_maintainer", id="fiction-scope", knowledge_revision=revision, date="2027-02-01",
                     assignment_id=item["id"], field="guidance.scope",
                     old_value=old, new_value=item["guidance"]["scope"], **review)
        after["changes"]["changes"].append(event)
        after["manifest"].update(knowledge_revision=revision, last_approved_change_id=event["id"])
        check_history(after)
        check_transition(before, after)
        event["source_reference"] = "Different evidence"
        with self.assertRaises(AssertionError):
            check_transition(before, after)
        item["field_reviews"]["scope"] = before["assignments"]["records"][-1]["field_reviews"]["scope"]
        with self.assertRaises(AssertionError):
            check_transition(before, after)
        event["status"] = "proposed"
        with self.assertRaises(AssertionError):
            check_history(after)

    def test_untracked_edits_after_migration(self):
        before = catalog()
        for name, group, field in (("ai-policies", "policies", "assignment_id"),
                                   ("prep", "records", "title"), ("assignments", "records", "title")):
            after = deepcopy(before)
            after[name][group][0][field] = "changed"
            with self.assertRaises(AssertionError):
                check_transition(before, after)

    def test_deadline_amendments_chain_from_base_to_current(self):
        before = catalog()
        before["assignments"]["records"].append(row())
        after = deepcopy(before)
        assignment = after["assignments"]["records"][-1]
        field = "submission_due_at"
        review = assignment["field_reviews"]["dates"]
        amendments = []
        base_revision = before["manifest"]["knowledge_revision"]
        for revision, day in enumerate((6, 7), start=base_revision + 1):
            review["last_checked_at"] = f"2026-02-0{day}"
            date = f"2027-03-0{day}T23:59:00-06:00"
            amendments.append(dict(
                id=f"fiction-revision-{revision}", knowledge_revision=revision,
                date=review["last_checked_at"], status="approved_by_enrolled_repository_maintainer",
                assignment_id=assignment["id"], field=field,
                old_value=assignment[field], new_value=date, **review,
            ))
            assignment[field] = date
        after["changes"]["changes"].extend(amendments)
        after["manifest"].update(knowledge_revision=revision, last_approved_change_id=amendments[-1]["id"])
        self.assertTrue(validate_catalog(lambda data: data.update(after)))
        check_transition(before, after)
        for index, key, message in ((0, "old_value", "Incorrect prior value"),
                                    (1, "old_value", "Broken field history"),
                                    (1, "new_value", "Incorrect updated value"),
                                    (1, "source_reference", "Change lacks matching evidence")):
            bad = deepcopy(after)
            bad["changes"]["changes"][base_revision + index][key] = "mismatch"
            with self.subTest(index=index, key=key), self.assertRaisesRegex(AssertionError, message):
                check_transition(before, bad)

    def test_round_trip_amendment_checks_final_date_evidence(self):
        before = catalog()
        before["assignments"]["records"].append(row())
        after = deepcopy(before)
        assignment = after["assignments"]["records"][-1]
        field = "submission_due_at"
        review = assignment["field_reviews"]["dates"]
        original = assignment[field]
        values = ("2027-03-06T23:59:00-06:00", original)
        for offset, value in enumerate(values, start=1):
            revision = before["manifest"]["knowledge_revision"] + offset
            review["last_checked_at"] = f"2026-02-0{offset + 5}"
            event = dict(
                id=f"fiction-round-trip-{revision}", knowledge_revision=revision,
                date=review["last_checked_at"], status="approved_by_enrolled_repository_maintainer",
                assignment_id=assignment["id"], field=field,
                old_value=assignment[field], new_value=value, **review,
            )
            after["changes"]["changes"].append(event)
            assignment[field] = value
        after["manifest"].update(knowledge_revision=revision, last_approved_change_id=event["id"])
        self.assertTrue(validate_catalog(lambda data: data.update(after)))
        check_transition(before, after)
        # Both final values now equal the base. The last event must still agree with the review.
        review["last_checked_at"] = before["assignments"]["records"][-1]["field_reviews"]["dates"]["last_checked_at"]
        with self.assertRaisesRegex(AssertionError, "Change lacks matching evidence"):
            check_transition(before, after)
