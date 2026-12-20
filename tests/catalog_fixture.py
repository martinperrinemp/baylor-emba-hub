"""Exercise the real validator with isolated, in-memory public snapshots."""
import json
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate import validate


def catalog():
    return {p.stem: json.loads(p.read_text()) for p in (ROOT / "data").glob("*.json")}


def validate_catalog(edit):
    data = catalog()
    edit(data)
    read = Path.read_text

    def snapshot(path, *args, **kwargs):
        if path.parent == ROOT / "data":
            return json.dumps(data[path.stem], ensure_ascii=False)
        return read(path, *args, **kwargs)

    with patch.object(Path, "read_text", snapshot):
        return validate()
