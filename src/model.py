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

def p_forward(k_f, k_b):
    "Probability that a step taken from state 2 is forward."
    return k_f / (k_f + k_b)

def mean_velocity(F, k_f0, k_b0, k_c, d_f, d_b, d=STEP, kBT=KBT):
    "Analytical steady-state velocity (nm/s), Eq. (6) in Ariga et al. (2018)."
    k_f = forward_step_rate(F, k_f0, d_f, kBT)
    k_b = backward_step_rate(F, k_b0, d_b, kBT)
    return d * (k_f - k_b) * k_c / (k_f + k_b + k_c)

def simulate(F, k_f0, k_b0, k_c, d_f, d_b, t_max, rng, d=STEP, kBT=KBT):
    """Simulate one kinesin trajectory under constant load F with the Gillespie algorithm.

    Returns arrays of step times (s) and positions (nm).
    """
    k_f = forward_step_rate(F, k_f0, d_f, kBT)
    k_b = backward_step_rate(F, k_b0, d_b, kBT)
    p_f = p_forward(k_f, k_b)

    t, x = 0.0, 0.0
    times, positions = [t], [x]
    while t < t_max:
        t += time_until_atp(k_c, rng)                 # state 1 -> state 2
        t += time_until_step(k_f, k_b, rng)           # state 2: when
        x += d if rng.random() < p_f else -d          # state 2: which direction
        times.append(t)
        positions.append(x)
    return np.array(times), np.array(positions)
