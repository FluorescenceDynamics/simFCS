import numpy as np
from .config import SimConfig
from .diffusion import Walkers
from .psf import GaussianMDF
from .detector import rate_to_counts

_MAX_BLOCK_ELEMS = 6_000_000  # cap on (steps * N) per vectorized block


class Simulator:
    def __init__(self, cfg: SimConfig, seed=0):
        self.rng = np.random.default_rng(seed)
        self.set_config(cfg)

    def set_config(self, cfg: SimConfig):
        self.cfg = cfg
        self.psf = GaussianMDF(cfg.w_r, cfg.w_z)
        self.walkers = Walkers(cfg.n_molecules, cfg.box_half, self.rng)
        self.reset_trace()

    def reset_trace(self):
        self._blocks = []          # list of int32 count arrays
        self.n_samples = 0
        self.last_rate = None      # (T,) most recent block rate, for live plot
        self.cur_pos = self.walkers.pos.copy()
        self.cur_weight = self.psf.weight(self.cur_pos)

    def reset(self):
        self.walkers.reseed(self.cfg.n_molecules, self.cfg.box_half, self.rng)
        self.reset_trace()

    def _sub_block(self, n_steps):
        cfg = self.cfg
        traj = self.walkers.block(n_steps, cfg.step_std, self.rng)  # (n,N,3)
        w = self.psf.weight(traj)                                   # (n,N)
        rate = cfg.brightness * w.sum(axis=1) + cfg.background      # (n,)
        counts = rate_to_counts(rate, cfg.dt, self.rng)
        self._blocks.append(counts)
        self.n_samples += n_steps
        self.cur_pos = self.walkers.pos.copy()
        self.cur_weight = w[-1]
        return rate

    def step(self, n_steps):
        """Advance n_steps timesteps, appending to the trace. Returns last block rate."""
        n = self.cfg.n_molecules
        chunk = max(1, min(n_steps, _MAX_BLOCK_ELEMS // max(n, 1)))
        rate_last = None
        remaining = n_steps
        while remaining > 0:
            k = min(chunk, remaining)
            rate_last = self._sub_block(k)
            remaining -= k
        self.last_rate = rate_last
        return rate_last

    def trace(self):
        if not self._blocks:
            return np.zeros(0, dtype=np.int32)
        return np.concatenate(self._blocks)

    @property
    def elapsed(self):
        return self.n_samples * self.cfg.dt
