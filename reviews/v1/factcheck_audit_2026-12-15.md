# Fact-check audit of `draft/manuscript.md`

Date: 15 December 2026. Auditor: independent fact-checking pass, report only (no
manuscript, bibliography, figure or corpus file was modified).

## Scope and method

Every sentence of the Abstract, Introduction, Sections 1 to 4 and the
Conclusions was checked, together with all 84 cells of Table 1, all 60 cells of
Table 2, the labels of both SVG figures and the 55 bibliography entries cited in
the manuscript. That is roughly 200 discrete claims. Each claim was compared
with the parsed primary text in `literature/corpus/`; `literature/map.md` was
not used as evidence.

Six parallel helper agents did a first pass on the text files only (no images),
and every item they flagged was then re-read in the corpus by the auditor before
being graded. Numbers they reported as supported were spot-checked by string
search. One figure that exists only as an image in the parsed text (Figure 3 of
the Overath meta-analysis) was checked by rendering page 8 of the PDF.
Bibliographic metadata were compared with Crossref, DataCite and Europe PMC.
Preprint-to-journal status was checked by web search for 21 of the 27 cited
preprints (details in the bibliography section).

## Summary verdict

The manuscript is close to ready but not yet ready. The large majority of claims
are supported by their sources, and the counts, rates and affinities in Table 2
match their sources in all 12 rows. Two statements are factually wrong and must
be corrected (Section 1). Eight further items are imprecise or attach a claim to
a source that does not state it (Section 2). The rest are small wording, table
or figure discrepancies (Section 3).

| Severity     | Count | Theme                                                                                                              |
| ------------ | ----- | ------------------------------------------------------------------------------------------------------------------ |
| CRITICAL     | 2     | One false mechanism claim that also contradicts the manuscript's own text; one wrong assay in Table 2              |
| MODERATE     | 8     | "Single-pass" wording, three misattributed or unsupported citations, Table 1 input labels, two Table 2 assay cells |
| MINOR        | 25    | Wording, table cells, figure labels, preprint updates, one bibliography entry                                      |
| UNVERIFIABLE | 7     | Values absent from the parsed corpus, mostly figure-only or supplementary                                          |

______________________________________________________________________

## 1. CRITICAL: factual errors or wrong mechanisms

### C1. Section 1, Stage 2, lines 171 to 173

> "Rigid frames are defined strictly for the 20 canonical amino acids, so
> IPA-based models cannot be extended to modified or cyclized peptides, nor to
> complexes containing nucleic acids or small molecules."

What the sources state:

- A backbone frame is independent of amino-acid identity. The manuscript says so
  itself at lines 252 to 254: "Since every amino acid shares the same rigid
  backbone triangle, diffusion requires no sequence in advance".
- AlphaFold2 has been extended to cyclized peptides. AfCycDesign introduces ring
  closure through the positional encoding
  (`literature/corpus/10.1038__s41467-025-59940-7.md`, line 38): "To apply
  cyclic constraints, we defined and applied a custom N x N cyclic offset matrix
  that introduces the circularization to the relative positional encoding".
