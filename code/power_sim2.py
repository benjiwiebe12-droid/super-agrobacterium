"""
Follow-up: WHAT actually limits power in the Stage E design?
Hypothesis from run 1: the variance floor is set by the number of independent
experimental units, not by explant number, because for NB2 counts
Var(log rate) -> cv^2 / n_units as mu grows.
"""
import numpy as np
from math import sqrt
from scipy.special import erfc

RNG = np.random.default_rng(7)
N_SPECIES, MARGIN, ALPHA, MIN_SUP = 8, 0.80, 0.05, 6
N_SIMS = 8000


def upper_p(z):
    return 0.5 * erfc(z / sqrt(2.0))


def holm_reject(p, alpha=ALPHA):
    s, k = p.shape
    order = np.argsort(p, axis=1)
    sp = np.take_along_axis(p, order, axis=1)
    ok = sp <= alpha / (k - np.arange(k))
    keep = np.cumprod(ok, axis=1).astype(bool)
    rej = np.zeros_like(keep)
    np.put_along_axis(rej, order, keep, axis=1)
    return rej


def run(n_explants, p0, eff, n_units, cv, effect_sd_log=0.0,
        n_sims=N_SIMS, holm=True, rng=RNG):
    shape, scale = 1.0 / cv**2, cv**2
    if effect_sd_log > 0:
        e = eff * np.exp(rng.normal(0, effect_sd_log, (n_sims, N_SPECIES)))
    else:
        e = np.full((n_sims, N_SPECIES), float(eff))

    mu0 = n_explants * p0
    mu1 = n_explants * p0 * e
    u0 = rng.gamma(shape, scale, (n_sims, N_SPECIES, n_units))
    u1 = rng.gamma(shape, scale, (n_sims, N_SPECIES, n_units))
    y0 = rng.poisson(mu0 * u0).sum(2)
    y1 = rng.poisson(mu1[:, :, None] * u1).sum(2)

    n_tot = n_units * n_explants
    a0, a1 = y0 + 0.5, y1 + 0.5
    logRR = np.log(a1 / n_tot) - np.log(a0 / n_tot)
    phi0 = 1 + cv**2 * (a0 / n_units)
    phi1 = 1 + cv**2 * (a1 / n_units)
    se = np.sqrt(phi1 / a1 + phi0 / a0)

    p_sup = upper_p(logRR / se)
    rej_sup = holm_reject(p_sup) if holm else (p_sup <= ALPHA)
    p_ni = upper_p((logRR - np.log(MARGIN)) / se)
    rej_ni = p_ni <= ALPHA

    sup_n = rej_sup.sum(1)
    ni_all = rej_ni.all(1)

    # pooled (random-effects) global superiority test across species
    w = 1.0 / se**2
    pooled = (logRR * w).sum(1) / w.sum(1)
    se_pooled = np.sqrt(1.0 / w.sum(1))
    # add between-species variance component empirically (DerSimonian-Laird-ish)
    q = (w * (logRR - pooled[:, None])**2).sum(1)
    c = w.sum(1) - (w**2).sum(1) / w.sum(1)
    tau2 = np.maximum(0.0, (q - (N_SPECIES - 1)) / c)
    w2 = 1.0 / (se**2 + tau2[:, None])
    pooled_re = (logRR * w2).sum(1) / w2.sum(1)
    se_re = np.sqrt(1.0 / w2.sum(1))
    p_global = upper_p(pooled_re / se_re)
    rej_global = p_global <= ALPHA

    return dict(
        mean_se=float(se.mean()),
        per_species_sup=float(rej_sup.mean()),
        sup_6of8=float((sup_n >= MIN_SUP).mean()),
        ni_8of8=float(ni_all.mean()),
        composite=float(((sup_n >= MIN_SUP) & ni_all).mean()),
        global_sup=float(rej_global.mean()),
        revised=float((rej_global & ni_all).mean()),
    )


print("=" * 86)
print("1. THE VARIANCE FLOOR: SE of log rate ratio vs explants, at fixed 6 units")
print("   (baseline 1%, true effect 2x, unit CV 0.5)")
print("=" * 86)
print(f"{'explants/arm/species':>22} | {'events/arm (bench)':>19} | {'mean SE(logRR)':>15}")
print("-" * 86)
for n in [100, 200, 400, 800, 1600, 3200, 6400]:
    r = run(n, 0.01, 2.0, 6, 0.5, n_sims=3000)
    print(f"{n:>22} | {n*6*0.01:>19.0f} | {r['mean_se']:>15.3f}")
