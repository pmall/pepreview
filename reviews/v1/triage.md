# V1 Colleague Review Triage (V1 to V2)

Baseline frozen at git tag `v1.0` (`manuscript/v1/`). Active V2 working files
live in `draft/manuscript.md` (with compiled deliverables in `manuscript/` and
`site/`).

> **Post-call V2 editorial spine (Dec 9, 2026):** See
> `reviews/v1/v2_editorial_spine.md` for the overarching narrative spine
> distilled after the follow-up call with Jerome (synthesizing `J01`, `E01`,
> `J07`, `J08`, and `J10`) and the minimal-change integration plan for V2.

## Reviewers

- **Jerome Amaudrut** (`reviews/v1/V1 review jerome.pdf`, 22 PDF annotations: 1
  FreeText insertion, 10 sticky-note comments, 11 highlights; plus 2 structural
  remarks by email).

## Overview Table

| ID  | Source     | Scope / Paragraph              | Short Summary                                                                                                                             | Status   |
| --- | ---------- | ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| J01 | PDF p. 1   | Title (L1)                     | Clarify non-small-molecule scope in title ("peptidic" / "Protein-Based Binders").                                                         | Accepted |
| J02 | PDF p. 1   | Intro (P02-P05)                | Reorder Introduction to open with therapeutic need for peptide/protein binders, then AlphaFold leap, then the binder-design question.     | Open     |
| J03 | PDF p. 1-3 | Sec 1.2 (P07-P09)              | Margin takeaway: two input paradigms (MSA vs. PLM), PLM better matched to binder design.                                                  | Open     |
| J04 | PDF p. 7   | Sec 3.1 (P25)                  | Question on Overath et al. "average precision spanning 0.1 to 1.0": what target hit 1.0 and why?                                          | Open     |
| J05 | PDF p. 8   | Sec 3.1 (P25)                  | Strongly target-dependent precision suggests model overfitting.                                                                           | Open     |
| J06 | PDF p. 8   | Sec 3.1 (P26)                  | Do dedicated binding classifiers (BoltzPPI) rely on known binders and break "de novo" design?                                             | Open     |
| J07 | PDF p. 9   | Sec 3.2 (P28)                  | Parallel with small-molecule hit definitions (primary hit vs. confirmed hit vs. lead-generating hit).                                     | Open     |
| J08 | PDF p. 9   | Sec 3.2 (P30) / Sec 4.4        | Practical campaign reality: overfitting risk, target dependence, hard reproducibility, running multiple methods, multi-target validation. | Open     |
| J09 | PDF p. 10  | Sec 4.3 (P34)                  | When no target structure exists, use design methods to engineer stabilized mutants for crystallization/X-ray.                             | Open     |
| J10 | PDF p. 11  | Conclusions (P37)              | Explicitly connect "no reliable way to calculate binding affinity" to the candidate-selection bottleneck.                                 | Open     |
| E01 | Email      | Abstract / Intro / Conclusions | Objectives and conclusions of the review did not stand out clearly enough.                                                                | Open     |
| E02 | Email      | Sec 1 & Sec 2 (P06-P22)        | Too much jargon for a non-specialist reader; add plain-language, high-level explanations before technical details.                        | Open     |

______________________________________________________________________

## Detailed Item-by-Item Log

### J01: Title clarity (non-small-molecule scope)

- **Location:** Title (`draft/manuscript.md` L1)
- **Concerned V1 text:**
  > Generative Methods for De Novo Binder Design: Architectural Trade-offs and
  > Experimental Reality
- **Jerome's comment:** Inserted `peptidic` before `Binder`; note: *"just to
  make immediately clear that we are not talking about small molecules."*
- **Candidate V2 title (author proposal):**
  > AI-Driven Design of Protein-Based Binders: Architectural Landscape and
  > Experimental Reality
- **Notes / Discussion:** "Protein-Based Binders" excludes small molecules and
  avoids the ambiguity of "protein binders" (which can mean small molecules that
  bind proteins) while covering peptides, macrocycles, minibinders, and
  antibodies. Open question: keep or drop "De Novo"?
- **Decision:** **Accepted.** Lock V2 title as: *AI-Driven Design of
  Protein-Based Binders: Architectural Landscape and Experimental Reality*, and
  explicitly state *de novo* in the opening of the Abstract and Introduction.

### J02: Introduction narrative order

- **Location:** Introduction (`P02`, `P03`, `P04`, `P05`, `draft/manuscript.md`
  L26-L75)
