import numpy as np
from src.model import simulate

def simulate_loads(forces, params, t_max, n_runs, rng):
    """Simulate the mean velocity for each load in `forces`.

    For every load F, 'n_runs' independent trajectories of length 't_max' (s)
    are simulated. The velocity of one run is its final position divided by
    its final time.

    Parameters
    ----------
    forces : array_like
        Loads to simulate (pN).
    params : dict
        Model parameters: k_f0, k_b0, k_c, d_f, d_b.
    t_max : float
        Duration of each run (s).
    n_runs : int
        Number of independent runs per load.
    rng : numpy.random.Generator
        Random number generator.

    Returns
    -------
    v_mean : ndarray
        Mean velocity for each load (nm/s).
    v_err : ndarray
        Standard error of the mean for each load (nm/s).
    back_frac : ndarray
        Fraction of backward steps for each load.
    """
    v_mean, v_err, back_frac = [], [], []
    for F in forces:                                  # outer loop: loads
        velocities = []
        n_back, n_steps = 0, 0
        for _ in range(n_runs):                       # inner loop: repeated runs
            times, positions = simulate(F, t_max=t_max, rng=rng, **params)
            velocities.append(positions[-1] / times[-1])
            steps = np.diff(positions)
            n_back += np.sum(steps < 0)
            n_steps += len(steps)
        velocities = np.array(velocities)
        v_mean.append(velocities.mean())
        v_err.append(velocities.std(ddof=1) / np.sqrt(n_runs))
        back_frac.append(n_back / n_steps)
    return np.array(v_mean), np.array(v_err), np.array(back_frac)
