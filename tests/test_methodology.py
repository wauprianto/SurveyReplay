import json
import unittest
from fractions import Fraction

from surveyreplay import ReplayError
from surveyreplay.logic import compile_rule, evaluate
from surveyreplay.methodology import (
    compare_repeat_versions,
    compare_versions,
    validate_logic,
    validate_repeat_units,
)


def form(cutoff, version, *, form_id="study", extra=(), label="Working"):
    return json.dumps(
        {
            "settings": {"form_id": form_id, "version": str(version)},
            "survey": [
                {"name": "age", "type": "integer"},
                {
                    "name": "working",
                    "type": "select_one yn",
                    "label": label,
                    "relevant": f"${{age}} >= {cutoff}",
                },
                *extra,
            ],
            "choices": [
                {"list_name": "yn", "name": "yes"},
                {"list_name": "yn", "name": "no"},
            ],
        }
    ).encode()


class ValidatorTests(unittest.TestCase):
    def test_exact_new_math_rules(self):
        for expression, expected in [
            ("abs(-.3)", Fraction(3, 10)),
            ("floor(-2.1)", -3),
            ("ceiling(-2.1)", -2),
            ("floor(2.1)", 2),
            ("ceiling(2.1)", 3),
            ("abs(${missing})", None),
            ("floor('bad')", None),
            ("coalesce(${missing}, count-selected('a b'))", 2),
        ]:
            with self.subTest(expression=expression):
                self.assertEqual(evaluate(compile_rule(expression), {}), expected)

    def test_validate_all_fields_and_no_literal_disclosure(self):
        f = form(
            15,
            1,
            extra=[
                {"name": "x", "type": "integer", "calculation": "abs(${age})"},
                {"name": "unknown", "type": "integer", "relevant": "${absent} = 1"},
                {"name": "unsupported", "type": "integer", "calculation": "random()"},
                {"name": "cycle1", "type": "calculate", "calculation": "${cycle2}"},
                {"name": "cycle2", "type": "calculate", "calculation": "${cycle1}"},
                {
                    "name": "wrong",
                    "type": "integer",
                    "relevant": "selected(${working}, 'private_code')",
                },
                {"name": "dot", "type": "integer", "relevant": ". > 0"},
                {
                    "name": "ambiguous",
                    "type": "integer",
                    "relevant": "count-selected(${age}) > 0",
                },
                {
                    "name": "choice",
                    "type": "select_one yn",
                    "choice_filter": "dynamic_rule",
                },
            ],
        )
        r = validate_logic(f)
        codes = {x["code"] for x in r["issues"]}
        self.assertEqual(r["status"], "blocked")
        self.assertTrue(
            {
                "unknown_reference",
                "unsupported_rule",
                "cyclic_dependencies",
                "unknown_choice_literal",
                "dot_outside_constraint",
                "choice_operand_not_select",
                "dynamic_choice_filter",
            }
            <= codes
        )
        self.assertNotIn("private_code", json.dumps(r))
        self.assertNotIn("dynamic_rule", json.dumps(r))
        self.assertEqual(r["dependencies"]["x"], ["age"])
        self.assertEqual(validate_logic(form(15, 1))["status"], "supported_subset")
        repeat = {"survey": [{"name": "r", "type": "begin_repeat"}]}
        self.assertEqual(
            validate_logic(repeat)["issues"][0]["code"], "repeat_requires_explicit_unit"
        )

    def test_static_bad_required_and_constraint_self_reference(self):
        f = {
            "survey": [
                {"name": "n", "type": "integer", "constraint": "${n} > 0"},
                {"name": "x", "type": "text", "required": "'false'"},
            ]
        }
        r = validate_logic(f)
        self.assertEqual(r["status"], "review")
        self.assertEqual(r["dependencies"]["n"], [])
        self.assertEqual(r["issues"][0]["code"], "implicit_text_truth")


