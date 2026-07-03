from dataclasses import dataclass, asdict
import numpy as np

# 1 molecule / um^3 expressed in nM
_UM3_TO_NM = 1.0e15 / 6.022e23 * 1e9  # = 1.661 nM per (molecule/um^3)


@dataclass
class SimConfig:
    # physical parameters (units: um, s, Hz)
    D: float = 400.0            # diffusion coeff, um^2/s
    w_r: float = 0.25           # lateral 1/e^2 radius, um
    w_z: float = 1.0            # axial 1/e^2 radius, um
    dt: float = 1.0e-6          # timestep, s
    n_molecules: int = 400      # particles in the box
    box_half: float = 3.0       # half box side, um (cube = [-L, L]^3)
    brightness: float = 5.0e5   # counts / molecule / s at focus center
    background: float = 1.0e3   # background count rate, Hz

    # ---- derived ----
    @property
    def kappa(self) -> float:
        return self.w_z / self.w_r

    @property
    def tau_D(self) -> float:
        return self.w_r ** 2 / (4.0 * self.D)

    @property
    def step_std(self) -> float:
        return float(np.sqrt(2.0 * self.D * self.dt))

    @property
    def step_ratio(self) -> float:
        # step_std relative to lateral radius; want << 1
        return self.step_std / self.w_r

    @property
    def box_volume(self) -> float:
        return (2.0 * self.box_half) ** 3

    @property
    def v_eff(self) -> float:
        return np.pi ** 1.5 * self.w_r ** 2 * self.w_z

    @property
    def n_focus(self) -> float:
        # mean occupancy of the detection volume
        return self.n_molecules / self.box_volume * self.v_eff

    @property
    def concentration_nM(self) -> float:
        return self.n_molecules / self.box_volume * _UM3_TO_NM

    def meta(self) -> dict:
        d = asdict(self)
        d.update(
            kappa=self.kappa, tau_D=self.tau_D, step_std=self.step_std,
            step_ratio=self.step_ratio, v_eff=self.v_eff,
            n_focus=self.n_focus, concentration_nM=self.concentration_nM,
        )
        return d
