"""
Does PAIRING the super strain and its benchmark within every experimental run
(same explant lot, same day, same operator) recover the lost power?

Unpaired: each arm gets its own independent run-level multiplier.
Paired:   both arms share the run-level multiplier u_run; only a smaller
          arm-within-run component u_arm differs.
Total variability is held constant so the comparison is fair:
          cv_total^2 = cv_run^2 + cv_arm^2
"""
import numpy as np
from math import sqrt
from scipy.special import erfc

RNG = np.random.default_rng(1234)
N_SPECIES, MARGIN, ALPHA, MIN_SUP = 8, 0.80, 0.05, 6
N_SIMS = 8000


def upper_p(z):
    return 0.5 * erfc(z / sqrt(2.0))


def holm_reject(p, alpha=ALPHA):
    s, k = p.shape
    o = np.argsort(p, axis=1)
    sp = np.take_along_axis(p, o, axis=1)
    ok = sp <= alpha / (k - np.arange(k))
    keep = np.cumprod(ok, axis=1).astype(bool)
    rej = np.zeros_like(keep)
    np.put_along_axis(rej, o, keep, axis=1)
    return rej


def gam(rng, cv, size):
    if cv <= 0:
        return np.ones(size)
    return rng.gamma(1.0 / cv**2, cv**2, size)


def run(n_expl, p0, eff, units, cv_total, paired, frac_run=0.80,
        n_sims=N_SIMS, rng=RNG):
    """frac_run = fraction of total variance that is shared run/day/lot effect."""
    if paired:
        cv_run = cv_total * sqrt(frac_run)
        cv_arm = cv_total * sqrt(1 - frac_run)
    else:
        cv_run, cv_arm = 0.0, cv_total   # all variability independent per arm

    e = np.full((n_sims, N_SPECIES), float(eff))
    mu0 = n_expl * p0
    mu1 = n_expl * p0 * e

    shared = gam(rng, cv_run, (n_sims, N_SPECIES, units))
    a0m = gam(rng, cv_arm, (n_sims, N_SPECIES, units))
    a1m = gam(rng, cv_arm, (n_sims, N_SPECIES, units))

    y0u = rng.poisson(mu0 * shared * a0m)
    y1u = rng.poisson(mu1[:, :, None] * shared * a1m)

    if paired:
        # within-unit log ratio, averaged across units (paired analysis)
        r0, r1 = y0u + 0.5, y1u + 0.5
        d = np.log(r1 / r0)                      # per-unit log ratio
        logRR = d.mean(axis=2)
        se = d.std(axis=2, ddof=1) / sqrt(units)
    else:
        y0, y1 = y0u.sum(2), y1u.sum(2)
        n_tot = units * n_expl
        b0, b1 = y0 + 0.5, y1 + 0.5
        logRR = np.log(b1 / n_tot) - np.log(b0 / n_tot)
        phi0 = 1 + cv_total**2 * (b0 / units)
        phi1 = 1 + cv_total**2 * (b1 / units)
        se = np.sqrt(phi1 / b1 + phi0 / b0)

    se = np.maximum(se, 1e-6)
    p_sup = upper_p(logRR / se)
    rej_sup = holm_reject(p_sup)
    p_ni = upper_p((logRR - np.log(MARGIN)) / se)
    rej_ni = p_ni <= ALPHA
    sup_n = rej_sup.sum(1)
    ni_all = rej_ni.all(1)
    return dict(se=float(se.mean()),
                per_sp=float(rej_sup.mean()),
                sup=float((sup_n >= MIN_SUP).mean()),
                ni=float(ni_all.mean()),
                comp=float(((sup_n >= MIN_SUP) & ni_all).mean()))


print("=" * 88)
print("PAIRED vs UNPAIRED DESIGN  (baseline 1%, 2x effect, total CV 0.5,")
print("200 explants/arm/species, 80% of variance shared at run/day/lot level)")
print("=" * 88)
print(f"{'units/arm':>10} | {'design':>9} | {'SE':>6} | {'per-sp sup':>11} | "
      f"{'sup 6/8':>8} | {'non-inf 8/8':>12} | {'composite':>10}")
print("-" * 88)
for u in [4, 6, 8, 12, 18]:
    for paired in (False, True):
        r = run(200, 0.01, 2.0, u, 0.5, paired)
        tag = "paired" if paired else "unpaired"
        print(f"{u:>10} | {tag:>9} | {r['se']:>6.3f} | {r['per_sp']:>11.2f} | "
              f"{r['sup']:>8.2f} | {r['ni']:>12.2f} | {r['comp']:>10.2f}")
    print("-" * 88)

print("\n" + "=" * 88)
print("PAIRED DESIGN: explants needed for 80% composite power, 6 units/arm")
print("=" * 88)
print(f"{'baseline':>10} | {'effect':>7} | {'explants/arm':>13} | {'power':>6} | "
      f"{'total explants (8 sp, 2 arms)':>30}")
print("-" * 88)
for p0, lab in [(0.05, "5%"), (0.01, "1%"), (0.002, "0.2%")]:
    for eff in [1.5, 2.0, 3.0]:
        hit = None
        for n in [50, 100, 200, 400, 800, 1600, 3200]:
            r = run(n, p0, eff, 6, 0.5, True, n_sims=4000)
            if r['comp'] >= 0.80:
                hit = (n, r['comp'], n * 6 * 2 * N_SPECIES)
                break
        if hit:
            n, pw, tot = hit
            print(f"{lab:>10} | {eff:>6.1f}x | {n:>13} | {pw:>6.2f} | {tot:>30,}")
        else:
            print(f"{lab:>10} | {eff:>6.1f}x | {'>3200':>13} | {'--':>6} | "
                  f"{'not reachable':>30}")

print("\n" + "=" * 88)
print("PAIRED, 12 units/arm - the design I would actually propose")
print("=" * 88)
print(f"{'baseline':>10} | {'effect':>7} | {'explants/arm':>13} | {'power':>6} | "
      f"{'total explants':>15}")
print("-" * 88)
for p0, lab in [(0.05, "5%"), (0.01, "1%"), (0.002, "0.2%")]:
    for eff in [1.5, 2.0]:
        hit = None
        for n in [50, 100, 200, 400, 800, 1600, 3200]:
            r = run(n, p0, eff, 12, 0.5, True, n_sims=4000)
            if r['comp'] >= 0.80:
                hit = (n, r['comp'], n * 12 * 2 * N_SPECIES)
                break
        if hit:
            n, pw, tot = hit
            print(f"{lab:>10} | {eff:>6.1f}x | {n:>13} | {pw:>6.2f} | {tot:>15,}")
        else:
            print(f"{lab:>10} | {eff:>6.1f}x | {'>3200':>13} | {'--':>6} | "
                  f"{'not reachable':>15}")
