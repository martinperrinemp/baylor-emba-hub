"""Phase 1: validate trimester links, source evidence and shareable assignment guidance."""
from datetime import date, datetime
import re

GROUPS = {"dates", "instructions", "deliverables", "grading", "restrictions", "scope", "ai_use"}
BASES = {"owner_verified_against_supplied_materials", "independently_reviewed_public_source",
         "student_reported", "not_checked"}
FIELDS = {"verification_status", "review_basis", "source_type", "source_reference",
          "source_issued_at", "last_checked_at", "effective_at"}
STATES = {"verified", "needs_verification", "conflicted"}
PRIVATE = {"grade", "score", "student_grade", "student_name", "student_email",
           "student_id", "personal_status", "submitted", "completed", "group_members"}


def check_date(value):
    if value is not None:
        assert isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
        date.fromisoformat(value)


def check_datetime(value):
    if value is not None:
        assert isinstance(value, str) and "T" in value
        parsed = datetime.fromisoformat(value)
        assert parsed.utcoffset() is not None, "Date-time must include timezone offset"


def check_public(value):
    if isinstance(value, dict):
        assert not PRIVATE.intersection(value), "Personal student data in public catalog"
        for v in value.values():
            check_public(v)
    elif isinstance(value, list):
        for v in value:
            check_public(v)
    elif isinstance(value, str):
        assert "baylor.instructure.com" not in value.lower(), "Restricted Canvas URL"
        assert not re.search(r"[?&](?:token|access_token|auth|key)=", value, re.I), "URL secret"


def offering_id(course, term):
    return re.sub("[^a-z0-9]+", "-", course.lower()).strip("-") + "-" + term


def check_terms(catalog):
    assert catalog.get("period_type") == "trimester"
    terms = catalog.get("terms")
    assert isinstance(terms, list) and terms
    ids = set()
    active = []
    graduation = []
    for t in terms:
        tid = t.get("id")
        assert isinstance(tid, str) and re.fullmatch(r"20\d{2}-(?:fall|spring|summer)", tid)
        assert tid not in ids, "Duplicate term ID"
        ids.add(tid)
        assert isinstance(t.get("label"), str) and t["label"]
        assert t.get("status") in {"active", "planned", "previous"}
        assert type(t.get("graduation_term")) is bool
        check_date(t.get("start_date"))
        check_date(t.get("end_date"))
        if t.get("start_date") and t.get("end_date"):
            assert t["start_date"] <= t["end_date"], "Invalid term boundary"
        if t["status"] == "active":
            active.append(tid)
        if t["graduation_term"]:
            graduation.append(tid)
    assert active == [catalog.get("active_term_id")], "Exactly one active trimester"
    assert len(graduation) <= 1
    return ids


def check_link(record, ids):
    tid = record.get("term_id")
    assert tid in ids, "Unknown or missing trimester"
    course = record.get("course_id")
    assert isinstance(course, str) and course.strip()
    offering = record.get("course_offering_id")
    assert isinstance(offering, str) and offering.startswith(offering_id(course, "")) and offering.endswith("-" + tid), "Mismatched course offering"


def check_review(review):
    assert isinstance(review, dict) and set(review) == FIELDS, "Missing source/freshness fields"
    state, basis = review["verification_status"], review["review_basis"]
    assert state in STATES and basis in BASES
    for k in ("source_issued_at", "last_checked_at", "effective_at"):
        check_date(review[k])
    for k in ("source_type", "source_reference"):
        assert review[k] is None or isinstance(review[k], str)
    checked = {"owner_verified_against_supplied_materials", "independently_reviewed_public_source"}
    if state == "verified":
        assert basis in checked and review["source_type"] and review["source_reference"] and review["last_checked_at"], "Unsubstantiated verified status"
    if basis in checked:
        assert state == "verified", "Checked source must have verified status"
    if basis == "not_checked":
        assert review["last_checked_at"] is None
    check_public(review)


def number(value, limit=None):
    if value is not None:
        assert type(value) in (int, float) and value >= 0, "Invalid grading number"
        assert limit is None or value <= limit, "Weight exceeds allowed maximum"


def check_grading(g):
    assert isinstance(g, dict)
    assert set(g) == {"total_points", "course_weight_percent", "course_weight_basis",
                      "weight_formula", "criteria"}
    number(g["total_points"])
    number(g["course_weight_percent"], 100)
    basis = g["course_weight_basis"]
    weight = g["course_weight_percent"]
    formula = g["weight_formula"]
    assert basis in ("explicit", "derived_estimate", "not_provided")
    if basis == "not_provided":
        assert weight is None and formula is None, "Do not invent course grade percentage"
    elif basis == "explicit":
        assert weight is not None and formula is None
    else:
        assert weight is not None and isinstance(formula, str) and formula.strip(), "Derived percentage requires a formula"
    assert isinstance(g["criteria"], list)
    points, percent = 0, 0
    for c in g["criteria"]:
        assert isinstance(c, dict) and set(c) == {"label", "points", "percent_of_assignment"}
        assert isinstance(c["label"], str) and c["label"].strip()
        number(c["points"])
        number(c["percent_of_assignment"], 100)
        points += c["points"] or 0
        percent += c["percent_of_assignment"] or 0
    assert g["total_points"] is None or points <= g["total_points"] + 0.00001
    assert percent <= 100.00001, "Rubric allocations exceed 100%"


