"""Permission must fail closed both in the catalog and at point of use."""
from datetime import date, timedelta
import unittest

from catalog_fixture import validate_catalog
from test_rollover import policy, row, source
from rollover import resolve_ai_policy


def validate_policies(*policies, assignment=None):
    def add(data):
        data["assignments"]["records"].append(assignment or row())
        data["ai-policies"]["policies"].extend(policies)
    return validate_catalog(add)


class PolicyTests(unittest.TestCase):
    def test_course_fallback_and_assignment_scope_through_validate(self):
        course = policy()
        self.assertTrue(validate_policies(course))
        self.assertTrue(resolve_ai_policy(row(), [course])["verified_permission"])
        specific = policy("assignment")
        self.assertTrue(validate_policies(course, specific))
        for bad in (dict(course, assignment_id="fiction-paper"),
                    dict(course, assignment_id=None),
                    dict(specific, assignment_id="missing"),
                    dict(specific, course_id="OTHER", course_offering_id="other-2027-spring"),
                    dict(specific, allowed_uses_captured=[42])):
            with self.subTest(bad=bad), self.assertRaises(AssertionError):
                validate_policies(bad)

    def test_unchecked_conflicted_stale_or_ambiguous_cannot_authorize(self):
        p = policy("assignment")
        for change in [
            dict(field_review=dict(source("needs_verification", "not_checked"), last_checked_at=None)),
            dict(field_review=source("conflicted", "student_reported")),
            dict(field_review=dict(source(), source_reference="Different reference")),
            dict(field_review=dict(source(), effective_at="2099-01-01")),
            dict(field_review=dict(source(), last_checked_at="2099-01-01")),
            dict(valid_through=(date.today() - timedelta(days=2)).isoformat()),
            dict(valid_through=None), dict(allowed_uses_captured=[]),
            dict(allowed_uses_captured=["Writing assessed papers"], restricted_uses_captured=[]),
            dict(restricted_uses_captured=["Do not use chatbots to generate ideas"]),
            dict(source_reference="unknown", field_review=dict(source(), source_reference="unknown")),
            dict(title="AI use forbidden"),
            dict(open_questions="Unsure whether AI is allowed"),
        ]:
            with self.subTest(change=change):
                bad = dict(p, **change)
                self.assertFalse(resolve_ai_policy(row(), [bad])["verified_permission"])
                with self.assertRaises(AssertionError):
                    validate_policies(bad)

    def test_conflicts_in_both_directions_at_any_scope(self):
        for left, right in [("course", "assignment"), ("assignment", "course"),
                            ("assignment", "assignment"), ("course", "course")]:
            with self.subTest(left=left, right=right):
                allow = policy(left)
                deny = dict(policy(right), id="second", restricted_uses_captured=[" BRAINSTORMING "],
                            allowed_uses_captured=["Editing"])
                result = resolve_ai_policy(row(), [allow, deny])
                self.assertEqual(result["status"], "conflicted")
                self.assertFalse(result["verified_permission"])
                self.assertEqual({s["id"] for s in result["evidence"]}, {allow["id"], "second"})
                with self.assertRaises(AssertionError):
                    validate_policies(allow, deny)

    def test_conflict_inside_one_policy_and_semantic_uncertainty(self):
        p = dict(policy("assignment"), restricted_uses_captured=["Brainstorming"])
        self.assertEqual(resolve_ai_policy(row(), [p])["status"], "conflicted")
        with self.assertRaises(AssertionError):
            validate_policies(p)
        for restriction in ["All AI use", "AI-assisted idea generation", "No generative tools"]:
            broad = dict(policy(), allowed_uses_captured=[], restricted_uses_captured=[restriction],
                         verified_permission=False)
            result = resolve_ai_policy(row(), [broad, policy("assignment")])
            self.assertFalse(result["verified_permission"])
            self.assertTrue(result["requires_human_review"])

    def test_every_applicable_source_matters(self):
        specific = policy("assignment")
        for course in (policy("course", "needs_verification"),
                       dict(policy(), valid_through="2026-01-03"),
                       dict(policy(), verified_permission=False)):
            self.assertFalse(resolve_ai_policy(row(), [course, specific])["verified_permission"])
        a = row()
        a["field_reviews"]["ai_use"] = source("conflicted", "student_reported")
        self.assertFalse(resolve_ai_policy(a, [specific])["verified_permission"])
        a["ai_policy_ids"] = [specific["id"]]
        with self.assertRaises(AssertionError):
            validate_policies(specific, assignment=a)
        self.assertFalse(resolve_ai_policy(row(), [])["verified_permission"])

    def test_explicit_links_must_apply_to_this_record(self):
        other = dict(row(), id="fiction-other", ai_policy_ids=["fiction-assignment"])
        other["field_reviews"]["ai_use"] = source()
        def add(data):
            data["assignments"]["records"].extend([row(), other])
            data["ai-policies"]["policies"].append(policy("assignment"))
        with self.assertRaises(AssertionError):
            validate_catalog(add)
        other["ai_policy_ids"] = ["ent-5342-paper-1-ai-guidance"]
        with self.assertRaises(AssertionError):
            validate_catalog(add)

    def test_ambiguous_assignment_evidence_requires_human_review(self):
        for restriction in ("All AI use is forbidden, including brainstorming.", "Brainstorming"):
            a = row()
            a["guidance"]["restrictions"] = [restriction]
            self.assertFalse(resolve_ai_policy(a, [policy()])["verified_permission"])
        for key in ("note", "title"):
            a = dict(row(), **{key: "No AI allowed"})
            self.assertFalse(resolve_ai_policy(a, [policy()])["verified_permission"])
        a = row()
        a["guidance"]["scope"]["excluded"] = ["All AI use"]
        self.assertFalse(resolve_ai_policy(a, [policy()])["verified_permission"])
        a = row()
        a["guidance"]["instructions_summary"] = "Do not use chatbots for ideas."
        self.assertFalse(resolve_ai_policy(a, [policy()])["verified_permission"])
        a = row()
        a["field_reviews"]["ai_use"] = dict(source(), effective_at="2099-12-31")
        self.assertFalse(resolve_ai_policy(a, [policy()])["verified_permission"])

    def test_course_conflict_in_empty_offering_or_mixed_case(self):
        deny = dict(policy(), id="deny", allowed_uses_captured=[], verified_permission=False,
                    restricted_uses_captured=["All AI use"])
        with self.assertRaises(AssertionError):
            validate_catalog(lambda d: d["ai-policies"]["policies"].extend([policy(), deny]))
        deny["course_id"] = "fiction 101"
        with self.assertRaises(AssertionError):
            validate_policies(policy(), deny)
        self.assertFalse(resolve_ai_policy(row(), [policy(), deny])["verified_permission"])


    def test_malformed_evidence_never_falls_back_to_other_grant(self):
        for bad in (dict(policy("assignment"), assignment_id=None),
                    dict(policy("assignment"), field_review=None)):
            self.assertFalse(resolve_ai_policy(row(), [policy(), bad])["verified_permission"])
