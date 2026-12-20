"""Phase 1: validate trimester links, source evidence and shareable assignment guidance."""
from datetime import date, datetime
import json
from math import isclose, isfinite
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from public_safety import check_public

CHICAGO = ZoneInfo("America/Chicago")
TERMS = ("2026-fall", "2027-spring", "2027-summer", "2027-fall", "2028-spring")
DATE_FIELDS = ("submission_due_at", "presentation_at", "official_due_at")
# Frozen public revision 5 deadline values from PR #19 (4e0bfdf). A new
# record or an edited date cannot claim this exemption via last_verified_at.
LEGACY_FALL_DEADLINES = json.loads(
    Path(__file__).with_name("legacy-fall-deadlines.json").read_text(encoding="utf-8")
)
# The archived tracker supplied these calendar dates without a time of day.
LEGACY_DATES = {
    "qba-5330-weeks-2-5-probability-through-hypothesis-testing-readiness-qu": "2026-10-15",
    "qba-5330-weeks-6-7-one-two-sample-tests-anova-readiness-quizzes": "2026-10-16",
    "qba-5330-weeks-8-11-regression-readiness-quizzes": "2026-11-12",
}

GROUPS = {"dates", "instructions", "deliverables", "grading", "restrictions", "scope", "ai_use"}
BASES = {"owner_verified_against_supplied_materials", "independently_reviewed_public_source",
         "student_reported", "not_checked"}
FIELDS = {"verification_status", "review_basis", "source_type", "source_reference",
          "source_issued_at", "last_checked_at", "effective_at"}
STATES = {"verified", "needs_verification", "conflicted"}


def check_date(value):
    if value is not None:
        assert isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
        try:
            date.fromisoformat(value)
        except ValueError:
            raise AssertionError("Invalid calendar date") from None


def check_datetime(value):
    if value is not None:
        assert isinstance(value, str) and "T" in value
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            raise AssertionError("Invalid timestamp") from None
        assert parsed.utcoffset() is not None, "Missing timezone offset"
        # Convert from the stated instant, including both sides of a DST transition.
        assert parsed.utcoffset() == parsed.astimezone(CHICAGO).utcoffset(), "Wrong Chicago offset"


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
    assert tuple(t["id"] for t in terms) == TERMS and graduation == [TERMS[-1]]
    current = TERMS.index(active[0])
    assert [t["status"] for t in terms] == (
        ["previous"] * current + ["active"] + ["planned"] * (len(TERMS) - current - 1)
    ), "Term statuses must follow the active trimester"
    return ids


def check_link(record, ids):
    tid = record.get("term_id")
    assert tid in ids, "Unknown or missing trimester"
    course = record.get("course_id")
    assert isinstance(course, str) and re.fullmatch(r"[A-Z0-9]+(?: [A-Z0-9]+)*", course)
    offering = record.get("course_offering_id")
    assert offering == offering_id(course, tid), "Mismatched course offering"


def check_review(review):
    assert isinstance(review, dict) and set(review) == FIELDS, "Missing source/freshness fields"
    state, basis = review["verification_status"], review["review_basis"]
    assert state in STATES and basis in BASES
    for k in ("source_issued_at", "last_checked_at", "effective_at"):
        check_date(review[k])
    for k in ("source_type", "source_reference"):
        assert review[k] is None or (isinstance(review[k], str) and review[k].strip())
    if review["last_checked_at"]:
        assert review["last_checked_at"] <= datetime.now(CHICAGO).date().isoformat(), "Future check"
        if review["source_issued_at"]:
            assert review["source_issued_at"] <= review["last_checked_at"], "Checked before issue"
    checked = {"owner_verified_against_supplied_materials", "independently_reviewed_public_source"}
    if state == "verified":
        assert basis in checked and review["source_type"] and review["source_reference"] and review["last_checked_at"], "Unsubstantiated verified status"
        assert all(review[k].strip().casefold() not in {"unknown", "n/a", "none", "tbd", "unverified"}
                   for k in ("source_reference", "source_type")), "Missing source"
    if basis in checked:
        assert state == "verified", "Checked source must have verified status"
    if basis == "not_checked":
        assert review["last_checked_at"] is None
    check_public(review)


def number(value, limit=None):
    if value is not None:
        assert type(value) in (int, float) and isfinite(value) and value >= 0, "Invalid grading number"
        assert limit is None or value <= limit, "Weight exceeds allowed maximum"


