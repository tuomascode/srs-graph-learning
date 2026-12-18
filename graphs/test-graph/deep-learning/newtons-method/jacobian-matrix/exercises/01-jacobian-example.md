# Task

Let $\mathbf{g}(w_1, w_2) = \begin{bmatrix} w_1^2 + w_2 \\ w_1 w_2 \end{bmatrix}$.

1. Compute the Jacobian $\mathbf{J}\mathbf{g}$.
2. What does each row of $\mathbf{J}\mathbf{g}$ represent?

# Answer

1. Each entry $(i,j)$ is $\frac{\partial g_i}{\partial w_j}$:

   $$\mathbf{J}\mathbf{g} = \begin{bmatrix} \frac{\partial g_1}{\partial w_1} & \frac{\partial g_1}{\partial w_2} \\ \frac{\partial g_2}{\partial w_1} & \frac{\partial g_2}{\partial w_2} \end{bmatrix} = \begin{bmatrix} 2w_1 & 1 \\ w_2 & w_1 \end{bmatrix}$$

2. Row $i$ of $\mathbf{J}\mathbf{g}$ is $\nabla g_i^\top$ — the transposed gradient of the $i$-th output with respect to all inputs.

   - Row 1: $\nabla(w_1^2 + w_2)^\top = \begin{bmatrix} 2w_1 & 1 \end{bmatrix}$
   - Row 2: $\nabla(w_1 w_2)^\top = \begin{bmatrix} w_2 & w_1 \end{bmatrix}$