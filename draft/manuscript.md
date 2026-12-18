# AI-Driven Design of Protein-Based Binders: Architectural Landscape and Experimental Reality

*Draft Review Manuscript prepared for PLOS Computational Biology. Authors,
affiliations, and required journal statements to be finalized prior to
submission.*

## Abstract

AI-driven protein structure predictors now support de novo design of peptides,
macrocycles, minibinders, and antibodies against chosen protein targets. This
review surveys the main architectural components of modern folding models,
including how evolutionary context enters through multiple sequence alignments
or protein language models and how residue representations are converted into
three-dimensional coordinates. It traces how these architectures give rise to
three binder-design workflows: generating a binder structure against a fixed
target before assigning a sequence, training a co-folding model to generate
binder structure and sequence jointly, and optimizing a binder sequence by
gradient descent through a frozen folding model. The review then examines how
confidence filters compare with experimental outcomes and summarizes wet-lab hit
rates reported under varied assay protocols and target panels. It concludes by
outlining the technical and translational gaps separating an in vitro binding
hit from a drug lead, focusing on the limitations of static structure models and
the lack of blinded prospective wet-lab benchmarks.

## Introduction

Protein-based binders form a major class of modern therapeutics, spanning linear
and macrocyclic peptides, emerging compact de novo proteins (minibinders), and
antibody formats such as nanobodies (VHHs), single-chain variable fragments
(scFvs), and monoclonal antibodies (mAbs). By engaging broad, often shallow
surfaces with high selectivity, they reach biological targets that lack the deep
binding pockets typically required by small-molecule drugs, notably
protein–protein interfaces and extracellular receptor domains. Expanding this
therapeutic repertoire to new targets requires direct, generalizable routes to
binder discovery. Conventional workflows rely on screening vast random display
libraries or animal immunization, empirical processes that must be repeated from
scratch for each target and are constrained by selection bias, experimental
throughput, and limited epitope control.

Recent breakthroughs in artificial intelligence have opened a computational
alternative by bringing protein structure prediction to near-experimental
accuracy. AlphaFold2 marked this turning point at the 14th Critical Assessment
of Structure Prediction (CASP14), using coevolutionary signals in multiple
sequence alignments (MSAs) to predict single-chain folds to a median Cα
root-mean-square deviation (RMSD) of 0.96 Å at 95% residue coverage
[@alphafold2]. AlphaFold-Multimer, AlphaFold3, and open MSA-based models
extended structure prediction to multi-chain protein complexes
[@alphafold_multimer; @alphafold3; @rosettafold3; @boltz1; @protenix_v1]. A
parallel family built on protein language models (PLMs), including ESMFold and
ESMFold2 alongside the hybrid architecture Chai-1, enabled accurate prediction
without relying on an MSA [@esm2; @esmc; @chai1].

De novo binder-design pipelines build on these folding models to propose
complementary partners against a chosen target, searching the space of $20^L$
possible sequences for an *L*-residue chain by diffusing a 3D binder shape
before sequence design, jointly generating binder geometry and sequence in a
single model, or refining a sequence directly through gradient descent
[@rfdiffusion; @boltzgen; @bindcraft]. Paired with computational filtering prior
to wet-lab validation, these pipelines now narrow experimental testing by many
orders of magnitude, down to tens of synthesized designs per target \[@chai2;
@rfpeptides; @boltzgen; @protenix_v2\].

This review surveys the mechanistic landscape of de novo binder design from a
drug-discovery perspective. The first two sections examine the main
architectural approaches inside folding models and trace how they shape distinct
binder-design workflows. The third section assesses why structural confidence
filters and published wet-lab hit rates offer an incomplete guide to selecting
candidates or comparing methods. The final section addresses the technical and
translational challenges that still separate an in vitro binding hit from a
viable drug lead, covering developability, quantitative affinity prediction,
flexible or uncharacterized targets, and prospective validation.

## 1. Protein Folding and Co-folding Architectures

Most contemporary protein folding models predict a three-dimensional structure
from an amino-acid sequence through a two-stage architecture (Fig 1). Given
evolutionary context for the input sequence, a reasoning trunk infers which
residues sit close together in space, and a coordinate module translates those
geometric relationships into explicit atomic positions. Extending the same
architecture to multiple interacting chains yields biomolecular co-folding,
providing the foundation for the binder-design workflows described in Section 2.

![Fig 1. Two-stage folding architecture.](fig1_cofolding_architecture.svg)

**Fig 1. Two-stage folding architecture.** Left: evolutionary context enters the
folding trunk either as a query multiple sequence alignment (MSA), where
correlated mutations among aligned homologs mark proximal positions, or as
contextual self-attention embeddings computed from a single sequence by a
protein language model (PLM). Center: Stage 1 builds a 1D per-residue strip and
a 2D residue-pair contact grid, reading out a binned distance probability
distribution (distogram) for each pair. Right: Stage 2 converts those
representations into 3D coordinates via deterministic placement of rigid
triangular backbone frames using Invariant Point Attention (IPA) or multi-step
refinement of an individual atom cloud (all-atom diffusion).

### Evolutionary inputs: multiple sequence alignments and protein language models

Protein folding models draw on a foundational principle of structural biology:
residues in physical contact inside a folded protein experience coupled
selective pressure, leaving correlated mutation patterns among homologous
sequences [@alphafold2]. Contemporary architectures supply this evolutionary
context to the folding trunk in two main forms, either observed directly from
sequence databases or learned into the parameters of a pre-trained network.

The classical approach searches large sequence databases at inference time to
assemble an MSA of natural homologs, a strategy used by AlphaFold2, AlphaFold3,
RoseTTAFold3, Boltz, and Protenix \[@alphafold2; @alphafold3; @rosettafold3;
@boltz1; @protenix_v1\]. An MSA provides empirical residue frequencies and
coevolutionary couplings directly from observed sequences, delivering high
accuracy for well-sampled natural protein families. Its limits appear when
natural homologs are scarce: both AlphaFold2 and AlphaFold3 show degraded
accuracy on shallow alignments [@alphafold2; @alphafold3] and single-sequence
inputs [@esm2].

