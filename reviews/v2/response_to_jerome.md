# Response to V2 Review Remarks (Jerome Amaudrut)

Summary of all 21 comments (`#0`–`#20`) from
`reviews/v2/AI-Driven Design of Protein-Based Binders_JA.docx` and how each was
addressed in `manuscript/manuscript.md` (and synced to
`manuscript/manuscript.docx` and `site/index.html`).

## Abstract & Introduction

- **#0 (Abstract — remove argumentative hit-rate phrasing and lighten
  transitions):** Removed the hit-rate pertinence argument and the *"Next ...
  Finally"* cadence; rewrote the second half of the Abstract in plain
  descriptive prose covering confidence filters, wet-lab hit rates under varied
  protocols, static structure limits, and the lack of blinded prospective
  wet-lab benchmarks. Kept the Introduction roadmap paragraph intact.
- **#1 (Introduction — *"by many orders of magnitude"*):** Replaced *"from
  thousands or millions of library variants to tens of synthesized"* with *"by
  many orders of magnitude, down to tens of synthesized"*.

## Section 1 — Protein Folding and Co-folding Architectures

- **#2 (Section 1 intro — empty comment):** Empty comment on the opening
  sentence; no change needed.
- **#3 (Section 1.2 — Evoformer, Pairformer, and ESMFold's recurrent folding
  trunk):** Clarified that all three are closely related forms building the same
  per-residue and pairwise representations: Pairformer streamlines AlphaFold2's
  Evoformer by reducing MSA processing inside the trunk, and ESMFold's folding
  trunk adapts that layout directly to PLM outputs.
- **#4 (Section 1.2 — define `distogram` inline):** Added an explicit inline
  definition (*"a matrix that assigns each pair of residues a probability
  distribution over discrete physical distance bins"*).
- **#5 (Section 1.3 — *"three main formalisms"* & flow-matching framing):**
  Dropped *"through three main formalisms"* so Stage 2 flows directly from IPA
  to all-atom diffusion, and reframed flow matching as a distinct framework
  currently explored alongside diffusion for 3D coordinate prediction (replacing
  stochastic exploration with straighter ODE trajectories that cut sampling
  steps sharply). Also aligned Section 1 terminology around coordinate
  *prediction* / *the coordinate module* instead of *generation*.
- **#6 (Section 1.3 — premature *"without iterative denoising"* jargon):**
  Removed *"without iterative denoising"* and *"In deterministic coordinate
  regression,"* from the IPA paragraph, and explicitly defined *denoising* on
  first use in the all-atom diffusion paragraph (*"refines them into a folded 3D
  structure over a fixed number of iterative steps, a process known as
  denoising"*).
- **#7 (Section 1.3 — clarify what IPA does with rigid frames):** Stated
  explicitly that IPA represents each amino acid as a rigid triangular backbone
  frame and directly predicts the rotations and translations that assemble those
  frames into a folded structure through deterministic regression (consistent
  with Section 2.3 and Table 1).
- **#8 (Section 1.3 — *"final 3D coordinates step by step"*):** Clarified both
  the stopping rule and what is optimized at each step: the module refines a
  cloud of randomly positioned atoms over a fixed number of iterative steps
  (denoising), using a network trained to recover native structures from
  perturbed coordinates to estimate cleaner positions at each step and nudge
  atoms toward them, before an internal confidence head picks a top prediction.

## Section 2 — Workflows for De Novo Binder Design

- **#9 & #10 (Section 2 intro & Section 2.1 opener — rushing through the three
  workflows in one sentence):** Expanded the single semicolon sentence into
  three distinct sentences drawn from the subsection openers (using *"masked
  binder generation"* for Workflow 2 and *"pre-trained structure predictor"* for
  Workflow 3), and lightly de-duplicated the opening sentences of Sections
  2.1–2.3.
- **#11 (Section 2.2 — training on non-experimental structures / *"IA
  sloch"*):** Confirmed directly from BoltzGen Methods (*"experimental
  structures from the PDB, as well as self-distilled structures from AlphaFold2
  (AFDB), as well as Boltz-1"*) and refined the prose to *"confidence-filtered
  structures distilled from AlphaFold2 and Boltz-1"* (reflecting BoltzGen
  Appendix B.1 cutoffs: global lDDT ≥ 0.5 on AFDB and strict ipTM/iPDE/PDE
  filters on Boltz-1 predictions).
