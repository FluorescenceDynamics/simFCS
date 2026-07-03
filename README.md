# FCS 3D Brownian / confocal simulator

Simplistic FCS simulation: point emitters doing 3D Brownian motion in a periodic box,
weighted by a Gaussian confocal detection volume, integrated into a Poisson photon
trace. Primary output: a photon trace saved as `.npy` (+ a `.meta.json` sidecar).

## Install & run
```
pip install -r requirements.txt
python run.py
```
or 
```
uv sync
uv run python run.py
```

Needs a display (desktop OpenGL). Runs on Windows/macOS/Linux.

## Layout
- **Parameters** (left): physics sliders, derived FCS readouts, run/acquisition/save.
- **Viewport** (center): molecules + focal-volume wireframe (1/e^2 ellipsoid).
  Red = currently inside the detection volume. Toggle `show 3D viz` off for speed.
- **ACF** (right): measured G(tau) (log-tau) with the analytic FCS overlay.
- **Photon trace** (bottom): live count-rate.
- **Theme selector** for background and theme

## Two ways to run the clock
- **Play/Pause**: live view, advances `steps/frame` per frame (playback speed).
- **Run acquisition**: clears the trace, runs to `duration` at full speed
  (turn viz off), shows progress. Then **Save photon trace**.

`save bin (us)` rebins by summing before saving (>= dt).

## Physics / units
um, s, Hz. D [um^2/s]. MDF = exp(-2(x^2+y^2)/w_r^2 - 2z^2/w_z^2).
tau_D = w_r^2/(4D), kappa = w_z/w_r.
G(tau) = (1/N)(1+tau/tau_D)^-1 (1+tau/(kappa^2 tau_D))^-1/2.
Periodic BC is exact (Brownian motion mod L). Keep `step/w_r < 0.3`
and `box_half` a few x `w_z` so wrap-recurrence stays slow vs tau_D.
Validated: measured G(tau) matches analytic within ~1-3% over two decades.

## Modules
config.py diffusion.py psf.py detector.py simulator.py correlate.py app.py

## Next (planned)
Cross-correlation (FCCS), multi-tau correlator, multi-species, triplet blinking,
anisotropic/confined diffusion, scanning focus, fit for D and N.
