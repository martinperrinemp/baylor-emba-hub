"""Synthetic privacy regression cases for the complete validation path."""
import unittest

from catalog_fixture import validate_catalog


class PublicSafetyTests(unittest.TestCase):
    def test_private_fields_outside_guidance(self):
        for edit in (
            lambda d: d["assignments"]["records"][0].update(student_grade=0),
            lambda d: d["prep"]["records"][0].update(studentID="synthetic"),
            lambda d: d["terms"]["terms"][0].update(personal_status="synthetic"),
            lambda d: d["ai-policies"].update(private_notes=[]),
            lambda d: d["manifest"].update(googleSheetId="synthetic"),
            lambda d: d["resources"]["resources"][1].update(accessToken="synthetic"),
        ):
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                validate_catalog(edit)

    def test_private_fields_in_nested_arrays_and_change_paths(self):
        for name in ("scores", "earnedPoints", "Progress", "student-email", "group_members",
                     "student\u200bId", "ＧＲＡＤＥ", "privateKey", "OAuth_token", "raw_syllabus",
                     "ssn", "account_number", "canvas_user", "submission_date",
                     "account_id", "enrollment_id", "points_received", "student_action_required"):
            with self.subTest(name=name), self.assertRaises(AssertionError):
                validate_catalog(lambda d: d["lessons-learned"]["lessons"].append(
                    {"detail": [{name: "synthetic"}]}))
        with self.assertRaises(AssertionError):
            validate_catalog(lambda d: d["changes"]["changes"][-1].update(field="details.student_grade"))

    def test_prose_is_checked_across_feeds(self):
        for value in (
            "contact fictional@example.invalid", "Authorization: Bearer synthetic",
            "source?access%5Ftoken%3Dsynthetic", "source api_key=synthetic",
            "-----BEGIN PRIVATE KEY-----", "student ID: synthetic",
            "See https://example.invalid/private", "docs.google.com/spreadsheets/d/synthetic",
            "See //canvas.example.invalid/course", "https%253A%252F%252Fexample.invalid",
            "https&#58;//example.invalid", "Other.instructure.com", "https://127.0.0.1",
            "grade: synthetic", "not_started", "See /feeds/calendars/user_1.ics",
            "/courses/1/files/2/download?verifier=synthetic", "My Student ID is 12345",
            "My score was 99 / 100.", "My grade was B+", "Student ID is xyz123", "Submitted 2027-04-01",
        ):
            with self.subTest(value=value), self.assertRaises(AssertionError):
                validate_catalog(lambda d: d["terms"].update(notes=value))
        for edit in (
            lambda d: d["changes"]["changes"][0].update(summary="?token=synthetic"),
            lambda d: d["program-calendar"]["class_dates"][0].update(note="file:///private"),
            lambda d: d["open-alerts"]["alerts"].append({"notes": ["?key=synthetic"]}),
            lambda d: d["assignments"]["records"][0].update(title="See https://example.invalid"),
        ):
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                validate_catalog(edit)

    def test_reviewed_link_shape_and_location_required(self):
        for url in ("https://www.youtube.com/watch?v=abcdefghijk&access_token=synthetic",
                    "https://joshdp34.github.io/QBA/../private",
                    "https://www.mckinsey.com/path#token=synthetic"):
            with self.subTest(url=url), self.assertRaises(AssertionError):
                validate_catalog(lambda d: d["prep"]["records"][0].update(external_resource_url=url))
        with self.subTest(case="copied candidate"), self.assertRaises(AssertionError):
            validate_catalog(lambda d: d["resources"]["resources"][1].update(
                url=d["resources"]["resources"][0]["url"]))
        with self.subTest(case="relative path"), self.assertRaises(AssertionError):
            validate_catalog(lambda d: d["resources"]["resources"][0].update(url="other/path"))
