# Propositional Logic Truth Table Generator

A command-line tool for working with propositional logic formulas:

- generate the **truth table** of a formula,
- **classify** it as a tautology, contradiction, or contingency,
- decide whether two formulas are **logically equivalent**,
- batch-process formulas from a file,
- output results either as ASCII-art tables or as **Markdown** tables.

The whole project is written from the ground up against the Python standard
library — no external dependencies, no `eval()`, no logic library. The lexer
and parser are hand-written; the parser uses standard recursive descent.

## Installation

Requires Python 3.9+. No dependencies.

```bash
git clone <your-repo-url>
cd truth_table_generator
```

## Usage

### Interactive REPL

```bash
python main.py
```

```
> P -> Q

+---+---+--------+
| P | Q | P -> Q |
+---+---+--------+
| T | T |   T    |
| T | F |   F    |
| F | T |   T    |
| F | F |   T    |
+---+---+--------+

Classification: Contingency (satisfiable but not valid)
```

### One-shot evaluation

```bash
python main.py "(P & Q) -> ~R"
```

### Logical equivalence

```bash
python main.py --equiv "P -> Q" "~P | Q"
```

```
  P -> Q
  is equivalent to
  ~P | Q
```

### Markdown output

For pasting into a README or notebook:

```bash
python main.py "P -> Q" --format markdown
```

| P | Q | P -> Q |
|---|---|---|
| T | T | T |
| T | F | F |
| F | T | T |
| F | F | T |

### Batch evaluation from a file

```bash
python main.py --file formulas.txt
```

The file should contain one formula per line. Lines starting with `#` are
treated as comments. See [`formulas.txt`](formulas.txt) for an example.

### Full help

```bash
python main.py --help
```

## Syntax

| Symbol  | Operator      | Precedence (1 = highest) |
|---------|---------------|--------------------------|
| `~`     | negation      | 1                        |
| `&`     | conjunction   | 2                        |
| `\|`    | disjunction   | 3                        |
| `->`    | implication   | 4 (right-associative)    |
| `<->`   | biconditional | 5                        |

Variables are single uppercase letters: `P`, `Q`, `R`, `S`, …
Parentheses `()` may be used freely for grouping.

## Examples

See [`examples.md`](examples.md) for a tour of classical results in
propositional logic verified with this tool, including De Morgan's laws,
the contrapositive, the paradoxes of material implication, and Peirce's law.

## Architecture

```
formula string
    │
    ▼
   Lexer ───────────────►  list of tokens
                              │
                              ▼
                            Parser ───────────►  AST
                                                 │
                                                 ▼
                                              Evaluator ───►  truth value
                                                              under one
                                                              assignment
                                                                  │
                                                                  ▼
                                                            Truth Table ───►
                                                              ASCII or
                                                              Markdown +
                                                              classification
```

| File              | Purpose                                                |
|-------------------|--------------------------------------------------------|
| `lexer.py`        | Tokenization of the input string                       |
| `ast_nodes.py`    | AST node classes (Variable, Not, And, Or, Implies, Iff)|
| `parser.py`       | Recursive descent parser                               |
| `evaluator.py`    | Walks the AST under a given variable assignment        |
| `truth_table.py`  | Enumeration, classification, equivalence, formatting   |
| `main.py`         | CLI entry point (argparse + REPL)                      |
| `tests.py`        | Unit and integration tests                             |
| `formulas.txt`    | Example input file for `--file` mode                   |

## Grammar

The parser implements the following grammar (lowest precedence first):

```
formula     := iff
iff         := implies ( '<->' implies )*       # left-associative
implies     := disjunction ( '->' implies )?    # right-associative
disjunction := conjunction ( '|' conjunction )*
conjunction := negation ( '&' negation )*
negation    := '~' negation | atom
atom        := VAR | '(' formula ')'
```

Implication is right-associative by standard convention:
`A -> B -> C` parses as `A -> (B -> C)`. All other binary connectives are
left-associative.

## Running Tests

```bash
python -m unittest tests.py
```

The test suite has 67 tests across:

- the lexer (including malformed input)
- the parser (associativity, precedence, error positions)
- the evaluator (each connective on every row of its truth table)
- a battery of classical laws: excluded middle, non-contradiction,
  De Morgan, contrapositive, transitivity, material implication, Peirce's
  law, and the affirming-the-consequent fallacy
- equivalence checking
- ASCII and Markdown formatters
- the CLI itself (argument parsing, error paths, equivalence mode,
  file mode)

## Why This Project

I studied philosophy as an undergraduate, including formal logic. When I
decided to apply to computer science, I wanted to build something that
connects the two fields rather than another generic CS project.

Implementing propositional logic from the ground up — writing the parser
myself rather than using `eval()` or a logic library — forced me to think
concretely about the relationship between the syntax of a formal language
and its semantics: the parser produces a structured object (the AST), and
the evaluator gives it meaning relative to an assignment. That
structure-meaning split is exactly what I had spent years reading Frege and
Tarski about. Seeing it appear as a clean separation of two Python modules
felt like the most satisfying kind of translation.

## License

MIT — see [LICENSE](LICENSE).
