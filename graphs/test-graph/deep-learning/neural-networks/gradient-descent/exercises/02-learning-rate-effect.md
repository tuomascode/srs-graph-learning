# Task

A loss function $\mathcal{L}(w) = (w - 2)^2$ has its minimum at $w = 2$. Start from $w_0 = 6$.

1. Compute the gradient $\frac{d\mathcal{L}}{dw}$ at $w_0 = 6$.
2. Perform 3 gradient descent steps with $\eta = 0.5$. Record $w$ and $\mathcal{L}(w)$ at each step.
3. Now try $\eta = 1.5$. What happens? Explain why.
4. What is the largest $\eta$ for which gradient descent is guaranteed to converge on this loss?

*(Hint for part 4: the Lipschitz constant of $\nabla\mathcal{L}$ is the second derivative.)*
