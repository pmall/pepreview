# V2 Review Triage (Jerome Amaudrut)

Source: `reviews/v2/AI-Driven Design of Protein-Based Binders_JA.docx` (21
comments, 0 tracked changes).

## Bucket 1: Abstract & Introduction

Status: **Locked in** (review in `reviews/v2/01_abstract_intro.html`).

- **#0 (Abstract):** Kept the opening intact (moved the single *"then"* from S3
  to S4); replaced *"Next ... Finally"* and removed the hit-rate pertinence
  argument, using plain descriptive prose (*"The review then examines how
  confidence filters compare with experimental outcomes and summarizes wet-lab
  hit rates reported under varied assay protocols and target panels. It
  concludes by outlining the technical and translational gaps separating an in
  vitro binding hit from a drug lead, focusing on the limitations of static
  structure models and the lack of blinded prospective wet-lab benchmarks."*).
  Changed *"limits"* to *"gaps"* to avoid repeating *"limits/limitations"*, and
  kept tone strictly observational (no *"not yet"* or *"need"*).
- **#0 (Introduction roadmap):** Restored original V2 Intro paragraph 4 verbatim
  (Jerome left no comment on it, and it already frames Section 3's scope and
  lists Section 4's topics in balanced proportion).
- **#1 (Introduction):** Replaced *"from thousands or millions of library
  variants to tens of synthesized"* with *"by many orders of magnitude, down to
  tens of synthesized"*.

## Bucket 2: Conclusions & Section 3/4 Reorganization

Status: **Locked in** (review in `reviews/v2/02_conclusions_reorg.html`).

### Editorial Decisions

1. **Section 3.2 (#19, minimal touch):** Keep the validated closing paragraph
   intact; fold in only the core clause from old Conclusions para 2
   (*"recovering viable candidates suited for lead optimization matters more
   than raising an average screening yield"*) without adding a cheap opener.
1. **Section 4.1 (#16, #17):** Keep AIntibody 2.9 pM HIC untouched; remove only
   the three misplaced natural-peptide sentences at the end of paragraph 3.
1. **New Section 4.5 (`### Complementary starting points from natural peptides`,
   #17):** Dedicated 1-paragraph subsection at the end of Section 4 (matching
   the 1-paragraph form of 4.2–4.4). Keeps `[@vinland]` strictly in the body
   (zero citations in Conclusions), develops the $20^L$ AI-vs.-natural-selection
   parallel, and grounds it in verified Vinland numbers plus its developability
   caveats.
1. **`## Conclusions` (2 citation-free paragraphs preserving validated V2 prose,
   #18–#20):**
   - **Paragraph 1 (Summary, #18 + condensed #19):** Preserves validated V2
     opening structure while adding Jerome's missing beats (rapid
     momentum/trade-offs, hit-rate/filter/unsolved-$K_D$ summary, closer to
     promise than formal demonstration).
   - **Paragraph 2 (Perspectives, #20):** Preserves validated V2 closing
     paragraph, framed explicitly around priority technical fronts (calibrated
     $K_D$, conformational dynamics + drug-like properties in design, open
     architectures + blinded multi-target benchmarks) and complementary routes
     (combining workflows + evolutionarily selected natural peptides), with zero
     citations.

## Bucket 3: Precision Points in Sections 1–3 (Deliberate One by One)

Status: **Done** (Sec 1 in `reviews/v2/03_bucket3_precisions.html`, Sec 2 in
`reviews/v2/04_bucket3_section2.html`, Sec 3 in
`reviews/v2/05_bucket3_section3.html`).

### Section 1

- **#2 (Sec 1 intro):** Empty comment on opening sentence—likely accidental
  (skip).
- **#3 (Sec 1.2, Evoformer / Pairformer / recurrent folding trunk):** **Done** —
  explained as three closely related forms (Evoformer, its simpler Pairformer
  successor reducing MSA processing in the trunk, and ESMFold's folding trunk
  adapting that layout to PLM embeddings).
- **#4 (Sec 1.2, `distogram`):** **Done** — made the inline definition explicit
  (*"predicts a distogram, a matrix that assigns each pair of residues a
  probability distribution over discrete physical distance bins"*).
- **#5 (Sec 1.3, `three main formalisms`):** **Done** — dropped *"through three
  main formalisms"* so Section 1.3 flows logically from IPA to all-atom
  diffusion to flow matching without hand-holding, and added a bridging opener
  to the flow-matching paragraph (*"Alongside diffusion, flow matching provides
  a distinct framework currently explored for coordinate prediction..."*).
- **#6 (Sec 1.3, `without iterative denoising`):** **Done** — removed the
  premature reference to denoising and *"In deterministic coordinate
  regression,"* from Paragraph 1, and explicitly defined *denoising* on first
  use in Paragraph 2 (*"refines them into a folded 3D structure over a fixed
  number of iterative steps, a process known as denoising"*).
- **#7 (Sec 1.3, `Invariant Point Attention (IPA)`):** **Done** — stated plainly
  that IPA predicts rotations and translations assembling each amino acid's
  rigid triangular backbone frame into a folded structure through deterministic
  regression (avoiding "single pass" imprecision, consistent with Sec 2.3 and
  Table 1).
- **#8 (Sec 1.3, `its final 3D coordinates step by step`):** **Done** —
  clarified as refining a cloud of randomly positioned atoms over a fixed number
  of iterative steps (denoising), with an explicit sentence explaining what is
  optimized at each step (*"Trained to recover native structures from perturbed
  coordinates, the network estimates cleaner atomic positions at each step and
  nudges every atom toward them"*), followed by confidence-head selection.

### Section 2

- **#9 & #10 (Sec 2 intro & Sec 2.1):** **Done** — expanded the one-sentence
  overview into three crisp sentences drawn from the subsection openers (using
  *"masked binder generation"* consistently across Sec 2, Fig 2, and Table 1,
  and *"pre-trained structure predictor"* for Workflow 3), and lightly
  de-duplicated the openers of Sec 2.1–2.3.
- **#11 (Sec 2.2, training on predicted structures distilled from
  AF2/Boltz-1):** **Done** — tightened to *"confidence-filtered structures
  distilled from AlphaFold2 and Boltz-1"* (verified against BoltzGen Appendix
  B.1: AFDB lDDT ≥ 0.5 and Boltz-1 ipTM/iPDE/PDE cutoffs), signaling quality
  filtering and the standard ML distillation term without drifting off-topic.
- **#12 (Sec 2.2, BoltzGen 14-atom backbone stacking):** **Done** — unified both
  RFdiffusion3 (Sec 2.1) and BoltzGen (Sec 2.2, split into its own paragraph)
  around *"14 placeholder positions"* (4 backbone + 10 side chain), framed the
  core divergence directly (RFdiffusion3 collapses unused placeholders onto
  Cβ/Cα and delegates sequence assignment to inverse folding; unified models
  make inverse folding optional, and BoltzGen needs no inverse-folding step
  because it is trained to stack unused placeholders onto the four backbone
  atoms in a predefined pattern per amino acid so counting them after diffusion
  recovers the sequence), closing with the plain-text threonine example (3 on N,
  4 on O, 3 side-chain positions).
- **#13 (Sec 2.2, BoltzGen refolding with Boltz-2):** **Done** — explained in
  three clear sentences: conditioning forces a binder to form at the interface,
  so Boltz-2 runs unconditioned structure prediction on the decoded sequence and
  target strictly as a computational self-consistency check and ranking filter
  before experimental testing.

### Section 3

- **#14 (Sec 3.1, average precision):** **Done** — *"a ranking metric from 0 to
  1"* -> *"a ranking metric ranging from 0 to 1"*.
- **#15 (Sec 3.1, overfitting to common interface motifs):** **Done** — added
  two sentences noting current safeguards (checking for target memorization on
  low-homology proteins below 30% sequence identity to bound PDB complexes in
  BoltzGen and Protenix-v2, and limiting single-predictor overfitting by
  rotating through multiple weight sets in BindCraft and PXDesign-h) alongside
  the gap Jerome flagged (overfitting to recurring local interface geometries is
  rarely measured directly, leaving generalization hard to separate from motif
  memorization).
