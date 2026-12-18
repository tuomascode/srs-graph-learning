Starting from setting the linear approximation of the gradient to zero:

$\nabla f(\mathbf{w}_0) + \mathbf{H}f(\mathbf{w}_0)(\mathbf{w} - \mathbf{w}_0) = \mathbf{0}$

$\mathbf{H}f(\mathbf{w}_0)(\mathbf{w} - \mathbf{w}_0) = -\nabla f(\mathbf{w}_0)$

$\mathbf{w} - \mathbf{w}_0 = -[\mathbf{H}f(\mathbf{w}_0)]^{-1}\nabla f(\mathbf{w}_0)$

$\mathbf{w} = \mathbf{w}_0 - [\mathbf{H}f(\mathbf{w}_0)]^{-1}\nabla f(\mathbf{w}_0)$

# hint

Set gradient approximation to zero and solve for w

$$\nabla f(\mathbf{w}) \approx \nabla f(\mathbf{w}_0) + \mathbf{H}f(\mathbf{w}_0)(\mathbf{w} - \mathbf{w}_0)$$
