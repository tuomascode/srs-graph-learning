# Task

A linear regression model has a single weight $w = 3.2$. After a forward pass over a mini-batch, you compute the loss gradient $\frac{\partial \mathcal{L}}{\partial w} = -0.8$. The learning rate is $\eta = 0.1$.

1. Write out the update rule symbolically.
2. Compute the new value of $w$ after one gradient descent step.
3. In which direction did the parameter move, and why does that make sense given the sign of the gradient?

**Bonus:** If the gradient were positive instead, what would happen to $w$?

# Answer

1. Update rule: $w_{t+1} = w_t - \eta \frac{\partial \mathcal{L}}{\partial w}$

2. $w_1 = 3.2 - 0.1 \times (-0.8) = 3.2 + 0.08 = 3.28$

3. $w$ increased (moved in the positive direction). The gradient was negative, meaning the loss decreases as $w$ increases — so the update correctly moves $w$ upward toward the minimum.

**Bonus:** A positive gradient means the loss is increasing with $w$, so the update $w \leftarrow w - \eta \cdot (+)$ decreases $w$, moving toward the minimum.