- RFpeptides uses frame-based RFdiffusion for macrocycles
  (`literature/corpus/10.1038__s41589-025-01929-w.md`, line 292: "backbone
  generation using RFdiffusion with the cyclic offset applied to the peptide
  chains").
- AlphaFold3 gives complexity, not impossibility, as its reason for moving to
  all-atom diffusion (`literature/corpus/10.1038__s41586-024-07487-w.md`, line
  56): "maintaining the backbone frame and side-chain torsion representation add
  quite a bit of complexity for general molecular graphs".

The sentence also contradicts two Table 1 rows, which list "RFpeptides ... SE(3)
frame diffusion ... Macrocyclic peptides" and "BindCraft / AfCycDesign ...
Single-pass IPA regression ... macrocycles (AfCycDesign)". The sentence carries
no citation.

Suggested fix: "Rigid frames and side-chain torsions are defined for canonical
amino acids, so extending this representation to modified residues, nucleic
acids and small molecules adds considerable complexity [@alphafold3]. Ring
closure can be handled with a cyclic positional offset, as in AfCycDesign and
RFpeptides, but general non-canonical chemistry is where frame-based coordinate
modules become cumbersome."

### C2. Table 2, row "Latent-X1 / Latent-X2 (macrocycles)", "Assay and hit criterion" cell

> "SPR measurable signal (X1: 91–100%, best 5.35 µM); BLI > 0.1 nm and kinetics
> (X2: 9/10 PHD2, 8/10 K-Ras G12D, best 1.54 nM)"

What the source states: the Latent-X2 macrocycle affinities were measured by
SPR, not BLI (`literature/corpus/10.48550__arXiv.2512.20263.md`).

- Line 218: "affinities were measured using an 8-point SPR assay for
  high-precision KD determination".
- Line 530: "For all macrocycles and antibodies produced in CHO cells SPR assays
  were performed using a Biacore 8K system".
- The single-point BLI screen with a 0.1 nm cutoff belongs to the antibody
  experiments (line 544, in Section D.4 on BLI): "Single-point BLI assays were
  used for initial screening, with reference-subtracted binding responses
  greater than 0.1 nm classified as hits".

The counts and affinities in the cell are correct (9/10, 8/10, 1.54 nM; line
127); only the assay is wrong.

Suggested fix: "SPR measurable signal (X1: 91–100%, best 5.35 µM); SPR 8-point
kinetics (X2: 9/10 PHD2, 8/10 K-Ras G12D, best 1.54 nM)". If a BLI criterion is
wanted, attach it to the Latent-X2 antibody results.

______________________________________________________________________

## 2. MODERATE: imprecisions, unsupported or misattributed citations, misleading framing

### M1. "Single-pass", "one pass" and "single forward pass" for the trunk and the IPA module

Locations and quotes:

- Lines 150 to 152: "Every step in the trunk is differentiable and executes in a
  single forward pass, so gradients from the distogram propagate straight back
  through the trunk without invoking coordinate generation \[@alphafold2;
  @boltz1\]".
- Lines 165 to 168: "models amino acids as rigid triangular frames and arranges
  them into a folded backbone in one deterministic pass".
- Lines 347 to 349: "AlphaFold2's single-pass IPA structure module computes
  coordinates in one differentiable forward pass".
- Fig 1 labels: "Single forward pass" (trunk) and "1 pass" (IPA panel).
- Table 1, "Coordinate formalism" cells of the BindCraft / AfCycDesign row and
  the Germinal / mBER row: "Single-pass IPA regression".

What the sources state: neither AlphaFold2 nor ESMFold runs in one pass.
AlphaFold2 recycles the whole network and stacks eight structure-module blocks
(`literature/corpus/10.1038__s41586-021-03819-2.md`, line 32: "Recycling (three
times)"; line 85: "8 blocks (shared weights)"; line 122: "trajectory over 4
recycling iterations and 48 Evoformer blocks"). ESMFold performs "three steps of
recycling" (`literature/corpus/10.1126__science.ade2574.md`, line 145), and
AlphaFold3-style trunks are also recycled
(`literature/corpus/10.64898__2026.09.04.749352.md`, line 81: "the 10 recycles
... used by AlphaFold3"). The term "single-pass regression" appears in none of
the sources. The true and useful distinction is that coordinates are regressed
deterministically in one module evaluation, which is then run once to condition
diffusion (`literature/corpus/10.1101__2024.11.19.624167.md`, line 163: the
trunk "can be run only once per complex"), and that this path is end-to-end
differentiable (AlphaFold2 ablation "No end-to-end structure gradients", line
120). For the distogram gradient path itself, the direct sources are
BoltzDesign1 (`literature/corpus/10.1101__2025.04.06.647261.md`, line 33: "we
apply a stop-gradient operation to the Diffusion Module") and ESMC
(`literature/corpus/10.64898__2026.06.03.729735.md`, line 1850), not the two
citations currently attached.

Suggested fix: replace "single-pass", "one pass" and "one deterministic pass"
with "deterministic coordinate regression (no iterative denoising)" throughout
the text, Fig 1 and Table 1; add one sentence noting that the trunk is recycled
before coordinates are produced; cite [@boltzdesign1; @esmc] for the distogram
gradient path at lines 150 to 154.

### M2. Section 2, lines 275 to 278: AlphaProteo's filter thresholds

> "Candidates are triaged on structural agreement and confidence, illustrated by
> AlphaProteo's thresholds of interchain predicted aligned error (iPAE) below 10
> Å, binder-aligned RMSD below 1 Å, and per-residue confidence (pLDDT) above 80
> [@alphaproteo]."

What the source states: these values are the success criteria of a pre-existing
AlphaFold2 benchmark that AlphaProteo adopted for comparison, not AlphaProteo's
own triage thresholds (`literature/corpus/10.48550__arXiv.2409.08022.md`, line
515): "we used an existing binder design benchmark based on AlphaFold 2 (AF2),
where a designed binder against each of 5 target proteins is considered a
success if its AF2 prediction has interchain predicted aligned error < 10,
binder-aligned binder RMSD < 1 Å, and pLDDT > 80 ... These criteria were shown
to be highly predictive of experimental binding success [S3]". AlphaProteo's own
optimized filters are different (lines 577 to 579): for AlphaFold3, "min pae
interaction < 1.5" and "rmsd < 2.5"; for AlphaFold2 initial guess, "af2 monomer
rmsd < 1.5" and "plddt > 90".

Suggested fix: "illustrated by a widely used AlphaFold2 success criterion that
the AlphaProteo analysis also adopted (interchain PAE below 10 Å, binder-aligned
RMSD below 1 Å, pLDDT above 80) [@alphaproteo]".

### M3. Table 1, row "RFdiffusion3 + LigandMPNN", "Design workflow" cell

> "All-atom diffusion, inverse folding (AlphaDesign [@alphadesign] alternative)"

What the source states: RFdiffusion3 uses ProteinMPNN and LigandMPNN only
(`literature/corpus/10.1126__science.aeh2982.md`, line 55): "in all the protein
design tasks, we used ProteinMPNN (or LigandMPNN (34) for challenges with
nonprotein atoms) to generate sequences after completing the diffusion
trajectory". The word "AlphaDesign" does not occur in the RFdiffusion3 journal
text or in its preprint (`10.1101__2025.09.18.676967.md`). AlphaDesign is also
not an inverse-folding method; it is a hallucination framework
(`literature/corpus/10.1038__s44320-025-00119-z.md`, line 11: "AlphaDesign, a
hallucination-based computational framework for de novo protein design").

Suggested fix: delete "(AlphaDesign alternative)" and the [@alphadesign]
citation. If AlphaDesign is worth citing, it belongs to the gradient-based
workflow in the third subsection of Section 2.

### M4. Table 1, "Input & trunk" cells of the AlphaFold-Multimer-based rows

> Row "BindCraft / AfCycDesign": "MSA (AlphaFold2 / AlphaFold-Multimer,
> single-sequence binder)"
>
> Row "Germinal / mBER": "MSA (AlphaFold-Multimer) + external IgLM or ESM-2
> prior"

What the sources state: the word MSA never occurs in the BindCraft paper, which
describes a single-sequence binder and a target structure template
(`literature/corpus/10.1038__s41586-025-09429-6.md`, line 336: "a random
sequence for the binder, which is predicted in single sequence mode, and a
structural input template for the target"). mBER runs AlphaFold-Multimer without
MSAs (`literature/corpus/10.1101__2025.09.26.678877.md`, line 255: "supplying an
informative template, without any MSA information"; line 109: "in the absence of
MSA information"). Labelling these rows as MSA-driven contradicts the argument
at lines 373 to 378, which relies on these pipelines lacking evolutionary
context for the binder.

Suggested fix: "Target structure template with single-sequence binder
(AlphaFold-Multimer via ColabDesign; no MSA described)" and "AlphaFold-Multimer
with target templates (mBER without MSA) plus external IgLM or ESM-2 prior".

### M5. Section 1, lines 187 to 190: PoseBusters and chirality

> "moving individual atoms without rigid residue templates introduces
> physical-validity errors, including steric clashes and chirality inversions
> documented on the PoseBusters benchmark [@posebusters; @alphafold3]."

What the sources state: AlphaFold3 reports a 4.4% chirality-violation rate, but
for small-molecule ligands in the PoseBusters set, and clashes mainly in large
protein–nucleic acid complexes
(`literature/corpus/10.1038__s41586-024-07487-w.md`, line 123): "the model
outputs do not always respect chirality (Fig. 5b) ... To address this in the
PoseBusters benchmark, we included a penalty for chirality violation ... we
still observe a chirality violation rate of 4.4% in the benchmark. The second
class of stereochemical violations is a tendency of the model to occasionally
produce overlapping (clashing) atoms". PoseBusters itself is a protein–ligand
docking benchmark (`literature/corpus/10.1039__D3SC04185A.md`, line 19:
"validates chemical and geometric consistency of a ligand including its
stereochemistry ... protein–ligand clashes"), not a benchmark of protein
structure predictors. In its current position the sentence implies that
protein-residue chirality inversions were documented there.

Suggested fix: "including steric clashes and ligand chirality violations (4.4%
of ligands in the PoseBusters evaluation of AlphaFold3) \[@alphafold3;
@posebusters\]".

### M6. Section 4, lines 596 to 597: Vinland statistic reversed

> "For example, the majority of viral peptide–host protein interfaces involve
> targets of known disease relevance [@vinland]."

What the source states: the paper reports the converse proportion
(`literature/corpus/10.1073__pnas.2308776121.md`, line 94): "63.2% of proteins
coded by genes involved in human diseases, retrieved from DisGeNET, are also
targets of viral proteins". It does not quantify how many viral peptide
interfaces have disease-relevant targets.

Suggested fix: "For example, 63.2% of proteins encoded by human disease genes
are also targeted by viral proteins [@vinland]."

### M7. Table 2, row "BindCraft", "Assay and hit criterion" and "Key caveats" cells

> "SPR binding observed (no numeric cutoff); 10–100% (mean 46.3%), best < 1 nM
> (PD-1), 5 nM (CbAgo)"
>
> "PD-1 sub-nM hit measured as bivalent Fc fusion (avidity); single assay
> format"

What the source states: two assay formats were used, and both quoted best
affinities are BLI measurements. Most targets were prescreened by SPR at a
single 10 µM concentration (`literature/corpus/10.1038__s41586-025-09429-6.md`,
line 436), but PD-1 was screened by BLI (line 62: "screened 53 designs for
binding using biolayer interferometry (BLI) in a bivalent Fc-fusion format") and
the CbAgo value is also BLI (line 156: "binds to CbAgo with a K_d of 5 nM, as
determined by BLI"). "Single assay format" is therefore wrong, and the success
rates, mean and both affinities are correct.

Suggested fix: "SPR single-point 10 µM prescreen and kinetics for most targets,
BLI for PD-1; binding observed, no numeric cutoff; 10–100% (mean 46.3%), best \<
1 nM (PD-1), 5 nM (CbAgo)" and the caveat "PD-1 sub-nM hit measured as bivalent
Fc fusion by BLI (avidity)".

### M8. "Single-sequence input is their weakest regime" attributed to the wrong sources

> Lines 113 to 115: "both AlphaFold2 and AlphaFold3 show their weakest accuracy
> on shallow alignments and single-sequence inputs [@alphafold2; @alphafold3]"
>
> Lines 371 to 372: "MSA-based predictors such as AlphaFold-Multimer can still
> fold the emerging binder without an alignment, but single-sequence input is
> their weakest regime [@alphafold2]"

What the sources state: both papers support the shallow-alignment half only.
AlphaFold2: "the accuracy decreases substantially when the median alignment
depth is less than around 30 sequences"
(`literature/corpus/10.1038__s41586-021-03819-2.md`, line 156). AlphaFold3:
"proteins with shallow MSAs are predicted with lower accuracy"
(`literature/corpus/10.1038__s41586-024-07487-w.md`, line 109). The
single-sequence ablation is reported by the ESM-2 study
(`literature/corpus/10.1126__science.ade2574.md`, line 147: "When evaluating
AlphaFold2 and RoseTTAFold on single sequences by ablating the MSA, their
performance degrades substantially"). At lines 371 to 372 the sentence is about
AlphaFold-Multimer but cites AlphaFold2.

Suggested fix: keep the shallow-alignment claim under the two existing citations
and add [@esm2] for the single-sequence ablation (or delete "and single-sequence
inputs"); at line 372 cite [@alphafold_multimer; @esm2].

______________________________________________________________________

## 3. MINOR: small wording, table or figure discrepancies

### Prose

1. **Lines 126 to 129.** "the resulting ESMFold2 matches MSA-enabled AlphaFold3
   on antibody–antigen complexes". The source reports a small excess rather than
   parity (`literature/corpus/10.64898__2026.06.03.729735.md`, line 123: "DockQ
   pass rate of 50% ± 2% ... from sequence alone, exceeding AlphaFold3's 47% ±
   2% with an MSA"). "Matches or slightly exceeds" would be exact.
1. **Lines 145 to 148.** "the simplified Pairformer in AlphaFold3, RoseTTAFold3,
   Boltz, Chai-1, and Protenix". "Pairformer" is the sources' own name for
   AlphaFold3, RoseTTAFold3 and Boltz-1 only. Chai-1 says it "largely follows"
   AlphaFold3 with "pair-bias self-attention"
   (`literature/corpus/10.1101__2024.10.10.615955.md`, line 170) and Protenix-v1
   names no trunk. Suggest "Pairformer-style trunk".
1. **Lines 318 to 322.** "Joint diffusion on structural databases also exposes
   memorization of heavily represented folds". The ubiquitin collapse is
   reported by the BoltzGen authors for their own model ("More specific to
   BoltzGen", `literature/corpus/10.1101__2025.11.20.689494.md`, line 890).
   Suggest "can also expose".
1. **Lines 333 to 335.** "or guided by an optional structural template". The
   template belongs to BindCraft, where it is the standard input, and
   BoltzDesign1 states the opposite
   (`literature/corpus/10.1101__2025.04.06.647261.md`, line 179: "It does not
   currently use templates as input"). Suggest "while BindCraft supplies the
   target as a structural template".
1. **Lines 359 to 361.** "a deterministic two-step ODE decoder inspired by flow
   matching". PXDesign writes "2-step ODE-based sampler"
   (`literature/corpus/10.1101__2025.08.15.670450.md`, line 194) and does not
   use "deterministic" or "flow matching" for it. Suggest "a two-step ODE
   sampler".
1. **Lines 545 to 546.** "the unpublished IsoDDE model, known only from
   third-party scaling plots [@opendde]". OpenDDE compares against IsoDDE on
   benchmark numbers as well as scaling curves and says only that public
   information is limited (`literature/corpus/10.48550__arXiv.2607.03787.md`,
   line 345). Suggest "IsoDDE, which has no published technical description and
   is known through third-party comparisons".
1. **Lines 626 to 629.** "though how reliably this works is largely untested, a
   caveat Germinal raised after designing against AlphaFold3 predictions".
   Germinal's caveat is narrower: all four tested targets had experimental
   structures against which the predictions were validated, and design quality
   "will, therefore, depend on the fidelity of the input model"
   (`literature/corpus/10.1038__s41587-026-03187-0.md`, line 111). Reword so
   that "largely untested" is the review's inference and the quoted caveat is
   Germinal's.
1. **Lines 444 to 449.** "AlphaFold3 ipSAE performed best overall". The best
   single metric is AF3 ipSAE_min, "the best-performing predictor across all
   targets" (file line 275 of
   `literature/corpus/10.1101__2025.08.14.670059.md`); combined features reach
   0.56 to 0.58 (Figure 3D of the same file). "Older design models also
   contributed" is not stated by the source, which names non-standardised
   binding definitions (line 71), heterogeneous assays (line 297) and
   pre-selection with AlphaFold2 metrics (line 279).
1. **Lines 563 to 572.** The model-validation and process-validation distinction
   and the 10^6 versus 10^3 counts are supported
   (`literature/corpus/10.1038__s41573-026-01496-2.md`, lines 293 and 96). The
   example "raising in vitro hit rates" as model validation is the review's
   addition; Bender et al. use protein folding as their example (line 348).
1. **Line 49.** AlphaFold-Multimer is named without a citation; the list
   [@alphafold3; @rosettafold3; @boltz1; @protenix_v1] omits
   [@alphafold_multimer], which first appears at line 415.

### Table 1

11. **Row "BoltzGen", modalities.** "(excludes full mAbs)" is not stated in the
    source; full antibodies were simply not tested. Suggest "(full antibodies
    not evaluated)".
01. **Row "BoltzProt-1", openness.** "Commercial API only (weights closed)". The
    source documents API and platform access only
    (`literature/corpus/10.64898__2026.06.23.733997.md`, line 213) and never
    uses "commercial" or "weights". Suggest "API and web platform only; no code
    or weights released".
01. **Row "Protenix-v2".** The trunk ("Pairformer"), the diffusion mechanism and
    the openness claim are not described in the Protenix-v2 preprint, which is
    results-focused (`literature/corpus/10.64898__2026.04.10.717613.md`, line
    45). Cite [@protenix_v1] for those three cells.
01. **Rows "RFdiffusion3 + LigandMPNN", "RFantibody", "RFpeptides", openness.**
    "Published architecture" understates the sources: code is released in each
    case, and RFdiffusion3 also releases weights ("available through Rosetta
    Commons Foundry", `literature/corpus/10.1126__science.aeh2982.md`, line
    409).
01. **Row "RFdiffusion3 + LigandMPNN", modalities.** "Minibinders, enzymes,
    ligand binders": only enzymes were validated experimentally; protein-binder
    and small-molecule-binder results are in silico (lines 57 and 59 of the same
    file).
01. **Row "BoltzDesign1 / RFOptimization", modalities.** Both methods report in
    silico results only; a note would prevent readers from taking the row as
    experimentally validated.
01. **Row "RFdiffusion3 + LigandMPNN", input.** "(no RoseTTAFold predictor
    init)" is not stated in the parsed text; the source only says the Pairformer
    was reduced to two layers and the network pre-trained on AF2 predictions and
    the PDB (lines 41 and 53).

### Table 2

18. **Row "PXDesign (PXDesign-d)".** Every number matches the 2 September 2025
    preprint version held in the corpus, but version 3 (posted 17 December 2025)
    reports seven targets with "nanomolar binder hit rates of 17–82% across six
    of seven", adds EGFR, re-validates PD-L1 after resolving expression
    problems, and adopts an end-to-end hit rate that includes non-expressed
    designs. The target count, the hit-rate range and the attrition caveat
    should be refreshed against the current version.
01. **Row "Protenix-v2", target scope.** "Manually chosen in-stock targets and
    epitopes": the source says targets were "sampled from that in-stock pool"
    after novelty filtering and epitopes were aligned with the Chai-2
    methodology (`literature/corpus/10.64898__2026.04.10.717613.md`, lines 89
    and 103).
01. **Row "Protenix-v2", caveats.** "bivalent VHH-Fc avidity (including 112 pM
    GPRC5D)": the source attributes avidity at GPRC5D to "the antigen's native
    dimeric state" (line 105).
01. **Row "RFpeptides", assay.** "SPR single-cycle kinetics at 100 µM": 100 µM
    was the single-point screen for a binding signal; the kinetics titrations
    peaked at 20 to 50 µM (`literature/corpus/10.1038__s41589-025-01929-w.md`,
    lines 88, 117 and 160). Suggest "SPR binding signal at 100 µM, then
    single-cycle kinetics".
01. **Row "Chai-2", assay.** "16% combined antibody" is the abstract's rounding;
    the main text reports 15.5% (20.0% VHH, 13.7% scFv)
    (`literature/corpus/10.1101__2025.07.05.663018.md`, line 131).

### Figures

23. **Fig 2, "Wet-Lab Assays" panel: "Tens of designs / target".** This holds
    for the four studies cited at lines 61 to 63, but Table 2 lists 95 per
    target for RFdiffusion, 54 to 172 for AlphaProteo, 9,000 per target for the
    RFantibody yeast display and over one million pooled designs for mBER.
    Suggest "Tens to hundreds of designs per target" or "10^1 to 10^3".
01. **Fig 1.** The "Single forward pass" and "1 pass" labels inherit issue M1.
    The figure also omits recycling and does not show the hybrid input of Chai-1
    described at lines 131 to 134.

### Bibliography

25. **`dflow` entry.** The published version is titled "D-Flow: Multimodal Flow
    Matching for D-Peptide Design" and carries volume 30, issue 11, pages 9275
    to 9284 (Crossref and Europe PMC). The entry has the preprint title, "pages
    = {1-10}" and no volume. The parsed corpus text is also the preprint
    version. Correct the entry through the `map-to-bib` skill.

All other cited entries agree with Crossref, DataCite or Europe PMC on title,
authors, year, volume, issue and pages. The AlphaDesign pages (1166 to 1189)
match Europe PMC; the Crossref record for that article simply lacks pages.

**Preprint status.** No journal version was found for any cited preprint
searched on 15 December 2026: Boltz-1, Boltz-2, Chai-1, Chai-2, AlphaProteo,
BoltzDesign1, BoltzGen, BoltzProt-1, mBER, OriginFlow, PXDesign, Protenix-v1,
Protenix-v2, ESMC, RoseTTAFold3, RFOptimization, Overath et al., ipSAE, PPIFlow
and FrameFlow. FrameFlow was presented at a NeurIPS 2023 workshop but has no
peer-reviewed journal or conference version. Searches for Latent-X1 and
Latent-X2 returned nothing conclusive. Not individually searched: AtlasFold,
OpenDDE, OpenGerminal, RoseTTAFold2 and AlphaFold-Multimer (the bibliography
notes record a check in September 2026 for the last two). Two cited sources have
newer versions than the corpus text: PXDesign (item 18) and RFOptimization (a
version 2 exists on bioRxiv).

______________________________________________________________________

## 4. UNVERIFIABLE: absent from the parsed corpus or image-only

1. **Fig 1, distogram panel: "64 distance bins", "2 Å" to "22 Å".** No parsed
   source states these values; the AlphaFold2 main text only says "a binned
   distance distribution (distogram) prediction"
   (`literature/corpus/10.1038__s41586-021-03819-2.md`, line 340). The numbers
   belong to the AlphaFold2 supplementary methods, which are not in the corpus.
   They match the auditor's recollection of that supplement but were not
   verified.
1. **`@colabdesign` (lines 339 to 341).** The Zenodo software record has no
   corpus file, so "ColabDesign popularized ... temperature annealing" cannot be
   checked directly. The schedule itself is confirmed in sources that use it:
   BindCraft (line 358), BoltzDesign1 (line 59) and PXDesign (line 635).
1. **Lines 444 to 446, Overath et al.: median average precision of 0.54 and the
   per-target extremes.** These values appear only in Figure 3 of
   `literature/corpus/10.1101__2025.08.14.670059.md`. The auditor read the
   figure on page 8 of the PDF: panel D gives 0.54 for ipSAE_min, and panel B
   places IL10Ra and MHC_SILSY1 near 0.1 and LTK at 1.0. The numbers are
   correct; the parsed text alone cannot support them.
1. **Table 2, row "Protenix-v2", designs tested for soluble targets.**
   Figure-only, as the manuscript itself notes.
1. **Table 2, row "Chai-2", 18.3 pM.** The value exists only as figure text
   (`literature/corpus/10.1101__2025.07.05.663018.md`, line 98); the parsed text
   does not identify its target, and the manuscript wisely does not name one.
1. **Lines 183 to 185, "hundreds of steps per structure".** The 200-step default
   of AlphaFold3 is not in its main text; it is supported by secondary sources
   in the corpus (AtlasFold line 81, ESMC line 113, PXDesign line 194,
   BoltzDesign1 line 25). The "roughly 1,000" figure for earlier generators is
   supported by FrameFlow (`literature/corpus/10.48550__arXiv.2310.05297.md`,
   line 29).
1. **Table 2, row "ESMFold2 campaign", "best 68 pM".** Supported as a value
   (`literature/corpus/10.64898__2026.06.03.729735.md`, line 191); the target is
   not named in the parsed text, which the manuscript's caveat already states.

______________________________________________________________________

## 5. What was checked and found correct

For balance, the following were verified against the primary text and need no
change.

- Table 2 counts, rates and affinities for the RFdiffusion, AlphaProteo,
  PXDesign (2025 version), ESMFold2, RFantibody, BoltzGen / BoltzProt-1, Chai-2,
  Protenix-v2, Germinal / mBER, RFpeptides and Latent-X1 rows, including the
  AlphaProteo re-test, the Latent-X1 re-measurement of two RFpeptides
  macrocycles (4.4-fold and 5-fold) and the AMBP 4% versus 48% contrast.
- The BoltzProt-1 controlled comparison (same pools, 15 designs per target,
  5/150 versus 12/150, 2 versus 3 targets of 10).
- Section 2 mechanisms: RFdiffusion3 and BoltzGen 14-atom masking and the
  decoding of sequence from stacked atoms, the BoltzGen training data, the
  ubiquitin collapse at lengths 73 to 76, the stop-gradient distogram path of
  BoltzDesign1, the final-step diffusion call of ESMFold2, the IgLM gradients in
  Germinal and the static ESM-2 bias in mBER.
- The AtlasFold selection-gap percentages (recomputed from its Tables 9 and 10;
  the ranges are the review's own arithmetic on those tables and are correct),
  the ipSAE definition, the AIntibody figures (30.4%, 2.9 pM, 1 of 26 groups, 29
  organizations, five developability assays), the Boltz-2 affinity-head scope,
  the BindCraft ipTM-versus-affinity statement and the NPM1 result in BoltzGen.
- Table 1 architecture cells for RFdiffusion, RFantibody, RFpeptides, PPIFlow,
  PXDesign, BoltzGen, BoltzDesign1 / RFOptimization, ESMC / ESMFold2 and the
  closed-platform row.

## Overall verdict on factual readiness

Not ready for submission in its current form. The two CRITICAL items are narrow
but real: one sentence in Section 1 states a mechanism claim that the
manuscript's own later text and Table 1 contradict, and one Table 2 cell names
the wrong assay. The eight MODERATE items are wording and attribution problems
that a referee who knows these papers would notice, above all the "single-pass"
description, the AlphaProteo thresholds, the AlphaDesign parenthetical and the
MSA labels in Table 1. All of them can be fixed by local edits within a day.
Once they are corrected, and the PXDesign row is refreshed against the current
preprint, the manuscript is factually ready for submission.
