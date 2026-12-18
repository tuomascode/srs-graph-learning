# Task

Let $f(w_1, w_2) = w_1^2 w_2 + w_2^3$.

Compute the Hessian $\mathbf{H}f$.

# Answer

$\frac{\partial f}{\partial w_1} = 2w_1 w_2$, 

$\frac{\partial f}{\partial w_2} = w_1^2 + 3w_2^2$, 

so $\nabla f = \begin{bmatrix} 2w_1 w_2 \\ w_1^2 + 3w_2^2 \end{bmatrix}$.

Differentiate each gradient entry with respect to each $w_j$:

$\mathbf{H}f = \begin{bmatrix} 2w_2 & 2w_1 \\ 2w_1 & 6w_2 \end{bmatrix}$
