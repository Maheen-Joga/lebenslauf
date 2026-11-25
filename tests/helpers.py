import copy
import json
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
BASE = json.loads((EXAMPLES / "profile.json").read_text(encoding="utf-8"))


def data(**changes) -> dict:
    """A deep copy of the example profile with top-level keys replaced."""
    d = copy.deepcopy(BASE)
    d.update(changes)
    return d


def personal(**changes) -> dict:
    d = copy.deepcopy(BASE)
    d["personal"].update(changes)
    return d