The alternative replaces database search with a PLM, a transformer network
pre-trained on billions of natural sequences to predict masked amino acids from
their surrounding sequence context. Learning to reconstruct masked residues
forces the network to internalize evolutionary constraints and implicit
structural statistics into its weights. Given only the query sequence, a PLM
outputs contextual per-residue representations that serve as a learned
substitute for an alignment. The first generation of this approach, ESMFold
built on the ESM-2 language model, showed that folding without MSAs is feasible,
though it lagged MSA-based AlphaFold2 in accuracy [@esm2]. Scaling the language
model to ESMC, trained on roughly 2.8 billion sequences, largely closed that
gap: the resulting ESMFold2 matches MSA-enabled AlphaFold3 on antibody–antigen
complexes purely from single sequences, a parity corroborated by independent
AtlasFold benchmarks [@esmc; @atlasfold].

Hybrid architectures combine observed and learned evolutionary inputs within one
model. Chai-1 pairs an MSA track with a PLM track that can run independently or
jointly, preserving its accuracy on antibody–protein interfaces even in
single-sequence mode where paired cross-chain coevolution is weak [@chai1].
ESMFold2 similarly retains an optional MSA encoder alongside its PLM encoder
[@esmc], showing that database alignments and learned priors can complement one
another depending on sequence depth.

### Stage 1: reasoning trunks, distograms, and co-folding

Stage 1 analyzes the input sequence together with its evolutionary context to
build two internal descriptions needed for folding: a per-residue profile
capturing each amino acid's local environment, and a pairwise map recording how
every pair of positions relates in space (Fig 1). Depending on the model, this
reasoning trunk takes three closely related forms: AlphaFold2's Evoformer
[@alphafold2], its simpler Pairformer successor adopted by AlphaFold3,
RoseTTAFold3, Boltz, Chai-1, and Protenix \[@alphafold3; @rosettafold3; @boltz1;
@chai1; @protenix_v1\], or the PLM-based recurrent folding trunk in ESMFold and
ESMFold2 [@esm2; @esmc]. All three build the same per-residue and pairwise
representations; Pairformer streamlines the original Evoformer by reducing MSA
processing inside the trunk, and ESMFold's folding trunk adapts that layout
directly to PLM outputs. From the pairwise map, the network predicts a
distogram, a matrix that assigns each pair of residues a probability
distribution over discrete physical distance bins. Although the trunk typically
recycles several times to refine its representations [@alphafold2], it runs once
per complex [@boltz1], and every operation inside it is differentiable.
Gradients from the distogram can therefore propagate straight back through the
trunk without invoking the coordinate module, a property exploited by
gradient-based sequence optimization in Section 2 [@boltzdesign1; @esmc].

Extending this pipeline from folding a single chain to co-folding a multi-chain
protein complex requires no architectural change to the trunk. Supplying
multiple interacting chains fills the same pairwise map with both intrachain and
interchain residue pairs, allowing the network to infer binding interfaces
alongside individual folds [@alphafold3].

### Stage 2: constructing 3D coordinates

Stage 2 translates the trunk's per-residue and pairwise representations into 3D
coordinates. AlphaFold2 introduced this step through its Invariant Point
Attention (IPA) structure module, later adopted in ESMFold [@alphafold2; @esm2].
IPA represents each amino acid as a rigid triangular backbone frame and directly
predicts the rotations and translations that assemble those frames into a folded
structure through deterministic regression. This formulation delivers fast
prediction, clean local peptide geometry, and direct differentiability from
predicted 3D coordinates back to the input sequence [@alphafold2]. Backbone
frames and side-chain torsions are parameterized for the 20 canonical amino
acids, so extending this representation to modified residues, nucleic acids, or
small molecules adds substantial complexity [@alphafold3].

