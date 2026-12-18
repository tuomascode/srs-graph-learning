Probability theory provides the mathematical language for reasoning under uncertainty — the foundation of statistics, machine learning, and Bayesian inference.

## Core concepts

- **Sample space** $\Omega$: the set of all possible outcomes.
- **Event** $A \subseteq \Omega$: a subset of outcomes we care about.
- **Probability measure** $P$: assigns a number in $[0,1]$ to each event, with $P(\Omega) = 1$.

## Axioms (Kolmogorov)

1. $P(A) \geq 0$ for all events $A$.
2. $P(\Omega) = 1$.
3. For mutually exclusive events: $P(A \cup B) = P(A) + P(B)$.

## Key rules

**Complement:** $P(A^c) = 1 - P(A)$

**Addition:** $P(A \cup B) = P(A) + P(B) - P(A \cap B)$

**Conditional probability:** $P(A \mid B) = \dfrac{P(A \cap B)}{P(B)}$, for $P(B) > 0$

**Independence:** $A \perp B \iff P(A \cap B) = P(A)P(B)$
