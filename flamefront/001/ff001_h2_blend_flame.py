"""
THE FLAME FRONT · Issue 1 · Code of the fortnight
From methane to hydrogen: how a lean premixed flame changes as H2 replaces CH4.

What it does
  For CH4/H2 fuel blends burning in air (lean, phi = 0.6, 300 K, 1 atm) it computes
    - adiabatic flame temperature  T_ad  (equilibrium, constant h and p)
    - laminar burning velocity     S_L   (1-D freely propagating flame)
  for H2 volume fractions 0 ... 100 % in the fuel, prints a table, writes a CSV
  and saves a figure.

Why it matters
  Gas turbine makers are now testing 50-100 % hydrogen in lean dry-low-emission
  combustors. At fixed equivalence ratio, hydrogen raises the flame speed far more
  than it raises the flame temperature: that is the flashback problem in one plot.

Requirements
  Python 3.9+, Cantera 3.x, NumPy, Matplotlib
    pip install cantera matplotlib
  Mechanism: GRI-Mech 3.0 (gri30.yaml, ships with Cantera).

Run
  python ff001_h2_blend_flame.py              # full run, about 1-3 min
  python ff001_h2_blend_flame.py --selftest   # quick check against a known value

Limits (read before you use the numbers)
  GRI-Mech 3.0 was built for natural gas; it is acceptable for these CH4/H2 trends
  but use a dedicated H2 mechanism for quantitative work on pure hydrogen.
  Lean H2 flames are thermo-diffusively unstable; S_L here is the 1-D
  (unstretched, planar) value, not what you see in a real burner.

Credits (please cite them if you use the results)
  Cantera, an open-source suite for chemical kinetics, thermodynamics and
  transport (BSD licence): https://cantera.org
  G. P. Smith, D. M. Golden, M. Frenklach et al., GRI-Mech 3.0,
  http://combustion.berkeley.edu/gri-mech/

License of this script: MIT. Flame Front, aayontar.github.io
"""
import argparse
import csv
import sys

import cantera as ct
import numpy as np

MECH = "gri30.yaml"
T0, P0 = 300.0, ct.one_atm
AIR = "O2:1.0, N2:3.76"


def fuel_string(x_h2):
    """Fuel composition by volume for a given H2 mole fraction in the fuel."""
    x_h2 = float(x_h2)
    parts = []
    if x_h2 < 1.0:
        parts.append(f"CH4:{1.0 - x_h2:.4f}")
    if x_h2 > 0.0:
        parts.append(f"H2:{x_h2:.4f}")
    return ", ".join(parts)


def mixture(phi, x_h2):
    gas = ct.Solution(MECH)
    gas.TP = T0, P0
    gas.set_equivalence_ratio(phi, fuel_string(x_h2), AIR)
    return gas


def adiabatic_temperature(phi, x_h2):
    gas = mixture(phi, x_h2)
    gas.equilibrate("HP")
    return gas.T


def burning_velocity(phi, x_h2, width=0.03, loglevel=0):
    gas = mixture(phi, x_h2)
    flame = ct.FreeFlame(gas, width=width)
    flame.set_refine_criteria(ratio=3, slope=0.07, curve=0.14)
    flame.transport_model = "mixture-averaged"
    flame.solve(loglevel=loglevel, auto=True)
    return flame.velocity[0]


def selftest():
    """Stoichiometric CH4-air at 300 K, 1 atm with GRI-Mech 3.0.
    Literature: S_L about 0.36-0.40 m/s, T_ad about 2220-2230 K."""
    tad = adiabatic_temperature(1.0, 0.0)
    sl = burning_velocity(1.0, 0.0)
    ok = (2200 < tad < 2245) and (0.34 < sl < 0.41)
    print(f"selftest: CH4-air phi=1  T_ad = {tad:7.1f} K   S_L = {sl:5.3f} m/s   "
          f"{'PASS' if ok else 'FAIL'}")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[2])
    ap.add_argument("--phi", type=float, default=0.6, help="equivalence ratio (default 0.6)")
    ap.add_argument("--selftest", action="store_true", help="run only the quick check")
    ap.add_argument("--noplot", action="store_true", help="skip the figure")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(0 if selftest() else 1)

    fractions = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 1.0])
    rows = []
    print(f"CH4/H2 blends in air, phi = {args.phi}, T0 = {T0:.0f} K, p = 1 atm, {MECH}")
    print(f"{'H2 in fuel [%vol]':>18} {'T_ad [K]':>10} {'S_L [cm/s]':>11}")
    for x in fractions:
        tad = adiabatic_temperature(args.phi, x)
        sl = burning_velocity(args.phi, x)
        rows.append((100 * x, tad, 100 * sl))
        print(f"{100 * x:18.0f} {tad:10.1f} {100 * sl:11.2f}")

    with open("ff001_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["H2_in_fuel_vol_pct", "T_ad_K", "S_L_cm_s"])
        w.writerows([[f"{a:.0f}", f"{b:.1f}", f"{c:.3f}"] for a, b, c in rows])
    print("wrote ff001_results.csv")

    if not args.noplot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams["font.family"] = "serif"
        plt.rcParams["font.serif"] = ["Times New Roman", "Times", "DejaVu Serif"]
        r = np.array(rows)
        # both quantities divided by their pure-methane value, on one axis,
        # so the reader sees how differently they grow
        fig, ax1 = plt.subplots(figsize=(6, 4))
        ax1.plot(r[:, 0], r[:, 2] / r[0, 2], "o-", color="#c8102e",
                 label=f"$S_L$ / $S_L$(CH$_4$)   ({r[0, 2]:.1f} → {r[-1, 2]:.1f} cm/s)")
        ax1.plot(r[:, 0], r[:, 1] / r[0, 1], "s--", color="#222222",
                 label=f"$T_{{ad}}$ / $T_{{ad}}$(CH$_4$)   ({r[0, 1]:.0f} → {r[-1, 1]:.0f} K)")
        ax1.axhline(1.0, color="#999999", lw=0.8)
        ax1.set_xlabel("H$_2$ in fuel [% vol]")
        ax1.set_ylabel("Ratio to pure-methane value [-]")
        ax1.legend(frameon=False, loc="upper left")
        ax1.set_title(f"CH$_4$/H$_2$-air, $\\phi$ = {args.phi}, 300 K, 1 atm")
        fig.tight_layout()
        fig.savefig("ff001_h2_blend_flame.png", dpi=200)
        print("wrote ff001_h2_blend_flame.png")


if __name__ == "__main__":
    main()
