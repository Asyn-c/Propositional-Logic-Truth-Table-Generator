"""
Command-line entry point for the propositional logic truth table generator.

Examples
--------

Interactive REPL::

    python main.py

One-shot evaluation::

    python main.py "(P & Q) -> R"

Markdown output (for pasting into a README or notebook)::

    python main.py "P -> Q" --format markdown

Logical equivalence check::

    python main.py --equiv "P -> Q" "~P | Q"

Batch evaluation from a file (one formula per non-empty, non-comment line)::

    python main.py --file formulas.txt
"""

from __future__ import annotations

import argparse
import sys
from typing import TextIO

from lexer import LexerError, tokenize
from parser import ParseError, parse
from truth_table import (
    CONTINGENCY,
    CONTRADICTION,
    FORMATTERS,
    TAUTOLOGY,
    are_equivalent,
    build_table,
    classify,
)

CLASSIFICATION_DESCRIPTIONS = {
    TAUTOLOGY: "Tautology (always true)",
    CONTRADICTION: "Contradiction (always false)",
    CONTINGENCY: "Contingency (satisfiable but not valid)",
}

BANNER = """\
Propositional Logic Truth Table Generator
==========================================
Operators:  ~ (not)   & (and)   | (or)   -> (implies)   <-> (iff)
Variables:  single uppercase letters (P, Q, R, ...)
Type a formula and press Enter. Type 'quit' to exit.
"""


def process_formula(
    formula: str,
    fmt: str = "ascii",
    out: TextIO = sys.stdout,
    err: TextIO = sys.stderr,
) -> int:
    """Tokenize, parse, evaluate, and print the truth table for one formula.

    Returns 0 on success and 1 if the formula could not be parsed.
    """
    try:
        ast = parse(tokenize(formula))
    except (LexerError, ParseError) as exc:
        print(f"  {exc}", file=err)
        return 1

    variables, rows = build_table(ast)
    if not variables:
        # Reachable only if the grammar is extended with constants; kept as a guard.
        print("  (formula has no variables)", file=out)
        return 0

    renderer = FORMATTERS[fmt]
    print(file=out)
    print(renderer(variables, rows, formula), file=out)
    print(file=out)
    print(
        f"Classification: {CLASSIFICATION_DESCRIPTIONS[classify(rows)]}",
        file=out,
    )
    print(file=out)
    return 0


def process_equivalence(
    formula_a: str,
    formula_b: str,
    out: TextIO = sys.stdout,
    err: TextIO = sys.stderr,
) -> int:
    """Check whether two formulas are logically equivalent."""
    try:
        ast_a = parse(tokenize(formula_a))
        ast_b = parse(tokenize(formula_b))
    except (LexerError, ParseError) as exc:
        print(f"  {exc}", file=err)
        return 1

    if are_equivalent(ast_a, ast_b):
        verdict = "is equivalent to"
    else:
        verdict = "is NOT equivalent to"

    print(file=out)
    print(f"  {formula_a}", file=out)
    print(f"  {verdict}", file=out)
    print(f"  {formula_b}", file=out)
    print(file=out)
    return 0


def process_file(path: str, fmt: str = "ascii") -> int:
    """Read formulas from a file. Lines starting with '#' are treated as comments."""
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError as exc:
        print(f"  Error reading {path}: {exc}", file=sys.stderr)
        return 1

    overall_status = 0
    for lineno, raw in enumerate(lines, start=1):
        formula = raw.strip()
        if not formula or formula.startswith("#"):
            continue
        print(f"--- line {lineno}: {formula}")
        status = process_formula(formula, fmt=fmt)
        if status != 0:
            overall_status = status
    return overall_status


def repl(fmt: str = "ascii") -> None:
    """Interactive read-eval-print loop."""
    print(BANNER)
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not line:
            continue
        if line.lower() in {"quit", "exit", "q"}:
            return
        process_formula(line, fmt=fmt)


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    p = argparse.ArgumentParser(
        prog="truth-table",
        description=(
            "Generate truth tables for propositional logic formulas, "
            "classify them as tautology / contradiction / contingency, "
            "and check logical equivalence."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Operators: ~ (not), & (and), | (or), -> (implies), <-> (iff).\n"
            "Variables are single uppercase letters."
        ),
    )
    p.add_argument(
        "formula",
        nargs="*",
        help=(
            "A formula to evaluate. If omitted (and --equiv / --file are not "
            "used), an interactive REPL is started."
        ),
    )
    p.add_argument(
        "--equiv",
        nargs=2,
        metavar=("A", "B"),
        help="Check whether two formulas A and B are logically equivalent.",
    )
    p.add_argument(
        "--file",
        metavar="PATH",
        help=(
            "Read formulas from a file (one per line; lines starting with "
            "'#' are treated as comments)."
        ),
    )
    p.add_argument(
        "--format",
        choices=sorted(FORMATTERS),
        default="ascii",
        help="Output format for the truth table (default: ascii).",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    if args.equiv:
        if args.file or args.formula:
            print(
                "  --equiv cannot be combined with positional formulas or --file",
                file=sys.stderr,
            )
            return 2
        return process_equivalence(args.equiv[0], args.equiv[1])

    if args.file:
        if args.formula:
            print(
                "  --file cannot be combined with positional formulas",
                file=sys.stderr,
            )
            return 2
        return process_file(args.file, fmt=args.format)

    if args.formula:
        # Join so that shells which split on whitespace still work.
        return process_formula(" ".join(args.formula), fmt=args.format)

    repl(fmt=args.format)
    return 0


if __name__ == "__main__":
    sys.exit(main())
