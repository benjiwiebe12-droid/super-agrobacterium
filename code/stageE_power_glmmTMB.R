# =============================================================================
# Stage E universality test - power analysis (publication-grade, R)
# Agrobacterium single-chassis ("super strain") project
#
# Design
#   8 plant species. Within each species, the super strain and that species'
#   best-in-class benchmark are run SIDE BY SIDE in every experimental unit
#   (same explant lot, same day, same operator) = paired / randomised block.
#   Endpoint: count of stable transgenic events out of N explants.
#
# Why simulation rather than simr::powerSim on a fitted model:
#   the quantity of interest is a COMPOSITE decision rule
#   (non-inferiority in 8/8 species AND superiority in >= 6/8),
#   which is not a single fixed effect, so canonical power functions
#   do not apply. We simulate the whole study and apply the rule.
#
# install.packages(c("glmmTMB","dplyr","tidyr","purrr"))
# =============================================================================

suppressPackageStartupMessages({
  library(glmmTMB); library(dplyr); library(tidyr); library(purrr)
})

set.seed(20261129)

# ---- design parameters ------------------------------------------------------
N_SPECIES   <- 8
N_UNITS     <- 12      # independent experimental units per species (e.g. 2 sites x 6 runs)
N_EXPLANTS  <- 800     # per arm per unit; scale by baseline rate (see note below)
BASELINE_P  <- 0.01    # benchmark event rate for this species tier
EFFECT      <- 2.0     # true rate ratio, super strain vs benchmark
CV_RUN      <- 0.45    # run/day/lot-level CV, SHARED by both arms (pairing)
CV_ARM      <- 0.22    # arm-within-unit CV, independent
MARGIN      <- 0.80    # non-inferiority margin (20%)
ALPHA       <- 0.05    # one-sided
MIN_SUP     <- 6       # superiority required in >= 6 of 8 species
N_SIMS      <- 500     # raise to >=2000 for a final proposal figure

# NOTE on N_EXPLANTS: the simulation in this project found the required value
# scales roughly inversely with baseline rate. At 12 paired units:
#   baseline 5%   -> ~100 explants/arm/unit
#   baseline 1%   -> ~800
#   baseline 0.2% -> ~3200 (infeasible; use a Tier 2 endpoint instead)

# ---- simulate one species ---------------------------------------------------
sim_species <- function(n_units, n_expl, p0, eff, cv_run, cv_arm) {
  u_run <- rgamma(n_units, shape = 1 / cv_run^2, scale = cv_run^2)
  a_b   <- rgamma(n_units, shape = 1 / cv_arm^2, scale = cv_arm^2)
  a_s   <- rgamma(n_units, shape = 1 / cv_arm^2, scale = cv_arm^2)
  tibble(
    unit  = factor(rep(seq_len(n_units), 2)),
    arm   = factor(rep(c("benchmark", "super"), each = n_units),
                   levels = c("benchmark", "super")),
    expl  = n_expl,
    events = c(rpois(n_units, n_expl * p0 * u_run * a_b),
               rpois(n_units, n_expl * p0 * eff * u_run * a_s))
  )
}

# ---- fit one species and return the log rate ratio + SE ---------------------
fit_species <- function(d) {
  m <- try(glmmTMB(events ~ arm + (1 | unit) + offset(log(expl)),
                   family = nbinom2, data = d), silent = TRUE)
  if (inherits(m, "try-error")) return(c(est = NA, se = NA))
  s <- summary(m)$coefficients$cond
  if (!"armsuper" %in% rownames(s)) return(c(est = NA, se = NA))
  c(est = s["armsuper", "Estimate"], se = s["armsuper", "Std. Error"])
}

# ---- one whole study --------------------------------------------------------
one_study <- function() {
  res <- map_dfr(seq_len(N_SPECIES), function(i) {
    d <- sim_species(N_UNITS, N_EXPLANTS, BASELINE_P, EFFECT, CV_RUN, CV_ARM)
    f <- fit_species(d)
    tibble(species = i, est = f["est"], se = f["se"])
  }) %>% filter(!is.na(est))

  if (nrow(res) < N_SPECIES) return(tibble(sup = NA, ni = NA, comp = NA))

  # superiority: H0 RR <= 1, one-sided, Holm across species
  p_sup <- pnorm(res$est / res$se, lower.tail = FALSE)
  rej_sup <- p.adjust(p_sup, method = "holm") <= ALPHA

  # non-inferiority: H0 RR <= MARGIN, one-sided, intersection-union
  # (no multiplicity correction needed; all 8 must pass)
  p_ni <- pnorm((res$est - log(MARGIN)) / res$se, lower.tail = FALSE)
  rej_ni <- p_ni <= ALPHA

  tibble(sup  = sum(rej_sup) >= MIN_SUP,
         ni   = all(rej_ni),
         comp = (sum(rej_sup) >= MIN_SUP) && all(rej_ni))
}

# ---- run --------------------------------------------------------------------
cat(sprintf(
  "Stage E power simulation\n  %d species | %d paired units/species | %d explants/arm/unit\n  baseline %.3f | true effect %.1fx | run CV %.2f | arm CV %.2f\n  rule: non-inferior %d/%d (margin %.2f) AND superior >=%d/%d (Holm)\n  %d simulated studies\n\n",
  N_SPECIES, N_UNITS, N_EXPLANTS, BASELINE_P, EFFECT, CV_RUN, CV_ARM,
  N_SPECIES, N_SPECIES, MARGIN, MIN_SUP, N_SPECIES, N_SIMS))

out <- map_dfr(seq_len(N_SIMS), ~ one_study())

cat(sprintf("  power, superiority >=%d/8        : %.3f\n", MIN_SUP, mean(out$sup,  na.rm = TRUE)))
cat(sprintf("  power, non-inferiority 8/8      : %.3f\n",            mean(out$ni,   na.rm = TRUE)))
cat(sprintf("  power, COMPOSITE success rule    : %.3f\n",           mean(out$comp, na.rm = TRUE)))
cat(sprintf("  convergence failures             : %d / %d\n",
            sum(is.na(out$comp)), N_SIMS))

# ---- sweep over explant number ---------------------------------------------
# Uncomment to find the required explant count for 80% power.
#
# for (n in c(100, 200, 400, 800, 1600)) {
#   N_EXPLANTS <<- n
#   o <- map_dfr(seq_len(200), ~ one_study())
#   cat(sprintf("  n=%5d  composite power = %.2f\n", n, mean(o$comp, na.rm = TRUE)))
# }

# ---- primary analysis model for the REAL data ------------------------------
# Single model across species, species-specific contrasts:
#
#   glmmTMB(events ~ species * arm + (1 | species:unit) + offset(log(expl)),
#           family = nbinom2, data = real_data)
#
# Then extract the 8 species-specific arm contrasts with emmeans:
#   emmeans(m, pairwise ~ arm | species, type = "link")
# and apply the same two tests as above. Report the random-effects pooled
# estimate as the secondary global-superiority endpoint.