class VersionTests(unittest.TestCase):
    def test_all_pairs_anchor_to_original_visibility(self):
        # The first person is originally eligible; second is hidden in the
        # original, despite a stale CSV yes. Later loosening MUST NOT revive it.
        forms = [form(18, 1), form(22, 2), form(15, 3)]
        data = b"age,working,weight\n20,yes,2\n16,yes,3\n22,no,1\n"
        r = compare_versions(
            forms, data, target="working", positive="yes", weight="weight"
        )
        p = r["pairwise"]
        self.assertEqual(
            [(x["before_index"], x["after_index"]) for x in p], [(0, 1), (0, 2), (1, 2)]
        )
        self.assertEqual(p[0]["result"]["before"]["estimate"], 200 / 3)
        self.assertEqual(p[0]["result"]["after"]["estimate"], 0)
        self.assertEqual(p[1]["result"]["after"]["estimate"], 200 / 3)
        self.assertEqual(p[1]["result"]["after"]["missing"], 1)
        self.assertEqual(p[2]["result"]["before"]["estimate"], 0)
        self.assertEqual(p[2]["result"]["after"]["estimate"], 200 / 3)
        self.assertEqual(p[2]["result"]["delta"], 200 / 3)
        self.assertTrue(
            all(
                x["sha256"]["historical_form"] == r["form_sha256"][0]
                and x["sha256"]["data"] == r["data_sha256"]
                for x in p
            )
        )
        self.assertTrue(
            all(x["comparability"]["status"] == "comparable_subset" for x in p)
        )
        self.assertTrue(all(not x["groups"] for x in p))

    def test_weighted_numeric_formula_reference(self):
        def numeric(expr, version):
            return json.dumps(
                {
                    "settings": {"form_id": "numeric", "version": str(version)},
                    "survey": [
                        {"name": "x", "type": "decimal"},
                        {"name": "y", "type": "calculate", "calculation": expr},
                    ],
                }
            ).encode()

        a, b, c = [
            numeric(ex, i)
            for i, ex in enumerate(("${x}", "abs(${x})", "ceiling(${x})"))
        ]
        r = compare_versions(
            [a, b, c], b"x,w\n-1.25,2\n2.5,1\n", target="y", weight="w"
        )
        # Before mean 0; abs mean 5/3; ceil mean 1/3.
        self.assertEqual(r["pairwise"][0]["result"]["before"]["estimate"], 0)
        self.assertEqual(r["pairwise"][0]["result"]["delta"], 5 / 3)
        self.assertEqual(r["pairwise"][1]["result"]["delta"], 1 / 3)
        self.assertEqual(r["pairwise"][2]["result"]["delta"], -4 / 3)
        self.assertEqual(r["options"]["weight"], "w")

    def test_conservative_comparability(self):
        data = b"age,working\n20,yes\n22,no\n"
        r = compare_versions(
            [form(15, 1), form(18, 2, label="Other"), form(18, 3, label="Other")],
            data,
            target="working",
            positive="yes",
        )
        self.assertTrue(all(x["result"]["delta"] is None for x in r["pairwise"]))
        self.assertTrue(
            all(
                "semantic_change" in x["comparability"]["reasons"]
                for x in r["pairwise"]
            )
        )
        r = compare_versions(
            [form(15, 1), form(18, 2, form_id=""), form(18, 3, form_id="other")],
            data,
            target="working",
            positive="yes",
        )
        self.assertIn(
            "form_identity_unverified", r["pairwise"][0]["comparability"]["reasons"]
        )
        self.assertIn(
            "form_identity_mismatch", r["pairwise"][1]["comparability"]["reasons"]
        )
        self.assertTrue(all(x["result"]["delta"] is None for x in r["pairwise"]))

    def test_group_privacy_across_all_pairs(self):
        forms = [form(15, 1), form(18, 2), form(21, 3)]
        # every group has sufficient counts except one small left cell in
        # a later pair: suppress all group outputs, including their labels.
        data = (
            b"age,working,area\n"
            + b"22,yes,privateA\n" * 5
            + b"22,no,privateA\n" * 5
            + b"20,yes,privateA\n"
        )
        r = compare_versions(
            forms, data, target="working", positive="yes", group="area"
        )
        self.assertTrue(r["privacy"]["groups_suppressed"])
        self.assertNotIn("privateA", json.dumps(r))
        self.assertTrue(all(not x["groups"] for x in r["pairwise"]))
        data = b"age,working,area\n" + b"22,yes,A\n" * 5 + b"22,no,A\n" * 5
        r = compare_versions(
            forms, data, target="working", positive="yes", group="area"
        )
        self.assertFalse(r["privacy"]["groups_suppressed"])
        self.assertTrue(all(x["groups"][0]["label"] == "A" for x in r["pairwise"]))
        with self.assertRaises(ReplayError):
            compare_versions(
                forms,
                data,
                target="working",
                positive="yes",
                group="area",
                min_group_size=2,
            )

    def test_fail_closed_and_unavailable(self):
        data = b"age,working\n20,yes\n22,no\n"
        a, b, c = form(15, 1), form(18, 2), form(21, 3)
        for versions in ([a, b], [a, b, b], [a, b, c] * 3):
            with self.assertRaises(ReplayError):
                compare_versions(versions, data, target="working", positive="yes")
        obj = json.loads(c)
        obj["survey"][1]["relevant"] = "selected(${working}, 'bad')"
        with self.assertRaises(ReplayError):
            compare_versions(
                [a, b, json.dumps(obj).encode()], data, target="working", positive="yes"
            )
        obj = json.loads(c)
        obj["survey"].append({"name": "gate", "type": "integer"})
        obj["survey"][1]["relevant"] = "${gate} >= 1"
        r = compare_versions(
            [a, b, json.dumps(obj).encode()], data, target="working", positive="yes"
        )
        self.assertIn(
            "unavailable_fields", r["pairwise"][1]["comparability"]["reasons"]
        )
        self.assertIsNone(r["pairwise"][1]["result"]["delta"])