def check_grading(g, review):
    assert isinstance(g, dict)
    assert set(g) - {"weight_assumptions"} == {"total_points", "course_weight_percent", "course_weight_basis",
                      "weight_formula", "criteria"}
    number(g["total_points"])
    number(g["course_weight_percent"], 100)
    basis = g["course_weight_basis"]
    weight = g["course_weight_percent"]
    formula = g["weight_formula"]
    assert basis in ("explicit", "derived_estimate", "not_provided")
    if basis != "derived_estimate":
        assert "weight_assumptions" not in g
    if basis == "not_provided":
        assert weight is None and formula is None, "Do not invent course grade percentage"
    elif basis == "explicit":
        assert weight is not None and formula is None
    else:
        assert weight is not None and isinstance(formula, str) and formula.strip(), "Derived percentage requires a formula"
        assert isinstance(g.get("weight_assumptions"), str) and g["weight_assumptions"].strip()
        assert review and review["verification_status"] == "verified", "Estimate needs checked weighting rules"
    assert isinstance(g["criteria"], list)
    points, percent, unweighted_points = 0, 0, 0
    for c in g["criteria"]:
        assert isinstance(c, dict) and set(c) == {"label", "points", "percent_of_assignment"}
        assert isinstance(c["label"], str) and c["label"].strip()
        number(c["points"])
        number(c["percent_of_assignment"], 100)
        if g["total_points"] and c["points"] is not None and c["percent_of_assignment"] is not None:
            assert isclose(100 * c["points"] / g["total_points"], c["percent_of_assignment"],
                           abs_tol=0.005), "Rubric percentage disagrees with points"
        if c["percent_of_assignment"] is None:
            unweighted_points += c["points"] or 0
        points += c["points"] or 0
        percent += c["percent_of_assignment"] or 0
    assert g["total_points"] is None or points <= g["total_points"] + 0.00001
    if g["total_points"]:
        percent += 100 * unweighted_points / g["total_points"]
    assert percent <= 100.00001, "Rubric allocations exceed 100%"


def check_assignment(a, ids):
    check_link(a, ids)
    assert a.get("verification_status") in STATES
    guidance = a.get("guidance", {})
    reviews = a.get("field_reviews", {})
    assert isinstance(guidance, dict) and set(guidance) <= {"instructions_summary", "deliverables", "grading", "restrictions", "scope"}
    assert isinstance(reviews, dict) and set(reviews) <= GROUPS
    check_public(a, catalog="assignments")
    for review in reviews.values():
        check_review(review)
    if "instructions_summary" in guidance:
        assert isinstance(guidance["instructions_summary"], str) and guidance["instructions_summary"].strip()
    for k in ("deliverables", "restrictions"):
        if k in guidance:
            assert isinstance(guidance[k], list) and all(isinstance(x, str) and x.strip() for x in guidance[k])
    if "grading" in guidance:
        check_grading(guidance["grading"], reviews.get("grading"))
    if "scope" in guidance:
        scope = guidance["scope"]
        assert isinstance(scope, dict) and set(scope) <= {"included", "excluded"}
        for vals in scope.values():
            assert isinstance(vals, list) and all(isinstance(x, str) and x.strip() for x in vals)
    present = set()
    legacy_deadlines = LEGACY_FALL_DEADLINES.get(a["id"], {}) if a["term_id"] == TERMS[0] else {}
    for key in DATE_FIELDS:
        value = a.get(key)
        if value is None:
            continue
        if (key == "official_due_at" and a["term_id"] == TERMS[0]
                and a.get("record_status") == "superseded_aggregate"
                and LEGACY_DATES.get(a["id"]) == value):
            continue
        check_datetime(value)
        if legacy_deadlines.get(key) != value:
            present.add("dates")
    if a.get("record_status") == "cancelled":
        assert a.get("submission_due_at") is None and a.get("official_due_at") is None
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


# Closed categories for grants. Keep arbitrary captured wording as unverified evidence.
USES = {"brainstorming", "editing", "research", "image generation", "slide generation"}
RESTRICTIONS = USES | {"writing assessed papers", "all ai use"}


def uses(policy, key):
    values = policy.get(key, [])
    assert isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)
    return {v.strip().casefold() for v in values}


def same_offering(first, second):
    return all(first[k] == second[k] for k in ("term_id", "course_id", "course_offering_id"))


def applies(policy, assignment):
    return policy["course_offering_id"] == assignment["course_offering_id"] and (
        policy["policy_scope"] == "course" or policy.get("assignment_id") == assignment["id"])


