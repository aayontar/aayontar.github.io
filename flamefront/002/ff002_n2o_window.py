"""
THE FLAME FRONT · Issue 2 · Code of the fortnight
The N2O window: how hot must burning ammonia be before its N2O stops mattering?

What it does
  1. Break-even: the N2O emission (g per g of NH3 fuel) at which the greenhouse
     effect of N2O alone equals the CO2 from burning marine gas oil (MGO) for the
     same fuel energy.
  2. Chemistry: a steady, isothermal, perfectly stirred reactor (PSR) fed with lean
     NH3-air. For reactor temperatures from 1000 to 2200 K it computes N2O, NO and
     unburned NH3, at 1 and 50 atm, and finds where N2O is above the break-even.
  It prints a table, writes a CSV and saves a figure.

Why it matters
  NOx rules look at NO and NO2. N2O is a third nitrogen product with a large
  greenhouse effect. It survives in lukewarm gas (near walls, in quenched or very
  lean pockets) and is destroyed in hot gas, where NO grows instead.

Requirements
  Python 3.9+, Cantera 3.2 or later, NumPy, Matplotlib
    pip install "cantera>=3.2" matplotlib
  Mechanism: ammonia-CO-H2-Alzueta-2023.yaml, phase "baseline" (ships with Cantera).

Run
  python ff002_n2o_window.py              # full run, well under a minute
  python ff002_n2o_window.py --selftest   # quick checks

Limits (read before you use the numbers)
  This is an idealised reactor, not an engine model: one temperature, one residence
  time, perfect mixing, no spray, no pilot fuel, no aftertreatment. Use the trend,
  not the absolute values. Mechanisms differ in their N2O chemistry; try --phase
  linear-Burke to see how much. The reactor starts from hot burned gas, so near
  ignition limits it gives the burning solution. The break-even covers fuel burning
  only: it leaves out fuel production, other gases and climate effects of NOx and NH3.

Credits (please cite them if you use the results)
  Cantera, an open-source suite for chemical kinetics, thermodynamics and
  transport (BSD licence): https://cantera.org
  M. U. Alzueta, I. Salas, H. Hashemi, P. Glarborg, CO-assisted NH3 oxidation,
  Combust. Flame 257 (2023) 112438 (mechanism).
  P. J. Singal, J. Lee, L. Lei, R. L. Speth, M. P. Burke, Proc. Combust. Inst. 40
  (2024) (Cantera version of the mechanism, "linear-Burke" phase).
  Reference break-even: document MEPC 83/7/23 (Pacific Environment, CSC, EDF, 2025).

License of this script: MIT. Flame Front, aayontar.github.io
"""
import argparse
import csv
import sys

import cantera as ct
import numpy as np

MECH = "example_data/ammonia-CO-H2-Alzueta-2023.yaml"
AIR = "O2:1.0, N2:3.76"

# inputs of the break-even
GWP_N2O = 273.0      # kg CO2e per kg N2O, 100 years, IPCC AR6
LHV_NH3 = 18.6       # MJ/kg
LHV_MGO = 42.7       # MJ/kg
CO2_MGO = 3.206      # kg CO2 per kg MGO
REFERENCE = 0.0051   # g N2O per g NH3, value given in MEPC 83/7/23


def break_even():
    """g N2O per g NH3 whose CO2-equivalent equals MGO's CO2 at equal fuel energy."""
    return (CO2_MGO / LHV_MGO) * LHV_NH3 / GWP_N2O


def ppm_wet(n2o_per_nh3, lam):
    """Convert g N2O / g NH3 to ppm by volume in wet exhaust of complete
    NH3 combustion (NH3 + 0.75 O2 -> 0.5 N2 + 1.5 H2O) with air ratio lam."""
    products = 0.5 + 1.5 + 0.75 * (lam - 1.0) + 0.75 * lam * 3.76
    return 1e6 * n2o_per_nh3 * (17.031 / 44.013) / products


def stirred_reactor(T, p_atm, phi, tau, phase):
    """Steady isothermal PSR. Returns N2O, NO and NH3 leaving, in g per g NH3 fed,
    and the share of fuel nitrogen found in the exhaust plus air nitrogen (should be 1)."""
    feed = ct.Solution(MECH, phase)
    feed.TP = 300.0, p_atm * ct.one_atm
    feed.set_equivalence_ratio(phi, "NH3:1.0", AIR)
    y_nh3 = feed["NH3"].Y[0]
    z_n = feed.elemental_mass_fraction("N")

    hot = ct.Solution(MECH, phase)
    hot.TPY = T, p_atm * ct.one_atm, feed.Y
    hot.equilibrate("TP")

    reactor = ct.IdealGasConstPressureReactor(hot, energy="off", clone=True)
    upstream = ct.Reservoir(feed, clone=True)
    downstream = ct.Reservoir(hot, clone=True)
    flow_in = ct.MassFlowController(upstream, reactor, mdot=lambda t: reactor.mass / tau)
    flow_out = ct.MassFlowController(reactor, downstream, mdot=lambda t: reactor.mass / tau)
    net = ct.ReactorNet([reactor])
    net.rtol, net.atol = 1e-9, 1e-18
    net.advance(60.0 * tau)
    out = reactor.phase
    del flow_in, flow_out
    result = [out[s].Y[0] / y_nh3 for s in ("N2O", "NO", "NH3")]
    return result + [out.elemental_mass_fraction("N") / z_n]