- **Concerned V1 text:** Currently opens with `P02` (AlphaFold2/AlphaFold3
  leap), then `P03` (prediction vs. generation), then `P04` ("Many
  therapeutically relevant protein targets present broad, flat surfaces..."),
  then `P05` (scope/roadmap).
- **Jerome's comment:** *"I would put this paragraph [P04] first in the
  introduction and follow this outline: (1) there is a therapeutic need for
  peptidic binders, (2) protein structure prediction made a leap with Alphafold
  and continues to improve, (3) can these methods be applied effectively to the
  discovery of new binders and how?"*
- **Proposed direction:** Reorder `P04` -> `P02` -> `P03` -> `P05`, bridging
  smoothly into the review's explicit objectives (links directly to `E01`).
- **Decision:** *Pending discussion.*

### J03: MSA versus PLM mechanistic takeaway

- **Location:** Sec 1.2 (`P07`-`P09`, `draft/manuscript.md` L118-L159), plus
  highlights in `P02` and Fig 1 caption.
- **Concerned V1 text (`P09` closing):**
  > Taken together, these results explain why single-sequence PLM trunks are
  > particularly well suited to designed peptides, minibinders, and antibody
  > loops whose sequences lack paired evolutionary alignments.
- **Jerome's comment:** *"sequence and structure prediction methods are built on
  2 different architecture/data: MSA (multiple sequence alignments), PLM
  (protein language model). PLM > MSA for binder design."*
- **Notes / Discussion:** Confirms the core contrast landed. Worth verifying
  that the subsection opening gives a clear plain-language intuition of MSA vs.
  PLM (ties into `E02`) and avoids implying PLM models always outperform MSA
  models in every regime.
- **Decision:** *Pending discussion.*

### J04: Overath et al. average precision range (0.1 to 1.0)

- **Location:** Sec 3.1 (`P25`, `draft/manuscript.md` L443-L448)
- **Concerned V1 text:**
  > AlphaFold3 ipSAE emerged as the strongest overall predictor of binding, with
  > its average precision spanning 0.1 to 1.0 depending on the target, partly
  > reflecting heterogeneous source assays and older design models in the pooled
  > dataset [@overath_meta].
- **Jerome's comment:** *"precision=1 means that all predicted actives were
  indeed true actives. what was the target and what are the details of that?"*
- **Verified corpus facts (`10.1101__2025.08.14.670059.md`, Fig 3B-D & Table
  1):**
  - Median average precision (AP) of AF3 `ipSAE_min` across the 15 targets was
    **0.54** (interquartile range roughly 0.35-0.70).
  - Both extremes (~0.1 and ~1.0) were small-sample outliers, as Overath et al.
    explicitly state: **LTK** reached AP ~1.0 (and precision = 1.0 at F1-max)
    with only **3 confirmed binders** out of 33 scored designs (30 nonbinders),
    while **IL10Ra** reached AP ~0.1 with only **2 confirmed binders** out of 22
    designs.
- **Proposed change:** Report the median AP (0.54) alongside the 0.1 to 1.0
  range and state explicitly that both extremes reflect small-sample targets
  with only two or three true binders.
- **Decision:** *Pending discussion.*

### J05: Target-dependent precision as a signal of overfitting

- **Location:** Sec 3.1 (`P25`, `draft/manuscript.md` L441-L453)
- **Concerned V1 text:**
  > Although confidence filters raise hit rates in large candidate pools
  > [@mber], their accuracy in predicting wet-lab binding fluctuates sharply
  > between targets. ... Evaluating refolding filters on a shared experimental
  > benchmark, PXDesign found that Protenix and AlphaFold2 selected largely
  > different subsets of true binders and that no single cutoff maximized
  > accuracy on all targets simultaneously [@pxdesign].
- **Jerome's comment:** *"The fact that precision is very target dependent is a
  sign that model suffers from overfit."*
- **Notes / Discussion:** Target-to-target spread can reflect both model
  overfitting/training-set bias (familiar folds or interface motifs in the PDB)
  and genuine biophysical differences across targets (interface energetics, flat
  polar surfaces vs. hydrophobic patches), compounded by assay heterogeneity and
  small sample sizes. Adding a concise sentence naming these
  competing/co-occurring causes directly addresses his point.
- **Decision:** *Pending discussion.*

### J06: BoltzPPI binding classifier and "de novo" design

- **Location:** Sec 3.1 (`P26`, `draft/manuscript.md` L455-L464)
- **Concerned V1 text:**
  > Replacing structure-prediction confidence with dedicated protein-protein
  > binding classifiers can also substantially improve hit rates on identical
  > candidate pools. In a controlled comparison on 10 low-homology targets,
  > BoltzProt-1 kept the BoltzGen generator and a fixed budget of 15 designs per
  > target, swapping BoltzGen's confidence scores for BoltzPPI, a binding
  > classifier trained on solved complex structures and synthetic negatives
  > [@boltzprot1].
- **Jerome's comment:** *"Building these classifiers requires data therefore
  known experimental binders. One could argue that this is no longer 'de novo'
  design."*
- **Verified corpus facts (`10.64898__2026.06.23.733997.md`, Sec 1 & Sec 2.2):**
  - BoltzPPI is **target-agnostic**: it is trained on general PDB and
    patent-derived protein-protein complexes (antibody-antigen, peptide-protein,
    general PPIs) plus synthetic negative pairs, not on known binders against
    the target being designed.
  - Its 10-target test panel specifically excluded targets homologous to bound
    complexes in the training set.
- **Proposed change:** Clarify that BoltzPPI is a *target-agnostic* classifier
  trained on general PPI complexes from the PDB and patents rather than
  target-specific binders, preserving de novo generation on novel targets.
- **Decision:** *Pending discussion.*

### J07: Hit-definition parallel with small-molecule screening

- **Location:** Sec 3.2 (`P28`, `draft/manuscript.md` L497-L508)
- **Concerned V1 text:**
  > Three experimental factors explain much of the apparent spread in published
  > hit rates and affinities. Hit definitions and assay rigor vary widely: some
  > studies call binders from a permissive primary screen alone ... Other
  > campaigns add orthogonal confirmation in a second, independent assay, which
  > reduces the final validated hit count relative to single-screen calls.
- **Jerome's comment:** *"the same is observed when comparing hit rates for
  small molecules and definition of what is truly a hit. primary hit ? confirmed
  hit ? hit that allowed reaching a lead ?"*
- **Proposed change:** Add a concise drug-discovery bridge noting that this
  mirrors the classic triage distinction in small-molecule screening between
  primary screening hits, orthogonally confirmed binders, and lead-quality
  compounds.
- **Decision:** *Pending discussion.*

### J08: Practical campaign selection, hype vs. rigor, and multi-target validation

- **Location:** Sec 3.2 (`P30`, `draft/manuscript.md` L532-L546) and Sec 4.4
  (`P35`, L626-L649)
- **Concerned V1 text (`P30` closing):**
  > Alongside these experimental confounders, several commercial systems keep
  > their architectures, weights, and selection pipelines undisclosed, placing
  > their wet-lab claims outside independent verification [@bender_perspective].
- **Jerome's comment:** *"A thought about the whole process: high risk of
  overfit, very target dependent, difficult reproducibility. Starting a new
  campaign, it would be hard to select the pipeline/method with the best chance
  of success and several methods (if not all) could be applied. This is a highly
  competitive field where showing a success is far more important than
  establishing the science behind it. Claims have to be reviewed with even more
  care. Demonstration to be fully valid will have to made twice on 2 different
  targets."*
- **Proposed direction:**
  - In Sec 3.2 (or Conclusions): state the practical implication clearly for
    drug-discovery teams: because no single generator or filter dominates across
    targets and different filters recover distinct true positives (as PXDesign
    demonstrated), practical campaigns often benefit from running complementary
    pipelines rather than betting on one headline method.
  - In Sec 4.4: reinforce that single-target demonstrations cannot establish
    generalizability; robust evaluation requires independent multi-target
    validation under shared protocols.
- **Decision:** *Pending discussion.*

### J09: Using protein design to engineer crystallizable target mutants when no structure exists

- **Location:** Sec 4.3 (`P34`, `draft/manuscript.md` L607-L615)
- **Concerned V1 text:**
  > When no experimental structure is available, how reliably binder design
  > works from predicted target coordinates is largely untested, a caveat
  > Germinal raised after designing against AlphaFold3 models [@germinal].
- **Jerome's comment:** *"When no experimental structure is available, the best
  use one can make of protein prediction methods would be to help designing a
  mutant where the structure is stabilized and more amenable to
  co-crystallization and X-Ray resolution."*
- **Notes / Discussion:** Pragmatic structural-biology perspective (stabilizing
  construct design, e.g., thermostabilizing mutations for
  crystallization/cryo-EM, is a well-established complementary use of protein
  design tools). Decide whether to include a brief, grounded mention in Sec 4.3
  (and verify a supporting citation if mentioning specific stabilization tools).
- **Decision:** *Pending discussion.*

### J10: Conclusions emphasis on inability to calculate binding affinity

- **Location:** Conclusions (`P37`, `draft/manuscript.md` L665-L679)
- **Concerned V1 text:**
  > Generating plausible binders is no longer the limiting step; the primary
  > bottleneck is identifying which candidates to test experimentally. Most
  > pipelines still filter designs using structural confidence scores from
  > co-folding models trained to minimize three-dimensional coordinate error on
  > bound complexes, not to distinguish binders from nonbinders. ... Beyond
  > initial hit discovery, quantitative protein-protein affinity prediction and
  > design against flexible or structurally uncharacterized targets are
  > unresolved modeling challenges.
- **Jerome's comment:** Highlighted *"identifying which candidates to test
  experimentally"* with note: *"no reliable way to calculate the binding
  affinity"*.
- **Proposed change:** Explicitly mention the absence of reliable
  binding-affinity prediction right alongside binder/nonbinder discrimination in
  the candidate-selection sentence, rather than separating it two sentences
  later (also ties into `E01` sharper Conclusions).
- **Decision:** *Pending discussion.*

### E01 (Email): Unclear objectives and conclusions

- **Location:** Abstract (`P01`), Introduction (`P05`), and Conclusions
  (`P36`-`P37`).
- **Jerome's comment:** *"- je n'ai pas bien saisi quels sont les objectifs et
  quelles sont les conclusions."*
- **Notes / Discussion:** Even though V1 is well-written, its Introduction ends
  with a topic list rather than explicit guiding questions/objectives, and its
  Conclusions read like a soft summary rather than crisp, concrete take-home
  messages for a drug-discovery practitioner. Combining `J02` + sharper framing
  in `P05` + clearer take-home conclusions in `P36`-`P37` will fix this
  directly.
- **Decision:** *Pending discussion.*

### E02 (Email): High jargon / accessibility of Sections 1 and 2 for non-ML readers

- **Location:** Sec 1 (`P06`-`P13`) and Sec 2 (`P14`-`P22`), plus Fig 1 / Fig 2
  integration.
- **Jerome's comment:** *"- les descriptions des différentes méthodes (parties 1
  et 2) s'adressent à un lecteur déjà très initié (dont je ne fais pas partie).
  Il y a beaucoup de jargon et une description plus générale et basique de
  comment procèdent les méthodes mériterait de figurer avant d'aller plus dans
  les détails."*
