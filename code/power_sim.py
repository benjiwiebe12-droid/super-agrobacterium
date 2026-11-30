"""
Stage E universality test - Monte Carlo power simulation.

Design:
  8 plant species. Per species: super strain vs that species' best-in-class
  benchmark, run in R independent experimental units (2 sites x 3 runs = 6).
  Each unit contributes a count of stable transgenic events from N explants.

Count model (NB2 via Gamma-Poisson):
  unit-level rate multiplier  u ~ Gamma(mean 1, CV = cv)   [run/site variability]
  events in unit              y ~ Poisson(N * p * effect * u)
  => Var(y) = mu + cv^2 * mu^2  (negative binomial)

Analysis (quasi-Poisson Wald test on the log rate ratio, closed form):
  logRR = log((y1+0.5)/n1) - log((y0+0.5)/n0)
  Var(logRR) = phi1/(y1+0.5) + phi0/(y0+0.5),  phi_j = 1 + cv^2 * mu_unit_j
  Superiority (one-sided):      H0 RR <= 1
  Non-inferiority (one-sided):  H0 RR <= margin   (margin = 0.8, i.e. 20%)

Study-level success, pre-specified:
  non-inferior in 8/8 species  AND  superior in >= 6/8 species
  Superiority p-values Holm-corrected across the 8 species.
"""
import numpy as np

RNG = np.random.default_rng(20261129)

N_SPECIES   = 8
N_UNITS     = 6        # 2 sites x 3 independent runs
CV          = 0.5      # run/site-level CV of transformation rate
MARGIN      = 0.80     # non-inferiority margin (20%)
ALPHA       = 0.05
MIN_SUP     = 6        # superiority required in >=6/8
N_SIMS      = 20000


def holm_reject(pvals, alpha=ALPHA):
    """Holm step-down. pvals shape (sims, species) -> bool reject matrix."""
    s, k = pvals.shape
    order = np.argsort(pvals, axis=1)
    sorted_p = np.take_along_axis(pvals, order, axis=1)
    thresh = alpha / (k - np.arange(k))
    ok = sorted_p <= thresh
    # Holm: once a test fails, all later (larger p) tests fail too
    keep = np.cumprod(ok, axis=1).astype(bool)
    rej_sorted = keep
    rej = np.zeros_like(rej_sorted)
    np.put_along_axis(rej, order, rej_sorted, axis=1)
    return rej


def simulate(n_explants, baseline_p, effect_ratio, effect_sd_log=0.0,
             n_sims=N_SIMS, rng=RNG):
    """Return (power_composite, power_superiority_6of8, power_noninf_8of8,
               mean_species_superiority)."""
    shape = 1.0 / CV**2
    scale = CV**2

    # per-species true effect (effect_sd_log > 0 => host-dependent, H2-flavoured)
    if effect_sd_log > 0:
        eff = effect_ratio * np.exp(
            rng.normal(0.0, effect_sd_log, size=(n_sims, N_SPECIES)))
    else:
        eff = np.full((n_sims, N_SPECIES), float(effect_ratio))

    mu0_unit = n_explants * baseline_p                 # benchmark arm, per unit
    mu1_unit = n_explants * baseline_p * eff            # super strain, per unit

    u0 = rng.gamma(shape, scale, size=(n_sims, N_SPECIES, N_UNITS))
    u1 = rng.gamma(shape, scale, size=(n_sims, N_SPECIES, N_UNITS))

    y0 = rng.poisson(mu0_unit * u0).sum(axis=2)
    y1 = rng.poisson(mu1_unit[:, :, None] * u1).sum(axis=2)

    n_tot = N_UNITS * n_explants
    a0, a1 = y0 + 0.5, y1 + 0.5
    logRR = np.log(a1 / n_tot) - np.log(a0 / n_tot)

    # overdispersion inflation estimated from the observed per-unit means
    phi0 = 1.0 + CV**2 * (a0 / N_UNITS)
    phi1 = 1.0 + CV**2 * (a1 / N_UNITS)
    var = phi1 / a1 + phi0 / a0
    se = np.sqrt(var)

    # one-sided normal tail
    from math import sqrt
    def upper_p(z):
        from scipy.special import erfc
        return 0.5 * erfc(z / sqrt(2.0))

    z_sup = logRR / se
    p_sup = upper_p(z_sup)
    rej_sup = holm_reject(p_sup)

    z_ni = (logRR - np.log(MARGIN)) / se
    p_ni = upper_p(z_ni)
    rej_ni = p_ni <= ALPHA          # each species must clear it; no correction
                                     # (all-8 requirement is already conservative)

    sup_count = rej_sup.sum(axis=1)
    ni_all = rej_ni.all(axis=1)

    pw_sup = float((sup_count >= MIN_SUP).mean())
    pw_ni = float(ni_all.mean())
    pw_comp = float(((sup_count >= MIN_SUP) & ni_all).mean())
    per_species = float(rej_sup.mean())
    return pw_comp, pw_sup, pw_ni, per_species