def selftest(phase):
    """1. break-even against the published 0.0051 g/g (3% tolerance)
       2. nitrogen is conserved in the reactor
       3. for a very long residence time the reactor must reach equilibrium NO"""
    be = break_even()
    ok1 = abs(be / REFERENCE - 1.0) < 0.03
    _, _, _, n_ratio = stirred_reactor(1500.0, 50.0, 0.5, 0.01, phase)
    ok2 = abs(n_ratio - 1.0) < 1e-6
    _, no_long, _, _ = stirred_reactor(2200.0, 50.0, 0.5, 100.0, phase)
    gas = ct.Solution(MECH, phase)
    gas.TP = 2200.0, 50.0 * ct.one_atm
    gas.set_equivalence_ratio(0.5, "NH3:1.0", AIR)
    y_nh3 = gas["NH3"].Y[0]
    gas.equilibrate("TP")
    no_eq = gas["NO"].Y[0] / y_nh3
    ok3 = abs(no_long / no_eq - 1.0) < 0.02
    ok = ok1 and ok2 and ok3
    print(f"selftest: break-even = {be:.5f} g N2O/g NH3 (published {REFERENCE})  "
          f"{'ok' if ok1 else 'FAIL'}")
    print(f"selftest: nitrogen out/in = {n_ratio:.8f}  {'ok' if ok2 else 'FAIL'}")
    print(f"selftest: long-time NO = {no_long:.5f}, equilibrium NO = {no_eq:.5f} g/g NH3  "
          f"{'ok' if ok3 else 'FAIL'}")
    print("selftest:", "PASS" if ok else "FAIL")
    return ok


def window(T, y, level):
    """Temperatures where y(T) crosses the level (log interpolation)."""
    ly, ll = np.log(y), np.log(level)
    cross = []
    for i in range(len(T) - 1):
        if (ly[i] - ll) * (ly[i + 1] - ll) < 0:
            cross.append(T[i] + (ll - ly[i]) / (ly[i + 1] - ly[i]) * (T[i + 1] - T[i]))
    return cross


def main():
    ap = argparse.ArgumentParser(description="N2O window of lean ammonia combustion")
    ap.add_argument("--phi", type=float, default=0.5, help="equivalence ratio (default 0.5)")
    ap.add_argument("--tau", type=float, default=0.01, help="residence time [s] (default 0.01)")
    ap.add_argument("--phase", default="baseline", choices=["baseline", "linear-Burke"])
    ap.add_argument("--selftest", action="store_true", help="run only the quick checks")
    ap.add_argument("--noplot", action="store_true", help="skip the figure")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(0 if selftest(args.phase) else 1)

    be = break_even()
    print(f"break-even: {be:.5f} g N2O per g NH3 = {ppm_wet(be, 1 / args.phi):.0f} ppm "
          f"in wet exhaust at air ratio {1 / args.phi:.1f}")
    print(f"lean NH3-air PSR, phi = {args.phi}, residence time = {1000 * args.tau:.0f} ms, "
          f"{args.phase}; g per g NH3 fed")
    temps = np.arange(1000.0, 2201.0, 25.0)
    data, rows = {}, []
    for p in (1.0, 50.0):
        data[p] = np.array([stirred_reactor(T, p, args.phi, args.tau, args.phase)[:3]
                            for T in temps])
        print(f"\np = {p:.0f} atm\n{'T [K]':>7} {'N2O':>10} {'NO':>10} {'NH3 left':>10}")
        for T, (n2o, no, nh3) in zip(temps, data[p]):
            rows.append((p, T, n2o, no, nh3))
            if T % 100 == 0:
                print(f"{T:7.0f} {n2o:10.2e} {no:10.2e} {nh3:10.2e}")
        k = int(np.argmax(data[p][:, 0]))
        edges = ", ".join(f"{c:.0f} K" for c in window(temps, data[p][:, 0], be))
        print(f"N2O crosses the break-even at: {edges};  peak {data[p][k, 0]:.4f} g/g "
              f"({data[p][k, 0] / be:.1f} x break-even) at {temps[k]:.0f} K")

    with open("ff002_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["p_atm", "T_K", "N2O_g_per_gNH3", "NO_g_per_gNH3", "NH3_left_g_per_gNH3"])
        w.writerows([[f"{r[0]:.0f}", f"{r[1]:.0f}"] + [f"{v:.4e}" for v in r[2:]] for r in rows])
    print("\nwrote ff002_results.csv")

    if not args.noplot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams["font.family"] = "serif"
        plt.rcParams["font.serif"] = ["Times New Roman", "Times", "Liberation Serif",
                                      "DejaVu Serif"]
        plt.rcParams["mathtext.fontset"] = "stix"
        plt.rcParams["font.size"] = 12
        fig, ax = plt.subplots(figsize=(6, 4.6))
        ax.semilogy(temps, data[50.0][:, 0], "-", color="#c8102e", lw=2.2, label="N$_2$O, 50 atm")
        ax.semilogy(temps, data[1.0][:, 0], "--", color="#c8102e", lw=1.6, label="N$_2$O, 1 atm")
        ax.semilogy(temps, data[50.0][:, 1], "-", color="#222222", lw=2.2, label="NO, 50 atm")
        ax.axhline(be, color="#1f7a3a", lw=1.6, ls=":", label="N$_2$O break-even with MGO")
        ax.set_ylim(1e-5, 1)
        ax.set_xlim(temps[0], temps[-1])
        ax.set_xlabel("Reactor temperature [K]")
        ax.set_ylabel("Emission [g per g NH$_3$ fed]")
        ax.legend(frameon=False, loc="lower right")
        ax.set_title(f"Lean NH$_3$-air stirred reactor, $\\phi$ = {args.phi}, "
                     f"{1000 * args.tau:.0f} ms", fontsize=12)
        fig.tight_layout()
        fig.savefig("ff002_n2o_window.png", dpi=200)
        print("wrote ff002_n2o_window.png")


if __name__ == "__main__":
    main()
