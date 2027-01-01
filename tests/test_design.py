"""Independent reference cases for additive experimental survey design features."""

import json
import unittest
from fractions import Fraction

from surveyreplay.design import estimate, poststratify
from surveyreplay.logic import ReplayError


def fixture(**overrides):
    data = {
        "values": [1, 3, 5, 7, 2, 4, 6, 8],
        "weights": [1, 2, 1, 2, 2, 1, 2, 1],
        "strata": ["a"] * 4 + ["b"] * 4,
        # Deliberately repeat PSU ids across strata; they are nested.
        "psu": ["p", "p", "q", "q"] * 2,
        "unit_ids": [str(i) for i in range(8)],
        "metric": "mean",
        "design": "with_replacement_ultimate_psu",
        "weight_type": "sampling",
    }
    data.update(overrides)
    return estimate(**data)


class SurveyDesign(unittest.TestCase):
    def test_independent_exact_mean_variance(self):
        r = fixture()
        # Totals 7,19,8,20 and PSU weights 3 each. Overall 54/12 = 4.5.
        # For m=2, m/(m-1) sum(centered^2) = difference^2.
        # Two stratum score differences both 12/12=1 => variance = 2.
        self.assertEqual(r["estimate"], 4.5)
        self.assertEqual(r["variance"], 2)
        self.assertAlmostEqual(r["standard_error"], 2**0.5)
        self.assertEqual(r["design_df"], 2)
        self.assertEqual(r["n_psu"], 4)
        self.assertEqual(r["n_strata"], 2)
        self.assertEqual(r["sum_weights"], 12)
        self.assertIsNone(r["confidence_interval"])
        self.assertEqual(r["status"], "experimental")

    def test_proportion_reference_and_rescaling(self):
        r = fixture(values=[0, 0, 1, 1, 0, 1, 1, 1], metric="proportion")
        # PSU weighted sums [0,3,1,3] and groups equal weight.
        # Estimate 7/12; variance ((3/12)^2+(2/12)^2)=13/144.
        self.assertAlmostEqual(r["estimate"], float(Fraction(7, 12)))
        self.assertAlmostEqual(r["variance"], float(Fraction(13, 144)))
        self.assertEqual(r["scale"], "fraction")
        scaled = fixture(
            values=[0, 0, 1, 1, 0, 1, 1, 1],
            metric="proportion",
            weights=[7, 14, 7, 14, 14, 7, 14, 7],
        )
        self.assertEqual(r["estimate"], scaled["estimate"])
        self.assertEqual(r["variance"], scaled["variance"])

    def test_unequal_psu_totals_ratio_linearization(self):
        r = estimate(
            [1, 2, 8],
            weights=[1, 1, 3],
            strata=["a"] * 3,
            psu=["p", "p", "q"],
            unit_ids=["1", "2", "3"],
            metric="mean",
            design="with_replacement_ultimate_psu",
            weight_type="sampling",
        )
        self.assertAlmostEqual(r["estimate"], 27 / 5)
        z1 = (3 - Fraction(27, 5) * 2) / 5
        z2 = (24 - Fraction(27, 5) * 3) / 5
        self.assertAlmostEqual(r["variance"], float((z1 - z2) ** 2))
        self.assertEqual(r["design_df"], 1)

    def test_three_psus_in_one_stratum(self):
        r = estimate(
            [2, 5, 8],
            weights=[1, 2, 1],
            strata=["a"] * 3,
            psu=["p", "q", "r"],
            unit_ids=["1", "2", "3"],
            metric="mean",
            design="with_replacement_ultimate_psu",
            weight_type="sampling",
        )
        # theta=5; scores -3/4,0,3/4; variance=(3/2)*(18/16).
        self.assertEqual(r["estimate"], 5)
        self.assertEqual(r["variance"], 27 / 16)
        self.assertEqual(r["design_df"], 2)

    def test_zero_variance_warning_and_private_summary(self):
        r = fixture(values=[1] * 8, metric="proportion", strata=["PRIVATE"] * 8)
        self.assertEqual(r["variance"], 0)
        self.assertTrue(any("Zero estimated variance" in w for w in r["warnings"]))
        self.assertNotIn("PRIVATE", json.dumps(r))

    def test_fail_closed(self):
        invalid = [
            {"weights": [1] * 7 + [0]},
            {"weights": [1] * 7 + [-1]},
            {"weights": [1] * 7 + [float("inf")]},
            {"values": [1] * 7 + [None]},
            {"values": [1] * 7 + [True]},
            {"values": [1] * 7 + [float("nan")]},
            {"values": [1] * 7 + ["1e-999"]},
            {"values": [1] * 7 + ["1_000"]},
            {"values": [1] * 7},
            {"values": "12345678"},
            {"strata": ["x"] * 7 + ["y"]},
            {"psu": ["p"] * 8},
            {"psu": ["p"] * 7 + [" q"]},
            {"unit_ids": ["1"] * 8},
            {"design": "unknown"},
            {"weight_type": "calibrated"},
            {"metric": "total"},
            {"metric": "proportion", "values": [0.25] * 8},
            {"values": [10**20] * 8},
        ]
        for override in invalid:
            with self.subTest(override=override), self.assertRaises(ReplayError):
                fixture(**override)
        # Almost 1 must not silently round to 1.
        with self.assertRaises(ReplayError):
            fixture(
                values=[1] * 7 + [0],
                weights=[1] * 7 + ["1e-30"],
                metric="proportion",
            )


class WeightCalibration(unittest.TestCase):
    def test_exact_targets_and_original_unchanged(self):
        w = [1, 2, 4, 6]
        r = poststratify(
            weights=w,
            cells=["private-A", "private-A", "private-B", "private-B"],
            unit_ids=["1", "2", "3", "4"],
            population_totals={"private-A": 30, "private-B": 50},
        )
        self.assertEqual(w, [1, 2, 4, 6])
        self.assertEqual(r["weights"], [10, 20, 20, 30])
        self.assertEqual(r["sum_weights_before"], 13)
        self.assertEqual(r["sum_weights_after"], 80)
        self.assertEqual(r["max_relative_cell_error"], 0)
        self.assertFalse(r["calibration_variance_supported"])
        self.assertNotIn("private-A", json.dumps(r))

    def test_rounding_tolerance(self):
        r = poststratify(
            weights=[1, 2],
            cells=["a", "a"],
            unit_ids=["1", "2"],
            population_totals={"a": 1},
        )
        self.assertAlmostEqual(sum(r["weights"]), 1)
        self.assertLessEqual(r["max_relative_cell_error"], 1e-12)

    def test_reject_missing_cells_invalid_and_small_cells(self):
        base = {
            "weights": [1] * 4,
            "cells": ["a", "a", "b", "b"],
            "unit_ids": ["1", "2", "3", "4"],
            "population_totals": {"a": 5, "b": 10},
        }
        for override in (
            {"population_totals": {"a": 5, "c": 10}},
            {"population_totals": {"a": 5}},
            {"population_totals": {"a": 0, "b": 10}},
            {"cells": ["a", "a", "a", "b"]},
            {"unit_ids": ["1"] * 4},
            {"weights": [1, 2, 3, None]},
            {"min_cell_size": True},
            {"min_cell_size": 1},
            {"min_cell_size": 3},
        ):
            with self.subTest(override=override), self.assertRaises(ReplayError):
                poststratify(**(base | override))


if __name__ == "__main__":
    unittest.main()
