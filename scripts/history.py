"""Check published revision links and compare field evidence with a trusted base."""
from collections import defaultdict

from rollover import BASES, check_date

REVIEW_GROUPS = {
    "submission_due_at": "dates",
    "presentation_at": "dates",
    "official_due_at": "dates",
    "record_status": None,
    "ai_policy_ids": "ai_use",
    "guidance.instructions_summary": "instructions",
    "guidance.deliverables": "deliverables",
    "guidance.grading": "grading",
    "guidance.restrictions": "restrictions",
    "guidance.scope": "scope",
}
EVIDENCE = ("source_reference", "review_basis", "last_checked_at")


def _value(record, path):
    for key in path.split("."):
        if not isinstance(record, dict) or key not in record:
            return None
        record = record[key]
    return record


def check_history(data):
    manifest = data["manifest"]
    changes = data["changes"]["changes"]
    assignments = {a["id"]: a for a in data["assignments"]["records"]}
    prep = {p["id"] for p in data["prep"]["records"]}
    assert changes and len(changes) == manifest["knowledge_revision"], "Missing revision"
    assert len({c["id"] for c in changes}) == len(changes), "Duplicate change ID"
    assert changes[-1]["id"] == manifest["last_approved_change_id"], "Stale manifest"
    latest = {}
    for revision, change in enumerate(changes, start=1):
        assert type(change["knowledge_revision"]) is int and change["knowledge_revision"] == revision
        assert change["date"]
        check_date(change["date"])
        for name, known in (("assignment", assignments), ("prep", prep)):
            if name + "_ids" in change:
                ids = change[name + "_ids"]
                assert len(ids) == len(set(ids)) == change[name + "_count"] and set(ids) <= set(known)
        # Early bulk corrections and cancellations include additional field edits.
        edits = change.get("field_corrections", []) + change.get("related_field_changes", [])
        if "field" in change:
            edits = [change] + edits
        for edit in edits:
            aid = edit.get("assignment_id", change.get("assignment_id"))
            field = edit["field"]
            assert aid in assignments, "Change references unknown assignment"
            assert change.get("course_id", assignments[aid]["course_id"]) == assignments[aid]["course_id"]
            assert "old_value" in edit and "new_value" in edit
            if (aid, field) in latest:
                assert edit["old_value"] == latest[aid, field], "Broken field history"
            latest[aid, field] = edit["new_value"]
        # The original five revisions predate field-specific review evidence.
        if revision > 5 and edits:
            assert change.get("status") == "approved_by_enrolled_repository_maintainer"
            assert all(isinstance(change.get(k), str) and change[k].strip() for k in EVIDENCE)
            assert change["review_basis"] in BASES - {"not_checked"}
            check_date(change["last_checked_at"])
            assert change["last_checked_at"] <= change["date"]
            check_date(change.get("effective_at"))
            check_date(change.get("source_issued_at"))
            if change.get("source_issued_at"):
                assert change["source_issued_at"] <= change["last_checked_at"]
    for (aid, field), value in latest.items():
        assert _value(assignments[aid], field) == value, "Catalog disagrees with field history"


def _check_assignment_edits(old, new, events):
    supported_reviews = defaultdict(list)
    for field, group in REVIEW_GROUPS.items():
        if field not in events and _value(old, field) == _value(new, field):
            continue
        assert field in events, f"Missing change for {field}"
        event = events[field][-1]
        if group:
            review = new.get("field_reviews", {}).get(group)
            assert review and all(event[k] == review[k] for k in EVIDENCE), "Change lacks matching evidence"
        supported_reviews[group].append(event)
    for field, amendments in events.items():
        assert amendments[0]["old_value"] == _value(old, field), "Incorrect prior value"
        for earlier, later in zip(amendments, amendments[1:]):
            assert earlier["new_value"] == later["old_value"], "Broken field history"
        assert amendments[-1]["new_value"] == _value(new, field), "Incorrect updated value"

    # A deadline event can support a dates review only. A stand-alone recheck
    # (e.g. a rubric re-read with no grading change) needs its own dated event.
    previous = old.get("field_reviews", {})
    current = new.get("field_reviews", {})
    for group in previous.keys() | current.keys():
        if previous.get(group) == current.get(group):
            continue
        review = current.get(group)
        supporting = supported_reviews[group]
        path = f"field_reviews.{group}"
        if path in events:
            supporting.append(events[path][-1])
        assert review and any(all(event[k] == review[k] for k in EVIDENCE)
                              for event in supporting), f"Missing independent {group} review"


def check_transition(before, after):
    """Compare validated snapshots to detect unlogged edits and ID reuse."""
    previous = before["changes"]["changes"]
    changes = after["changes"]["changes"]
    assert changes[:len(previous)] == previous, "Published history is append-only"
    additions = defaultdict(lambda: defaultdict(list))
    for event in changes[len(previous):]:
        if "field" in event:
            additions[event["assignment_id"]][event["field"]].append(event)
    for name, key in (("prep", "records"), ("ai-policies", "policies"), ("assignments", "records")):
        current = {item["id"]: item for item in after[name][key]}
        for old in before[name][key]:
            aid = old["id"]
            assert aid in current, "Published IDs cannot be removed or renamed"
            new = current[aid]
            if "term_id" not in old:
                # The initial Fall migration may only add identity tags.
                original = {k: v for k, v in new.items() if k not in {"term_id", "course_offering_id"}}
                assert new["term_id"] == "2026-fall" and original == old, "Fall migration changed content"
                continue
            assert old["course_id"] == new["course_id"]
            assert old["term_id"] == new["term_id"], "IDs cannot move between terms"
            # Other kinds of amendments need their own event model before publication.
            if name != "assignments":
                assert old == new, "Changing published prep or policies requires a reviewed migration"
            else:
                tracked = set(REVIEW_GROUPS) | {"guidance", "field_reviews"}
                assert all(old.get(k) == new.get(k) for k in old.keys() | new.keys() if k not in tracked), \
                    "Untracked assignment edit"
                _check_assignment_edits(old, new, additions[aid])