def required_n(baseline_p, effect_ratio, effect_sd_log=0.0, target=0.80):
    grid = [25, 50, 75, 100, 150, 200, 300, 400, 600, 800, 1200, 1600, 2400, 3200]
    for n in grid:
        pw = simulate(n, baseline_p, effect_ratio, effect_sd_log, n_sims=4000)[0]
        if pw >= target:
            return n, pw
    return None, None


if __name__ == "__main__":
    print("=" * 78)
    print("STAGE E POWER SIMULATION - single-chassis universality test (H1)")
    print(f"8 species | {N_UNITS} independent units/arm (2 sites x 3 runs) | "
          f"unit-level CV {CV}")
    print(f"Success = non-inferior 8/8 (margin {MARGIN}) AND superior "
          f">={MIN_SUP}/8 (Holm, one-sided alpha {ALPHA})")
    print(f"{N_SIMS} simulations per cell")
    print("=" * 78)

    rates = [(0.002, "0.2% (recalcitrant woody)"),
             (0.01,  "1%   (typical dicot)"),
             (0.05,  "5%   (tobacco/tomato-like)")]
    effects = [1.5, 2.0, 3.0]
    ns = [50, 100, 200, 400, 800]

    for p, lab in rates:
        print(f"\nBaseline rate: {lab}")
        print(f"{'explants/arm/species':>22} | " +
              " | ".join(f"{e}x effect".rjust(11) for e in effects))
        print("-" * 78)
        for n in ns:
            cells = []
            for e in effects:
                pw = simulate(n, p, e)[0]
                cells.append(f"{pw:>11.2f}")
            total = n * N_UNITS * 2 * N_SPECIES
            print(f"{n:>22} | " + " | ".join(cells) +
                  f"   (total {total:,} explants)")

    print("\n" + "=" * 78)
    print("REQUIRED EXPLANTS PER ARM PER SPECIES FOR 80% POWER (composite)")
    print("=" * 78)
    print(f"{'baseline':>26} | {'1.5x':>8} | {'2x':>8} | {'3x':>8}")
    print("-" * 78)
    for p, lab in rates:
        row = []
        for e in effects:
            n, pw = required_n(p, e)
            row.append(f"{n:>8}" if n else "  >3200")
        print(f"{lab:>26} | " + " | ".join(row))

    print("\n" + "=" * 78)
    print("SENSITIVITY: what if module effects are HOST-DEPENDENT (H1 false)?")
    print("True mean effect 2x, but species effects vary log-normally.")
    print("=" * 78)
    print(f"{'SD of log effect':>18} | {'n=200':>8} | {'n=400':>8} | "
          f"{'n=800':>8} | interpretation")
    print("-" * 78)
    for sd, interp in [(0.0, "perfectly additive (H1)"),
                       (0.25, "mild host dependence"),
                       (0.50, "moderate host dependence"),
                       (0.75, "strong host dependence (H2)")]:
        cells = [f"{simulate(n, 0.01, 2.0, sd)[0]:>8.2f}" for n in (200, 400, 800)]
        print(f"{sd:>18} | " + " | ".join(cells) + f" | {interp}")

    print("\n" + "=" * 78)
    print("WHICH CRITERION BINDS? (baseline 1%, 2x effect)")
    print("=" * 78)
    print(f"{'n/arm':>8} | {'composite':>10} | {'superior 6/8':>13} | "
          f"{'non-inf 8/8':>12} | {'per-species sup':>16}")
    print("-" * 78)
    for n in [100, 200, 400, 800, 1600]:
        c, s, ni, ps = simulate(n, 0.01, 2.0)
        print(f"{n:>8} | {c:>10.2f} | {s:>13.2f} | {ni:>12.2f} | {ps:>16.2f}")
