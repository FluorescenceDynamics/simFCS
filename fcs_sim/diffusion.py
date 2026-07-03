import numpy as np


def wrap(pos, box_half):
    L = 2.0 * box_half
    return (pos + box_half) % L - box_half


class Walkers:
    def __init__(self, n, box_half, rng):
        self.box_half = float(box_half)
        self.pos = rng.uniform(-box_half, box_half, size=(n, 3)).astype(np.float32)

    def reseed(self, n, box_half, rng):
        self.box_half = float(box_half)
        self.pos = rng.uniform(-box_half, box_half, size=(n, 3)).astype(np.float32)

    def block(self, n_steps, step_std, rng):
        # free random walk via cumsum, then project onto the torus (wrap every step).
        # BM in a periodic box == free BM taken mod L, so this is exact per-step periodicity.
        incr = rng.standard_normal((n_steps, self.pos.shape[0], 3), dtype=np.float32)
        incr *= np.float32(step_std)
        traj = self.pos[None, :, :] + np.cumsum(incr, axis=0)
        traj = wrap(traj, self.box_half)
        self.pos = traj[-1]
        return traj
