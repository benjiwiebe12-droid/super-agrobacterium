# Engineering a single broad-host-range "super" *Agrobacterium*

An interactive project-design talk for 433 BIO. Eight chapters, built to be
presented in about ten minutes with the diagrams driven live rather than read
off slides.

**Live site:** https://benjiwiebe12-droid.github.io/super-agrobacterium/

No account or login is needed to view it. It works on phones, and it prints
to PDF (every chapter expands, so the print version is the whole talk).

---

## What the talk argues

Transformation — not sequencing, not design — is the rate-limiting step in
plant biology. Under 0.1% of the world's 370,000+ higher plant species can be
genetically modified today, and the strains doing that work have barely
changed since the 1990s.

**H1:** the enhancing modules published over the last decade work through
mechanisms that are general to hosts rather than tuned to one, so their
effects should be largely additive. One maximally stacked chassis will match
or beat the best species-specific strain in most species.

The project tests that with a six-stage gated pipeline over four years, and
the talk's two load-bearing chapters are:

- **Chapter 04 — building the chassis.** How a wild plant pathogen becomes a
  delivery vehicle, as an interactive build: step through five rungs
  (disarm → landing pad → *thyA* → modules → *recA*) and watch the
  bacterium's DNA change, with a cell-level diagram of the injection into a
  plant cell. Includes a control that demonstrates why the rung *order* is
  load-bearing — knock out *recA* first and the remaining four rungs become
  unbuildable, because they are built *using* homologous recombination.
- **Chapter 05–06 — the statistics.** Monte Carlo simulation of the whole
  Stage E study showed the design as originally written reaches only **5%**
  power against a 2× effect at a 1% baseline, against a target of 80%. More
  explants cannot fix it: the standard error flattens onto a floor of
  √(2·CV²/runs) = 0.289 at six runs. Independent runs, not explants, are the
  binding resource. The corrected design — pairing the strains within every
  run, and twelve runs per arm instead of six — reaches **99%**.

## Chapters

| | Chapter | |
|---|---|---|
| 01 | The bottleneck | why this problem is worth four years |
| 02 | Hypothesis | H1, and the three independent ways it can fail |
| 03 | The plan | six gated stages, each with its methods, measures and gate |
| 04 | **Building the chassis** | Stage B, interactive — the centrepiece |
| 05 | The power problem | what the simulations found |
| 06 | The corrected design | five changes, four of them free |
| 07 | Resources and the ask | equipment, the one real cost, permits |
| 08 | References | 15 sources, each tied to the claim it carries |

## The simulations

`code/` holds the four power simulations the statistics chapters are built
on, exactly as run:

| File | What it answers |
|---|---|
| `power_sim.py` | Power of the design as written; which half of the success rule binds |
| `power_sim2.py` | The variance floor; runs vs. explants vs. run-to-run CV as levers |
| `power_sim3.py` | Paired vs. unpaired designs; the recommended design |
| `stageE_power_glmmTMB.R` | Independent check under the full mixed model planned for the real data |
| `parse_outputs.py` | Converts their printed output into the twelve datasets the page reads |

Counts of transgenic events are modelled as negative binomial (Poisson events
with a gamma-distributed run effect). "Power" is the share of simulated
studies meeting the pre-specified success rule when the chassis' true
improvement was the stated effect.

**Every figure on the site is simulation output used to size the experiment.
No bench work has been done.**

## Known open items

Carried on the site itself rather than quietly dropped:

- ~~**The apple *WOX5* claim.**~~ **Resolved.** The deck's "about 2% to 20%"
  is real: Liu et al. 2024 (*Plant Biotechnology Journal* 22:2093–2103,
  [doi:10.1111/pbi.14328](https://doi.org/10.1111/pbi.14328), PMID 38491985)
  report that in apple and kiwifruit, *MdWOX5* raised hairy-root-to-shoot
  regeneration from 3.3% to **20.6%** and cut the timeline from about 11
  weeks to 9. One qualification is now stated on the site: the gain is
  measured in hairy-root-to-shoot conversion, not leaf-disc *Agrobacterium*
  transformation — which is why that route is one of the three Stage D
  declares.
- **"6 replicates" — total or per run?** 24 × 8 × 6 = 1,152 matches the
  deck's "about 1,000 data points" and implies 6 *in total*, two per run. Six
  *per run* would be 3,456. Worth settling in writing at Stage 0, since it
  changes the Stage A budget threefold.
- **The glmmTMB check used 500 simulated studies**, so its "100%" means
  "very likely above 99%". Raise to 2,000+ for a final proposal figure. R
  emitted 50 or more fitting warnings during that run; no fit failed, and the
  warnings were not investigated.
- **Three citation gaps:** the 350+/11/3 clade tally, the *Ochrobactrum*
  claim (searches surfaced *Ensifer* work only), and the individual
  module and benchmark-strain citations.

## How this site is built

The page began as a Claude dashboard artifact, which supplies a `dash`
runtime, hosted datasets and a design-token stylesheet. Making it a public
site meant replacing all three:

- **`runtime.css`** defines the 33 design tokens the page expects, for light
  and dark mode. It also carries `[hidden] { display: none !important }` —
  without it, `.se-chapter { display: flex }` overrides the `hidden`
  attribute and all eight chapters render stacked on one page.
- **`runtime.js`** is a ~90-line shim for the four entry points the page
  uses: `dash.draw`, `dash.data`, `dash.colors`, `dash.setLink`. It also
  attaches a `ResizeObserver` per drawing, because charts inside a hidden
  chapter measure zero width at first paint and would otherwise keep it.
- **The twelve datasets are inlined** as `window.SE_DATA` (11 KB). The
  originals embed the full simulation source in each file's metadata, which
  is 189 KB of duplication; the sources ship once, under `code/`, instead.

The build is one file plus `code/`, with no dependencies at runtime beyond
d3 v7 from a CDN.

```
python3 build.py     # -> dist/index.html
node verify.js       # headless check: drawings render, data binds, [hidden] holds
```

`verify.js` checks that every drawing renders, that the KPI figures resolve to
real values rather than placeholders, and that nothing competes with the
`[hidden]` rule. It deliberately does **not** rely on jsdom's
`getComputedStyle`, which does not apply the author cascade and passes on a
build where every chapter is visible at once.

## Source of the framing

Goralogia GS, Willig C, Strauss SH (2025). Engineering *Agrobacterium* for
improved plant transformation. *The Plant Journal* **121**: e70015.
[doi:10.1111/tpj.70015](https://doi.org/10.1111/tpj.70015) · open access

Full bibliography, with each entry tied to the specific number or design
decision it supports, is chapter 08 of the site.

- [PROMPTS.md](PROMPTS.md) — the instructions that built this, and what each one changed
