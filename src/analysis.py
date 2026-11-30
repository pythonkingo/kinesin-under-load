import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

params = dict(k_f0=981, k_b0=22.8, k_c=129, d_f=3.3, d_b=0.47)   # Ariga et al., 1 mM ATP
forces = np.arange(0, 8.5, 0.5)
rng = np.random.default_rng(seed=1)

t0 = time.time()
v_mean, v_err, back_frac = simulate_loads(forces, params, t_max=20, n_runs=50, rng=rng)
print(f"runtime {time.time()-t0:.1f} s")

F_fine = np.linspace(0, 8, 200)
plt.errorbar(forces, v_mean, yerr=v_err, fmt="o", label="Gillespie simulation")
plt.plot(F_fine, mean_velocity(F_fine, **params), label="Analytical, Eq. (6)")
plt.axhline(0, color="gray", lw=0.8)
plt.xlabel("Load F (pN)")
plt.ylabel("Mean velocity v (nm/s)")
plt.legend()
plt.savefig("force_velocity.png", dpi=150, bbox_inches="tight")
