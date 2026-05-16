"""
AST node definitions for propositional logic formulas.

Each node represents one kind of subformula. The parser produces a tree of
these nodes; the evaluator walks the tree recursively.
"""

from __future__ import annotations


class Node:
    """Base class for all AST nodes. Exists for isinstance checks and clarity."""
    pass


class Variable(Node):
    """A propositional variable, e.g. P, Q, R."""

    def __init__(self, name: str) -> None:
        self.name = name

    def __repr__(self) -> str:
        return f"Variable({self.name!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Variable) and self.name == other.name

    def __hash__(self) -> int:
        return hash(("Variable", self.name))


class Not(Node):
    """Negation: ~A"""

    def __init__(self, operand: Node) -> None:
        self.operand = operand

    def __repr__(self) -> str:
        return f"Not({self.operand!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Not) and self.operand == other.operand

    def __hash__(self) -> int:
        return hash(("Not", self.operand))


class _BinaryOp(Node):
    """Shared implementation for binary connectives. Not used directly."""

    op_name = "?"

    def __init__(self, left: Node, right: Node) -> None:
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.left!r}, {self.right!r})"

    def __eq__(self, other: object) -> bool:
        return (
            type(other) is type(self)
            and self.left == other.left
            and self.right == other.right
        )

    def __hash__(self) -> int:
        return hash((type(self).__name__, self.left, self.right))


class And(_BinaryOp):
    """Conjunction: A & B"""
    op_name = "&"


class Or(_BinaryOp):
    """Disjunction: A | B"""
    op_name = "|"


class Implies(_BinaryOp):
    """Material implication: A -> B"""
    op_name = "->"


class Iff(_BinaryOp):
    """Biconditional / material equivalence: A <-> B"""
    op_name = "<->"