def check_policy(p, ids, assignments):
    check_link(p, ids)
    check_public(p)
    assert p.get("verification_status") in STATES
    assert type(p.get("verified_permission")) is bool
    assert p.get("policy_scope") in {"assignment", "course"}
    if p["policy_scope"] == "assignment":
        a = assignments.get(p.get("assignment_id"))
        assert a is not None and same_offering(a, p), "Incorrect AI policy assignment"
    else:
        assert "assignment_id" not in p, "Course-level policy cannot link a specific assignment"
    assert isinstance(p.get("source_reference"), str) and p["source_reference"].strip()
    allowed = uses(p, "allowed_uses_captured")
    denied = uses(p, "restricted_uses_captured")
    check_date(p.get("valid_through"))
    if "field_review" in p:
        review = p["field_review"]
        check_review(review)
        assert review["verification_status"] == p["verification_status"], "Policy and review disagree"
        if review["verification_status"] == "verified":
            assert review["source_reference"] == p["source_reference"], "Policy and source disagree"
            assert p.get("source_type", review["source_type"]) == review["source_type"]
            assert p.get("last_verified_at", review["last_checked_at"]) == review["last_checked_at"]
    else:
        assert p["term_id"] == TERMS[0] and p["verification_status"] == "needs_verification"
    if p["verified_permission"]:
        assert p["verification_status"] == "verified", "Unverified policy cannot authorize AI"
        today = datetime.now(CHICAGO).date().isoformat()
        assert p.get("valid_through") and today <= p["valid_through"], "No current permission window"
        assert not review["effective_at"] or review["effective_at"] <= today, "Not yet effective"
        assert "restricted_uses_captured" in p and allowed and allowed <= USES
        assert denied <= RESTRICTIONS and not allowed & denied and "all ai use" not in denied
        assert not any(p.get(k) for k in ("title", "open_questions", "captured_guidance",
                                          "disclosure_requirement_captured")), "Reconcile policy wording first"


def resolve_ai_policy(assignment, policies):
    """Resolve only the intersection of explicit, checked allowances. Never infer from silence."""
    if not __debug__:
        raise RuntimeError("Policy resolution requires Python assertions enabled")
    try:
        policies = list(policies)
        for p in policies:
            assert p["policy_scope"] in {"course", "assignment"}
            if p["policy_scope"] == "assignment":
                assert isinstance(p["assignment_id"], str) and p["assignment_id"]
            else:
                assert "assignment_id" not in p
            assert isinstance(p.get("field_review", {}), dict)
        return _resolve(assignment, [p for p in policies if applies(p, assignment)])
    except (AssertionError, AttributeError, KeyError, TypeError, ValueError):
        return {"status": "unverified", "requires_human_review": True, "verified_permission": False,
                "allowed_uses": [], "policy_ids": [], "applied_policy_ids": [], "evidence": [], "conflicts": []}


AI_WORDING = re.compile(
    r"\b(ai|chatbots?|chatgpt|claude|llms?|generative|artificial intelligence|language models?)\b", re.I
)


def mentions_ai(value):
    if isinstance(value, dict):
        return any(mentions_ai(v) for v in value.values())
    if isinstance(value, list):
        return any(mentions_ai(v) for v in value)
    return isinstance(value, str) and AI_WORDING.search(value)


def _resolve(assignment, relevant):
    selected = [p for p in relevant if p["policy_scope"] == "assignment"] or relevant
    conflicts = []
    status = "verified" if selected else "unknown"
    permitted = set()
    try:
        grants = [(p["id"], uses(p, "allowed_uses_captured")) for p in relevant]
        for p in relevant:
            denied = uses(p, "restricted_uses_captured")
            for other, allowed in grants:
                for use in sorted(allowed if "all ai use" in denied else allowed & denied):
                    conflicts.append([other, p["id"], use])
        if conflicts or any(p.get("verification_status") == "conflicted" or
                            p.get("field_review", {}).get("verification_status") == "conflicted"
                            for p in relevant):
            status = "conflicted"
        elif selected:
            check_link(assignment, TERMS)
            for p in relevant:
                check_policy(p, TERMS, {assignment["id"]: assignment})
            review = assignment.get("field_reviews", {}).get("ai_use")
            assert review is not None or not assignment.get("ai_policy_ids")
            if review is not None:
                check_review(review)
                assert review["verification_status"] == "verified"
                assert not review["effective_at"] or review["effective_at"] <= datetime.now(CHICAGO).date().isoformat()
            # Unclassified restrictions need human reconciliation even if the policy list looks clean.
            guidance = assignment.get("guidance", {})
            restrictions = uses(guidance, "restrictions")
            if restrictions:
                restriction_review = assignment["field_reviews"]["restrictions"]
                check_review(restriction_review)
                assert restriction_review["verification_status"] == "verified"
            assert restrictions <= RESTRICTIONS and "all ai use" not in restrictions
            assert not any(restrictions & allowed for _, allowed in grants)
            # Prose about AI in other guidance cannot amend a structured permission.
            assert not any(mentions_ai(assignment.get(k)) for k in
                           ("title", "note", "cancellation_note", "guidance"))
            assert set(assignment.get("ai_policy_ids", [])) <= {p["id"] for p in relevant}
            assert all(p["verified_permission"] for p in relevant)
            permitted = set.intersection(*(allowed for _, allowed in grants))
            if not permitted:
                status = "unverified"
    except (AssertionError, KeyError, TypeError, ValueError):
        status = "unverified"
    return {"status": status, "policy_ids": [p["id"] for p in relevant],
            "applied_policy_ids": [p["id"] for p in selected],
            "conflicts": conflicts, "requires_human_review": status != "verified",
            "evidence": [{"id": p["id"], "source_reference": p.get("source_reference"),
                          "last_checked_at": p.get("field_review", {}).get("last_checked_at")}
                         for p in relevant],
            "allowed_uses": sorted(permitted), "verified_permission": bool(permitted)}


