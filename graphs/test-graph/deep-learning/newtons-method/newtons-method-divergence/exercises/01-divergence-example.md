# Task

Let $f(w) = e^{-w^2/2}$.

1. Derive update rule
2. Does it diverge for some $w$?

# Answer

By the chain rule: 

$f'(w) = -w\,e^{-w^2/2}$

$f''(w) = (w^2-1)e^{-w^2/2}$.

The $e^{-w^2/2}$ factor cancels:

$w \leftarrow w - \frac{-w\,e^{-w^2/2}}{(w^2-1)e^{-w^2/2}} = w + \frac{w}{w^2-1} = w\cdot\frac{w^2-1+1}{w^2-1} = w\cdot\frac{w^2}{w^2-1}$

For $|w| > 1$,  $\dfrac{w^2}{w^2-1} > 1$.
