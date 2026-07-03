import time
import json
import numpy as np
from imgui_bundle import imgui, implot, implot3d, hello_imgui, immapp

from .config import SimConfig
from .simulator import Simulator
from . import correlate

# ---------- unit circle for wireframe rings ----------
_TH = np.linspace(0, 2 * np.pi, 64, dtype=np.float32)
_COS, _SIN = np.cos(_TH), np.sin(_TH)


def _f32(a):
    return np.ascontiguousarray(a, dtype=np.float32)


_INPUT_W = 70
_THEMES = [t for t in hello_imgui.ImGuiTheme_ if t != hello_imgui.ImGuiTheme_.count]
_THEME_NAMES = [hello_imgui.imgui_theme_name(t) for t in _THEMES]


def _slider_float(label, value, lo, hi, fmt="%.3f"):
    imgui.text(label)
    imgui.set_next_item_width(max(50, imgui.get_content_region_avail().x - _INPUT_W - 8))
    changed, value = imgui.slider_float(f"##{label}_s", value, lo, hi, fmt)
    imgui.same_line()
    imgui.set_next_item_width(_INPUT_W)
    changed2, value = imgui.input_float(f"##{label}_i", value, 0.0, 0.0, fmt)
    if changed2:
        value = min(max(value, lo), hi)
    return changed or changed2, value


def _slider_int(label, value, lo, hi):
    imgui.text(label)
    imgui.set_next_item_width(max(50, imgui.get_content_region_avail().x - _INPUT_W - 8))
    changed, value = imgui.slider_int(f"##{label}_s", value, lo, hi)
    imgui.same_line()
    imgui.set_next_item_width(_INPUT_W)
    changed2, value = imgui.input_int(f"##{label}_i", value)
    if changed2:
        value = min(max(value, lo), hi)
    return changed or changed2, value


