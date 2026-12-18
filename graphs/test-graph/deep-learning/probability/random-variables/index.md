A random variable (RV) is a function $X: \Omega \to \mathbb{R}$ that maps outcomes to real numbers, enabling algebraic manipulation of random events.

## Discrete vs continuous

**Discrete RV:** takes countably many values. Described by a **probability mass function (PMF)**:

$$P(X = x) = p(x), \quad \sum_x p(x) = 1$$

**Continuous RV:** takes values in an interval. Described by a **probability density function (PDF)**:

$$P(a \leq X \leq b) = \int_a^b f(x)\,dx, \quad \int_{-\infty}^\infty f(x)\,dx = 1$$

Note: $P(X = x) = 0$ for a continuous RV — probability lives in intervals, not points.

## Cumulative distribution function (CDF)

$$F(x) = P(X \leq x)$$

The CDF is defined for all RVs. For discrete: step function. For continuous: $F'(x) = f(x)$.

## Common distributions

| Distribution | Type | PMF/PDF | Parameters |
|---|---|---|---|
| Bernoulli$(p)$ | Discrete | $p^x(1-p)^{1-x}$ | $p \in [0,1]$ |
| Binomial$(n,p)$ | Discrete | $\binom{n}{k}p^k(1-p)^{n-k}$ | $n, p$ |
| Poisson$(\lambda)$ | Discrete | $e^{-\lambda}\lambda^k/k!$ | $\lambda > 0$ |
| Uniform$(a,b)$ | Continuous | $\frac{1}{b-a}$ | $a < b$ |
| Normal$(\mu,\sigma^2)$ | Continuous | $\frac{1}{\sigma\sqrt{2\pi}}e^{-\frac{(x-\mu)^2}{2\sigma^2}}$ | $\mu, \sigma > 0$ |
