"""
Unit and integration tests for the truth-table generator.

Run with:
    python -m unittest tests.py
or:
    python tests.py
"""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest

from ast_nodes import And, Iff, Implies, Not, Or, Variable
from evaluator import collect_variables, evaluate
from lexer import (
    LexerError,
    TOKEN_AND,
    TOKEN_EOF,
    TOKEN_IFF,
    TOKEN_IMPLIES,
    TOKEN_LPAREN,
    TOKEN_NOT,
    TOKEN_OR,
    TOKEN_RPAREN,
    TOKEN_VAR,
    tokenize,
)
from main import (
    build_arg_parser,
    main,
    process_equivalence,
    process_file,
    process_formula,
)
from parser import ParseError, parse
from truth_table import (
    CONTINGENCY,
    CONTRADICTION,
    TAUTOLOGY,
    are_equivalent,
    build_table,
    classify,
    format_ascii,
    format_markdown,
    format_table,
)


def _types(tokens):
    return [t.type for t in tokens]


class LexerTests(unittest.TestCase):
    def test_single_variable(self):
        self.assertEqual(_types(tokenize("P")), [TOKEN_VAR, TOKEN_EOF])

    def test_all_operators(self):
        tokens = tokenize("~P & Q | R -> S <-> T")
        self.assertEqual(
            _types(tokens),
            [
                TOKEN_NOT, TOKEN_VAR, TOKEN_AND, TOKEN_VAR,
                TOKEN_OR, TOKEN_VAR, TOKEN_IMPLIES, TOKEN_VAR,
                TOKEN_IFF, TOKEN_VAR, TOKEN_EOF,
            ],
        )

    def test_parentheses(self):
        tokens = tokenize("(P)")
        self.assertEqual(
            _types(tokens),
            [TOKEN_LPAREN, TOKEN_VAR, TOKEN_RPAREN, TOKEN_EOF],
        )

    def test_whitespace_is_ignored(self):
        a = _types(tokenize("P&Q"))
        b = _types(tokenize("  P   &   Q  "))
        self.assertEqual(a, b)

    def test_lowercase_variable_rejected(self):
        with self.assertRaises(LexerError):
            tokenize("p & Q")

    def test_multichar_identifier_rejected(self):
        with self.assertRaises(LexerError):
            tokenize("PQ")

    def test_unexpected_character(self):
        with self.assertRaises(LexerError):
            tokenize("P + Q")

    def test_incomplete_arrow(self):
        with self.assertRaises(LexerError):
            tokenize("P - Q")

    def test_incomplete_iff(self):
        with self.assertRaises(LexerError):
            tokenize("P <- Q")


class ParserTests(unittest.TestCase):
    def _parse(self, text):
        return parse(tokenize(text))

    def test_variable(self):
        self.assertEqual(self._parse("P"), Variable("P"))

    def test_negation(self):
        self.assertEqual(self._parse("~P"), Not(Variable("P")))

    def test_double_negation(self):
        self.assertEqual(self._parse("~~P"), Not(Not(Variable("P"))))

    def test_conjunction(self):
        self.assertEqual(self._parse("P & Q"), And(Variable("P"), Variable("Q")))

    def test_and_binds_tighter_than_or(self):
        # P | Q & R  ==  P | (Q & R)
        self.assertEqual(
            self._parse("P | Q & R"),
            Or(Variable("P"), And(Variable("Q"), Variable("R"))),
        )

    def test_implies_right_associative(self):
        # P -> Q -> R  ==  P -> (Q -> R)
        self.assertEqual(
            self._parse("P -> Q -> R"),
            Implies(Variable("P"), Implies(Variable("Q"), Variable("R"))),
        )

    def test_and_left_associative(self):
        # P & Q & R  ==  (P & Q) & R
        self.assertEqual(
            self._parse("P & Q & R"),
            And(And(Variable("P"), Variable("Q")), Variable("R")),
        )

    def test_parentheses_override(self):
        self.assertEqual(
            self._parse("(P | Q) & R"),
            And(Or(Variable("P"), Variable("Q")), Variable("R")),
        )

    def test_complex_formula(self):
        ast = self._parse("(P & Q) -> ~R")
        self.assertEqual(
            ast,
            Implies(
                And(Variable("P"), Variable("Q")),
                Not(Variable("R")),
            ),
        )

    def test_unbalanced_paren(self):
        with self.assertRaises(ParseError):
            self._parse("(P & Q")

    def test_dangling_operator(self):
        with self.assertRaises(ParseError):
            self._parse("P &")

    def test_empty_input(self):
        with self.assertRaises(ParseError):
            self._parse("")

    def test_trailing_garbage(self):
        with self.assertRaises(ParseError):
            self._parse("P Q")