def check_course_sessions(calendar, ids):
    # The original Fall schedule stays in place for older clients.
    sessions = {}
    for session in calendar["fall_2026_sessions"]:
        assert session["id"] not in sessions, "Duplicate class session"
        sessions[session["id"]] = dict(session, term_id=TERMS[0])
    rows = calendar.get("course_sessions", [])
    assert isinstance(rows, list), "Expected an array of course sessions"
    for session in rows:
        assert isinstance(session, dict)
        assert set(session) == {"id", "term_id", "course_id", "course_offering_id", "date",
                                "start_time", "end_time", "field_review"}, "Invalid course session fields"
        check_link(session, ids)
        assert re.fullmatch(r"[a-z0-9][a-z0-9-]*", session["id"]) and session["id"] not in sessions
        assert session["date"], "Missing course session date"
        check_date(session["date"])
        for key in ("start_time", "end_time"):
            value = session[key]
            assert value is None or re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value)
        if session["start_time"] and session["end_time"]:
            assert session["start_time"] < session["end_time"], "Invalid session time range"
        check_review(session["field_review"])
        sessions[session["id"]] = session
    return sessions


def check_term_activations(data, sessions):
    active = TERMS.index(data["terms"]["active_term_id"])
    recorded = [event for event in data["changes"]["changes"] if event.get("change_type") == "term_activation"]
    assert len(recorded) == active, "Term activation requires an approved import event"
    for previous, current, event in zip(TERMS, TERMS[1:], recorded):
        assert event.get("status") == "approved_by_enrolled_repository_maintainer"
        assert (event.get("old_value"), event.get("new_value")) == (previous, current), "Invalid term transition"
        assert any(a["term_id"] == current and a.get("record_status") not in {"cancelled", "superseded_aggregate"}
                   for a in data["assignments"]["records"]), "Activated term has no active assignments"
        assert any(s["term_id"] == current for s in sessions.values()), "Activated term has no course sessions"


def check_rollover(data):
    ids = check_terms(data["terms"])
    assert data["assignments"]["timezone"] == data["prep"]["timezone"] == "America/Chicago"
    assignments = data["assignments"]["records"]
    prep = data["prep"]["records"]
    policies = data["ai-policies"]["policies"]
    index = {a["id"]: a for a in assignments}
    readings = {p["id"]: p for p in prep}
    rules = {p["id"]: p for p in policies}
    assert len(index) == len(assignments) and len(readings) == len(prep) and len(rules) == len(policies)
    calendar = data["program-calendar"]
    assert calendar["timezone"] == "America/Chicago"
    sessions = check_course_sessions(calendar, ids)
    check_term_activations(data, sessions)
    for p in prep:
        check_link(p, ids)
        if "class_session_id" in p:
            session = sessions.get(p["class_session_id"])
            assert session and p["term_id"] == session["term_id"] and p["course_id"] == session["course_id"]
            if p["date_meaning"] == "class_session_discussion_date_only_NOT_a_canvas_submission_deadline":
                assert p["due_or_discuss_date"] == session["date"]
        for aid in p.get("assignment_ids", []):
            assert aid in index and same_offering(p, index[aid])
    course_rules = [p for p in policies if p["policy_scope"] == "course"]
    for p in policies:
        check_policy(p, ids, index)
        if p["policy_scope"] == "course" and p["verified_permission"]:
            # A course can be staged before any assignments exist.
            result = resolve_ai_policy(p, course_rules)
            assert result["verified_permission"], "Inconsistent course evidence"
    for a in assignments:
        check_assignment(a, ids)
        for aid in a.get("superseded_by", []):
            assert aid in index and aid != a["id"] and same_offering(a, index[aid])
        for pid in a.get("prep_ids", []):
            assert pid in readings and same_offering(a, readings[pid])
        for pid in a.get("ai_policy_ids", []):
            assert pid in rules and applies(rules[pid], a), "AI policy does not apply"
        if any(p["verified_permission"] and applies(p, a) for p in policies):
            assert resolve_ai_policy(a, policies)["verified_permission"], "Reconcile conflicting AI evidence"
    return True
