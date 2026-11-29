import numpy as np


def classify_state(mean_c, tol=5e-3):
    """Stand-in: 'resolved' if mean c has fallen to ~0 by the end of the run, else 'chronic'."""
    mean_c = np.asarray(mean_c, dtype=float)
    tail = mean_c[-max(1, len(mean_c) // 20):]   # last 5% of the run
    final = float(tail.mean())
    label = "resolved" if final < tol else "chronic"
    return label, {"final_mean_c": final, "tolerance": tol}