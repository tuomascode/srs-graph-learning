import numpy as np

TYPE = "expectation_calc"


def generate() -> str:
    rng = np.random.default_rng()
    n = int(rng.integers(3, 7))
    values = sorted(round(float(v), 1) for v in rng.uniform(0, 10, n))
    raw = rng.uniform(1, 5, n)
    probs = [round(float(p), 3) for p in raw / raw.sum()]
    probs[-1] = round(1.0 - sum(probs[:-1]), 3)
    return f"""# --- Expected Value ---
# type: expectation_calc
# A consultant's daily project count follows a discrete distribution.
# Compute the expected number of projects per day.

import numpy as np

values = np.array({values})
probabilities = np.array({probs})

result_expected_value = None

self_grade = 0
"""


def check(module) -> tuple:
    expected = float(np.dot(module.values, module.probabilities))
    if module.result_expected_value is None:
        return ("TBD", "result_expected_value is not set")
    if abs(module.result_expected_value - expected) < 1e-6:
        return (True, f"Correct: {expected:.6f}")
    return (False, f"Expected {expected:.6f}, got {module.result_expected_value}")
