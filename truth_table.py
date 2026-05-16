"""
Generate, classify, and format truth tables for propositional formulas.

Also provides logical equivalence checking between two formulas.
"""

from __future__ import annotations

from itertools import product
from typing import Callable

from ast_nodes import Iff, Node
from evaluator import collect_variables, evaluate

# Classification labels.
TAUTOLOGY = "tautology"
CONTRADICTION = "contradiction"
CONTINGENCY = "contingency"

# A row is an assignment paired with the formula's value under it.
Row = tuple[dict[str, bool], bool]


def build_table(ast: Node) -> tuple[list[str], list[Row]]:
    """Enumerate all 2^n assignments and compute the formula on each.

    Returns
    -------
    variables : list[str]
        Sorted list of variable names occurring in the formula.
    rows : list[Row]
        One entry per assignment, in order from all-True to all-False.
    """
    variables = collect_variables(ast)
    rows: list[Row] = []
    # product yields True before False, so the table starts with the all-True row.
    for values in product([True, False], repeat=len(variables)):
        assignment = dict(zip(variables, values))
        result = evaluate(ast, assignment)
        rows.append((assignment, result))
    return variables, rows


def classify(rows: list[Row]) -> str:
    """Classify a formula based on the rows of its truth table."""
    results = [result for _, result in rows]
    if all(results):
        return TAUTOLOGY
    if not any(results):
        return CONTRADICTION
    return CONTINGENCY


def are_equivalent(ast_a: Node, ast_b: Node) -> bool:
    """Decide whether two formulas are logically equivalent.

    Two formulas A and B are logically equivalent iff A <-> B is a tautology.
    Equivalently, they take the same truth value under every assignment to
    the union of their variables — the truth table of `Iff(A, B)` checks this
    automatically because `collect_variables` walks both subtrees.
    """
    _, rows = build_table(Iff(ast_a, ast_b))
    return classify(rows) == TAUTOLOGY


# ---------- output formats ----------


def format_ascii(
    variables: list[str], rows: list[Row], formula_string: str
) -> str:
    """Render the table as an ASCII-art box.

    Example::

        +---+---+--------+
        | P | Q | P -> Q |
        +---+---+--------+
        | T | T |   T    |
        | T | F |   F    |
        | F | T |   T    |
        | F | F |   T    |
        +---+---+--------+
    """
    headers = list(variables) + [formula_string]
    widths = [max(1, len(h)) for h in headers]

    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def render_row(cells: list[str]) -> str:
        return (
            "| "
            + " | ".join(cell.center(w) for cell, w in zip(cells, widths))
            + " |"
        )

    lines = [border, render_row(headers), border]
    for assignment, result in rows:
        cells = ["T" if assignment[v] else "F" for v in variables]
        cells.append("T" if result else "F")
        lines.append(render_row(cells))
    lines.append(border)
    return "\n".join(lines)


def format_markdown(
    variables: list[str], rows: list[Row], formula_string: str
) -> str:
    """Render the table as a GitHub-flavored Markdown table.

    Useful for pasting truth tables straight into README files or notebooks.
    """
    headers = list(variables) + [formula_string]
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    for assignment, result in rows:
        cells = ["T" if assignment[v] else "F" for v in variables]
        cells.append("T" if result else "F")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


# Registry so the CLI can look up renderers by name.
FORMATTERS: dict[str, Callable[[list[str], list[Row], str], str]] = {
    "ascii": format_ascii,
    "markdown": format_markdown,
}


# Backwards-compatible alias used in earlier revisions of the module.
format_table = format_ascii
