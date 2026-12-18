Backpropagation is an efficient application of the chain rule to compute gradients of the loss with respect to every parameter in a neural network.

## Chain rule recap

For composed functions $f(g(x))$:

$$\frac{d}{dx}f(g(x)) = f'(g(x)) \cdot g'(x)$$

In a network, the loss $\mathcal{L}$ depends on parameters through many nested function calls. Backpropagation traverses these in reverse order, reusing intermediate computations.

## Algorithm (single layer)

Forward pass stores $z^{(l)} = W^{(l)}a^{(l-1)} + b^{(l)}$ and $a^{(l)} = \sigma(z^{(l)})$.

Backward pass computes the error signal $\delta^{(l)}$:

$$\delta^{(L)} = \nabla_{a^{(L)}}\mathcal{L} \odot \sigma'(z^{(L)})$$
$$\delta^{(l)} = \left(W^{(l+1)\top}\delta^{(l+1)}\right) \odot \sigma'(z^{(l)})$$

Gradients:

$$\frac{\partial\mathcal{L}}{\partial W^{(l)}} = \delta^{(l)}\left(a^{(l-1)}\right)^\top, \qquad \frac{\partial\mathcal{L}}{\partial b^{(l)}} = \delta^{(l)}$$

## Why it works

Each $\delta^{(l)}$ captures how much the loss changes if $z^{(l)}$ changes. By propagating these error signals backward layer by layer, every parameter gradient is computed with a single backward sweep — $O(|\theta|)$ rather than $O(|\theta|^2)$.
