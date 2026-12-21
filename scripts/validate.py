"""Validate every public snapshot before publication. See requirements-validation.txt."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess

from jsonschema import Draft202012Validator

from history import check_history, check_transition
from public_safety import check_public
from rollover import check_rollover

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas"
# Only these envelopes are published. Record schemas and recursive safety checks
# cover their contents, including auxiliary feeds outside the rollover schemas.
ENVELOPES = {
    "manifest": "knowledge_revision updated_at last_approved_change_id open_urgent_alert_count status notes",
    "assignments": "timezone records status official_sources imported_from",
    "prep": "timezone records status official_sources imported_from notes",
    "resources": "resources",
    "ai-policies": "default policies guidance",
    "lessons-learned": "lessons",
    "changes": "changes",
    "open-alerts": "alerts",
    "program-calendar": ("timezone source_priority calendar_last_transcribed general_class_times class_dates "
                         "key_events payment_dates fall_2026_sessions course_sessions residency_sessions other_sessions notes"),
    "terms": "program period_type active_term_id notes terms",
}
FILES = tuple(ENVELOPES)
MAX_BYTES = 256_000  # cloudflare/src/public.mjs


def unique_object(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs), "Duplicate JSON key"
    return obj


def finite_number(value):
    number = float(value)
    assert math.isfinite(number), "Non-finite JSON number"
    return number


@lru_cache
def schema(name):
    spec = json.loads((SCHEMAS / f"{name}.schema.json").read_text())
    Draft202012Validator.check_schema(spec)
    return Draft202012Validator(spec, format_checker=Draft202012Validator.FORMAT_CHECKER)


def validate(base_ref=None):
    if not __debug__:
        raise RuntimeError("Catalog validation requires Python assertions enabled")
    data = {}
    for name in FILES:
        raw = (ROOT / "data" / f"{name}.json").read_text(encoding="utf-8")
        assert len(raw.encode("utf-8")) <= MAX_BYTES, f"Oversized snapshot: {name}"
        obj = json.loads(raw, object_pairs_hook=unique_object,
                         parse_float=finite_number, parse_constant=finite_number)
        assert isinstance(obj, dict) and isinstance(obj.get("schema_version"), str), name
        assert set(obj) <= {"schema_version", *ENVELOPES[name].split()}, f"Unexpected field in {name}"
        check_public(obj, catalog=name)
        data[name] = obj

    for name, key, spec in (("assignments", "records", "assignment"), ("prep", "records", "prep"),
                            ("ai-policies", "policies", "ai-policy"), ("terms", None, "term")):
        records = data[name].get(key) if key else [data[name]]
        assert isinstance(records, list), f"Expected array in {name}"
        for index, record in enumerate(records):
            error = next(schema(spec).iter_errors(record), None)
            if error:
                # Avoid printing private input values in CI.
                raise AssertionError(f"{name}[{index}] {error.json_path}: failed {error.validator}")

    manifest = data["manifest"]
    assert type(manifest.get("knowledge_revision")) is int and manifest["knowledge_revision"] >= 0
    assert manifest["open_urgent_alert_count"] == sum(1 for x in data["open-alerts"]["alerts"] if x.get("urgent"))
    resources = data["resources"]["resources"]
    assert len({x["id"] for x in resources}) == len(resources), "Duplicate resource ids"
    assert all("verification_status" in x and "ai_tool" in x for x in resources)
    assert data["ai-policies"].get("default") == "unknown_requires_official_verification"
    check_rollover(data)
    check_history(data)
    if base_ref:
        previous = {
            name: json.loads(subprocess.check_output(
                ["git", "show", "--end-of-options", f"{base_ref}:data/{name}.json"], cwd=ROOT))
            for name in ("assignments", "prep", "ai-policies", "changes")
        }
        check_transition(previous, data)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", help="Compare IDs, field reviews and history to a local Git revision")
    validate(parser.parse_args().base_ref)
    print("Baylor EMBA hub data validation: PASS")
