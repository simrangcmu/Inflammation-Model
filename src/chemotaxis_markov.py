import numpy as np


def p_mem(sigma, wrap=True):
    """8x8 directional-memory matrix: row = previous heading, column = next heading."""
    theta = np.arange(8) * np.pi / 4
    diff = theta[None, :] - theta[:, None]
    if wrap:
        # circular angle difference, in (-pi, pi]
        diff = np.arctan2(np.sin(diff), np.cos(diff))
    w = np.exp(-(diff ** 2) / (2 * sigma ** 2))
    return w / w.sum(axis=1, keepdims=True)