class EvaluatorTests(unittest.TestCase):
    def test_variable(self):
        self.assertTrue(evaluate(Variable("P"), {"P": True}))
        self.assertFalse(evaluate(Variable("P"), {"P": False}))

    def test_negation(self):
        self.assertFalse(evaluate(Not(Variable("P")), {"P": True}))
        self.assertTrue(evaluate(Not(Variable("P")), {"P": False}))

    def test_conjunction(self):
        ast = And(Variable("P"), Variable("Q"))
        self.assertTrue(evaluate(ast, {"P": True, "Q": True}))
        self.assertFalse(evaluate(ast, {"P": True, "Q": False}))
        self.assertFalse(evaluate(ast, {"P": False, "Q": True}))
        self.assertFalse(evaluate(ast, {"P": False, "Q": False}))

    def test_disjunction(self):
        ast = Or(Variable("P"), Variable("Q"))
        self.assertTrue(evaluate(ast, {"P": True, "Q": False}))
        self.assertFalse(evaluate(ast, {"P": False, "Q": False}))

    def test_implication(self):
        ast = Implies(Variable("P"), Variable("Q"))
        # The only False row is T -> F.
        self.assertTrue(evaluate(ast, {"P": True, "Q": True}))
        self.assertFalse(evaluate(ast, {"P": True, "Q": False}))
        self.assertTrue(evaluate(ast, {"P": False, "Q": True}))
        self.assertTrue(evaluate(ast, {"P": False, "Q": False}))

    def test_biconditional(self):
        ast = Iff(Variable("P"), Variable("Q"))
        self.assertTrue(evaluate(ast, {"P": True, "Q": True}))
        self.assertFalse(evaluate(ast, {"P": True, "Q": False}))
        self.assertFalse(evaluate(ast, {"P": False, "Q": True}))
        self.assertTrue(evaluate(ast, {"P": False, "Q": False}))

    def test_collect_variables_sorted_unique(self):
        ast = parse(tokenize("(Q & P) | (P -> R)"))
        self.assertEqual(collect_variables(ast), ["P", "Q", "R"])

    def test_collect_variables_single_var(self):
        self.assertEqual(collect_variables(Variable("P")), ["P"])


class ClassicalLawTests(unittest.TestCase):
    """End-to-end checks against classical results in propositional logic."""

    def _classify(self, formula):
        ast = parse(tokenize(formula))
        _, rows = build_table(ast)
        return classify(rows)

    # ----- tautologies -----

    def test_excluded_middle(self):
        self.assertEqual(self._classify("P | ~P"), TAUTOLOGY)

    def test_non_contradiction(self):
        self.assertEqual(self._classify("~(P & ~P)"), TAUTOLOGY)

    def test_double_negation(self):
        self.assertEqual(self._classify("~~P <-> P"), TAUTOLOGY)

    def test_contrapositive(self):
        self.assertEqual(
            self._classify("(P -> Q) <-> (~Q -> ~P)"), TAUTOLOGY
        )

    def test_de_morgan_and(self):
        self.assertEqual(
            self._classify("~(P & Q) <-> (~P | ~Q)"), TAUTOLOGY
        )

    def test_de_morgan_or(self):
        self.assertEqual(
            self._classify("~(P | Q) <-> (~P & ~Q)"), TAUTOLOGY
        )

    def test_transitivity(self):
        self.assertEqual(
            self._classify("((P -> Q) & (Q -> R)) -> (P -> R)"), TAUTOLOGY
        )

    def test_material_implication(self):
        self.assertEqual(
            self._classify("(P -> Q) <-> (~P | Q)"), TAUTOLOGY
        )

    def test_ex_falso(self):
        # From a falsehood, anything follows.
        self.assertEqual(self._classify("~P -> (P -> Q)"), TAUTOLOGY)

    def test_peirce_law(self):
        # Classical but not intuitionistically valid.
        self.assertEqual(
            self._classify("((P -> Q) -> P) -> P"), TAUTOLOGY
        )

    # ----- contradictions -----

    def test_p_and_not_p(self):
        self.assertEqual(self._classify("P & ~P"), CONTRADICTION)

    def test_iff_negation(self):
        self.assertEqual(self._classify("P <-> ~P"), CONTRADICTION)

    # ----- contingencies (incl. classical fallacies) -----

    def test_single_variable(self):
        self.assertEqual(self._classify("P"), CONTINGENCY)

    def test_affirming_the_consequent(self):
        self.assertEqual(
            self._classify("((P -> Q) & Q) -> P"), CONTINGENCY
        )

    def test_converse_implication(self):
        self.assertEqual(
            self._classify("(P -> Q) -> (Q -> P)"), CONTINGENCY
        )


class FormatTableTests(unittest.TestCase):
    def test_two_variable_table_shape(self):
        ast = parse(tokenize("P -> Q"))
        variables, rows = build_table(ast)
        rendered = format_table(variables, rows, "P -> Q")
        lines = rendered.split("\n")
        # Header border, header, border under header, 4 data rows, bottom border.
        self.assertEqual(len(lines), 8)
        # All border lines should be identical.
        self.assertEqual(lines[0], lines[2])
        self.assertEqual(lines[0], lines[-1])
        # The data row count should match 2^n.
        data_rows = lines[3:-1]
        self.assertEqual(len(data_rows), 4)

    def test_format_table_alias(self):
        # The legacy alias should still resolve to format_ascii.
        self.assertIs(format_table, format_ascii)


