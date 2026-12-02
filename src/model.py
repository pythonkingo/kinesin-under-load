import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import math
import random

KBT = 4.11   # thermal energy k_B*T at 298 K, in pN*nm
STEP = 8.0   # kinesin step size, in nm

# state (1): τ₁ ~ Exp(k_c), alltså P(τ₁ > t) = e^(−k_c·t) och medelväntetiden = 1/k_c.
def time_until_atp(k_c, rng):
    "Draw the waiting time (s) in state 1 until the chemical step, tau_1 : Exp(k_c)."
    u = 1.0 - rng.random()          # in (0, 1], avoids log(0)
    return -np.log(u) / k_c

def time_until_step(k_f, k_b, rng):
    "Draw the waiting time (s) in state 2 until a step occurs, tau_2 : Exp(k_f + k_b)."
    u = 1.0 - rng.random()
    return -np.log(u) / (k_f + k_b)

def forward_step_rate(F, k_f0, d_f, kBT=KBT):
    "Forward step rate (1/s) under hindering load F (pN), Bell's law."
    return k_f0 * np.exp(-d_f * F / kBT)

def backward_step_rate(F, k_b0, d_b, kBT=KBT):
    "Backward step rate (1/s) under hindering load F (pN), Bell's law."
    return k_b0 * np.exp(d_b * F / kBT)

def chemical_rate(F, k_c, d_c=0.0, kBT=KBT):
    """Rate (1/s) of the chemical step in state 1 under hindering load F (pN).

    k_c(F) = k_c * exp(-d_c * F / kBT), where k_c is the rate at zero load.
    With d_c = 0 (default) the chemical step is load independent, as in
    Ariga et al. (2018). A positive d_c tests assumption A10.
    """
    return k_c * np.exp(-d_c * F / kBT)

def simulate_spring(kappa, k_f0, k_b0, k_c, d_f, d_b, t_max, rng,
                    d_c=0.0, d=STEP, kBT=KBT):
    """Simulate one kinesin trajectory pulling against a linear spring.

    The load is elastic, F = kappa * x, with the spring anchored at x = 0.
    This replaces the constant-load assumption (A11). The load only changes
    when the motor steps, so the rates are recomputed once per cycle and the
    Gillespie algorithm remains exact.

    Returns arrays of step times (s) and positions (nm).
    """
    t, x = 0.0, 0.0
    times, positions = [t], [x]
    while t < t_max:
        F = kappa * x                                   # current load (pN)
        k_f = forward_step_rate(F, k_f0, d_f, kBT)
        k_b = backward_step_rate(F, k_b0, d_b, kBT)
        k_c_F = chemical_rate(F, k_c, d_c, kBT)
        t += time_until_atp(k_c_F, rng)                 # state 1 -> state 2
        t += time_until_step(k_f, k_b, rng)             # state 2: when
        x += d if rng.random() < p_forward(k_f, k_b) else -d
        times.append(t)
        positions.append(x)
    return np.array(times), np.array(positions)

def p_forward(k_f, k_b):
    "Probability that a step taken from state 2 is forward."
    return k_f / (k_f + k_b)

def stall_force(k_f0, k_b0, d_f, d_b, kBT=KBT):
    """Analytical stall force (pN), where k_f(F) = k_b(F).

    F_stall = kBT * ln(k_f0 / k_b0) / (d_f + d_b). Independent of k_c and d_c.
    """
    return kBT * np.log(k_f0 / k_b0) / (d_f + d_b)

def mean_velocity(F, k_f0, k_b0, k_c, d_f, d_b, d_c=0.0, d=STEP, kBT=KBT):
    """Analytical steady-state velocity (nm/s), Eq. (6) in Ariga et al. (2018).

    If k_c is infinite (no chemical state), this reduces to v = d * (k_f - k_b).
    """
    k_f = forward_step_rate(F, k_f0, d_f, kBT)
    k_b = backward_step_rate(F, k_b0, d_b, kBT)
    if np.isinf(k_c):
        return d * (k_f - k_b)
    k_c_F = chemical_rate(F, k_c, d_c, kBT)
    return d * (k_f - k_b) * k_c_F / (k_f + k_b + k_c_F)

def simulate(F, k_f0, k_b0, k_c, d_f, d_b, t_max, rng, d_c=0.0, d=STEP, kBT=KBT):
    """Simulate one kinesin trajectory under constant load F with the Gillespie algorithm.

    Returns arrays of step times (s) and positions (nm).
    """
    k_f = forward_step_rate(F, k_f0, d_f, kBT)
    k_b = backward_step_rate(F, k_b0, d_b, kBT)
    k_c_F = chemical_rate(F, k_c, d_c, kBT)
    p_f = p_forward(k_f, k_b)

    t, x = 0.0, 0.0
    times, positions = [t], [x]
    while t < t_max:
        t += time_until_atp(k_c_F, rng)               # state 1 -> state 2
        t += time_until_step(k_f, k_b, rng)           # state 2: when
        x += d if rng.random() < p_f else -d          # state 2: which direction
        times.append(t)
        positions.append(x)
    return np.array(times), np.array(positions)


def numerical_stall_force(params, F_max=30.0, n_points=30001):
    """Stall force (pN) found numerically as the zero of the analytical velocity.

    Evaluates mean_velocity on a fine grid of loads from 0 to F_max and
    interpolates linearly at the first sign change. Unlike stall_force, this
    makes no assumption about which parameters enter the stall condition.
    Returns np.nan if the velocity does not change sign below F_max.
    """
    F = np.linspace(0.0, F_max, n_points)
    v = mean_velocity(F, **params)
    idx = np.where(np.diff(np.sign(v)) != 0)[0]
    if len(idx) == 0:
        return np.nan
    i = idx[0]
    return F[i] - v[i] * (F[i + 1] - F[i]) / (v[i + 1] - v[i])