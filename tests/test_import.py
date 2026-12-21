"""Exercise the manual import path with fictional metadata only."""
import unittest

from catalog_fixture import validate_catalog
from test_rollover import policy, row, source


def stage(data):
    # Model the first import regardless of which term the seed catalog publishes.
    registry = data["terms"]
    registry["active_term_id"] = "2026-fall"
    for term in registry["terms"]:
        term["status"] = "active" if term["id"] == "2026-fall" else "planned"
    events = data["changes"]["changes"]
    events[:] = [event for event in events if event.get("change_type") != "term_activation"]
    for revision, event in enumerate(events, start=1):
        event["knowledge_revision"] = revision
    data["manifest"].update(knowledge_revision=len(events), last_approved_change_id=events[-1]["id"])
    data["program-calendar"].setdefault("course_sessions", [])
    assignment = row()
    assignment["prep_ids"] = ["fiction-prep"]
    data["assignments"]["records"].append(assignment)
    data["prep"]["records"].append({
        "id": "fiction-prep", "title": "Read the fictional topic summary",
        "course_id": assignment["course_id"], "term_id": assignment["term_id"],
        "course_offering_id": assignment["course_offering_id"], "module": "Module 1",
        "due_or_discuss_date": "2027-03-05", "verification_status": "needs_verification",
        "date_meaning": "class_session_discussion_date_only_NOT_a_canvas_submission_deadline",
        "class_session_id": "fiction-session", "assignment_ids": [assignment["id"]],
    })
    data["program-calendar"]["course_sessions"].append({
        "id": "fiction-session", "date": "2027-03-05", "start_time": "09:00", "end_time": "10:30",
        "course_id": assignment["course_id"], "term_id": assignment["term_id"],
        "course_offering_id": assignment["course_offering_id"], "field_review": source(),
    })
    data["ai-policies"]["policies"].append(policy("course", "needs_verification"))


def activate(data):
    stage(data)
    registry = data["terms"]
    registry["active_term_id"] = "2027-spring"
    registry["terms"][0]["status"] = "previous"
    registry["terms"][1]["status"] = "active"
    revision = data["manifest"]["knowledge_revision"] + 1
    event = dict(id="fiction-approved-import", knowledge_revision=revision, date="2026-02-01",
                 change_type="term_activation", status="approved_by_enrolled_repository_maintainer",
                 old_value="2026-fall", new_value="2027-spring")
    data["changes"]["changes"].append(event)
    data["manifest"].update(knowledge_revision=revision, last_approved_change_id=event["id"])


class ImportTests(unittest.TestCase):
    def test_stage_without_activating_and_validate_approved_import(self):
        self.assertTrue(validate_catalog(stage))
        self.assertTrue(validate_catalog(activate))

    def test_reject_invalid_session_links_and_times(self):
        for edit in (
            lambda d: d["program-calendar"]["course_sessions"][-1].update(start_time="24:00"),
            lambda d: d["program-calendar"]["course_sessions"][-1].update(date="2027-02-30"),
            lambda d: d["prep"]["records"][-1].update(class_session_id="session-2026-10-16-friday_1300"),
            lambda d: d["program-calendar"]["course_sessions"][-1].update(
                term_id="2027-summer", course_offering_id="fiction-101-2027-summer"),
        ):
            def invalid(data):
                stage(data)
                edit(data)
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                validate_catalog(invalid)

    def test_reject_unapproved_and_incomplete_activation(self):
        for edit in (
            lambda d: d["changes"]["changes"][-1].update(status="proposed"),
            lambda d: d["changes"]["changes"][-1].update(old_value="2027-fall"),
            lambda d: d["manifest"].update(knowledge_revision=5),
            lambda d: d["program-calendar"]["course_sessions"].clear(),
        ):
            def invalid(data):
                activate(data)
                edit(data)
            with self.subTest(edit=edit), self.assertRaises(AssertionError):
                validate_catalog(invalid)
