Bayes' theorem relates the conditional probability $P(A \mid B)$ to its reverse $P(B \mid A)$.

## Statement

$$P(A \mid B) = \frac{P(B \mid A)\,P(A)}{P(B)}$$

In the Bayesian interpretation:

| Term | Name | Meaning |
|------|------|---------|
| $P(A)$ | Prior | Belief about $A$ before seeing $B$ |
| $P(B \mid A)$ | Likelihood | How probable $B$ is if $A$ is true |
| $P(B)$ | Marginal / Evidence | Normalising constant |
| $P(A \mid B)$ | Posterior | Updated belief after seeing $B$ |

## Law of total probability

$$P(B) = P(B \mid A)\,P(A) + P(B \mid A^c)\,P(A^c)$$

This expands the denominator when $P(B)$ is not directly available.

## Medical test example

A disease has prevalence 1% ($P(D)=0.01$). A test has 95% sensitivity ($P(+\mid D)=0.95$) and 90% specificity ($P(-\mid D^c)=0.90$).

$$P(D \mid +) = \frac{0.95 \times 0.01}{0.95 \times 0.01 + 0.10 \times 0.99} \approx 0.087$$

Even with a positive result, there is only an 8.7% chance of having the disease — illustrating the **base rate fallacy**.
