# How this was built — the prompts

A cleaned-up record of the instructions that produced this site, in the order
they were given, with what each one changed. The wording is tidied; the intent
is unchanged. Useful if you want to rebuild something like this, or to show how
the thing was actually made.

The work was done in Claude Code. Each numbered block is one instruction from
me; the notes under it are what came out of it.

---

## 1 — The starting brief

> A 10-minute project-design talk for 433 BIO: engineering a single
> broad-host-range "super" *Agrobacterium*. Build it as something I can click
> through live, not slides I read off.

Produced the first version: nine chapters, the hypothesis, the six-stage
pipeline, the resource ask, and the reference list, with charts driven from
real simulation output rather than hand-typed numbers.

## 2 — Make the centrepiece visual and interactive

> This section needs visuals and maybe an interaction to explain how it's done
> — it's the main focus of the presentation, the rest are extra points. Plain
> text doesn't make it easy to understand. A diagram is ideal, plus whatever
> else you think would help.

Became **chapter 04, "Building the chassis"**: a six-step builder where each
click adds a rung (disarm → landing pad → *thyA* → modules → *recA*) and the
bacterium's DNA schematic redraws to match. Includes a deliberate
wrong-order control — knock out *recA* first and the remaining rungs become
unbuildable, because they are built *using* homologous recombination.

## 3 — Show the inside of the cell

> Add a visual of how this is working inside the bacteria as we click through.

Added the cell-level diagram: the bacterium docked against a plant cell,
the T-strand crossing, hover tooltips on each part, and a layout that stacks
on a phone.

## 4 — Keep going downward

> Yes, keep going with this for the section below.

Extended the same treatment to the editing chapters — a base-editing vs.
double-strand-break comparison with a live C→T toggle, and the off-target
accumulation chart.

## 5 — Put it on the open web

> Make this webpage available. Find somewhere free so I can share a link with
> everyone.

I first offered a shareable Claude artifact link. That was not good enough:

> I want it to be a website. For people to view it they'd need to log into
> Claude. I want it for everyone to view it.

So the page was ported off the Claude runtime entirely — a standalone
stylesheet for the 33 design tokens, a ~90-line shim for the four `dash`
entry points the page calls, the twelve datasets inlined, and a headless
verification script. Deployed to GitHub Pages. No login, no account.

## 6 — Cut the repetition

> Everything looks good. My only issue is a lot of repeating information. Edit
> it so there's no repeating information — you can re-ramp the processes too,
> to make it easy to follow.

Merged the methods chapter into the pipeline chapter and stripped the
duplicated stage detail: nine chapters → eight, 158 KB → 143 KB.

## 7 — The bug report

> I clicked on the link and everything is duplicated?

A real bug, and the most instructive moment in the build. On the standalone
site every chapter rendered at once, stacked down one enormous page.

Cause: `.se-chapter { display: flex }` is an author rule, and the browser's
own `[hidden] { display: none }` is a user-agent rule — so the author rule
wins and the `hidden` attribute stops hiding anything. The Claude host
supplies an `!important` normalisation; my standalone stylesheet did not.
One line fixed it:

```css
[hidden] { display: none !important; }
```

Worse, my own verification script had *passed* this build — it checked the
`hidden` attribute, not the rendered result, and cheerfully reported "8
chapters, 1 visible" on a page where all eight were visible. The replacement
check was rewritten to inspect the stylesheet structurally, and then tested
against a deliberately broken build to confirm it actually fails.

## 8 — Stop every chapter opening the same way

> I don't want every single tab to have exactly the same start. I want them to
> be different.

Eight chapters, eight different opening devices: a single large statistic, a
thesis statement, a split comparison, a feature panel, a verdict strip, a
before/after delta, a direct ask, and a quiet index.

## 9 — The outstanding claims

> Just do the apple *WOX5* claim — that's the last thing on this project.

Two things were flagged on the page as unverified. This one turned out to be
**my error, not the deck's**: I had twice told him the figure couldn't be
sourced. It can. Liu et al. 2024 (*Plant Biotechnology Journal* 22:2093–2103,
PMID 38491985) report *MdWOX5* raising apple regeneration from 3.3% to 20.6%
and cutting the timeline from ~11 weeks to 9. The citation is now on the page
with its one real qualification, and the "could not source" block is gone.

---

## What it took

| | |
|---|---|
| Chapters | 8 |
| Interactive diagrams | 28 drawings, all SVG, no image files |
| Power simulations | 4 (3 Python, 1 R) |
| Page size | 172 KB, one file, d3 from a CDN |
| Runtime dependencies | d3 v7 only |
| Bugs that reached the live site | 1 (§7) |

## What I'd tell someone doing this again

- **"Make it visual" was the highest-leverage instruction in the whole
  build.** The prose version of chapter 04 was accurate and nobody would have
  followed it.
- **Insist on the real thing.** The first answer to "put it online" was a
  link that needed an account. Pushing back once got an actual website.
- **A green check is not a working page.** The verification script passed a
  build that was visibly broken end to end. Test the test by breaking the
  thing on purpose.
- **Say what's unverified, on the page.** Both open claims were labelled
  rather than quietly dropped — which is why one of them got resolved.

See [README.md](README.md) for what the talk argues and how the build works.