class MarkdownFormatTests(unittest.TestCase):
    def test_markdown_header_and_separator(self):
        ast = parse(tokenize("P & Q"))
        variables, rows = build_table(ast)
        rendered = format_markdown(variables, rows, "P & Q")
        lines = rendered.split("\n")
        self.assertEqual(lines[0], "| P | Q | P & Q |")
        self.assertEqual(lines[1], "|---|---|---|")
        # Header + separator + 2^2 rows.
        self.assertEqual(len(lines), 2 + 4)

    def test_markdown_rows_contain_only_T_F(self):
        ast = parse(tokenize("P | Q"))
        variables, rows = build_table(ast)
        rendered = format_markdown(variables, rows, "P | Q")
        # Every data row should consist of T/F entries.
        for line in rendered.split("\n")[2:]:
            cells = [c.strip() for c in line.strip("|").split("|")]
            for cell in cells:
                self.assertIn(cell, {"T", "F"})


class EquivalenceTests(unittest.TestCase):
    """Tests for the are_equivalent helper."""

    def _equiv(self, a: str, b: str) -> bool:
        return are_equivalent(parse(tokenize(a)), parse(tokenize(b)))

    def test_material_implication(self):
        # P -> Q  is equivalent to  ~P | Q
        self.assertTrue(self._equiv("P -> Q", "~P | Q"))

    def test_contrapositive(self):
        self.assertTrue(self._equiv("P -> Q", "~Q -> ~P"))

    def test_de_morgan(self):
        self.assertTrue(self._equiv("~(P & Q)", "~P | ~Q"))

    def test_double_negation(self):
        self.assertTrue(self._equiv("~~P", "P"))

    def test_non_equivalent(self):
        # P -> Q is NOT equivalent to Q -> P.
        self.assertFalse(self._equiv("P -> Q", "Q -> P"))

    def test_different_variables(self):
        # P and Q involve disjoint variables and so are not equivalent.
        self.assertFalse(self._equiv("P", "Q"))

    def test_self_equivalence(self):
        self.assertTrue(self._equiv("P & Q", "P & Q"))


class CLITests(unittest.TestCase):
    """Integration tests for the command-line front-end."""

    def test_arg_parser_accepts_formula(self):
        args = build_arg_parser().parse_args(["P -> Q"])
        self.assertEqual(args.formula, ["P -> Q"])

    def test_arg_parser_accepts_equiv(self):
        args = build_arg_parser().parse_args(["--equiv", "P -> Q", "~P | Q"])
        self.assertEqual(args.equiv, ["P -> Q", "~P | Q"])

    def test_arg_parser_format_default(self):
        args = build_arg_parser().parse_args([])
        self.assertEqual(args.format, "ascii")

    def test_arg_parser_rejects_unknown_format(self):
        with self.assertRaises(SystemExit):
            build_arg_parser().parse_args(["--format", "xml"])

    def test_process_formula_success(self):
        out, err = io.StringIO(), io.StringIO()
        status = process_formula("P | ~P", out=out, err=err)
        self.assertEqual(status, 0)
        self.assertIn("Tautology", out.getvalue())

    def test_process_formula_parse_error(self):
        out, err = io.StringIO(), io.StringIO()
        status = process_formula("P &", out=out, err=err)
        self.assertEqual(status, 1)
        self.assertIn("Parse error", err.getvalue())

    def test_process_formula_lex_error(self):
        out, err = io.StringIO(), io.StringIO()
        status = process_formula("P + Q", out=out, err=err)
        self.assertEqual(status, 1)
        self.assertIn("Lexer error", err.getvalue())

    def test_process_equivalence_true(self):
        out, err = io.StringIO(), io.StringIO()
        status = process_equivalence("P -> Q", "~P | Q", out=out, err=err)
        self.assertEqual(status, 0)
        self.assertIn("is equivalent to", out.getvalue())

    def test_process_equivalence_false(self):
        out, err = io.StringIO(), io.StringIO()
        status = process_equivalence("P -> Q", "Q -> P", out=out, err=err)
        self.assertEqual(status, 0)
        self.assertIn("NOT equivalent", out.getvalue())

    def test_process_file(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".txt", delete=False, encoding="utf-8"
        ) as fh:
            fh.write("# a comment\n")
            fh.write("\n")
            fh.write("P | ~P\n")
            fh.write("P & ~P\n")
            path = fh.name
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                status = process_file(path)
            self.assertEqual(status, 0)
        finally:
            os.unlink(path)

    def test_main_rejects_combined_equiv_and_formula(self):
        with contextlib.redirect_stderr(io.StringIO()):
            status = main(["--equiv", "P", "Q", "R"])
        self.assertEqual(status, 2)


if __name__ == "__main__":
    unittest.main()
