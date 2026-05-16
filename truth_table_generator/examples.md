# Examples: Classical Laws and Paradoxes

This file walks through classical results in propositional logic and shows
how to verify each one with the truth table generator.

Each formula below has been checked against the generator and the expected
classification is given. Run them yourself with:

```bash
python main.py "<formula>"
```

---

## Classical Laws (Tautologies)

These are valid in classical propositional logic — true under every
assignment.

### Law of Excluded Middle (*tertium non datur*)
```
P | ~P
```
Either P or its negation must hold; there is no third option.

### Law of Non-Contradiction
```
~(P & ~P)
```
P and not-P cannot both hold.

### Double Negation
```
~~P <-> P
```
Negating twice returns to the original.

### De Morgan's Laws
```
~(P & Q) <-> (~P | ~Q)
~(P | Q) <-> (~P & ~Q)
```
Negation distributes over conjunction and disjunction by exchanging the
connective.

### Contrapositive
```
(P -> Q) <-> (~Q -> ~P)
```
An implication is equivalent to its contrapositive — the foundation of
*reductio ad absurdum* arguments.

### Transitivity of Implication
```
((P -> Q) & (Q -> R)) -> (P -> R)
```
Chains of implications compose.

### Material Implication
```
(P -> Q) <-> (~P | Q)
```
Material implication can be defined in terms of negation and disjunction.
This is one of the equivalences that distinguishes material implication
from other notions of "if ... then ..." in natural language.

### Peirce's Law
```
((P -> Q) -> P) -> P
```
A tautology that contains no negation. Notable because it is **not**
provable in intuitionistic logic — it marks one of the lines between
classical and constructive reasoning.

---

## Classical Fallacies (Contingencies)

These are *not* tautologies — they have at least one counter-model. The
truth table will show a row where the formula evaluates to F.

### Affirming the Consequent
```
((P -> Q) & Q) -> P
```
The fallacy: "If P then Q. Q. Therefore P." False when P is false but Q is
true.

### Denying the Antecedent
```
((P -> Q) & ~P) -> ~Q
```
The fallacy: "If P then Q. Not P. Therefore not Q." False when P is false
but Q is true.

### Converse of an Implication
```
(P -> Q) -> (Q -> P)
```
Implication is not symmetric.

---

## Contradictions

These are false under every assignment.

### Direct Contradiction
```
P & ~P
```

### Self-Negating Biconditional
```
P <-> ~P
```
A proposition cannot be equivalent to its own negation.

---

## Paradoxes of Material Implication

These are tautologies that strike many people as surprising, because
"if ... then ..." in everyday speech does not behave like material
implication.

### A true proposition is implied by anything
```
P -> (Q -> P)
```
If P is true, then "if Q then P" is true regardless of Q. This is sometimes
called the first paradox of material implication.

### Ex falso quodlibet (from falsehood, anything follows)
```
~P -> (P -> Q)
```
If P is false, then "if P then Q" is true regardless of Q.

These results have driven the development of relevance logic and other
non-classical systems that try to capture a stricter sense of "if ... then ..."

---

## A Multi-Variable Example

```
(P -> Q) & (Q -> R) & (R -> P) <-> (P <-> Q) & (Q <-> R)
```

A 3-variable formula expressing that a cycle of implications among P, Q,
and R is equivalent to all three being mutually biconditional. Try it!
