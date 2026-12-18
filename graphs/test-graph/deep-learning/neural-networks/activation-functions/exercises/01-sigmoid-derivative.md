# Task

We denote by $w$ an $n$-dimensional vector.

1. Calculate the gradient of $f_1(w) = \|w\|^2$. Hint: write out the function so that you express it as a function of the individual entries $w_i$; then take the partial derivatives as in the definition of a gradient.
2. Calculate the Hessian of $f_1(w) = \|w\|^2$. Hint: start from the result of the preceding.
3. Derive Newton's method for optimizing $f_1(w) = \|w\|^2$. It works incredibly well; why?


# Answer

1. $f_1(w) = \sum_i w_i^2$; only the $i$-th term depends on $w_i$, so $\frac{\partial f_1}{\partial w_i} = 2w_i$. Thus $\nabla f_1(w) = 2w$.

2. $\frac{\partial^2 f_1}{\partial w_i \partial w_j} = 2\delta_j^i$, where $\delta_j^i = 1$ if $i=j$, else $0$. Collecting: $Hf_1(w) = 2I$.

3. $w \leftarrow w - (2I)^{-1}(2w) = w - Iw = 0$.

   One step. $f_1$ is quadratic, so Newton's quadratic approximation is exact — the method finds the optimum in a single iteration regardless of starting point.