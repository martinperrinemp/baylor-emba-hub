"""Boundary checks for the feeds used by the Worker and assignment consumers."""
import unittest

from catalog_fixture import validate_catalog
from test_rollover import row, source


def add_assignment(item):
    return validate_catalog(lambda data: data["assignments"]["records"].append(item))


class CatalogTests(unittest.TestCase):
    def test_bad_record_and_envelope_shapes(self):
        for edit in (
            lambda d: d["assignments"]["records"][0].pop("title"),
            lambda d: d["prep"]["records"][0].update(due_or_discuss_date="2027-02-31"),
            lambda d: d["assignments"]["records"][0].update(submission_due_at="not a date"),
            lambda d: d["ai-policies"]["policies"][0].update(allowed_uses_captured="editing"),
            lambda d: d["assignments"].update(timezone="UTC"),
            lambda d: d["terms"].update(notes="é" * 128000),
            lambda d: d["terms"]["terms"].pop(),
            lambda d: d["terms"]["terms"][0].update(start_date="2026-02-29"),
        ):
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                validate_catalog(edit)

    def test_no_early_activation_even_with_consistent_flags(self):
        def activate(data):
            registry = data["terms"]
            registry["active_term_id"] = "2027-spring"
            registry["terms"][0]["status"] = "previous"
            registry["terms"][1]["status"] = "active"
            data["changes"]["changes"] = [
                event for event in data["changes"]["changes"] if event.get("change_type") != "term_activation"
            ]
        with self.assertRaises(AssertionError):
            validate_catalog(activate)

    def test_chicago_offsets_and_nonexistent_local_time(self):
        self.assertTrue(add_assignment(dict(row(), submission_due_at="2027-04-01T23:59:00-05:00")))
        for stamp in ("2027-03-14T02:30:00-06:00", "2027-04-01T23:59:00-06:00",
                      "2027-03-05T23:59:00+09:00", "2027-03-05T23:59:00", "2027-03-05"):
            with self.subTest(stamp=stamp), self.assertRaises(AssertionError):
                add_assignment(dict(row(), submission_due_at=stamp))

    def test_checked_dates_and_new_fall_guidance(self):
        for change in (dict(source_issued_at="2026-01-03"), dict(last_checked_at="2099-01-01"),
                       dict(effective_at="2026-04-31"), dict(source_reference="   ")):
            item = row()
            item["field_reviews"]["grading"].update(change)
            with self.subTest(change=change), self.assertRaises(AssertionError):
                add_assignment(item)
        with self.assertRaises(AssertionError):
            validate_catalog(lambda d: d["assignments"]["records"][0].update(guidance=row()["guidance"]))

    def test_preparation_and_replacement_links(self):
        def valid(data):
            aid = data["assignments"]["records"][0]["id"]
            a = data["assignments"]["records"][0]
            prep = next(p for p in data["prep"]["records"] if p["course_id"] == a["course_id"])
            a["prep_ids"] = [prep["id"]]
            prep["assignment_ids"] = [aid]
        self.assertTrue(validate_catalog(valid))
        for edit in (
            lambda d: d["prep"]["records"][0].update(assignment_ids=["fiction-paper"]),
            lambda d: d["prep"]["records"][0].update(class_session_id="missing"),
            lambda d: d["prep"]["records"][0].update(course_offering_id="ent-5342-extra-2026-fall"),
            lambda d: d["assignments"]["records"][0].update(superseded_by=["fiction-paper"]),
            lambda d: d["assignments"]["records"][-1].update(prep_ids=[d["prep"]["records"][0]["id"]]),
        ):
            def invalid(data):
                data["assignments"]["records"].append(row())
                edit(data)
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                validate_catalog(invalid)

    def test_grading_and_derived_weight_require_checked_support(self):
        item = row()
        grading = item["guidance"]["grading"]
        grading.update(course_weight_basis="derived_estimate", weight_formula="30 / 2")
        with self.assertRaises(AssertionError):
            add_assignment(item)
        grading["weight_assumptions"] = "Two equally weighted papers, no drops"
        self.assertTrue(add_assignment(item))
        item["field_reviews"]["grading"] = dict(source("needs_verification", "not_checked"),
                                                  last_checked_at=None, source_reference=None)
        with self.assertRaises(AssertionError):
            add_assignment(item)
        for change in (dict(total_points=30), dict(total_points=False), dict(total_points=float("inf")),
                       dict(course_weight_basis="not_provided"), dict(course_weight_percent=None),
                       dict(course_weight_percent=-1), dict(course_weight_percent=101),
                       dict(criteria=[dict(label="A", points=90, percent_of_assignment=None),
                                      dict(label="B", points=None, percent_of_assignment=90)]),
                       dict(criteria=[dict(label="Criterion", points=30, percent_of_assignment=90)])):
            item = row()
            item["guidance"]["grading"].update(change)
            with self.subTest(change=change), self.assertRaises(AssertionError):
                add_assignment(item)

    def test_new_fall_assignment_cannot_claim_legacy_dates(self):
        item = dict(row(), term_id="2026-fall", course_offering_id="fiction-101-2026-fall",
                    submission_due_at="2026-10-01T23:59:00-05:00", last_verified_at="2026-12-01")
        review = item["field_reviews"].pop("dates")
        with self.assertRaisesRegex(AssertionError, "Each supplied field needs its own source review"):
            add_assignment(item)
        item["field_reviews"]["dates"] = review
        self.assertTrue(add_assignment(item))

    def test_existing_fall_dates_only_qualify_when_unchanged(self):
        # Use a historical row whose prior date is not already tied to a change event.
        def edit(data):
            item = data["assignments"]["records"][0]
            item["submission_due_at"] = "2026-10-01T23:59:00-05:00"
        with self.assertRaisesRegex(AssertionError, "Each supplied field needs its own source review"):
            validate_catalog(edit)
