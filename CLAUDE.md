# CLAUDE.md

Guidance for working in this repository.

## What this is

A **forward FCS** (fluorescence correlation spectroscopy) simulator. Point emitters
undergo 3D Brownian motion in a periodic box; a Gaussian confocal detection volume
weights each molecule's contribution; the summed signal becomes a Poisson
photon-count trace. The trace can be autocorrelated and compared against the
analytic FCS model, and saved to `.npy`. A Dear ImGui desktop app drives it
interactively.

## Original requirements (as specified by the user)

Physics core
- Simulate Brownian motion in 3D.
- Simulate a confocal PSF and measure its intensity as molecules move through it.

GUI
- Dear ImGui app to control the input parameters.
- A panel that visualizes the moving particles and the focal volume together.
- Parameters in a side panel.
- ACF plots in a separate panel.
- Visualization must be toggleable with a checkbox.

Primary goal
- Save a photon trace of the desired requirements (dt, duration, brightness, ...)
  as an `.npy` file.

Direction
- Will expand to cross-correlation (FCCS) and other tools incrementally, so the
  modules must stay extensible.

## Entry point

`python run.py` -> `fcs_sim.app.main()` builds the docked ImGui app and runs it.
Requires a display / desktop OpenGL (Windows, macOS, Linux).

```
pip install -r requirements.txt
python run.py
```

Headless use (no GUI, for scripting / validation): import the package directly.

```python
from fcs_sim import SimConfig, Simulator, correlate
sim = Simulator(SimConfig(D=400, w_r=0.25, w_z=1.0, dt=1e-6, n_molecules=400))
sim.step(1_000_000)                 # advance 1e6 timesteps, accumulate the trace
counts = sim.trace()                # int32 photon counts per bin
tau, g = correlate.autocorr_fft(counts, sim.cfg.dt)
```

## File map

`run.py`
: CLI entry point. Imports and calls `fcs_sim.app.main()`.

`requirements.txt`
: numpy, imgui-bundle.

`fcs_sim/__init__.py`
: Package exports: `SimConfig`, `Simulator`, `correlate`.

`fcs_sim/config.py`
: `SimConfig` dataclass holding physical parameters (D, w_r, w_z, dt,
  n_molecules, box_half, brightness, background) in um / s / Hz. Derived
  properties: `kappa`, `tau_D`, `step_std`, `step_ratio`, `box_volume`, `v_eff`,
  `n_focus`, `concentration_nM`. `meta()` returns a JSON-serializable dict of all
  values (written as the `.npy` sidecar on save).

`fcs_sim/diffusion.py`
: `Walkers` — particle state `(N, 3)`, float32. `block(n_steps, step_std, rng)`
  generates a vectorized random walk via cumsum and projects onto the torus
  (periodic BC is exact: Brownian motion in a box == free BM taken mod L, wrapped
  every step). `wrap(pos, box_half)` is the mod-L helper.

`fcs_sim/psf.py`
: `GaussianMDF(w_r, w_z)` — the confocal molecular detection function,
  `weight(pos) = exp(-2(x^2+y^2)/w_r^2 - 2 z^2/w_z^2)`, normalized to 1 at the
  focus center. Pluggable interface: swap in a vectorial/measured PSF later
  (note: doing so breaks the closed-form G(tau) check).

`fcs_sim/detector.py`
: `rate_to_counts(rate_hz, dt, rng)` — turns an expected photon rate per bin into
  Poisson counts.

`fcs_sim/simulator.py`
: `Simulator` — the engine. Holds cfg, psf, walkers, rng, and the accumulating
  trace (list of int32 blocks). Key methods: `set_config`, `reset`,
  `reset_trace`, `step(n_steps)` (chunked so `steps * N` stays under a memory
  cap), `trace()`, `elapsed`. Exposes `cur_pos`, `cur_weight`, `last_rate` for the
  live viewport and trace panels.

`fcs_sim/correlate.py`
: `autocorr_fft(counts, dt)` — normalized FCS autocorrelation
  G(tau) = <I(t)I(t+tau)>/<I>^2 - 1, FFT-based, returned log-spaced.
  `analytic_g(tau, n_focus, tau_D, kappa)` — the closed-form 3D-Gaussian FCS model
  used as the validation / overlay curve.

`fcs_sim/app.py`
: The Dear ImGui app (imgui-bundle: imgui + implot + implot3d).
  - `State` — all editable params + runtime flags, plus `sync_params`,
    `compute_acf`, `push_live`, `save`.
  - `tick(state)` — per-frame stepping (via `pre_new_frame`); handles Play/Pause
    live mode and the timed acquisition run.
  - `panel_params` / `panel_viewport` / `panel_acf` / `panel_trace` — the four
    dockable windows.
  - `main()` — assembles the docking layout and calls `immapp.run`.

## Data flow

`Walkers.block` (positions) -> `GaussianMDF.weight` (per-molecule weight) ->
sum over molecules * brightness + background (rate, Hz) ->
`rate_to_counts` (Poisson) -> trace buffer -> `autocorr_fft` (ACF) / `np.save`.

## Physics conventions

Units are um, s, Hz everywhere; convert only at display. Key relations:
`tau_D = w_r^2 / (4 D)`, `kappa = w_z / w_r`,
`V_eff = pi^1.5 w_r^2 w_z`, `<N_focus> = (N / box_volume) * V_eff`,
`step_std = sqrt(2 D dt)`.
Keep `step_std / w_r < 0.3` (else molecules teleport across the focus) and
`box_half` a few times `w_z` (so wrap-recurrence stays slow vs tau_D).

## Run model (single simulation clock)

There is one clock; the photon trace always records truthfully from the last
reset.
- **Play/Pause** — live view; advances `steps/frame` per frame (a playback-speed
  control only).
- **Run acquisition** — clears the trace, runs to a target `duration` at full
  speed with a progress bar; turn `show 3D viz` off to remove render cost.
- **Save photon trace** — writes `<name>.npy` (int32 counts) plus
  `<name>.npy.meta.json`. `save bin (us)` rebins by summing (must be >= dt).

## Coding conventions

Modular Python over long scripts. Minimal comments, concise code. float32 for the
hot arrays (positions, trajectories). Prefer vectorized numpy; a python loop over
timesteps is a smell. New analysis tools go in their own module (e.g. a future
`fccs.py`, `multitau.py`) and are surfaced as an extra dockable panel in `app.py`.

## Validation

Simulating a real trace and correlating it reproduces the analytic G(tau) within
~1-3% across two decades of lag, and G(0) recovers the configured occupancy N.
Any change to `diffusion.py`, `psf.py`, `detector.py`, or `correlate.py` should be
re-checked this way (headless script above) before trusting the GUI.

## Archive

`_archive/` holds stray/duplicate files removed from the repo root during a
layout cleanup (the package used to be nested an extra `fcs_sim/` level deep).
Not part of the live codebase; kept for reference only.

## Roadmap (planned, not yet implemented)

Cross-correlation (FCCS) via a second detection channel in `detector.py`;
multi-tau correlator (log-spaced, us -> s) in `correlate.py`; multi-species
mixtures; triplet blinking; anisotropic / confined diffusion; a scanning focus;
a fit routine to recover D and N from the trace.
