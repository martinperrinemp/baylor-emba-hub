"""Regression tests: fictional Spring coursework only; no real imported Spring records."""
import copy
from datetime import date, timedelta
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from rollover import check_assignment, check_policy, check_review, check_terms, resolve_ai_policy
from validate import validate


def source(status="verified", basis="owner_verified_against_supplied_materials"):
    return dict(verification_status=status, review_basis=basis, source_type="syllabus",
                source_reference="Fictional course source checked against provided material",
                source_issued_at="2026-01-01", last_checked_at="2026-01-02", effective_at=None)


def row():
    return dict(id="fiction-paper", course_id="FICTION 101", term_id="2027-spring",
                course_offering_id="fiction-101-2027-spring", title="Fictional final",
                source_type="syllabus", verification_status="needs_verification",
                submission_due_at="2027-03-05T23:59:00-06:00", presentation_at=None,
                official_due_at=None, guidance=dict(
                    instructions_summary="Explain the fictional case in your own words.",
                    deliverables=["One paper, written by the student"],
                    grading=dict(total_points=100, course_weight_percent=15,
                                 course_weight_basis="explicit", weight_formula=None,
                                 criteria=[dict(label="Analysis", points=60, percent_of_assignment=60)]),
                    restrictions=["Writing assessed papers"],
                    scope=dict(included=["Unit 1"], excluded=["Unit 2"])),
                field_reviews={k: source() for k in (
                    "dates", "instructions", "deliverables", "grading", "restrictions", "scope")})


def policy(scope="course", status="verified"):
    p = dict(id="fiction-" + scope, course_id="FICTION 101",
             term_id="2027-spring", course_offering_id="fiction-101-2027-spring",
             policy_scope=scope, verification_status=status,
             verified_permission=(status == "verified"),
             source_reference=source()["source_reference"],
             valid_through=(date.today() + timedelta(days=10)).isoformat(),
             allowed_uses_captured=["Brainstorming"],
             restricted_uses_captured=["Writing assessed papers"],
             field_review=source() if status == "verified" else source(status, "student_reported"))
    if scope == "assignment":
        p["assignment_id"] = "fiction-paper"
    return p


class RolloverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = json.loads((ROOT / "data/terms.json").read_text())
        cls.ids = check_terms(cls.terms)

    def test_existing_catalog_preserved_and_valid(self):
        self.assertTrue(validate())
        a = json.loads((ROOT / "data/assignments.json").read_text())["records"]
        prep = json.loads((ROOT / "data/prep.json").read_text())["records"]
        self.assertEqual((len(a), len(prep)), (58, 104))
        self.assertEqual({r["term_id"] for r in a + prep}, {"2026-fall"})
        exam = next(r for r in a if r["id"] == "qba-5330-final-final-exam")
        cancelled = next(r for r in a if r["id"] == "qba-5330-module-5-module-5-deliverable")
        self.assertEqual(exam["submission_due_at"], "2026-12-15T23:59:00-06:00")
        self.assertEqual(cancelled["record_status"], "cancelled")
        self.assertIsNone(cancelled["submission_due_at"])
        self.assertEqual(json.loads((ROOT / "data/manifest.json").read_text())["knowledge_revision"], 5)

    def test_five_terms_and_no_premature_spring_activation(self):
        self.assertEqual([t["id"] for t in self.terms["terms"]],
                         ["2026-fall", "2027-spring", "2027-summer", "2027-fall", "2028-spring"])
        self.assertEqual(self.terms["active_term_id"], "2026-fall")
        self.assertEqual([t["status"] for t in self.terms["terms"]],
                         ["active", "planned", "planned", "planned", "planned"])
        self.assertTrue(self.terms["terms"][-1]["graduation_term"])
        self.assertTrue(all(t["start_date"] is None for t in self.terms["terms"]))

    def test_reject_duplicate_active_term(self):
        terms = copy.deepcopy(self.terms)
        terms["terms"][1]["status"] = "active"
        with self.assertRaises(AssertionError):
            check_terms(terms)

    def test_new_assignment_with_source_review_passes(self):
        check_assignment(row(), self.ids)

    def test_new_deadline_needs_timezone_and_own_review(self):
        a = row()
        a["submission_due_at"] = "2027-03-05"
        with self.assertRaises(AssertionError):
            check_assignment(a, self.ids)
        a = row()
        del a["field_reviews"]["dates"]
        with self.assertRaises(AssertionError):
            check_assignment(a, self.ids)

    def test_wrong_trimester_and_offering_rejected(self):
        for key, value in (("term_id", "2028-winter"), ("course_offering_id", "other-2027-spring")):
            a = row()
            a[key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):
                check_assignment(a, self.ids)

    def test_review_cannot_be_verified_by_unchecked_student_note(self):
        r = source("verified", "student_reported")
        with self.assertRaises(AssertionError):
            check_review(r)
        r = source()
        r["last_checked_at"] = None
        with self.assertRaises(AssertionError):
            check_review(r)
        r = source("needs_verification", "not_checked")
        r["last_checked_at"] = None
        check_review(r)

    def test_updated_deadline_does_not_update_rubric_date(self):
        a = row()
        a["field_reviews"]["dates"]["last_checked_at"] = "2026-02-01"
        check_assignment(a, self.ids)
        self.assertEqual(a["field_reviews"]["grading"]["last_checked_at"], "2026-01-02")

    def test_grading_percentages_and_formula_require_evidence(self):
        a = row()
        g = a["guidance"]["grading"]
        g["course_weight_percent"] = None
        g["course_weight_basis"] = "not_provided"
        check_assignment(a, self.ids)
        g["course_weight_percent"] = 12
        g["course_weight_basis"] = "derived_estimate"
        with self.assertRaises(AssertionError):
            check_assignment(a, self.ids)
        g["weight_formula"] = "36 / 3"
        g["weight_assumptions"] = "Three equally weighted papers, no drops"
        check_assignment(a, self.ids)
        g["course_weight_percent"] = 150
        with self.assertRaises(AssertionError):
            check_assignment(a, self.ids)

    def test_rubric_cannot_exceed_points_or_percent(self):
        a = row()
        a["guidance"]["grading"]["criteria"].append(dict(
            label="Additional", points=50, percent_of_assignment=50))
        with self.assertRaises(AssertionError):
            check_assignment(a, self.ids)

    def test_private_grades_and_canvas_links_rejected(self):
        for key, value in (("student_grade", 90),
                           ("personal_status", "Submitted"),
                           ("instructions_summary", "https://baylor.instructure.com/private")):
            a = row()
            a["guidance"][key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):
                check_assignment(a, self.ids)

    def test_course_policy_and_missing_assignment_rejected(self):
        a = row()
        check_policy(policy("course"), self.ids, {a["id"]: a})
        p = policy("assignment")
        p["assignment_id"] = "missing"
        with self.assertRaises(AssertionError):
            check_policy(p, self.ids, {a["id"]: a})

    def test_ai_permission_unknown_fallback_and_conflict(self):
        a = row()
        course = policy("course")
        self.assertEqual(resolve_ai_policy(a, [])["status"], "unknown")
        self.assertEqual(resolve_ai_policy(a, [course])["applied_policy_ids"], [course["id"]])
        specific = policy("assignment", "needs_verification")
        self.assertEqual(resolve_ai_policy(a, [course, specific])["status"], "unverified")
        specific = policy("assignment")
        specific["allowed_uses_captured"] = ["Writing assessed papers"]
        result = resolve_ai_policy(a, [course, specific])
        self.assertEqual(result["status"], "conflicted")
        self.assertFalse(result["verified_permission"])

    def test_new_unverified_policy_cannot_grant_permission(self):
        a = row()
        p = policy("course", "needs_verification")
        p["verified_permission"] = True
        with self.assertRaises(AssertionError):
            check_policy(p, self.ids, {a["id"]: a})


if __name__ == "__main__":
    unittest.main()
