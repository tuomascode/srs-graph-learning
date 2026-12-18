Neural networks are function approximators built from layers of parameterised affine transformations followed by non-linear activations. Training minimises a loss function over a dataset by iteratively adjusting parameters via gradient descent.

## Architecture

A feedforward network with $L$ layers computes:

$$\mathbf{a}^{(l)} = \sigma\!\left(W^{(l)}\mathbf{a}^{(l-1)} + \mathbf{b}^{(l)}\right)$$

where $\sigma$ is an activation function applied element-wise.

## Training loop

1. **Forward pass** — compute predictions $\hat{y}$ from inputs $x$.
2. **Loss** — measure error $\mathcal{L}(\hat{y}, y)$ (e.g. cross-entropy, MSE).
3. **Backward pass** — propagate gradients via backpropagation.
4. **Update** — adjust each parameter by $\theta \leftarrow \theta - \eta \nabla_\theta \mathcal{L}$.

Key hyperparameters: learning rate $\eta$, batch size, number of epochs, network depth/width.
