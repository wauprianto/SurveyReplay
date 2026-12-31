import io
import json
import random
import unittest

from openpyxl import Workbook

from surveyreplay import ReplayError, audit, compare, load_form
from surveyreplay.demo import demo, form, sample, xlsx
from surveyreplay.forms import responses


def encode(obj):
    return json.dumps(obj).encode()


def replay(a, b, data, **options):
    return audit(
        encode(a), encode(b), data, target="working", positive="yes", **options
    )


def q(name, kind="integer", **kw):
    return {"type": kind, "name": name, **kw}


class FormTests(unittest.TestCase):
    def test_xlsx_matches_json(self):
        self.assertEqual(load_form(form(15)), load_form(xlsx(form(15))))
        self.assertEqual(load_form(encode(form(18))), load_form(xlsx(form(18))))

    def test_compare_tracks_multiple_changes(self):
        a, b = form(15), form(18)
        b["survey"][1]["required"] = "no"
        b["choices"][0]["label::English (en)"] = "No"
        b["survey"].append(q("income"))
        changes = compare(load_form(a), load_form(b))
        self.assertEqual(
            {c["change"] for c in changes}, {"added", "choices", "required", "relevant"}
        )
        self.assertEqual({c["risk"] for c in changes}, {"review", "critical", "impact"})

    def test_invalid_structure(self):
        for fields in [
            [],
            [q("x"), q("x")],
            [q("x", "begin_group")],
            [q("z", "end_group")],
            [q("x", "begin repeat")],
            [q("bad name")],
            [q("x", "select_one missing")],
        ]:
            with self.subTest(fields=fields), self.assertRaises(ReplayError):
                load_form({"survey": fields})

    def test_duplicate_codes_rejected(self):
        obj = form(18)
        obj["choices"][1]["name"] = "yes"
        with self.assertRaises(ReplayError):
            load_form(obj)

    def test_response_formats(self):
        self.assertEqual(
            responses(b"\xef\xbb\xbfage;working\n18;yes"),
            [{"age": "18", "working": "yes"}],
        )
        self.assertEqual(responses(b'a\tb\n"x,y"\t12\n'), [{"a": "x,y", "b": "12"}])
        wb = Workbook()
        wb.active.append(["age", "working"])
        wb.active.append([18, "yes"])
        buf = io.BytesIO()
        wb.save(buf)
        self.assertEqual(responses(buf.getvalue()), [{"age": "18", "working": "yes"}])

    def test_reject_invalid_responses(self):
        for blob in [
            b"",
            b"PKno",
            b"age,age\n1,2",
            b"a,\n1,2",
            b"a\n",
            b"age\n\xff",
            b"a,b\n1,2,3",
            b'a\n"broken',
            b"a\0b\n1",
        ]:
            with self.subTest(blob=blob), self.assertRaises(ReplayError):
                responses(blob)

    def test_reject_formulas(self):
        a = form(15)
        a["survey"][0]["constraint"] = "=1+2"
        with self.assertRaisesRegex(ReplayError, "formulas"):
            load_form(xlsx(a))


