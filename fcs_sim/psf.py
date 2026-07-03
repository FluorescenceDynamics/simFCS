import numpy as np


class GaussianMDF:
    """3D Gaussian molecular detection function, normalized to 1.0 at focus center."""

    def __init__(self, w_r, w_z):
        self.w_r = w_r
        self.w_z = w_z

    def weight(self, pos):
        # pos: (..., 3) -> (...) weights in [0, 1]
        x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
        return np.exp(-2.0 * (x * x + y * y) / self.w_r ** 2
                      - 2.0 * z * z / self.w_z ** 2)