class State:
    def __init__(self):
        c = SimConfig()
        # editable params (dt exposed in microseconds)
        self.D = c.D
        self.w_r = c.w_r
        self.w_z = c.w_z
        self.dt_us = c.dt * 1e6
        self.n_molecules = c.n_molecules
        self.box_half = c.box_half
        self.brightness = c.brightness
        self.background = c.background

        self.sim = Simulator(self._cfg(), seed=0)
        self._struct = (self.n_molecules, self.box_half)

        self.running = False
        self.viz = True
        self.steps_per_frame = 200
        self.render_cap = 4000

        # acquisition
        self.acq_seconds = 1.0
        self.acquiring = False
        self.acq_target = 0

        # save
        self.save_path = "photon_trace.npy"
        self.save_bin_us = self.dt_us
        self.status = "ready"

        # acf
        self.auto_acf = True
        self.acf_tau = np.zeros(0)
        self.acf_g = np.zeros(0)
        self.acf_gan = np.zeros(0)

        # live intensity ring (kHz)
        self.live = np.zeros(2000, dtype=np.float32)
        self._last_frame = -1

        # theme (rp set by main() once RunnerParams exists)
        self.rp = None
        self.theme_idx = _THEMES.index(hello_imgui.ImGuiTheme_.imgui_colors_light)

    def _cfg(self):
        return SimConfig(
            D=self.D, w_r=self.w_r, w_z=self.w_z, dt=self.dt_us * 1e-6,
            n_molecules=int(self.n_molecules), box_half=self.box_half,
            brightness=self.brightness, background=self.background,
        )

    def sync_params(self):
        c = self.sim.cfg
        c.D, c.w_r, c.w_z = self.D, self.w_r, self.w_z
        c.dt = self.dt_us * 1e-6
        c.brightness, c.background = self.brightness, self.background
        self.sim.psf.w_r, self.sim.psf.w_z = self.w_r, self.w_z
        struct = (int(self.n_molecules), self.box_half)
        if struct != self._struct:
            self._struct = struct
            self.sim.set_config(self._cfg())

    def compute_acf(self):
        c = self.sim.cfg
        counts = self.sim.trace()
        self.acf_tau, self.acf_g = correlate.autocorr_fft(counts, c.dt)
        if self.acf_tau.size:
            self.acf_gan = correlate.analytic_g(
                self.acf_tau, c.n_focus, c.tau_D, c.kappa)

    def push_live(self, rate):
        if rate is None or rate.size == 0:
            return
        khz = rate.astype(np.float32) / 1e3
        if khz.size > 400:
            khz = khz[:: khz.size // 400]
        n = min(khz.size, self.live.size)
        self.live = np.roll(self.live, -n)
        self.live[-n:] = khz[-n:]

    def save(self):
        c = self.sim.cfg
        counts = self.sim.trace()
        if counts.size == 0:
            self.status = "nothing to save (trace empty)"
            return
        bin_f = max(1, int(round(self.save_bin_us / self.dt_us)))
        if bin_f > 1:
            m = (counts.size // bin_f) * bin_f
            counts = counts[:m].reshape(-1, bin_f).sum(1).astype(np.int32)
        np.save(self.save_path, counts)
        meta = c.meta()
        meta["saved_dt"] = c.dt * bin_f
        meta["n_samples"] = int(counts.size)
        with open(self.save_path + ".meta.json", "w") as f:
            json.dump(meta, f, indent=2)
        self.status = f"saved {counts.size} bins -> {self.save_path} (dt={c.dt*bin_f*1e6:.2f} us)"


# ---------------- per-frame stepping ----------------
def tick(st: State):
    fid = imgui.get_frame_count()
    if fid == st._last_frame:
        return
    st._last_frame = fid
    st.sync_params()

    rate = None
    if st.acquiring:
        budget = 0.4 if not st.viz else 0.05
        t0 = time.perf_counter()
        while st.acquiring and time.perf_counter() - t0 < budget:
            remaining = st.acq_target - st.sim.n_samples
            if remaining <= 0:
                st.acquiring = False
                st.status = f"acquisition done: {st.sim.n_samples} bins ({st.sim.elapsed:.3f} s)"
                break
            rate = st.sim.step(min(20000, remaining))
    elif st.running:
        rate = st.sim.step(int(st.steps_per_frame))

    st.push_live(rate)
    if st.auto_acf and (st.running or st.acquiring) and fid % 30 == 0:
        st.compute_acf()


# ---------------- panels ----------------
def panel_params(st: State):
    imgui.text_colored(imgui.ImVec4(0.6, 0.8, 1, 1), "Physical parameters")
    _, st.D = _slider_float("D (um^2/s)", st.D, 1.0, 1000.0, "%.0f")
    _, st.w_r = _slider_float("w_r (um)", st.w_r, 0.1, 1.0, "%.3f")
    _, st.w_z = _slider_float("w_z (um)", st.w_z, 0.3, 4.0, "%.3f")
    _, st.dt_us = _slider_float("dt (us)", st.dt_us, 0.1, 20.0, "%.2f")
    _, st.n_molecules = _slider_int("N molecules", int(st.n_molecules), 10, 4000)
    _, st.box_half = _slider_float("box half (um)", st.box_half, 1.0, 6.0, "%.2f")
    _, st.brightness = _slider_float("brightness (Hz)", st.brightness, 1e4, 2e6, "%.0f")
    _, st.background = _slider_float("background (Hz)", st.background, 0.0, 1e4, "%.0f")

    c = st.sim.cfg
    imgui.separator_text("derived")
    imgui.text(f"tau_D = {c.tau_D*1e6:.1f} us    kappa = {c.kappa:.2f}")
    imgui.text(f"<N_focus> = {c.n_focus:.2f}    conc = {c.concentration_nM:.1f} nM")
    col = imgui.ImVec4(1, 0.4, 0.4, 1) if c.step_ratio > 0.3 else imgui.ImVec4(0.5, 1, 0.5, 1)
    imgui.text_colored(col, f"step/w_r = {c.step_ratio:.3f} (keep < 0.3)")

    imgui.separator_text("run")
    if imgui.button("Play" if not st.running else "Pause"):
        st.running = not st.running
        st.acquiring = False
    imgui.same_line()
    if imgui.button("Reset"):
        st.sim.reset()
        st.running = False
        st.acquiring = False
        st.status = "reset"
    imgui.same_line()
    if imgui.button("Clear trace"):
        st.sim.reset_trace()
    _, st.viz = imgui.checkbox("show 3D viz", st.viz)
    _, st.steps_per_frame = _slider_int("steps/frame", int(st.steps_per_frame), 10, 5000)
    imgui.text(f"trace: {st.sim.n_samples:,} bins  ({st.sim.elapsed:.3f} s)")

    imgui.separator_text("appearance")
    changed, st.theme_idx = imgui.combo("color mode", st.theme_idx, _THEME_NAMES)
    if changed and st.rp is not None:
        st.rp.imgui_window_params.tweaked_theme.theme = _THEMES[st.theme_idx]
        hello_imgui.apply_tweaked_theme(st.rp.imgui_window_params.tweaked_theme)
        _sync_plot_theme()

    imgui.separator_text("acquisition")
    _, st.acq_seconds = _slider_float("duration (s)", st.acq_seconds, 0.01, 30.0, "%.2f")
    est = int(st.acq_seconds / (st.dt_us * 1e-6))
    imgui.text(f"= {est:,} bins")
    if not st.acquiring:
        if imgui.button("Run acquisition"):
            st.sim.reset_trace()
            st.acq_target = est
            st.acquiring = True
            st.running = False
            st.status = "acquiring..."
    else:
        if imgui.button("Cancel"):
            st.acquiring = False
            st.status = "acquisition cancelled"
        frac = min(1.0, st.sim.n_samples / max(1, st.acq_target))
        imgui.progress_bar(frac, imgui.ImVec2(-1, 0), f"{frac*100:.0f}%")

    imgui.separator_text("save .npy")
    _, st.save_path = imgui.input_text("file", st.save_path)
    _, st.save_bin_us = _slider_float("save bin (us)", st.save_bin_us, st.dt_us, max(st.dt_us * 50, st.dt_us), "%.2f")
    if imgui.button("Save photon trace"):
        st.save()
    imgui.text_wrapped(st.status)


def _draw_focal_volume(w_r, w_z):
    spec = implot3d.Spec()
    spec.line_color = imgui.ImVec4(1.0, 0.75, 0.2, 0.9)
    spec.line_weight = 1.6
    zero = np.zeros_like(_COS)
    rings = [
        ("##xy", w_r * _COS, w_r * _SIN, zero),
        ("##xz", w_r * _COS, zero, w_z * _SIN),
        ("##yz", zero, w_r * _COS, w_z * _SIN),
    ]
    for frac in (-0.6, 0.6):
        r = w_r * np.sqrt(max(0.0, 1 - frac * frac))
        rings.append((f"##lat{frac}", r * _COS, r * _SIN, np.full_like(_COS, frac * w_z)))
    for label, x, y, z in rings:
        implot3d.plot_line(label, _f32(x), _f32(y), _f32(z), spec)


def panel_viewport(st: State):
    c = st.sim.cfg
    if not st.viz:
        imgui.text_disabled("visualization off (running at full speed)")
        return
    if implot3d.begin_plot("##vol", imgui.ImVec2(-1, -1)):
        implot3d.setup_axes("x (um)", "y (um)", "z (um)")
        L = st.box_half
        implot3d.setup_axes_limits(-L, L, -L, L, -L, L)

        _draw_focal_volume(st.w_r, st.w_z)

        pos = st.sim.cur_pos
        w = st.sim.cur_weight
        if pos.shape[0] > st.render_cap:
            pos = pos[: st.render_cap]
            w = w[: st.render_cap]
        x, y, z = _f32(pos[:, 0]), _f32(pos[:, 1]), _f32(pos[:, 2])

        dim = implot3d.Spec()
        dim.marker = implot3d.Marker_.circle
        dim.marker_size = 1.5
        dim.fill_color = imgui.ImVec4(0.5, 0.55, 0.65, 0.5)
        implot3d.plot_scatter("molecules", x, y, z, dim)

        m = w > np.exp(-2.0)
        if m.any():
            hot = implot3d.Spec()
            hot.marker = implot3d.Marker_.circle
            hot.marker_size = 4.0
            hot.fill_color = imgui.ImVec4(1.0, 0.3, 0.2, 1.0)
            implot3d.plot_scatter("detected", _f32(pos[m, 0]), _f32(pos[m, 1]), _f32(pos[m, 2]), hot)
        implot3d.end_plot()
    imgui.text(f"in focus now: {int((st.sim.cur_weight > np.exp(-2)).sum())}")


def panel_acf(st: State):
    if imgui.button("Compute ACF"):
        st.compute_acf()
    imgui.same_line()
    _, st.auto_acf = imgui.checkbox("auto while running", st.auto_acf)
    if implot.begin_plot("##acf", imgui.ImVec2(-1, -1)):
        implot.setup_axes("tau (s)", "G(tau)", implot.AxisFlags_.auto_fit, implot.AxisFlags_.auto_fit)
        implot.setup_axis_scale(implot.ImAxis_.x1, implot.Scale_.log10)
        if st.acf_tau.size:
            implot.plot_line("measured", _f32(st.acf_tau), _f32(st.acf_g))
            implot.plot_line("analytic", _f32(st.acf_tau), _f32(st.acf_gan))
        implot.end_plot()


def panel_trace(st: State):
    if implot.begin_plot("##trace", imgui.ImVec2(-1, -1)):
        implot.setup_axes("recent samples", "rate (kHz)", implot.AxisFlags_.auto_fit, implot.AxisFlags_.auto_fit)
        implot.plot_line("intensity", _f32(st.live))
        implot.end_plot()


def _sync_plot_theme():
    implot.style_colors_auto()
    implot3d.style_colors_auto()


# ---------------- app assembly ----------------
def main():
    st = State()

    def dock_windows():
        left = hello_imgui.DockableWindow("Parameters", "LeftSpace", lambda: panel_params(st))
        center = hello_imgui.DockableWindow("Viewport", "MainDockSpace", lambda: panel_viewport(st))
        right = hello_imgui.DockableWindow("ACF", "RightSpace", lambda: panel_acf(st))
        bottom = hello_imgui.DockableWindow("Photon trace", "BottomSpace", lambda: panel_trace(st))
        return [left, center, right, bottom]

    def splits():
        s_left = hello_imgui.DockingSplit("MainDockSpace", "LeftSpace", imgui.Dir.left, 0.24)
        s_right = hello_imgui.DockingSplit("MainDockSpace", "RightSpace", imgui.Dir.right, 0.32)
        s_bottom = hello_imgui.DockingSplit("MainDockSpace", "BottomSpace", imgui.Dir.down, 0.25)
        return [s_left, s_right, s_bottom]

    rp = hello_imgui.RunnerParams()
    rp.app_window_params.window_title = "FCS 3D Brownian / confocal simulator"
    rp.imgui_window_params.default_imgui_window_type = (
        hello_imgui.DefaultImGuiWindowType.provide_full_screen_dock_space)
    rp.imgui_window_params.tweaked_theme.theme = hello_imgui.ImGuiTheme_.imgui_colors_light
    rp.docking_params.docking_splits = splits()
    rp.docking_params.dockable_windows = dock_windows()
    rp.callbacks.pre_new_frame = lambda: tick(st)
    rp.callbacks.post_init = _sync_plot_theme
    st.rp = rp

    addons = immapp.AddOnsParams(with_implot=True, with_implot3d=True)
    immapp.run(rp, addons)


if __name__ == "__main__":
    main()
