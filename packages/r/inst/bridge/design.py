"""Fixed local SurveyReplay R transport; not a general Python evaluator."""
import json
from pathlib import Path
import sys

from surveyreplay import __version__
from surveyreplay.design import estimate, poststratify


def main():
    if len(sys.argv) != 4 or __version__ not in {"1.1.0", "1.1.1", "1.5.0", "1.5.1"}:
        raise ValueError("Unsupported bridge invocation or engine version")
    operation, input_path, output_path = sys.argv[1:]
    if operation not in {"estimate", "poststratify"}:
        raise ValueError("Unsupported operation")
    with Path(input_path).open("r", encoding="utf-8") as source:
        request = json.load(source)
    if operation == "estimate":
        keys = {"values", "weights", "strata", "psu", "unit_ids", "metric", "design", "weight_type"}
        if set(request) != keys:
            raise ValueError("Unexpected request")
        values = request.pop("values")
        result = estimate(values, **request)
    else:
        keys = {"weights", "cells", "unit_ids", "population_totals", "min_cell_size"}
        if set(request) != keys:
            raise ValueError("Unexpected request")
        result = poststratify(**request)
    # Strict JSON: a non-finite value or non-serializable result fails closed.
    with Path(output_path).open("x", encoding="utf-8") as target:
        json.dump({"schema": 1, "version": __version__, "operation": operation,
                   "result": result}, target, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    main()
