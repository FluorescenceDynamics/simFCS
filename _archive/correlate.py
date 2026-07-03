import numpy as np


def autocorr_fft(counts, dt, n_points=256, max_lag_frac=0.25):
    """Normalized FCS autocorrelation G(tau) = <I(t)I(t+tau)>/<I>^2 - 1.
    Returns log-spaced (tau, G) with tau > 0."""
    x = np.asarray(counts, dtype=np.float64)
    n = x.size
    mean = x.mean()
    if n < 8 or mean <= 0:
        return np.zeros(0), np.zeros(0)

    m = 1 << (2 * n - 1).bit_length()          # zero-pad to >= 2n
    f = np.fft.rfft(x, m)
    ac = np.fft.irfft(f * np.conj(f), m)[:n]
    ac /= np.arange(n, 0, -1)                    # unbiased <I(t)I(t+tau)>
    g = ac / mean ** 2 - 1.0

    max_lag = max(2, int(n * max_lag_frac))
    lags = np.unique(np.round(
        np.geomspace(1, max_lag, n_points)).astype(int))
    lags = lags[lags < n]
    return lags * dt, g[lags]


def analytic_g(tau, n_focus, tau_D, kappa):
    tau = np.asarray(tau, dtype=np.float64)
    g0 = 1.0 / max(n_focus, 1e-12)
    lat = 1.0 / (1.0 + tau / tau_D)
    ax = 1.0 / np.sqrt(1.0 + tau / (kappa ** 2 * tau_D))
    return g0 * lat * ax
