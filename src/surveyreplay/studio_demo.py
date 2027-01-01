"""Trace only the bundled fictional rows with the same engine Plan as the audit."""

import json

from .demo import form, sample
from .engine import Plan
from .forms import load_form, responses


def synthetic_replay(age: int):
    """Never accept an uploaded file or user record in this function.

    The two-question demo has identical dependencies on both sides. Historical
    visibility is applied when simulating the new rule, just as in engine.audit.
    Generated IDs are UI navigation labels, not input identifiers.
    """
    initial = Plan(load_form(json.dumps(form(15)).encode()), "working")
    revised = Plan(load_form(json.dumps(form(age)).encode()), "working")
    items = []
    for i, row in enumerate(responses(sample()), 1):
        original = initial.run(row)
        simulated = revised.run(row, original)
        a, b = original["working"], simulated["working"]
        if None in (a.visible, b.visible):
            flow = "unknown"
        elif a.visible:
            flow = "kept" if b.visible else "left"
        else:
            flow = "entered" if b.visible else "outside"
        items.append(
            {
                "id": f"R-{i:04d}",
                "age": int(row["age"]),
                "before_visible": a.visible,
                "after_visible": b.visible,
                "before_status": a.status,
                "after_status": b.status,
                "before_value": a.value if a.status == "valid" else None,
                "after_value": b.value if b.status == "valid" else None,
                "flow": flow,
            }
        )
    return {"age_limit": age, "rows": items}