class RepeatIntegrityTests(unittest.TestCase):
    def test_explicit_parent_child_keys_no_identifiers(self):
        parents = b"id\nsecret1\nsecret2\nsecret3\n"
        children = b"pid,cid\nsecret1,same\nsecret2,same\nsecret2,other\n"
        opts = {"parent_key": "id", "child_parent_key": "pid", "child_key": "cid"}
        r = validate_repeat_units(parents, children, **opts)
        self.assertEqual(
            (
                r["parent_count"],
                r["child_count"],
                r["parents_with_children"],
                r["parents_without_children"],
            ),
            (3, 3, 2, 1),
        )
        self.assertFalse(r["replay_performed"])
        self.assertNotIn("secret", json.dumps(r))
        for data in (
            b"pid,cid\nsecret1,same\nsecret1,same\n",
            b"pid,cid\nunknown,x\n",
            b"pid,cid\nsecret1,\n",
        ):
            with self.assertRaises(ReplayError):
                validate_repeat_units(parents, data, **opts)
        with self.assertRaises(ReplayError):
            validate_repeat_units(b"id\nsecret1\nsecret1\n", children, **opts)

    def test_normalized_child_replay_is_child_weighted_not_parent_weighted(self):
        parents = b"id,weight\nA,1000\nB,1\nC,13\n"
        children = b"pid,cid,age,working,w\nA,1,20,yes,2\nA,2,22,no,1\nB,1,16,yes,3\n"
        options = {
            "parent_key": "id",
            "child_parent_key": "pid",
            "child_key": "cid",
            "target": "working",
            "positive": "yes",
            "child_weight": "w",
        }
        r = compare_repeat_versions(
            [form(18, 1), form(22, 2), form(15, 3)], parents, children, **options
        )
        self.assertEqual(r["unit"], "child")
        self.assertFalse(r["parent_data_joined"])
        self.assertFalse(r["parent_weights_inherited"])
        self.assertEqual(r["integrity"]["child_count"], 3)
        self.assertEqual(r["replay"]["pairwise"][2]["result"]["delta"], 200 / 3)
        with self.assertRaises(ReplayError):
            compare_repeat_versions(
                [form(18, 1), form(22, 2), form(15, 3)],
                parents,
                children,
                child_group="pid",
                **options,
            )
