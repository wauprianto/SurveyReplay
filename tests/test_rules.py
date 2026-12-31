import unittest

from surveyreplay.logic import ReplayError, compile_rule, evaluate, refs


class RuleTests(unittest.TestCase):
    def test_precedence_and_decimal(self):
        rule = compile_rule("2 * (3 + 4) = 14 and -.5 < 0 or false()")
        self.assertIs(evaluate(rule, {}), True)

    def test_else_and_missing(self):
        rule = compile_rule("if(${n} >= 18, 7 div 2, 8 mod 3)")
        self.assertEqual(evaluate(rule, {"n": 19}), 3.5)
        self.assertEqual(evaluate(rule, {"n": 15}), 2)
        self.assertIsNone(evaluate(rule, {}))

    def test_three_valued_logic(self):
        for expr, result in [
            ("false() and ${x}", False),
            ("${x} or true()", True),
            ("${x} or false()", None),
            ("not(${x})", None),
            ("${x} != 0", None),
            ("1 div 0", None),
            ("number('NaN')", None),
            ("coalesce(${x}, 3)", 3),
        ]:
            with self.subTest(expr=expr):
                self.assertEqual(evaluate(compile_rule(expr), {}), result)

    def test_names_and_codes(self):
        rule = compile_rule("selected(${a-b}, 'aa') and ${a.b} = '01'")
        self.assertEqual(refs(rule), {"a-b", "a.b"})
        self.assertTrue(evaluate(rule, {"a-b": "bb aa", "a.b": "01"}))
        self.assertFalse(evaluate(rule, {"a-b": "aa", "a.b": "1"}))
        self.assertFalse(evaluate(rule, {"a-b": "aaa", "a.b": "01"}))

    def test_functions_and_dot(self):
        rule = compile_rule("count-selected(${codes}) = 2 and string-length(.) = 4")
        self.assertTrue(evaluate(rule, {"codes": "A B"}, "work"))

    def test_reject_unknown_or_oversize_expressions(self):
        for expr in [
            "random()",
            "import os",
            "${n} +",
            "if(1,2)",
            "1 2",
            "1 end 2",
            "__import__('os')",
            "[2]",
            "x.y",
            "9" * 500,
            "(" * 200 + "1" + ")" * 200,
            "${x}" + " " * 2049 + "=3",
            "'unterminated",
        ]:
            with self.subTest(expr=expr), self.assertRaises(ReplayError):
                compile_rule(expr)
