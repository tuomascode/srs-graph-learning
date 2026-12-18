Gradient descent is an iterative optimisation algorithm that moves parameters in the direction of steepest loss decrease.

# hint
Iterative parameter update using $\theta \leftarrow \theta - \eta \nabla \mathcal{L}$. Key choices: learning rate $\eta$ and batch size (batch / stochastic / mini-batch).

## Update rule

$$\theta_{t+1} = \theta_t - \eta \nabla_\theta \mathcal{L}(\theta_t)$$

- $\eta$ is the **learning rate** — too large causes divergence, too small causes slow convergence.
- The gradient $\nabla_\theta \mathcal{L}$ points uphill; negating it gives the descent direction.

## Variants

| Variant | Gradient computed from |
|---------|------------------------|
| Batch GD | Entire dataset |
| Stochastic GD (SGD) | Single sample |
| Mini-batch GD | Subset of $m$ samples |

Mini-batch GD is the practical standard: it balances noise (which helps escape local minima) against the efficiency of vectorised operations.

## Convergence conditions

For a convex loss with learning rate $\eta < \frac{1}{L}$ (where $L$ is the Lipschitz constant of $\nabla\mathcal{L}$), gradient descent converges to the global minimum. For non-convex losses (typical in deep learning) it converges to a stationary point, usually a good local minimum or saddle point that generalises well.