- **Notes / Discussion:** Crucial feedback from our exact target reader
  ("curious scientific reader from a drug-discovery perspective"). Dense ML
  terms (`Pairformer`, `distogram`, `IPA`, `SE(3)`, `SDE/ODE`,
  `straight-through`, `softmax/simplex`, `stop-gradient`, `DiT`) currently
  arrive before plain-English intuition. Adding a brief, jargon-free conceptual
  overview at the start of Section 1 (how a co-folder turns sequences into 3D
  coordinates) and Section 2 (how the three binder-design strategies work
  conceptually before naming specific architectures) plus trimming or glossing
  unnecessary ML jargon will dramatically widen readability without dumbing down
  the mechanistic rigor.
- **Decision:** *Pending discussion.*

## Standalone Emphasis Highlights (Jerome)

Passages highlighted without a text comment (confirming strong resonance):

- p. 7 (Sec 3.1, `P23`): *"structure-prediction confidence heads are trained on
  solved bound complexes to estimate coordinate error, not to distinguish
  binders from nonbinders or predict affinity."*
- p. 7 (Sec 3.1, `P24`): *"even on known complexes those heads routinely fail to
  rank the most accurate pose first."*
- p. 10 (Sec 4.2, `P33`): *"quantitative affinity (KD) prediction for
  protein-protein complexes remains unsolved."*
- p. 10 (Sec 4.2, `P33`): *"only 1 of 26 participating groups outperformed
  random selection when ranking closely related antibody clones."*

## Additional Team V2 Ideas (Outside Jerome's Review)

- **Natural / viral peptide precursors (Vinland team idea):** Consider adding a
  brief, literature-grounded bridge in Section 4 (e.g., alongside motif grafting
  in `AfCycDesign`) noting that natural interaction motifs (including viral
  peptides evolved to engage host PPIs and dynamic epitopes) offer complementary
  functional starting points for AI redesign, then echoing that point concisely
  in Conclusions if earned in the body.
