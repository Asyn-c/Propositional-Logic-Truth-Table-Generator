"""
Evaluator for propositional logic AST.

Walks the AST recursively and computes its truth value under a given
variable assignment.
"""

from __future__ import annotations

from ast_nodes import And, Iff, Implies, Node, Not, Or, Variable


def evaluate(node: Node, assignment: dict[str, bool]) -> bool:
    """Compute the truth value of `node` under the given variable assignment.

    Parameters
    ----------
    node : Node
        Root of an AST (or any subtree).
    assignment : dict[str, bool]
        Maps variable names to truth values. Must define every variable that
        appears in `node`.

    Returns
    -------
    bool
        The truth value of the formula.
    """
    if isinstance(node, Variable):
        if node.name not in assignment:
            raise KeyError(f"variable {node.name!r} has no assigned value")
        return assignment[node.name]

    if isinstance(node, Not):
        return not evaluate(node.operand, assignment)

    if isinstance(node, And):
        return evaluate(node.left, assignment) and evaluate(node.right, assignment)

    if isinstance(node, Or):
        return evaluate(node.left, assignment) or evaluate(node.right, assignment)

    if isinstance(node, Implies):
        # Material implication: P -> Q is equivalent to (not P) or Q.
        p = evaluate(node.left, assignment)
        q = evaluate(node.right, assignment)
        return (not p) or q

    if isinstance(node, Iff):
        return evaluate(node.left, assignment) == evaluate(node.right, assignment)

    raise TypeError(f"unknown AST node type: {type(node).__name__}")


def collect_variables(node: Node) -> list[str]:
    """Return a sorted list of unique variable names occurring in `node`."""
    found: set[str] = set()
    _collect(node, found)
    return sorted(found)


def _collect(node: Node, found: set[str]) -> None:
    if isinstance(node, Variable):
        found.add(node.name)
    elif isinstance(node, Not):
        _collect(node.operand, found)
    elif isinstance(node, (And, Or, Implies, Iff)):
        _collect(node.left, found)
        _collect(node.right, found)
    else:
        raise TypeError(f"unknown AST node type: {type(node).__name__}")
