"""
Lexer for propositional logic formulas.

Turns a string like "(P & Q) -> ~R" into a list of tokens.

Token types:
    VAR     - propositional variable (a single uppercase letter)
    NOT     - negation operator ~
    AND     - conjunction operator &
    OR      - disjunction operator |
    IMPLIES - implication operator ->
    IFF     - biconditional operator <->
    LPAREN  - left parenthesis (
    RPAREN  - right parenthesis )
    EOF     - end of input (synthetic, added by the lexer)
"""

from __future__ import annotations

# Token type constants.
TOKEN_VAR = "VAR"
TOKEN_NOT = "NOT"
TOKEN_AND = "AND"
TOKEN_OR = "OR"
TOKEN_IMPLIES = "IMPLIES"
TOKEN_IFF = "IFF"
TOKEN_LPAREN = "LPAREN"
TOKEN_RPAREN = "RPAREN"
TOKEN_EOF = "EOF"


class Token:
    """One lexical unit. Carries its type, its source value, and its position."""

    def __init__(self, type_: str, value: str | None, position: int) -> None:
        self.type = type_
        self.value = value
        self.position = position

    def __repr__(self) -> str:
        return f"Token({self.type}, {self.value!r}, pos={self.position})"


class LexerError(Exception):
    """Raised when the lexer encounters an invalid character or token."""

    def __init__(self, message: str, position: int) -> None:
        super().__init__(f"Lexer error at position {position}: {message}")
        self.position = position


def tokenize(text: str) -> list[Token]:
    """Convert a formula string into a list of tokens (ending with EOF)."""
    tokens: list[Token] = []
    i = 0
    n = len(text)

    while i < n:
        c = text[i]

        # Skip whitespace.
        if c.isspace():
            i += 1
            continue

        # Variables: single uppercase letters.
        if c.isalpha():
            if not c.isupper():
                raise LexerError(
                    f"variables must be uppercase letters, got '{c}'", i
                )
            # Reject multi-character identifiers to keep semantics simple.
            if i + 1 < n and text[i + 1].isalpha():
                raise LexerError(
                    "variables must be single letters (e.g. P, Q, R)", i
                )
            tokens.append(Token(TOKEN_VAR, c, i))
            i += 1
            continue

        # Single-character operators.
        if c == "~":
            tokens.append(Token(TOKEN_NOT, "~", i))
            i += 1
        elif c == "&":
            tokens.append(Token(TOKEN_AND, "&", i))
            i += 1
        elif c == "|":
            tokens.append(Token(TOKEN_OR, "|", i))
            i += 1
        elif c == "(":
            tokens.append(Token(TOKEN_LPAREN, "(", i))
            i += 1
        elif c == ")":
            tokens.append(Token(TOKEN_RPAREN, ")", i))
            i += 1

        # Multi-character operators: -> and <->
        elif c == "-":
            if i + 1 < n and text[i + 1] == ">":
                tokens.append(Token(TOKEN_IMPLIES, "->", i))
                i += 2
            else:
                raise LexerError("expected '->' after '-'", i)
        elif c == "<":
            if i + 2 < n and text[i + 1] == "-" and text[i + 2] == ">":
                tokens.append(Token(TOKEN_IFF, "<->", i))
                i += 3
            else:
                raise LexerError("expected '<->' after '<'", i)

        else:
            raise LexerError(f"unexpected character '{c}'", i)

    tokens.append(Token(TOKEN_EOF, None, n))
    return tokens
