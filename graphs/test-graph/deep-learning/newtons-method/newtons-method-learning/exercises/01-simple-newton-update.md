# Task

Let $f(w) = 1 - w^4$.

Derive Newton methods update rule

Does it converge?

# Answer

1. $w \leftarrow w - [Hf(w)]^{-1}\nabla f(w)$

2. $f'(w) = -4w^3$; $\quad f''(w) = -12w^2$

3. $w \leftarrow w - \dfrac{-4w^3}{-12w^2}$

4. $= w - \dfrac{1}{3}w = \dfrac{2}{3}w$

   Each step scales $w$ by $\tfrac{2}{3} < 1$, so $w \to 0$, which is the global maximum of $f$ (i.e., the optimum).