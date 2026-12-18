Activation functions introduce non-linearity into neural networks. Without them, any deep network collapses to a single linear transformation.

## Common functions

| Function | Formula | Range | Notes |
|----------|---------|-------|-------|
| Sigmoid | $\sigma(z) = \frac{1}{1+e^{-z}}$ | $(0, 1)$ | Saturates; vanishing gradient |
| Tanh | $\tanh(z)$ | $(-1, 1)$ | Zero-centred; still saturates |
| ReLU | $\max(0, z)$ | $[0, \infty)$ | Sparse, fast; dying neuron problem |
| Leaky ReLU | $\max(\alpha z, z)$ | $(-\infty, \infty)$ | Fixes dying neurons |
| GELU | $z \cdot \Phi(z)$ | $\approx(-0.17, \infty)$ | Used in transformers |

## Vanishing gradient

Sigmoid and tanh derivatives approach 0 for large $|z|$, making gradients tiny after many layers. ReLU avoids this in the positive region — its derivative is 1 where active.

## Choosing an activation

- **Hidden layers:** ReLU or its variants are the default.
- **Output layer:** sigmoid for binary classification, softmax for multiclass, linear for regression.
