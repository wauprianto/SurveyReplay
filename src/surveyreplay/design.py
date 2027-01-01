"""Experimental, explicit-design survey estimators and weight calibration.

No design inference, raw identifiers in outputs, or automatic weighting.
The stable replay API is independent of this module.
"""

from __future__ import annotations

import math
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any

from .logic import ReplayError, report_number

_MAX_ROWS = 100_000
_DESIGN = "with_replacement_ultimate_psu"
_MAX_MAG = 10**50
_MIN_MAG = Fraction(1, 10**50)


def _vectors(**columns: Sequence[Any]) -> int:
    """Bound vector sizes and ensure caller supplied aligned, finite sequences."""
    sizes = set()
    for column in columns.values():
        if not isinstance(column, Sequence) or isinstance(
            column, (str, bytes, bytearray)
        ):
            raise ReplayError("Design inputs must be aligned sequences")
        sizes.add(len(column))
    if len(sizes) != 1 or not 1 <= next(iter(sizes)) <= _MAX_ROWS:
        raise ReplayError("Design inputs must have the same size, 1–100000 rows")
    return next(iter(sizes))


def _label(value: Any) -> str:
    # No strip or coercion: identifiers must be explicit, not silently merged.
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 128
        or value != value.strip()
        or any(unicodedata.category(c).startswith("C") for c in value)
    ):
        raise ReplayError("Design identifiers must be nonempty, clean strings")
    return value


def _units(unit_ids: Sequence[str]) -> None:
    if len({_label(v) for v in unit_ids}) != len(unit_ids):
        raise ReplayError(
            "Analysis unit identifiers must be unique; resolve repeats first"
        )


def _number(value: Any, *, positive: bool = False) -> Fraction:
    # Limit decimal exponent and digits before creating Fraction. No unbounded
    # denominators from arbitrary rational inputs; complete cases only.
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ReplayError("All design numeric inputs must be finite complete decimals")
    try:
        token = str(value)
        if len(token) > 128 or "_" in token or token != token.strip():
            raise ValueError
        decimal = Decimal(token)
    except (InvalidOperation, ValueError, OverflowError):
        raise ReplayError(
            "All design numeric inputs must be finite complete decimals"
        ) from None
    if (
        not decimal.is_finite()
        or len(decimal.as_tuple().digits) > 34
        or abs(decimal.as_tuple().exponent) > 100
        or (decimal and not -50 <= decimal.adjusted() <= 50)
    ):
        raise ReplayError("Decimal outside supported design numeric range")
    result = Fraction(decimal)
    if abs(result) > _MAX_MAG or (result and abs(result) < _MIN_MAG):
        raise ReplayError("Decimal outside supported design numeric range")
    if positive and result <= 0:
        raise ReplayError("Weights and population totals must be positive")
    return result


def estimate(
    values: Sequence[Any],
    *,
    weights: Sequence[Any],
    strata: Sequence[str],
    psu: Sequence[str],
    unit_ids: Sequence[str],
    metric: str,
    design: str,
    weight_type: str,
) -> dict[str, Any]:
    """Estimate a ratio mean or proportion and its design-linearized variance.

    Require declaration of ultimate-PSU, independent-strata, with-replacement
    approximation and fixed inverse-inclusion-probability sampling weights.
    No domains, changing eligibility, FPC, calibration-adjusted variance,
    missing-value deletion, or multi-stage variance component estimation.
    Proportion output is a fraction (0..1), not percentage points.
    """
    if design != _DESIGN or weight_type != "sampling":
        raise ReplayError(
            "Only explicit with-replacement ultimate-PSU sampling design is supported"
        )
    if metric not in ("mean", "proportion"):
        raise ReplayError("Metric must be mean or proportion")
    n = _vectors(values=values, weights=weights, strata=strata, psu=psu, units=unit_ids)
    _units(unit_ids)
    # Exact decimal arithmetic. Aggregate each PSU once to avoid retaining raw
    # data in the result; IDs are not returned. PSU IDs are nested in strata.
    clusters: dict[str, dict[str, tuple[Fraction, Fraction]]] = defaultdict(dict)
    total_weight = Fraction()
    total_weighted = Fraction()
    for raw_y, raw_w, raw_h, raw_p in zip(values, weights, strata, psu, strict=True):
        y = _number(raw_y)
        if metric == "proportion" and y not in (0, 1):
            raise ReplayError("Proportion requires an explicit complete 0/1 indicator")
        w = _number(raw_w, positive=True)
        h, p = _label(raw_h), _label(raw_p)
        sw, sy = clusters[h].get(p, (Fraction(), Fraction()))
        wy = w * y
        clusters[h][p] = (sw + w, sy + wy)
        total_weight += w
        total_weighted += wy
    if any(len(cluster) < 2 for cluster in clusters.values()):
        raise ReplayError(
            "At least two sampled PSUs per stratum are required; singleton strata unsupported"
        )

    theta = total_weighted / total_weight
    variance = Fraction()
    df = 0
    for cluster in clusters.values():
        m = len(cluster)
        # Ratio linearization: z_i = sum of w*(y-theta) over the PSU,
        # centering among sampled PSUs within each stratum.
        scores = [(sy - theta * sw) / total_weight for sw, sy in cluster.values()]
        centered = sum(scores) / m
        variance += Fraction(m, m - 1) * sum((z - centered) ** 2 for z in scores)
        df += m - 1
    estimate_value = report_number(theta)
    variance_value = report_number(variance)
    se = math.sqrt(variance_value)
    if not math.isfinite(se) or (variance and not se):
        raise ReplayError("Standard error outside JSON numeric range")
    # Catch an irrational/non-integral SE rounded to an integer by floating-point.
    if se.is_integer() and Fraction(int(se)) ** 2 != variance:
        raise ReplayError("Standard error rounded to an unsafe integer; rescale values")

    warnings = ["Sampling design and weights depend on caller-supplied declarations."]
    if df < 30:
        warnings.append(
            "Few PSU degrees of freedom: asymptotic approximations may be unreliable."
        )
    if not variance:
        warnings.append(
            "Zero estimated variance is not proof of zero sampling uncertainty."
        )
    return {
        "method": "ratio_taylor_wr_ultimate_psu",
        "status": "experimental",
        "metric": metric,
        "scale": "fraction" if metric == "proportion" else "outcome_units",
        "estimate": estimate_value,
        "variance": variance_value,
        "standard_error": se,
        "design_df": df,
        "n_units": n,
        "n_strata": len(clusters),
        "n_psu": df + len(clusters),
        "sum_weights": report_number(total_weight),
        "confidence_interval": None,
        "assumptions": {
            "sampling_weights": "fixed inverse inclusion probabilities",
            "strata": "independent",
            "variance": _DESIGN,
            "finite_population_correction": "none",
            "missing": "reject",
            "analysis_units": "unique complete sample units",
        },
        "warnings": warnings,
    }