- **#12 (Section 2.2 — BoltzGen 14-atom backbone stacking, *"Pas clair pour
  moi"*):** Unified both RFdiffusion3 (Section 2.1) and BoltzGen (Section 2.2,
  split into its own paragraph) around a **fixed set of 14 placeholder
  positions** (4 backbone + 10 side chain) to handle unknown sequences. Drew the
  core contrast directly: RFdiffusion3 collapses unused placeholders onto Cβ/Cα
  and delegates sequence assignment to inverse folding, whereas unified models
  make inverse folding optional and BoltzGen needs no inverse-folding step
  because it is trained to stack unused placeholders onto the four backbone
  atoms in a predefined pattern per amino acid so counting them after diffusion
  recovers the binder sequence directly, illustrated with a plain-text threonine
  example (3 on N, 4 on O, leaving 3 side-chain positions).
- **#13 (Section 2.2 — BoltzGen refolding with Boltz-2, *"validation"*):**
  Clarified in three crisp sentences that BoltzGen's conditioning forces a
  binder to form at the target interface, so the pipeline uses Boltz-2 to refold
  the target and the decoded binder without conditioning; explicitly framed this
  step as a computational self-consistency check (discarding candidates where
  Boltz-2 fails to reproduce BoltzGen's complex and supplying confidence scores
  for ranking before experimental testing), not experimental validation.

## Section 3 — Candidate Selection and Experimental Evidence

- **#14 (Section 3.1 — average precision):** Changed *"a ranking metric from 0
  to 1"* to *"a ranking metric ranging from 0 to 1"*.
- **#15 (Section 3.1 — is interface-motif overfitting measured or treated?):**
  Added two sentences explaining that recent campaigns try to check for target
  memorization by testing on low-homology proteins below 30% sequence identity
  to bound PDB complexes (BoltzGen, Protenix-v2) or to limit overfitting to a
  single predictor by rotating through multiple weight sets during optimization
  (BindCraft, PXDesign-h), while explicitly noting that overfitting to recurring
  local interface geometries is rarely measured directly, making it hard to
  separate genuine generalization from motif memorization.
- **#19 (Section 3.2 — move primary hit-rate reflection out of Conclusions):**
  Folded the core point (*"recovering viable candidates suited for lead
  optimization matters more than raising an average screening yield"*) into the
  closing paragraph of Section 3.2 and summarized it concisely in Conclusions.

## Section 4 & Conclusions

- **#16 (Section 4.1 — AIntibody 2.9 pM hydrophobic hit):** Kept the AIntibody
  example intact as a concrete illustration of why high affinity alone does not
  produce a viable therapeutic candidate.
- **#17 (Section 4.1 → new Section 4.5 — natural peptides & $20^L$ parallel):**
  Removed the three misplaced natural-peptide sentences from Section 4.1 and
  created a dedicated closing subsection (**4.5 Complementary starting points
  from natural peptides**) developing the parallel between AI exploration of
  $20^L$ sequence space and evolutionary selection in living cells, grounded in
  verified Vinland data and developability caveats.
- **#18 (Conclusions — missing concise synthesis):** Revised Paragraph 1 of
  Conclusions to open with a crisp synthesis of the review's main takeaways:
  rapid momentum and architectural trade-offs, variable hit rates and imperfect
  filters, unsolved quantitative $K_D$ prediction, and the gap between promise
  and formal demonstration in accelerating drug discovery.
- **#20 (Conclusions — perspectives, priorities, and natural-peptide role):**
  Framed Paragraph 2 of Conclusions cleanly around priority technical fronts
  (calibrated affinity prediction, conformational dynamics and drug-like
  properties during design, open architectures and blinded multi-target
  benchmarks) alongside complementary routes combining computational workflows
  with evolutionarily selected natural peptides, keeping Conclusions completely
  citation-free.
