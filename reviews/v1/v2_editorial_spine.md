# V2 Editorial Spine: Post-Call Synthesis with Jerome (Dec 9, 2026)

This note records the conceptual spine distilled after the follow-up call with
Jerome Amaudrut on V1. **Manuscript files were intentionally left untouched.**
When applying V2 edits, use this spine to guide **minimal, surgical revisions**
to `draft/manuscript.md` alongside `reviews/v1/triage.md` so that V2 can serve
as a definitive revision rather than a full rewrite.

## 1. The Core Insight: Hits, Validated Hits, and Leads

Published binder-design campaigns cannot be compared head-to-head because of
differences in assay rigor, avidity, construct attrition, and target curation.
That methodological critique is true, but it stops too early—it implies that if
we simply fixed benchmarking, a clear "best" method would emerge.

Jerome's deeper drug-discovery point pushes past that:

- **Even a perfect comparison of primary (or even orthogonally validated) hit
  rates would not answer the drug-discovery question.**
- In real drug discovery, the funnel runs from **primary screening hit** to
  **orthogonally validated binder** to **viable drug lead**. Many validated
  binders never become leads for practical medicinal-chemistry or biologics
  reasons (poor physicochemical properties, solubility/HIC liabilities such as
  AIntibody's 2.9 pM HIC failure, synthesis/expression issues, aggregation,
  immunogenicity, lack of functional modulation, or simply properties chemists
  will not advance).
- **Drug discovery is an extreme-value problem, not an average-rate problem.** A
  viable lead is so rare and valuable that discovery teams do not care whether a
  pipeline has a 20% or 55% primary hit rate; they care whether *at least one*
  molecule survives all the way into lead optimization.

## 2. The Implied "Practical Floor" and Why a Landscape Beats a Leaderboard

From a medicinal-chemistry and virtual-screening perspective, a **practical
floor** on hit rate is implied (even when left unspoken):

- Hit rate mattered decisively to bring experimental budgets down from
  $10^{12}$-variant display libraries to tens of synthesized candidates per
  target. Crossing that floor is what makes computational de novo design
  affordable and practical.
- **Above that floor, chasing higher primary hit rates yields steep diminishing
  returns.** Once multiple workflows can produce several confirmed binders from
  ~10–30 designs, maximizing structural and sequence diversity matters far more
  than incremental gains in average primary hit rate.
- **Mapping the mechanistic landscape is therefore the rational drug-discovery
  strategy, not a consolation prize for missing benchmarks.** Because different
  architectures carry different inductive biases and failure modes (MSA vs. PLM
  trunks, fixed vs. induced-fit targets, frame vs. all-atom diffusion vs.
  gradient optimization, and refolding filters that retain largely
  non-overlapping sets of true positives as in PXDesign), and because synthesis
  budgets are now small enough to run several pipelines in parallel, discovery
  teams benefit from combining complementary methods to maximize the odds that
  *at least one* validated hit becomes a lead.

## 3. How This Unifies Existing V1 Triage Items

This spine directly resolves and connects the biggest open items in
`reviews/v1/triage.md`:

- **J01 (Accepted V2 title):** *AI-Driven Design of Protein-Based Binders:
  Architectural Landscape and Experimental Reality* — gives **"Architectural
  Landscape"** a substantive scientific justification rather than a purely
  descriptive label.
- **E01 (Unclear objectives and conclusions):** Supplies a sharp, memorable
  thesis for the Abstract, Introduction closing, and Conclusions without turning
  the review into a model ranking.
- **J07 (Small-molecule hit-definition parallel):** Directly anchors the
  *primary hit → confirmed hit → lead-generating hit* distinction.
- **J08 (Running multiple pipelines / target dependence / overfitting):**
  Reframes "running several methods (if not all)" from a sign of defeat into a
  principled portfolio strategy driven by the rarity of leads.
- **J10 (No reliable affinity calculation):** Explains why candidate selection
  remains the bottleneck even after generation has cleared the practical floor.

## 4. Minimal-Change Integration Plan for `draft/manuscript.md`

Keep the existing structure and prose intact; thread the spine in through a
small set of targeted edits when executing V2:

1. **Abstract (`P01`) & Introduction closing (`P05`):**
   - Explicitly state the review's objective: mapping the architectural
     landscape and experimental realities so practitioners understand how
     distinct workflows complement one another, rather than ranking models by
     headline hit rates.
1. **Sections 1 & 2 (Architectures & Workflows):**
   - No structural overhaul beyond `E02` (brief plain-language conceptual intros
     before jargon) and `J03`. Keep a light thread noting that different
     architectural choices create different inductive biases and search basins.
1. **Section 3.2 (`P28` & `P30` — Reading wet-lab campaigns critically):**
   - In `P28`, add the concise small-molecule screening parallel (`J07`: primary
     hit vs. orthogonally confirmed hit vs. lead-generating hit).
   - At the end of `P30` (or a brief closing paragraph of Sec 3.2), go one step
     beyond non-comparability: note that once workflows clear the practical
     small-budget floor, even a perfect primary hit-rate comparison would not
     predict which method yields a lead. In practice, because leads are rare and
     pipelines recover non-overlapping binders, running complementary methods
     across the landscape is often more valuable than betting on a single
     headline hit rate (`J08`).
1. **Section 4.1 (`P31`–`P32` — The translational gap):**
   - Add one linking phrase tying Bender et al.'s *model validation vs. process
     validation* directly back to the spine: maximizing primary hit rate is
     model validation; securing even one developable, functional lead is process
     validation.
1. **Section 4.4 (`P35` — Blinded prospective benchmarks):**
   - Lightly reframe the closing sentence so prospective multi-target benchmarks
     are motivated by measuring *lead-relevant outcomes* (orthogonal
     confirmation, developability, and function, as AIntibody began doing)
     rather than chasing a leaderboard of primary hit rates.
1. **Conclusions (`P36`–`P37`):**
   - Tighten around three clear take-home points (`E01`, `J10`):
     1. Generative pipelines have crossed the practical floor (tens of designs
        per target) through several mechanistically distinct architectures.
     1. Candidate selection (lack of reliable affinity prediction and
        target-dependent confidence filters) and the attrition from primary or
        validated hits to drug leads make primary hit rate the wrong lone
        yardstick.
     1. Understanding the architectural landscape lets discovery teams combine
        complementary workflows to improve their odds of finding a rare lead,
        while the field addresses affinity prediction, dynamic/uncharacterized
        targets, and lead-relevant multi-target evaluation.
