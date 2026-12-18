# Task

Let $z(a, b) = \text{ReLU}(a^2 + b\log(a^2))$.

Introduce intermediate variables:

$$u = a^2, \quad v = \log(u), \quad w = bv, \quad s = u + w, \quad z = \text{ReLU}(s)$$

**(a)** Draw the computational graph. Nodes are the variables above plus inputs $a, b$; edges point from each variable to the nodes that depend on it. Label each edge with the operation.


```
a ──[x²]──► u ──[log]──► v ──[×b]──► w ──►
             │                              + ──► s ──[ReLU]──► z
             └──────────────────────────────►
b ───────────────────────────────[×v]──► w
```

**(b)** Write the forward pass table: for each intermediate variable, state its expression and the local partial derivatives of its output with respect to its inputs.

| Node | Expression | Local partials |
|---|---|---|
| $u$ | $a^2$ | $\partial u/\partial a = 2a$ |
| $v$ | $\log(u)$ | $\partial v/\partial u = 1/u$ |
| $w$ | $bv$ | $\partial w/\partial b = v,\quad \partial w/\partial v = b$ |
| $s$ | $u + w$ | $\partial s/\partial u = 1,\quad \partial s/\partial w = 1$ |
| $z$ | $\text{ReLU}(s)$ | $\partial z/\partial s = \mathbf{1}[s > 0]$ |

**(c)** Evaluate $\dfrac{\partial z}{\partial a}$ and $\dfrac{\partial z}{\partial b}$ at $a = 2,\ b = 1$ using the backward pass.


Forward values: $u=4,\ v=\log 4,\ w=\log 4,\ s=4+\log 4 > 0,\ z = s$.

Seed: $\bar{z} = 1$.

Backward:
- $\bar{s} = 1$
- $\bar{w} = 1$
- $\bar{u} = \bar{s}\cdot 1 + \bar{w}\cdot b\cdot(1/u) = 1 + \tfrac{1}{4} = \tfrac{5}{4}$
- $\dfrac{\partial z}{\partial b} = \bar{w}\cdot v = \log 4 \approx 1.386$
- $\dfrac{\partial z}{\partial a} = \bar{u}\cdot 2a = \tfrac{5}{4}\cdot 4 = 5$