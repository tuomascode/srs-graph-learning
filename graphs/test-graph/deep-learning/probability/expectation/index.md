The expectation (expected value) of a random variable is its probability-weighted average — the long-run mean over many independent repetitions.

## Definitions

**Discrete:**
$$E[X] = \sum_x x \cdot P(X = x)$$

**Continuous:**
$$E[X] = \int_{-\infty}^\infty x\, f(x)\,dx$$

## Properties

**Linearity** (holds always, even for dependent RVs):
$$E[aX + bY] = aE[X] + bE[Y]$$

**Expectation of a function:**
$$E[g(X)] = \sum_x g(x)\,P(X=x)$$

**Independence:** if $X \perp Y$ then $E[XY] = E[X]E[Y]$.

## Variance

$$\text{Var}(X) = E[(X - E[X])^2] = E[X^2] - (E[X])^2$$

Standard deviation $\sigma = \sqrt{\text{Var}(X)}$ has the same units as $X$.

## Common expectations

| Distribution | $E[X]$ | $\text{Var}(X)$ |
|---|---|---|
| Bernoulli$(p)$ | $p$ | $p(1-p)$ |
| Binomial$(n,p)$ | $np$ | $np(1-p)$ |
| Poisson$(\lambda)$ | $\lambda$ | $\lambda$ |
| Uniform$(a,b)$ | $\frac{a+b}{2}$ | $\frac{(b-a)^2}{12}$ |
| Normal$(\mu,\sigma^2)$ | $\mu$ | $\sigma^2$ |