print(f"\n   asymptotic floor with 6 units, cv=0.5:  "
      f"sqrt(2 * 0.25 / 6) = {sqrt(2*0.25/6):.3f}")
print("   log(2) = 0.693, so z can never exceed ~0.693/0.289 = 2.40 at 6 units.")

print("\n" + "=" * 86)
print("2. POWER vs NUMBER OF INDEPENDENT RUNS (the real lever)")
print("   baseline 1%, 2x effect, 200 explants/arm/species, cv 0.5")
print("=" * 86)
print(f"{'units/arm':>10} | {'SE':>6} | {'per-sp sup':>11} | {'sup 6/8':>8} | "
      f"{'non-inf 8/8':>12} | {'composite':>10} | {'revised rule':>13}")
print("-" * 86)
for u in [6, 9, 12, 18, 24, 36]:
    r = run(200, 0.01, 2.0, u, 0.5)
    print(f"{u:>10} | {r['mean_se']:>6.3f} | {r['per_species_sup']:>11.2f} | "
          f"{r['sup_6of8']:>8.2f} | {r['ni_8of8']:>12.2f} | "
          f"{r['composite']:>10.2f} | {r['revised']:>13.2f}")

print("\n" + "=" * 86)
print("3. POWER vs PROTOCOL STANDARDISATION (reducing run-to-run CV)")
print("   baseline 1%, 2x effect, 200 explants, 12 units/arm")
print("=" * 86)
print(f"{'unit CV':>8} | {'SE':>6} | {'sup 6/8':>8} | {'non-inf 8/8':>12} | "
      f"{'composite':>10} | {'revised rule':>13}")
print("-" * 86)
for cv in [0.20, 0.30, 0.40, 0.50, 0.70]:
    r = run(200, 0.01, 2.0, 12, cv)
    print(f"{cv:>8.2f} | {r['mean_se']:>6.3f} | {r['sup_6of8']:>8.2f} | "
          f"{r['ni_8of8']:>12.2f} | {r['composite']:>10.2f} | {r['revised']:>13.2f}")

print("\n" + "=" * 86)
print("4. FEASIBLE DESIGNS: 80% power on the REVISED rule")
print("   (global superiority by random-effects meta-analysis across species")
print("    AND per-species non-inferiority in 8/8 at a 20% margin)")
print("=" * 86)
print(f"{'baseline':>10} | {'effect':>7} | {'units':>6} | {'cv':>5} | "
      f"{'explants/arm':>13} | {'power':>6} | {'total explants':>15}")
print("-" * 86)
found = []
for p0, plab in [(0.05, "5%"), (0.01, "1%"), (0.002, "0.2%")]:
    for eff in [2.0, 3.0]:
        hit = None
        for units, cv in [(12, 0.4), (18, 0.4), (24, 0.3), (36, 0.3)]:
            for n in [100, 200, 400, 800, 1600]:
                r = run(n, p0, eff, units, cv, n_sims=4000)
                if r['revised'] >= 0.80:
                    hit = (units, cv, n, r['revised'],
                           n * units * 2 * N_SPECIES)
                    break
            if hit:
                break
        if hit:
            u, cv, n, pw, tot = hit
            print(f"{plab:>10} | {eff:>6.1f}x | {u:>6} | {cv:>5.2f} | "
                  f"{n:>13} | {pw:>6.2f} | {tot:>15,}")
        else:
            print(f"{plab:>10} | {eff:>6.1f}x | {'--':>6} | {'--':>5} | "
                  f"{'not reachable within tested grid':>13}")

print("\n" + "=" * 86)
print("5. CAN THE ORIGINAL RULE EVER WORK? (superior 6/8 Holm + non-inf 8/8)")
print("   best case tested: 3x effect, 5% baseline, cv 0.3")
print("=" * 86)
print(f"{'units':>6} | {'explants':>9} | {'composite power':>16}")
print("-" * 86)
for u in [12, 18, 24, 36]:
    for n in [200, 400]:
        r = run(n, 0.05, 3.0, u, 0.3, n_sims=4000)
        print(f"{u:>6} | {n:>9} | {r['composite']:>16.2f}")