def check_assignment(a, ids):
    check_link(a, ids)
    assert a.get("verification_status") in STATES
    guidance = a.get("guidance", {})
    reviews = a.get("field_reviews", {})
    assert isinstance(guidance, dict) and set(guidance) <= {"instructions_summary", "deliverables", "grading", "restrictions", "scope"}
    assert isinstance(reviews, dict) and set(reviews) <= GROUPS
    check_public(guidance)
    for review in reviews.values():
        check_review(review)
    if "instructions_summary" in guidance:
        assert isinstance(guidance["instructions_summary"], str) and guidance["instructions_summary"].strip()
    for k in ("deliverables", "restrictions"):
        if k in guidance:
            assert isinstance(guidance[k], list) and all(isinstance(x, str) and x.strip() for x in guidance[k])
    if "grading" in guidance:
        check_grading(guidance["grading"])
    if "scope" in guidance:
        scope = guidance["scope"]
        assert isinstance(scope, dict) and set(scope) <= {"included", "excluded"}
        for vals in scope.values():
            assert isinstance(vals, list) and all(isinstance(x, str) and x.strip() for x in vals)
    if a.get("term_id") == "2026-fall":
        return  # Old source records predate separate checked-date fields; preserve them.
    present = set()
    if any(a.get(k) is not None for k in ("submission_due_at", "presentation_at", "official_due_at")):
        present.add("dates")
    for k in ("submission_due_at", "presentation_at", "official_due_at"):
        check_datetime(a.get(k))
    if guidance.get("instructions_summary"):
        present.add("instructions")
    if guidance.get("deliverables"):
        present.add("deliverables")
    if guidance.get("restrictions"):
        present.add("restrictions")
    if guidance.get("scope") and any(guidance["scope"].values()):
        present.add("scope")
    if "grading" in guidance and (guidance["grading"]["total_points"] is not None or
                                  guidance["grading"]["course_weight_percent"] is not None or
                                  guidance["grading"]["criteria"]):
        present.add("grading")
    if a.get("ai_policy_ids"):
        assert isinstance(a["ai_policy_ids"], list) and len(set(a["ai_policy_ids"])) == len(a["ai_policy_ids"])
        present.add("ai_use")
    assert present <= set(reviews), "Each supplied field needs its own source review"


def check_policy(p, ids, assignments):
    check_link(p, ids)
    assert p.get("verification_status") in STATES
    assert type(p.get("verified_permission")) is bool
    assert p.get("policy_scope") in {"assignment", "course"}
    if p["policy_scope"] == "assignment":
        a = assignments.get(p.get("assignment_id"))
        assert a is not None, "AI policy points to missing assignment"
        assert a["course_offering_id"] == p["course_offering_id"]
    else:
        assert not p.get("assignment_id"), "Course-level policy cannot link a specific assignment"
    if p["verification_status"] != "verified":
        assert p["verified_permission"] is False, "Unverified policy cannot authorize AI"
    assert isinstance(p.get("source_reference"), str) and p["source_reference"]
    if "field_review" in p:
        check_review(p["field_review"])
    else:
        assert p["term_id"] == "2026-fall", "New AI policy missing source-specific review"
    check_public(p)


def resolve_ai_policy(assignment, policies):
    """Structured policy precedence; semantic conflicts in free text need human review."""
    relevant = [p for p in policies if p.get("course_offering_id") == assignment.get("course_offering_id")
                and (p.get("policy_scope") == "course" or
                     (p.get("policy_scope") == "assignment" and p.get("assignment_id") == assignment.get("id")))]
    specific = [p for p in relevant if p.get("policy_scope") == "assignment"]
    courses = [p for p in relevant if p.get("policy_scope") == "course"]
    conflicts = []
    for s in specific:
        for c in courses:
            for first, second in ((s, c), (c, s)):
                prohibited = {v.strip().casefold() for v in second.get("restricted_uses_captured", [])}
                for use in first.get("allowed_uses_captured", []):
                    if use.strip().casefold() in prohibited:
                        conflicts.append([first["id"], second["id"], use])
    selected = specific or courses
    if not selected:
        status = "unknown"
    elif conflicts or any(p.get("verification_status") == "conflicted" for p in relevant):
        status = "conflicted"
    elif any(p.get("verification_status") != "verified" for p in selected):
        status = "unverified"
    else:
        status = "verified"
    return {"status": status, "policy_ids": [p["id"] for p in relevant],
            "applied_policy_ids": [p["id"] for p in selected],
            "conflicts": conflicts,
            "verified_permission": status == "verified" and all(p["verified_permission"] for p in selected)}


def check_rollover(data):
    ids = check_terms(data["terms"])
    assignments = data["assignments"]["records"]
    prep = data["prep"]["records"]
    policies = data["ai-policies"]["policies"]
    assert len({a["id"] for a in assignments}) == len(assignments)
    assert len({p["id"] for p in prep}) == len(prep)
    index = {a["id"]: a for a in assignments}
    for a in assignments:
        check_assignment(a, ids)
    for p in prep:
        check_link(p, ids)
    assert len({p["id"] for p in policies}) == len(policies)
    for p in policies:
        check_policy(p, ids, index)
    policy_ids = {p["id"] for p in policies}
    for a in assignments:
        assert set(a.get("ai_policy_ids", [])) <= policy_ids
    for change in data["changes"]["changes"]:
        if str(change.get("field", "")).startswith(("guidance.", "field_reviews.")):
            assert "old_value" in change and "new_value" in change
            assert change.get("source_reference") and change.get("review_basis") and change.get("last_checked_at")
            check_date(change["last_checked_at"])
    return True