To model all of these components within a single coordinate module, AlphaFold3
replaced rigid frames with all-atom diffusion [@alphafold3], a design shared by
RoseTTAFold3, Boltz, Chai-1, Protenix, and ESMFold2 \[@rosettafold3; @boltz1;
@chai1; @protenix_v1; @esmc\]. Instead of placing pre-built amino-acid frames,
the module starts from a cloud of randomly positioned atoms and refines them
into a folded 3D structure over a fixed number of iterative steps, a process
known as denoising [@alphafold3]. Trained to recover native structures from
perturbed coordinates, the network estimates cleaner atomic positions at each
step and nudges every atom toward them [@alphafold3]. Stochastic denoising draws
a distribution of plausible structures over multiple random seeds and relies on
an internal confidence head to pick a top prediction [@alphafold3]. This
approach carries two main limitations. First, iterative denoising typically
requires hundreds of steps per structure, and up to roughly 1,000 in earlier
diffusion models [@frameflow], making sampling slow and backpropagating
coordinate gradients through the full denoising chain computationally
impractical [@boltzdesign1]. Second, moving individual atoms without rigid
residue templates introduces physical-validity errors, including steric clashes
and ligand chirality violations (4.4% in AlphaFold3's PoseBusters evaluation)
[@posebusters; @alphafold3]. Current models address stereochemistry either at
inference time through explicit steering potentials during denoising, as in
Boltz-1x [@boltz1], or during training by encoding stereochemical geometry
directly, as in RoseTTAFold3 [@rosettafold3].

Alongside diffusion, flow matching provides a distinct framework currently
explored for 3D coordinate prediction, formulating the transition from random
positions to a folded structure as a deterministic ordinary differential
equation (ODE). It replaces stochastic exploration with straighter trajectories
that cut the number of sampling steps sharply. Introduced on protein monomers by
FrameFlow [@frameflow], this formalism has been extended to target-conditioned
protein binders and D-peptides in models such as PPIFlow, OriginFlow, and D-Flow
[@ppiflow; @originflow; @dflow]. Reducing coordinate prediction to a handful of
ODE steps also makes backpropagating coordinate gradients through all-atom
structures tractable again [@pxdesign].

### Notable alternatives outside the two-stage pipeline

Not every folding architecture separates pairwise reasoning from coordinate
construction. Early RoseTTAFold and RoseTTAFold2 maintained three parallel
tracks (1D sequence, 2D pairwise distance, and 3D coordinates) that exchanged
information throughout the network, allowing spatial motifs or target geometry
to be supplied directly as input coordinates [@rosettafold; @rosettafold2]. ESM3
departs even further from the folding-trunk layout, encoding sequence,
structure, and function as discrete tokens inside one multimodal masked language
model so any modality can be prompted or generated jointly [@esm3]. In practice,
neither lineage stayed outside the two-stage paradigm for high-accuracy
structure prediction: both groups converged back on a dedicated reasoning trunk
paired with all-atom diffusion in RoseTTAFold3 and ESMFold2 \[@rosettafold3;
@esmc\].

## 2. Workflows for De Novo Binder Design

De novo binder design builds on folding architectures to generate an unknown
partner chain for a chosen target protein. Practical pipelines address this
through three distinct workflows that differ in how tightly they rely on
co-folding models and whether they start from 3D geometry or from sequence (Fig
2). The first workflow splits design into two sequential tasks, generating a 3D
binder shape against a fixed target structure before finding an amino-acid
sequence that folds into that shape. The second avoids requiring a separate
sequence-assignment step by training a full all-atom co-folding model on both
structure prediction and masked binder generation, producing binder geometry and
sequence jointly. The third trains no generative model at all, freezing a
pre-trained structure predictor and using gradient descent to optimize a binder
sequence directly against the target. Table 1 summarizes representative open and
commercial systems from all three workflows.

![Fig 2. Three de novo binder-design workflows.](fig2_design_workflows.svg)

**Fig 2. Three de novo binder-design workflows.** Each row tracks an unknown
binder of length *L* from its starting input (left) through a target-conditioned
workflow (center) to filtering and wet-lab assays (right). Row 1 diffuses binder
coordinates against a fixed 3D target and assigns a sequence afterward by
inverse folding. Row 2 trains a full all-atom co-folder on both structure
prediction and masked binder generation so target and binder coordinates are
diffused together and the sequence is decoded from the generated geometry. Row 3
optimizes a continuous *L* × 20 sequence probability matrix through a frozen
folding model via backpropagation and temperature annealing.

### Structure generation with inverse folding

Decoupled pipelines generate a 3D binder scaffold against a fixed target
conformation before assigning a sequence. RFdiffusion established this approach
by fine-tuning early three-track RoseTTAFold into a denoising network
[@rfdiffusion]. Using RoseTTAFold's 3D track to hold the target coordinates
fixed, the model iteratively denoises *L* random rigid backbone frames into a
folded binder scaffold on the target surface [@rfdiffusion]. Since every amino
acid shares the same rigid backbone triangle, diffusion requires no sequence in
advance, yielding a clean canonical backbone with no side chains and no
amino-acid identities.

RFdiffusion3 replaces rigid backbone frames with a standalone all-atom diffusion
module similar to AlphaFold3's coordinate module, modeling side chains alongside
ligands and nucleic acids at atomic resolution against the fixed target
[@rfdiffusion3]. Diffusing individual atomic coordinates without a known
sequence raises a variable-size problem, since canonical amino acids contain
between four heavy atoms in glycine and fourteen in tryptophan. RFdiffusion3
solves this by assigning every unknown residue a fixed set of 14 placeholder
positions: four for the backbone and ten for the side chain. During coordinate
positioning, smaller amino acids simply collapse their unused placeholders onto
the Cβ atom (or Cα for glycine), leaving the final sequence to be assigned
afterward by inverse folding [@rfdiffusion3].

Once diffusion produces a 3D binder geometry, assigning an amino-acid sequence
becomes an inverse-folding problem: the reverse of structure prediction, where a
network inspects fixed coordinates and predicts amino acids that pack the binder
core and complement the target surface. Graph neural networks over neighboring
residues perform this step, most commonly ProteinMPNN for protein-only complexes
[@proteinmpnn] or LigandMPNN when ligands or nucleic acids border the interface
[@ligandmpnn]. A structure predictor then refolds each proposed binder sequence
together with the target to check whether the predicted complex reproduces the
diffused structure [@rfdiffusion]. Candidates are triaged on structural
agreement and confidence, illustrated by a widely used AlphaFold2 benchmark
criterion also adopted in the AlphaProteo study: interchain predicted aligned
error (iPAE) below 10 Å, binder-aligned RMSD below 1 Å, and per-residue
confidence (pLDDT) above 80 [@alphaproteo].

This decoupled workflow carries two structural limitations. The binder geometry
is built against a single frozen target conformation, so diffusion cannot
accommodate flexible loops, disordered epitopes, or induced-fit rearrangements.
Equally important, diffusion and inverse folding are optimized independently, so
high native sequence recovery on fixed-backbone benchmarks does not ensure that
a designed sequence will fold accurately [@proteinmpnn].

### Unified prediction-and-design all-atom models

Unified all-atom models make the inverse-folding step optional by combining
standard structure prediction and masked binder generation inside a single
co-folding architecture. BoltzGen implements this approach on Boltz-2's
Pairformer trunk and all-atom diffusion module, training jointly on experimental
Protein Data Bank (PDB) complexes and confidence-filtered structures distilled
from AlphaFold2 and Boltz-1 [@boltzgen]. During training, the model alternates
between co-folding when all sequences are supplied and binder generation when a
partner chain or interface is masked.

Diffusing all-atom coordinates for a binder with no known sequence poses the
same variable-size problem as in RFdiffusion3, and BoltzGen adopts the same 14
placeholder positions per unknown residue [@boltzgen]. Unlike RFdiffusion3,
BoltzGen needs no inverse-folding step and relies on the final arrangement of
those 14 positions to encode each residue's amino-acid identity. The model is
trained to stack unused placeholders onto the four backbone atoms in a
predefined pattern for each amino acid; counting the stacked placeholders after
diffusion then recovers the binder sequence directly [@boltzgen]. For example,
three placeholders on the backbone nitrogen and four on the oxygen identify
threonine, leaving three positions for its side chain [@boltzgen].

The full co-folding architecture also changes how the target enters generation.
BoltzGen denoises atomic coordinates for the target and binder simultaneously,
allowing the target conformation to adapt as the binding interface forms
[@boltzgen]. Through its conditioning interface, users can still anchor rigid
target domains with pairwise distance constraints when an experimental structure
is available, or leave flexible loops, intrinsically disordered regions, and
uncharacterized sequence-only targets free to fold alongside the emerging binder
[@boltzgen].

Although BoltzGen matches Boltz-2 on standard folding benchmarks, its
conditioning forces a binder to form at the target interface, so the decoded
sequence will not necessarily fold back into that complex when predicted freely.
To test whether the sequence actually supports the generated geometry, the
pipeline uses Boltz-2 to refold the target and the decoded binder without
conditioning [@boltzgen]. This computational self-consistency check discards
candidates where Boltz-2 fails to reproduce BoltzGen's complex and supplies
confidence scores to rank designs before experimental testing [@boltzgen]. Joint
diffusion on structural databases also exposes memorization of heavily
represented folds; at binder lengths of 73 to 76 residues, BoltzGen's sampled
diversity collapses onto ubiquitin, reflecting more than 900 ubiquitin entries
in the PDB [@boltzgen].

### Gradient-based sequence optimization

Gradient-based workflows keep a pre-trained structure predictor's weights frozen
and optimize the unknown binder sequence directly by backpropagation. Each
position of the binder is represented as a probability distribution over all 20
amino acids, forming a continuous *L* × 20 matrix. On every optimization cycle,
the model predicts a complex from this probability matrix and the target,
computes a design loss rewarding confident folding and tight interchain
contacts, and backpropagates the loss gradients to update the residue
probabilities. The target can be folded from sequence alone, as in BoltzDesign1
[@boltzdesign1], or supplied as a structural template, as in BindCraft
[@bindcraft], and in both cases its backbone and side chains can adapt to the
emerging binder.

Turning that continuous matrix back into a binder sequence requires choosing one
amino acid at each position, typically by selecting the residue with the highest
probability once optimization finishes. ColabDesign popularized a schedule
called temperature annealing to manage this transition, progressively reducing a
temperature parameter to sharpen the probability distributions [@colabdesign].
Starting at high temperature keeps probabilities spread over multiple amino
acids so the optimizer explores sequence space without getting trapped early in
poor local solutions. As the temperature drops, each position concentrates onto
a single residue so the final discrete sequence preserves the predicted fold.

How loss gradients reach the sequence depends on how the model generates
structure. AlphaFold2's IPA structure module produces coordinates through
deterministic regression, so gradients from both the predicted structure and
confidence heads propagate straight back to the binder sequence [@alphafold2].
BindCraft builds on this full-network differentiability in AlphaFold-Multimer
[@bindcraft]. All-atom diffusion models break that direct path, since
backpropagating coordinate gradients through hundreds of iterative denoising
steps is impractical [@boltzdesign1]. One workaround stops gradients before
diffusion and optimizes interchain contacts through the trunk's distogram and
confidence heads. BoltzDesign1 applies this distogram path to Boltz-1
[@boltzdesign1], and ESMFold2 does the same, invoking diffusion only in the
final steps to compute interface predicted TM-score (ipTM) [@esmc]. A second
workaround replaces multi-step stochastic diffusion with a two-step ODE sampler,
restoring coordinate-level backpropagation in PXDesign-h [@pxdesign].

A final architectural difference arises from how the structure predictor encodes
the input sequence. Folding models rely on evolutionary context, which is
readily available for a natural target protein but missing for a synthetic
binder with no natural homologs. PLM-based models handle this directly: in
ESMFold2, the ESMC language model builds evolutionary representations from the
binder sequence alone and adds a sequence-likelihood loss inside the same
gradient loop, keeping designed sequences faithful to natural protein chemistry
alongside structural contact losses [@esmc]. MSA-based predictors such as
AlphaFold-Multimer can still fold the emerging binder without an alignment, but
single-sequence input is their weakest regime [@alphafold_multimer; @esm2]. In
addition, optimizing structural confidence with no evolutionary prior invites
unnatural amino-acid sequences that score well in silico but fail to fold into
soluble proteins. Pipelines built on AlphaFold-Multimer therefore pair the
folding model with an external PLM to enforce sequence realism, adding live
gradients from the antibody language model IgLM in Germinal [@germinal] or fixed
amino-acid preferences from ESM-2 in mBER [@mber].

**Table 1. Representative De Novo Binder-Design Systems.**

| System                                                                             | Input & trunk                                                                       | Coordinate formalism                                    | Design workflow                                                                                            | Modalities                                                           | Openness                                       |
| ---------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ---------------------------------------------- |
| RFdiffusion + ProteinMPNN [@rfdiffusion; @proteinmpnn]                             | Fixed 3D target (RoseTTAFold fine-tuned)                                            | SE(3) frame diffusion                                   | Backbone diffusion, inverse folding, AlphaFold2 refolding filter                                           | Minibinders, protein scaffolds                                       | Open code and weights                          |
| RFdiffusion3 + LigandMPNN [@rfdiffusion3; @ligandmpnn]                             | Pre-trained 2-layer Pairformer                                                      | All-atom U-Net diffusion (100 steps)                    | All-atom diffusion, ProteinMPNN or LigandMPNN inverse folding                                              | Enzymes (wet-lab); minibinders, ligand binders (in silico)           | Open code and weights (Foundry)                |
| RFantibody [@rfantibody]                                                           | Fixed 3D target (RoseTTAFold fine-tuned)                                            | SE(3) frame diffusion                                   | Epitope-conditioned CDR diffusion, ProteinMPNN                                                             | VHHs, scFvs, mAbs                                                    | Open code                                      |
| RFpeptides [@rfpeptides]                                                           | Fixed 3D target (RFdiffusion with cyclic positional offset)                         | SE(3) frame diffusion                                   | Cyclic backbone diffusion, ProteinMPNN, AfCycDesign filter                                                 | Macrocyclic peptides                                                 | Open code                                      |
| PPIFlow [@ppiflow]                                                                 | Structure-conditioned flow network                                                  | ODE flow matching                                       | ODE flow-matching generation, inverse folding                                                              | Protein–protein binders                                              | Published architecture                         |
| PXDesign-d / PXDesign-h [@pxdesign]                                                | MSA (Protenix Pairformer)                                                           | DiT Cartesian diffusion (d) / 2-step ODE (h)            | Structure diffusion + inverse folding (d) or gradient optimization (h)                                     | Minibinders                                                          | Open Protenix platform                         |
| Protenix-v2 [@protenix_v1; @protenix_v2]                                           | MSA (Pairformer)                                                                    | All-atom diffusion                                      | All-atom diffusion generation, confidence ranking                                                          | Minibinders, VHHs, Fv, mAbs                                          | Open Protenix platform                         |
| BoltzGen [@boltzgen]                                                               | MSA (Pairformer)                                                                    | All-atom diffusion                                      | Unified prediction and masked binder generation; Boltz-2 refolding filter                                  | Minibinders, peptides, VHHs (full antibodies not evaluated)          | Open weights, training code, and data (MIT)    |
| BoltzProt-1 [@boltzprot1]                                                          | MSA (Pairformer)                                                                    | All-atom diffusion                                      | Refined BoltzGen generator ranked by BoltzPPI binding classifier                                           | VHHs, protein binders                                                | API and web platform only (no code or weights) |
| BindCraft / AfCycDesign [@bindcraft; @afcycdesign]                                 | Target structure template, single-sequence binder (AlphaFold2 / AlphaFold-Multimer) | Deterministic IPA regression                            | Full-network backpropagation (BindCraft adds ProteinMPNN surface redesign; AfCycDesign adds cyclic offset) | Minibinders (BindCraft); macrocycles (AfCycDesign)                   | Open code (ColabDesign / AlphaFold2 weights)   |
| BoltzDesign1 / RFOptimization [@boltzdesign1; @rfoptimization]                     | MSA (Boltz-1 or RoseTTAFold3 Pairformer)                                            | Diffusion bypassed (distogram and confidence gradients) | Distogram gradient optimization (BoltzDesign1) or discrete mutation search (RFOptimization)                | Minibinders, cyclic peptides, ligand binders (in silico)             | Open code on MIT/BSD predictor weights         |
| Germinal / mBER [@germinal; @mber]                                                 | AlphaFold-Multimer with target template (mBER without MSA) + IgLM or ESM-2 prior    | Deterministic IPA regression                            | Backpropagation regularized by live IgLM (Germinal) or static ESM-2 (mBER) priors                          | scFvs and VHHs (Germinal); VHHs (OpenGerminal [@opengerminal]; mBER) | Open code (OpenGerminal Apache-2.0)            |
| ESMC / ESMFold2 [@esmc]                                                            | PLM (6B ESMC, optional MSA)                                                         | Sliding-window atom-attention diffusion                 | Native single-sequence backpropagation through ESMC and folding trunk distogram                            | Minibinders, scFvs                                                   | Biohub / EvolutionaryScale release             |
| AlphaProteo / Chai-2 / Latent-X1 & X2 [@alphaproteo; @chai2; @latentx1; @latentx2] | Undisclosed (Chai-2 folding module resembles hybrid Chai-1)                         | Undisclosed generative architectures                    | Published wet-lab campaigns with confidence and self-consistency filtering                                 | Minibinders, macrocycles, VHHs, scFvs                                | Closed (architectures and weights withheld)    |

*Abbreviations: CDR, complementarity-determining region; DiT, diffusion
transformer; Fv, variable fragment; IPA, Invariant Point Attention; mAb,
monoclonal antibody; MSA, multiple sequence alignment; ODE, ordinary
differential equation; PLM, protein language model; scFv, single-chain variable
fragment; SE(3), three-dimensional rigid-body group; VHH, nanobody.*

## 3. Candidate Selection and Experimental Evidence

### Candidate selection and filtering limits

Evaluating a structure predictor against an experimentally solved reference
relies on external geometric metrics such as DockQ interface scores [@dockq] and
atomic RMSD [@kabsch]. De novo binders have no experimental structure before
synthesis, so every design workflow depends on internal self-consistency checks
and model-estimated confidence scores to select candidates for wet-lab testing.
Standard filters pair self-consistency RMSD between generated and refolded
coordinates with pLDDT [@alphafold2], ipTM, and iPAE [@alphafold_multimer].
Recent pipelines also adopt the interaction prediction score from aligned errors
(ipSAE), which restricts ipTM to interchain residue pairs below a predicted
aligned error threshold so disordered tails or chain trimming do not dilute
interface scores [@ipsae]. These confidence heads are trained on solved bound
complexes to estimate coordinate error, not to distinguish binders from
nonbinders or predict affinity, and three lines of evidence show why they fall
short for candidate selection.

First, internal confidence scores routinely fail to rank the most accurate pose
at the top even on experimentally solved complexes. Evaluating seven predictors
on the FoldBench benchmark [@foldbench], AtlasFold compared each model's
top-ranked prediction against the best structure generated in the same run and
found a consistent selection gap [@atlasfold]. Confidence ranking missed an
acceptable pose (DockQ > 0.23) already present in the sampled pool on 11 to 21%
of antibody–antigen complexes (4.5% for Boltz-1) and 3 to 8% of general
protein–protein interfaces [@atlasfold]. The FoldBench study documented a
related failure mode for antibodies: a predictor can model the
complementarity-determining region H3 (CDR-H3) binding loop accurately and still
dock the antibody at the wrong site, with per-sample confidence scores failing
to separate near-native poses from misdocked decoys [@foldbench].

Second, confidence filters enrich active pools on unseen de novo designs
[@mber], but their accuracy in predicting wet-lab binding varies sharply from
target to target. Overath et al. quantified this spread by re-scoring 3,766
experimentally tested designs against 15 targets from six campaigns through a
uniform pipeline [@overath_meta]. They evaluated each filter using average
precision, a ranking metric ranging from 0 to 1 that summarizes precision over
all score cutoffs and reaches 1.0 only when every true binder outranks every
nonbinder [@overath_meta]. Among individual metrics, AlphaFold3's minimum ipSAE
variant performed best overall with a median average precision of 0.54, yet
per-target values ranged from roughly 0.1 on IL10Ra and a peptide-MHC complex to
1.0 on LTK [@overath_meta]. Both extremes occurred on targets with only two or
three true binders, where moving a single molecule shifts the score
dramatically; heterogeneous source assays, inconsistent binding definitions, and
prior AlphaFold2 filtering also contributed to the spread [@overath_meta].
Consistent with this target dependence, many experimental nonbinders in the
Germinal antibody campaign cleared the same ipSAE cutoff as validated binders
[@germinal], and PXDesign found that Protenix and AlphaFold2 filters selected
largely different subsets of true positives with no universal threshold
[@pxdesign]. This spread reflects both overfitting to common interface motifs in
structural training sets and genuine biophysical differences between protein
surfaces. Recent campaigns try to check for target memorization by testing on
low-homology proteins below 30% sequence identity to bound PDB complexes
[@boltzgen; @protenix_v2], or to limit overfitting to a single predictor by
rotating through multiple weight sets during optimization \[@bindcraft;
@pxdesign\]. Even with these safeguards, overfitting to recurring local
interface geometries is rarely measured directly, making it hard to separate
genuine generalization from motif memorization.

Third, replacing structure-prediction confidence with a binary classifier that
predicts protein–protein binding directly can substantially raise wet-lab yield
on an identical candidate pool. In a controlled comparison on 10 low-homology
targets (15 nanobody designs per target), BoltzProt-1 drew from the same
BoltzGen pools and substituted BoltzPPI for BoltzGen's confidence scores
[@boltzprot1]. Trained on general PDB and patent-derived complexes as positives
and synthetic protein pairs as negatives, BoltzPPI requires no known binders to
the query protein and can therefore score candidates against unseen targets
[@boltzprot1]. Changing only the ranking step more than doubled confirmed
binders from 3.3% (5/150) to 8.0% (12/150) and expanded target coverage from 2
to 3 of the 10 targets, showing that candidate selection shapes experimental
yield independently of the generative model [@boltzprot1]. Still, learning from
known complexes may bias selection toward familiar sequence or interface motifs
instead of genuinely novel solutions.

### Reading wet-lab campaigns critically

Recent experimental campaigns spanning minibinders, nanobodies, antibodies, and
macrocyclic peptides have shown that computational de novo design can recover
nanomolar and occasionally picomolar binders from modest synthesis budgets.
Table 2 summarizes representative studies by modality alongside their target
scope, testing budgets, hit criteria, and main caveats. Target panels, assay
formats, and positivity thresholds vary widely between campaigns, so headline
hit rates act as context-dependent demonstrations instead of direct head-to-head
rankings.

**Table 2. Representative Wet-Lab De Novo Binder Campaigns and Assay Context.**

| System                                                     | Target scope and selection                                                            | Designs tested per target                          | Assay and hit criterion                                                                                                                                | Key caveats                                                                                                               |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| **Minibinders**                                            |                                                                                       |                                                    |                                                                                                                                                        |                                                                                                                           |
| RFdiffusion [@rfdiffusion]                                 | 5 author-selected targets                                                             | 95/target (475 pooled)                             | Single-point BLI at 10 µM ≥ 50% positive control; 19% pooled, best 28 nM (influenza HA)                                                                | Single assay; AlphaProteo yeast-display re-test recovered lower rates at 10–20× lower target concentration [@alphaproteo] |
| AlphaProteo [@alphaproteo]                                 | 8 author-selected targets                                                             | 54–172/target                                      | Yeast-display flow-cytometry binding signal > 0.2 (1.3 for IL-17A); 9–88% on 7 targets, 0/54 TNFα, best 82 pM (IL-7Rα)                                 | Undisclosed generative architecture; single display format for hit calls                                                  |
| BindCraft [@bindcraft]                                     | 12 author-selected targets                                                            | 6–53/target                                        | SPR 10 µM prescreen and kinetics for most targets, BLI for PD-1 and CbAgo (no numeric cutoff); 10–100% (mean 46.3%), best < 1 nM (PD-1), 5 nM (CbAgo)  | PD-1 sub-nM hit measured as bivalent Fc fusion by BLI (avidity)                                                           |
| PXDesign (PXDesign-d) [@pxdesign]                          | 7 author-selected targets                                                             | 8–18/target                                        | BLI > 0.06 nm at 1 µM (5 µM PD-L1) then $K_D$ < 1,000 nM; 17–82% end-to-end on 6 targets, 0/16 TNFα                                                    | Expression system shifted PD-L1 yield (11→16/17 expressed); v3 uses end-to-end denominators; diffusion mode only          |
| ESMFold2 campaign [@esmc]                                  | 5 author-selected targets (minibinders and scFvs)                                     | 84/cohort                                          | BLI stringent (0.25–0.4 nm) and inclusive (> 0.1 nm); mean 70.0% minibinders (best 68 pM), 21.0% scFvs                                                 | Author-selected targets; best-hit target not stated in text                                                               |
| **Nanobodies and antibodies**                              |                                                                                       |                                                    |                                                                                                                                                        |                                                                                                                           |
| RFantibody [@rfantibody]                                   | 4 targets (yeast display); 3 targets (SPR)                                            | 9,000/target (display); 95/target (SPR)            | Yeast display or single-concentration SPR; 0–2% confirmed hit rate, best 78 nM (HA), 1.4 µM (RSV site III)                                             | Authors note library screening is still necessary given current success rates                                             |
| BoltzGen / BoltzProt-1 [@boltzgen; @boltzprot1]            | 9 novel targets (\<30% PDB identity, BoltzGen); 10 low-homology targets (BoltzProt-1) | 15/target                                          | BoltzGen: sensorgram or ≥ 300% control (6/9 targets, best 6.1 nM VHH); BoltzProt-1: flipped orientation + vendor confirmation (8.0% vs. 3.3% BoltzGen) | BoltzProt-1 separates orthogonal confirmation from screening hits and is API-only (weights closed)                        |
| Chai-2 [@chai2]                                            | 52 novel targets (scFv/VHH); 5 targets (minibinders)                                  | ≤ 20/target/format (antibody); 20–25 (minibinders) | BLI > 0.1 nm and > 300% background; 15.5% combined antibody (26/52 targets), 68% minibinders (best 18.3 pM)                                            | Undisclosed generative architecture; avidity flagged on EFNA5 scFv and 4/10 minibinder affinities                         |
| Protenix-v2 [@protenix_v2]                                 | Novelty-filtered soluble panel + 4 GPCRs                                              | 16–30/target (GPCRs); figure-only (soluble)        | BLI > background + 0.05 nm; binders on all soluble targets (2–48%), GPCR VHH-Fc 16–88%, mAb 0–50%                                                      | Sampled in-stock targets; epitopes aligned to Chai-2; VHH-Fc and native GPRC5D dimer avidity (112 pM)                     |
| Germinal / mBER [@germinal; @mber]                         | 4 VHH + 2 scFv targets (Germinal); 145 of 436 targets, random hotspots (mBER)         | 43–101 ordered (Germinal); 1,153,241 pooled (mBER) | Germinal: split-luciferase + BLI (or SPR + BLI for Fab, best 170 nM VHH); mBER: phage enrichment (median ~0.4%, up to 38% ipTM-filtered)               | Germinal VHH rates use BLI sub-denominators; mBER reports phage enrichment without affinity quantification                |
| **Macrocyclic peptides**                                   |                                                                                       |                                                    |                                                                                                                                                        |                                                                                                                           |
| RFpeptides [@rfpeptides]                                   | 4 author-selected targets                                                             | 6–14 tested (of 11–27 selected)                    | SPR 100 µM screen then single-cycle kinetics (no numeric cutoff); 2–4 hits/target, best 6 nM (GABARAP), crystal structures                             | Synthesis attrition (14/27 MCL-1, 11/26 RbtA tested); single assay format                                                 |
| Latent-X1 / Latent-X2 (macrocycles) [@latentx1; @latentx2] | 3 targets, 2 RFpeptides-matched (X1); 2 targets (X2)                                  | 11–17 of 30 submitted (X1); 10/target (X2)         | SPR measurable signal (X1: 91–100%, best 5.35 µM); 8-point SPR kinetics (X2: 9/10 PHD2, 8/10 K-Ras G12D, best 1.54 nM)                                 | Undisclosed architecture; synthesis attrition in X1; single assay format                                                  |

*Abbreviations: BLI, biolayer interferometry; Fab, antigen-binding fragment; Fc,
fragment crystallizable; GPCR, G protein-coupled receptor; ipTM, interface
predicted TM-score; $K_D$, equilibrium dissociation constant; mAb, monoclonal
antibody; PDB, Protein Data Bank; scFv, single-chain variable fragment; SPR,
surface plasmon resonance; VHH, nanobody.*

Experimental protocols explain much of the apparent spread in published hit
rates and affinities. Hit definitions vary widely, and quoted yields reflect
primary or confirmed in vitro binding, not lead-stage viability. Several studies
call binders from a single permissive screen, such as qualitative surface
plasmon resonance (SPR) signals without a numeric cutoff \[@bindcraft;
@rfpeptides; @latentx1\] or small biolayer interferometry (BLI) shifts near
background [@protenix_v2; @pxdesign; @chai2]. Requiring orthogonal confirmation
in a second assay lowers validated counts substantially. For example,
BoltzProt-1 separates initial screening hits from binders verified by reversing
sensor orientation and re-testing at an external vendor [@boltzprot1], and
Germinal checked its antigen-binding fragment hits with both SPR and BLI
[@germinal]. Apparent affinities are also inflated by multivalent avidity when
binders are assayed as dimeric Fc fusions or on dense sensor surfaces, a caveat
flagged on picomolar and sub-nanomolar hits in Protenix-v2, BindCraft, and
Chai-2 [@protenix_v2; @bindcraft; @chai2]. Denominator choices matter just as
much: excluding constructs that fail chemical synthesis or protein expression
raises reported yields sharply in cyclic-peptide campaigns \[@rfpeptides;
@latentx1\] and protein screens alike [@pxdesign]. Even identical molecules
shift when re-tested under different laboratory protocols. When AlphaProteo
re-tested RFdiffusion's full published panels by yeast display at 10- to 20-fold
lower target concentrations, hit rates fell roughly in half on IL-7Rα and
dropped to zero on TrkA [@alphaproteo; @rfdiffusion]; similarly, Latent-X1
measured RFpeptides' two top macrocycles 4.4- to 5-fold weaker in its own SPR
assay [@latentx1; @rfpeptides].

Target and epitope curation introduce an equally large swing. Most campaigns
test small panels of author-selected targets and epitopes, yet binding
difficulty varies sharply even on a single protein: two epitopes on AMBP in
Protenix-v2 yielded 4% and 48% hit rates [@protenix_v2]. On randomly sampled
exposed hotspots in mBER's million-scale VHH screen, median per-design hit rates
dropped to roughly 0.4%, two orders of magnitude below curated small-panel
reports, even though its best individual sites reached 38% after ipTM filtering
[@mber]. Since assay choices and target selection shape outcomes so strongly,
published results alone cannot separate model capability from experimental
setup; when commercial platforms also withhold their architectures, weights, and
filtering pipelines, their claims cannot be independently audited
[@bender_perspective]. This applies to AlphaProteo, Chai-2, Latent-X1 and
Latent-X2, and API-only BoltzProt-1 \[@alphaproteo; @chai2; @latentx1;
@latentx2; @boltzprot1\], as well as IsoDDE, which lacks a published technical
description and is known through third-party comparisons [@opendde].

Even under standardized assays and open benchmarks, primary hit rate would still
be an incomplete criterion for drug discovery. Once a workflow delivers
confirmed binders within a manageable testing budget, recovering viable
candidates suited for lead optimization matters more than raising an average
screening yield, since additional hits from one model often share similar
scaffolds or binding modes. Combining complementary pipelines that recover
distinct sets of true binders [@pxdesign] can therefore yield a broader pool of
viable lead candidates than selecting one model by its average hit rate.

## 4. From In Vitro Binding Hits to Drug Leads

### The translational gap

Nearly every de novo binder-design study frames its work around therapeutic
discovery, aiming to accelerate drug development, engineer species
cross-reactivity, or block clinically relevant interactions \[@boltzgen; @chai2;
@bindcraft; @latentx2; @mber\]. Reviewing a decade of artificial intelligence in
pharmaceutical research, Bender et al. draw a useful distinction between model
validation and process validation [@bender_perspective]. Model validation
measures performance on an isolated task, such as accurately predicting complex
structures or raising in vitro hit rates; process validation instead asks
whether those outputs yield viable leads and reduce clinical failure
[@bender_perspective]. Public databases already contain more than $10^6$
bioactive small molecules compared with roughly $10^3$ marketed drugs, a
reminder that confirming target binding in a biophysical assay is only the first
step toward a peptide or protein therapeutic [@bender_perspective].

Clinical translation simultaneously demands high expression, solubility, thermal
stability, low self-association, minimal immunogenicity, suitable
pharmacokinetics, and the intended functional modulation beyond passive binding
[@bender_perspective; @latentx2]. The blinded AIntibody antibody challenge
offered a concrete illustration of this trade-off: on its out-of-library
engineering task, 30.4% of computational designs did not bind, and the
highest-affinity binder in the competition (2.9 pM) failed to elute from a
hydrophobic interaction chromatography column, indicating poor developability
[@aintibody]. Despite these requirements, nearly all open generative frameworks
optimize and filter exclusively for predicted binding geometry, leaving
developability and immunogenicity to downstream screening.

Early results from closed platforms suggest that joint optimization of binding
and drug-like properties is achievable. Latent-X2, for instance, reports de novo
macrocycles and antibodies whose developability and low-immunogenicity profiles
match or exceed approved therapeutics, including binders on 9 of 18 antibody
targets down to 26.2 pM [@latentx2]. Its architecture is withheld, so
independent researchers cannot examine how those competing objectives are
balanced [@latentx2].

### Quantitative protein–protein affinity prediction

Both initial candidate prioritization and subsequent potency optimization are
held back by the same core modeling gap: quantitative binding-affinity ($K_D$)
prediction for protein–protein complexes is still unsolved. Current co-folding
confidence scores act at best as rough binary filters for complex formation
instead of calibrated free-energy estimators, so they cannot separate weak
micromolar hits from nanomolar leads or guide affinity-maturing mutations.
BindCraft likewise notes that even where AlphaFold2 ipTM helps distinguish
binders from nonbinders, it does not predict how tightly they bind [@bindcraft].
The same bottleneck appeared among computational methods in the AIntibody
challenge, where only 1 of 26 participating groups outperformed random selection
when ranking closely related antibody clones sharing the same CDR-H3 loop by
binding strength [@aintibody]. Dedicated affinity-prediction modules added onto
structure predictors, such as Boltz-2's affinity head, have so far succeeded on
small-molecule free-energy benchmarks, but they are trained exclusively on
single-protein ligand assays and do not apply to multimeric protein–protein
interactions [@boltz2]. Consequently, potency ranking and affinity maturation
continue to depend on experimental kinetics after design.

### Targets without experimental structures and conformational dynamics

Current design workflows depend heavily on static, experimentally solved target
structures and struggle with flexible, uncharacterized, or intrinsically
disordered proteins. Nearly all successful wet-lab campaigns so far have started
from an experimental crystal or cryo-electron microscopy structure of the target
protein, or from a well-folded predicted domain \[@rfdiffusion; @bindcraft;
@rfpeptides; @latentx1\]. Where no experimental structure exists, current
pipelines typically design directly against predicted target models. How
reliably this works on truly uncharacterized proteins is largely untested, and
Germinal noted after designing against AlphaFold3 models that outcomes depend on
the fidelity of the predicted target structure [@germinal]. In such cases,
engineering stabilized target mutants to enable experimental structure
determination can serve as a practical upstream step before launching a binder
campaign. Flexible loops and intrinsically disordered regions pose a deeper
challenge because they lack a single fixed conformation in solution; PDB-trained
folding models produce static snapshots and can hallucinate artificial secondary
structure in unstructured stretches unless mitigated during training
[@alphafold3]. Recent campaigns have begun targeting flexible extracellular
loops on G protein-coupled receptors [@protenix_v2] and disordered regions. On
NPM1, BoltzGen observed live-cell nucleolar co-localization for 1 of 5 designed
peptides, which does not confirm direct binding to the disordered region
[@boltzgen]. Overall, reliable design against dynamic or structurally
uncharacterized proteins is still an open problem.

### Blinded prospective benchmarks for de novo design

Beyond these technical challenges, the field still lacks a standardized, blinded
prospective wet-lab benchmark for target-conditioned de novo binder design.
Structure prediction matured rapidly around shared blind assessments led by CASP
and unified benchmark suites such as FoldBench [@foldbench], where models are
scored under common protocols on held-out experimental structures. De novo
binder evaluation is harder to standardize because every proposed sequence must
be synthesized, expressed, and assayed physically, leaving the field dependent
on disconnected, self-selected campaigns. Independent replication of entire
campaigns is rare, with AlphaProteo's re-testing of RFdiffusion's full panels as
a notable exception [@alphaproteo; @rfdiffusion], and retrospective re-analysis
by Overath et al. standardizes computational scoring without removing assay
heterogeneity among source studies [@overath_meta]. The AIntibody challenge
proved that unified wet-lab benchmarking involving 29 organizations is feasible,
combining uniform affinity kinetics with a five-assay developability panel
[@aintibody]. That benchmark was still narrow in scope, testing
library-conditioned antibody optimization against the well-characterized
SARS-CoV-2 receptor-binding domain instead of target-conditioned de novo design
spanning diverse modalities [@aintibody]. Extending blinded, multi-group
prospective testing to novel targets and uncurated epitopes for peptides,
minibinders, and antibodies is the logical next step. Pairing those trials with
full reporting of ordered constructs, orthogonal binding confirmation, measured
affinities, and developability profiles will shift benchmarking from raw
screening hit rates toward outcomes that matter for lead discovery.

### Complementary starting points from natural peptides

Generating a functional, drug-like binder de novo asks computational models to
search an enormous space of $20^L$ possible sequences and filter it toward
properties that are difficult to infer from static structure alone. This raises
the question of whether binder discovery always has to start from a blank slate,
since searching this vast sequence space for active, cell-compatible binders is
precisely what nature has already carried out through evolution. Studying
natural peptides therefore offers a complementary source of starting points, as
natural selection optimized them to modulate biological pathways inside living
cells. For example, the majority of viral peptide–host protein interfaces
involve targets of known disease relevance [@vinland]. Advancing linear natural
peptides into therapeutics still demands solutions to proteolytic instability,
delivery, or immunogenicity [@vinland], and computational design frameworks can
support that optimization.

## Conclusions

AI-driven methods now make it practical to design de novo peptides, minibinders,
and antibodies against chosen targets, turning computational binder design into
a rapidly expanding area of drug discovery. Multiple architectural families and
design workflows coexist, each built on different choices for evolutionary
inputs and three-dimensional structure generation, with distinct strengths and
limitations. On well-characterized targets with experimental structures,
multiple approaches routinely yield nanomolar in vitro binders from modest
synthesis budgets. Such target engagement is only the opening step; none of
these architectures solves the harder problem of advancing a hit into a viable
drug candidate. Comparing methods and ranking initial hits also exposes shared
bottlenecks, since published hit rates depend heavily on assay setup and target
curation, structural confidence filters vary sharply between targets, and
quantitative prediction of protein–protein binding affinity is still unsolved.
For now, the prospect that AI-driven binder design will accelerate the discovery
of new therapeutics rests more on early promise than on formal demonstration.

Closing the gap between an in vitro binder and a therapeutic requires expanding
how the design problem is framed as well as how candidates and methods are
tested. Most successful campaigns start from static experimental structures and
optimize for binding geometry alone, leaving flexible or uncharacterized targets
out of reach; biological function, developability, and immunogenicity are
deferred to downstream screening. Progress toward viable leads will depend on
reliable affinity prediction, models that incorporate conformational dynamics
alongside drug-like properties, and openly shared architectures tested in
blinded, multi-target prospective benchmarks to establish which methods
genuinely generalize. Beyond single-model de novo generation, combining
complementary workflows or building on natural sequences selected by evolution
offers practical starting points for lead optimization. Integrating
computational design with experimental protein engineering will ultimately
determine how far AI-driven binder design fulfills its translational promise.

## References

All inline citations use verified Pandoc keys resolving to the repository BibTeX
catalog for compilation into numbered Vancouver-style references upon manuscript
submission.
