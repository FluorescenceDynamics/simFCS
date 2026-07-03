import numpy as np


def rate_to_counts(rate_hz, dt, rng):
    # rate_hz: (T,) expected photon rate per bin -> Poisson counts (T,)
    return rng.poisson(np.clip(rate_hz * dt, 0.0, None)).astype(np.int32)
