"""
Recursive descent parser for propositional logic.

Grammar (lowest precedence first; precedence rises as we descend):

    formula     := iff
    iff         := implies ( '<->' implies )*       # left-associative
    implies     := disjunction ( '->' implies )?    # right-associative
    disjunction := conjunction ( '|' conjunction )*
    conjunction := negation ( '&' negation )*
    negation    := '~' negation | atom
    atom        := VAR | '(' formula ')'

Implication is right-associative, following standard convention:
    A -> B -> C  parses as  A -> (B -> C).
The other binary connectives are left-associative.
"""

from __future__ import annotations

from ast_nodes import And, Iff, Implies, Node, Not, Or, Variable
from lexer import (
    TOKEN_AND,
    TOKEN_EOF,
    TOKEN_IFF,
    TOKEN_IMPLIES,
    TOKEN_LPAREN,
    TOKEN_NOT,
    TOKEN_OR,
    TOKEN_RPAREN,
    TOKEN_VAR,
    Token,
)


class ParseError(Exception):
    """Raised when the parser cannot match the input against the grammar."""

    def __init__(self, message: str, position: int) -> None:
        super().__init__(f"Parse error at position {position}: {message}")
        self.position = position


class Parser:
    """Turns a list of tokens into an AST."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    # ------- helpers -------

    def _peek(self) -> Token:
        return self.tokens[self.pos]

    def _advance(self) -> Token:
        token = self.tokens[self.pos]
        self.pos += 1
        return token

    def _expect(self, token_type: str, description: str) -> Token:
        token = self._peek()
        if token.type != token_type:
            actual = "end of input" if token.type == TOKEN_EOF else repr(token.value)
            raise ParseError(
                f"expected {description}, got {actual}", token.position
            )
        return self._advance()

    # ------- grammar rules -------

    def parse(self) -> Node:
        """Top-level entry point. Parses a full formula and checks for EOF."""
        result = self._parse_iff()
        if self._peek().type != TOKEN_EOF:
            tok = self._peek()
            raise ParseError(
                f"unexpected token {tok.value!r} after end of formula",
                tok.position,
            )
        return result

    def _parse_iff(self):
        left = self._parse_implies()
        while self._peek().type == TOKEN_IFF:
            self._advance()
            right = self._parse_implies()
            left = Iff(left, right)
        return left

    def _parse_implies(self):
        # Right-associative: recurse into _parse_implies for the right side.
        left = self._parse_or()
        if self._peek().type == TOKEN_IMPLIES:
            self._advance()
            right = self._parse_implies()
            return Implies(left, right)
        return left

    def _parse_or(self):
        left = self._parse_and()
        while self._peek().type == TOKEN_OR:
            self._advance()
            right = self._parse_and()
            left = Or(left, right)
        return left

    def _parse_and(self):
        left = self._parse_not()
        while self._peek().type == TOKEN_AND:
            self._advance()
            right = self._parse_not()
            left = And(left, right)
        return left

    def _parse_not(self):
        if self._peek().type == TOKEN_NOT:
            self._advance()
            # Recurse so that ~~P is parsed correctly.
            return Not(self._parse_not())
        return self._parse_atom()

    def _parse_atom(self):
        token = self._peek()
        if token.type == TOKEN_VAR:
            self._advance()
            return Variable(token.value)
        if token.type == TOKEN_LPAREN:
            self._advance()
            inner = self._parse_iff()
            self._expect(TOKEN_RPAREN, "')'")
            return inner
        actual = "end of input" if token.type == TOKEN_EOF else repr(token.value)
        raise ParseError(
            f"expected variable or '(', got {actual}", token.position
        )


def parse(tokens: list[Token]) -> Node:
    """Convenience function: parse a list of tokens into an AST."""
    return Parser(tokens).parse()