def poststratify(
    *,
    weights: Sequence[Any],
    cells: Sequence[str],
    unit_ids: Sequence[str],
    population_totals: Mapping[str, Any],
    min_cell_size: int = 2,
) -> dict[str, Any]:
    """Scale weights to explicit, exhaustive known joint population cell totals.

    Returns new ordered weights only for local caller use. No cell labels or
    identifiers are returned. This does not implement calibration-aware
    uncertainty. Do not pass calibrated weights to estimate as sampling weights.
    """
    n = _vectors(weights=weights, cells=cells, units=unit_ids)
    _units(unit_ids)
    if type(min_cell_size) is not int or not 2 <= min_cell_size <= _MAX_ROWS:
        raise ReplayError("Minimum cell size must be an integer from 2 to 100000")
    if (
        not isinstance(population_totals, Mapping)
        or not 1 <= len(population_totals) <= n
    ):
        raise ReplayError(
            "Population totals must be an explicit, nonempty cell mapping"
        )
    targets = {
        _label(k): _number(v, positive=True) for k, v in population_totals.items()
    }
    labels = [_label(v) for v in cells]
    counts = Counter(labels)
    if set(targets) != set(counts):
        raise ReplayError(
            "Population and sample cells must match exhaustively; empty cells unsupported"
        )
    if any(count < min_cell_size for count in counts.values()):
        raise ReplayError(
            "At least one cell is below minimum size; combine cells before calibration"
        )

    original = [_number(w, positive=True) for w in weights]
    sums: dict[str, Fraction] = defaultdict(Fraction)
    for label, weight in zip(labels, original, strict=True):
        sums[label] += weight
    factors = {k: t / sums[k] for k, t in targets.items()}
    adjusted = [w * factors[k] for k, w in zip(labels, original, strict=True)]
    output = [report_number(w) for w in adjusted]
    # Verify the totals of the actual *presented* decimal weights (not just
    # the mathematical exact totals internally) to relative tolerance.
    presented: dict[str, Fraction] = defaultdict(Fraction)
    for label, weight in zip(labels, output, strict=True):
        presented[label] += Fraction(str(weight))
    max_error = max(abs(presented[k] - t) / t for k, t in targets.items())
    if max_error > Fraction(1, 10**12):
        raise ReplayError("Presented weights fail cell totals tolerance")
    return {
        "method": "poststratification",
        "status": "experimental",
        "weights": output,
        "n_units": n,
        "n_cells": len(counts),
        "min_cell_size_policy": min_cell_size,
        "sum_weights_before": report_number(sum(original)),
        "sum_weights_after": report_number(sum(adjusted)),
        "max_relative_cell_error": report_number(max_error),
        "weight_type": "calibrated",
        "calibration_variance_supported": False,
        "warnings": [
            "Weights are local per-unit outputs in input order; do not share as anonymized data.",
            "Calibration does not guarantee representativeness or correct nonresponse bias.",
            "Calibration-aware variance is not implemented; do not use these weights as fixed sampling weights for design uncertainty.",
        ],
    }
