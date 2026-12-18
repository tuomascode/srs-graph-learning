import numpy as np

TYPE = "gradient_step"


def generate() -> str:
    rng = np.random.default_rng()
    param = round(float(rng.uniform(-5, 5)), 3)
    gradient = round(float(rng.uniform(-3, 3)), 4)
    lr = float(rng.choice([0.01, 0.05, 0.1, 0.2, 0.5]))
    return f"""# --- Gradient Descent Step ---
# type: gradient_step
# A model parameter is updated using one step of gradient descent.
# Given the current parameter value, the loss gradient, and the learning rate,
# compute the updated parameter value.

param = {param}
gradient = {gradient}
learning_rate = {lr}

result_updated_param = None

self_grade = 0
"""


def check(module) -> tuple:
    expected = module.param - module.learning_rate * module.gradient
    if module.result_updated_param is None:
        return ("TBD", "result_updated_param is not set")
    if abs(module.result_updated_param - expected) < 1e-9:
        return (True, f"Correct: {expected:.6f}")
    return (False, f"Expected {expected:.6f}, got {module.result_updated_param}")