class ReplayTests(unittest.TestCase):
    def test_synthetic_reference(self):
        d = demo()
        r = d["result"]
        self.assertTrue(d["synthetic"])
        self.assertEqual(r["before"]["estimate"], 45)
        self.assertEqual(r["after"]["estimate"], 50)
        self.assertEqual(r["delta"], 5)
        self.assertEqual(
            r["flow"],
            {"kept": 800, "left": 200, "entered": 0, "unknown": 0, "outside": 0},
        )
        self.assertEqual(r["after"]["positive"], 400)
        self.assertEqual(d["warnings"], [])

    def test_excel_pipeline(self):
        report = audit(
            xlsx(form(15)), xlsx(form(18)), sample(), target="working", positive="yes"
        )
        self.assertEqual(report["result"], demo()["result"])
        self.assertEqual(len(report["sha256"]["data"]), 64)

    def test_weighted_and_grouped(self):
        report = demo(weight="weight", group="area")
        self.assertAlmostEqual(report["result"]["before"]["estimate"], 650 / 1400 * 100)
        self.assertAlmostEqual(report["result"]["delta"], 25 / 7)
        self.assertEqual(sum(g["n"] for g in report["groups"]), 1000)

    def test_nonpositive_or_bad_weights(self):
        for value in ["0", "-1", "", "NaN", "1e313", "x"]:
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ReplayError, "weight"),
            ):
                replay(
                    form(15),
                    form(18),
                    f"age,working,w\n18,yes,{value}\n".encode(),
                    weight="w",
                )

    def test_expansion_does_not_revive_hidden_answers(self):
        r = replay(form(18), form(15), b"age,working\n16,yes\n18,no\n")
        self.assertIn("entered", r["warnings"])
        result = r["result"]
        self.assertEqual(result["flow"]["entered"], 1)
        self.assertEqual(result["after"]["required_missing"], 1)
        self.assertEqual(result["after"]["estimate"], 0)
        self.assertEqual(result["after"]["bounds"], [0, 50])

    def test_missing_invalid_and_unknown_are_distinct(self):
        r = replay(form(15), form(18), b"age,working\n,yes\n17,invalid\n125,no\n20,\n")
        a, b = r["result"]["before"], r["result"]["after"]
        self.assertEqual((a["unknown"], a["invalid"], a["missing"]), (2, 1, 1))
        self.assertIsNone(b["estimate"])
        self.assertIsNone(r["result"]["delta"])
        self.assertEqual(b["bounds"], [0, 100])

    def test_code_or_label_change_withholds_delta(self):
        for key in ("survey", "choices"):
            after = form(18)
            after[key][0]["label::English (en)"] = "Reworded"
            report = replay(form(15), after, sample(), group="area")
            self.assertIn("semantics", report["warnings"])
            self.assertIsNone(report["result"]["delta"])
            self.assertIsNone(report["groups"][0]["delta"])

    def test_numeric_calculated_mean(self):
        a = {
            "survey": [
                q("score", "calculate", calculation="${x} + 2 * ${y}"),
                q("x"),
                q("y"),
            ]
        }
        b = {
            "survey": [
                q("score", "calculate", calculation="${x} + ${y}"),
                q("x"),
                q("y"),
            ]
        }
        r = audit(
            encode(a), encode(b), b"x,y,w\n2,3,1\n3,4,3", target="score", weight="w"
        )["result"]
        self.assertAlmostEqual(r["before"]["estimate"], 10.25)
        self.assertAlmostEqual(r["after"]["estimate"], (5 + 3 * 7) / 4)
        self.assertAlmostEqual(r["delta"], -3.75)

    def test_dynamic_required_and_validation(self):
        fields = [
            q("x"),
            q("score", constraint=". >= 0 and . <= ${x}", required="${x} > 5"),
        ]
        a = encode({"survey": fields})
        r = audit(a, a, b"x,score\n3,5\n,1\n6,\n2,1", target="score")["result"]["after"]
        self.assertEqual(
            (r["invalid"], r["unchecked"], r["required_missing"], r["valid"]),
            (1, 1, 1, 1),
        )

    def test_nested_groups_and_header_mapping(self):
        a = form(15)
        a["survey"].insert(1, q("g", "begin group", relevant="${age} >= 18"))
        a["survey"].insert(2, q("h", "begin_group"))
        a["survey"].extend([{"type": "end_group"}, {"type": "end group"}])
        for path in ["g/h/working", "g-h-working", "g.h.working"]:
            r = replay(a, a, f"age,{path}\n16,yes\n18,no".encode())["result"]
            self.assertEqual(r["before"]["eligible"], 1)
        with self.assertRaisesRegex(ReplayError, "ambiguous"):
            replay(a, a, b"age,g/h/working,working\n16,yes,yes\n")

    def test_selected_multiple(self):
        a = form(15)
        a["survey"][1]["type"] = "select_multiple yn"
        r = replay(a, a, b"age,working\n17,yes no\n18,no\n19,yes yes\n")["result"]
        self.assertEqual(r["before"]["estimate"], 50)
        self.assertEqual(r["before"]["invalid"], 1)

    def test_extra_dependencies_are_checked_under_old_form(self):
        a, b = form(15), form(15)
        for obj in (a, b):
            obj["survey"].append(q("more", relevant="${age} > 18"))
        b["survey"][1]["relevant"] = "${more} = 1"
        r = replay(a, b, b"age,more,working\n17,1,yes\n19,1,no")["result"]
        self.assertEqual(r["after"]["estimate"], 0)
        self.assertEqual(r["after"]["unknown"], 1)

    def test_new_field_is_not_historical(self):
        b = form(15)
        b["survey"].append(q("added"))
        b["survey"][1]["relevant"] = "${added} > 0"
        r = replay(form(15), b, b"age,working,added\n18,yes,1")
        self.assertEqual(r["unavailable"], ["added"])
        self.assertEqual(r["result"]["after"]["unknown"], 1)

    def test_cyclic_or_unsupported_rules_are_explicit(self):
        for rule in ["${working} = 'no'", "regex(${age},'a')", "${no_field}>0"]:
            b = form(18)
            b["survey"][1]["relevant"] = rule
            self.assertTrue(audit(encode(form(15)), encode(b))["changes"])
            with self.assertRaises(ReplayError):
                replay(form(15), b, sample())

    def test_reference_loop(self):
        rng = random.Random(45)
        records = [
            (rng.randrange(12, 28), rng.choice(["yes", "no"]), rng.random() + 0.01)
            for _ in range(240)
        ]
        dataset = (
            "age,working,w\n" + "\n".join(f"{x},{y},{w}" for x, y, w in records)
        ).encode()
        for threshold in range(15, 25):
            r = replay(form(15), form(threshold), dataset, weight="w")["result"]
            selected = [(y, w) for x, y, w in records if threshold <= x <= 24]
            expected = (
                100
                * sum(w for y, w in selected if y == "yes")
                / sum(w for y, w in selected)
            )
            self.assertAlmostEqual(r["after"]["estimate"], expected)
            self.assertEqual(sum(r["flow"].values()), len(records))
            self.assertEqual(r["after"]["eligible"], len(selected))
