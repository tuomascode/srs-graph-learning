import numpy as np

TYPE = "bayes_update"


def generate() -> str:
    rng = np.random.default_rng()
    prior = round(float(rng.uniform(0.01, 0.30)), 2)
    sensitivity = round(float(rng.uniform(0.70, 0.99)), 2)
    specificity = round(float(rng.uniform(0.70, 0.99)), 2)
    return f"""# --- Bayes Update ---
# type: bayes_update
# A diagnostic test is applied to a patient drawn from a population.
# Given the disease prevalence, test sensitivity, and test specificity,
# compute the probability the patient has the disease given a positive test result.

prior = {prior}           # P(disease)
sensitivity = {sensitivity}    # P(positive | disease)
specificity = {specificity}    # P(negative | no disease)

result_posterior = None   # P(disease | positive)

self_grade = 0
"""


def check(module) -> tuple:
    p_pos = module.sensitivity * module.prior + (1 - module.specificity) * (1 - module.prior)
    expected = (module.sensitivity * module.prior) / p_pos
    if module.result_posterior is None:
        return ("TBD", "result_posterior is not set")
    if abs(module.result_posterior - expected) < 1e-6:
        return (True, f"Correct: {expected:.6f}")
    return (False, f"Expected {expected:.6f}, got {module.result_posterior}")
