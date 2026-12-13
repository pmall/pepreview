# AI-Driven Design of Protein-Based Binders: Architectural Landscape and Experimental Reality

*Draft Review Manuscript prepared for PLOS Computational Biology. Authors,
affiliations, and required journal statements to be finalized prior to
submission.*

## Introduction

Protein-based binders form a major class of modern therapeutics, spanning linear
and macrocyclic peptides, compact de novo proteins (minibinders), and antibody
formats such as nanobodies (VHHs), single-chain variable fragments (scFvs), and
monoclonal antibodies (mAbs). By engaging broad, often shallow surfaces with
high selectivity, they address biological targets that lack the deep binding
pockets typically required by small-molecule drugs, including many
protein–protein interactions and cell-surface receptors. Expanding this
therapeutic repertoire to new targets and smaller, more modular formats requires
direct, generalizable routes to binder discovery. Conventional workflows rely on
screening vast random display libraries or animal immunization, empirical
processes that must be repeated from scratch for each target and are constrained
by selection bias, experimental throughput, and immunogenicity.

Recent breakthroughs in artificial intelligence have opened a computational
alternative by bringing protein structure prediction to near-experimental
accuracy. AlphaFold2 marked this turning point at CASP14, using coevolutionary
signals in multiple sequence alignments (MSAs) to predict single-chain folds to
a median Cα root-mean-square deviation (RMSD) of 0.96 Å at 95% residue coverage
[@alphafold2]. AlphaFold3 and open MSA-based co-folding models such as
RoseTTAFold3, Boltz, and Protenix extended structure prediction to multi-chain
protein complexes as well as nucleic acids and small molecules \[@alphafold3;
@rosettafold3; @boltz1; @protenix_v1\]. A parallel lineage rooted in protein
language models (PLMs), including ESMFold, ESMFold2, and the hybrid architecture
Chai-1, has further broadened the folding landscape [@esm2; @esmc; @chai1].

Adapting these architectures to de novo binder design reverses the task, turning
structure predictors into generative workflows that explore the combinatorial
space of $20^L$ possible sequences for a chain of length *L* to propose
complementary partners against a target protein [@rfdiffusion; @boltzgen].
Paired with computational filtering prior to wet-lab validation, these pipelines
now narrow experimental testing from thousands or millions of variants \[@chai2;
@rfantibody\] to tens of synthesized designs per target \[@chai2; @rfpeptides;
@boltzgen; @protenix_v2\].

This review surveys the mechanistic landscape of de novo binder design from a
drug-discovery and protein-engineering perspective. We first examine the main
architectural approaches inside co-folding models and trace how they shape
distinct binder-design workflows. We then assess why structural confidence
filters and published wet-lab hit rates offer an incomplete guide to selecting
candidates or comparing methods. The final section addresses the technical and
translational challenges that still separate an in vitro binding hit from a
viable drug lead, including quantitative affinity prediction, flexible or
uncharacterized targets, developability, and prospective validation.

## 1. Protein Folding and Co-folding Architectures

Most contemporary protein folding models predict a three-dimensional structure
from an amino-acid sequence through a two-stage architecture (Fig 1). Given
evolutionary context for the input sequence, a reasoning trunk infers which
residues sit close together in space, and a coordinate module translates those
geometric relationships into explicit atomic positions. Extending the same
architecture to multiple interacting chains yields biomolecular co-folding,
providing the foundation for the binder-design workflows in Section 2.

![Fig 1. Two-stage folding architecture.](fig1_cofolding_architecture.svg)

**Fig 1. Two-stage folding architecture.** Left: evolutionary context enters the
folding trunk either as a query multiple sequence alignment (MSA), where
correlated mutations among aligned homologs mark proximal positions, or as
contextual self-attention embeddings computed from a single sequence by a
protein language model (PLM). Center: Stage 1 builds a 1D per-residue strip and
a 2D residue-pair contact grid, reading out a binned distance probability
distribution (distogram) for each pair. Right: Stage 2 converts those
representations into 3D coordinates via single-pass placement of rigid
triangular backbone frames (IPA) or multi-step denoising of an individual atom
cloud (all-atom diffusion).

### Evolutionary inputs: multiple sequence alignments and protein language models

Protein folding models draw on a foundational principle of structural biology:
residues in physical contact inside a folded protein experience coupled
selective pressure, leaving correlated mutation patterns among homologous
sequences [@alphafold2]. Contemporary architectures supply this evolutionary
context to the folding trunk in two main forms, either observed directly from
sequence databases or learned into the parameters of a pre-trained network.

The classical approach searches large sequence databases at inference time to
assemble a multiple sequence alignment (MSA) of natural homologs, a strategy
used by AlphaFold2, AlphaFold3, RoseTTAFold3, Boltz, and Protenix \[@alphafold2;
@alphafold3; @rosettafold3; @boltz1; @protenix_v1\]. An MSA provides empirical
residue frequencies and coevolutionary couplings directly from observed
sequences, delivering high accuracy for well-sampled natural protein families.
Its limits appear when natural homologs are scarce: both AlphaFold2 and
AlphaFold3 show their weakest accuracy on shallow alignments and single-sequence
inputs [@alphafold2; @alphafold3]. Searching an external sequence database is
also a discrete, non-differentiable step, so errors measured on a predicted
structure cannot flow backward through the lookup to adjust an input sequence.

A second approach replaces database search with a protein language model (PLM),
a transformer network pre-trained on billions of natural sequences to predict
masked amino acids from their surrounding sequence context. Learning to
reconstruct masked residues forces the network to internalize evolutionary
constraints and implicit structural statistics into its weights. Given only the
query sequence, a PLM outputs contextual per-residue representations that serve
as a learned substitute for an alignment. Early single-sequence systems such as
ESM-2 and ESMFold proved that folding without MSAs or templates is feasible,
though they initially lagged MSA-based AlphaFold2 in accuracy [@esm2]. Scaling
the language model has largely closed that gap even on protein complexes: ESMC,
trained on roughly 2.8 billion sequences, drives ESMFold2 to match MSA-enabled
AlphaFold3 on antibody–antigen complexes purely from single sequences, a parity
corroborated by independent AtlasFold benchmarks [@esmc; @atlasfold]. Operating
natively on single sequences through a differentiable network also allows errors
computed from the folding trunk to flow backward through the PLM and adjust the
input sequence directly [@esmc].

Hybrid architectures combine observed and learned evolutionary inputs within one
model. Chai-1 pairs an MSA track with a PLM track that can run independently or
jointly, matching its own MSA-enabled performance on antibody–protein interfaces
in single-sequence mode where paired cross-chain coevolution is weak [@chai1].
ESMFold2 similarly retains an optional MSA encoder alongside its PLM trunk
[@esmc], showing that database alignments and learned priors can complement one
another depending on sequence depth.

### Stage 1: reasoning trunks, distograms, and co-folding

Stage 1 analyzes the input sequence together with its evolutionary context to
build two internal descriptions needed for folding: a per-residue profile
capturing each amino acid's local environment, and a pairwise map recording how
every pair of positions relates in space (Fig 1). Depending on the model, this
reasoning trunk is implemented as the Evoformer in AlphaFold2 [@alphafold2], the
simplified Pairformer in AlphaFold3, RoseTTAFold3, Boltz, Chai-1, and Protenix
[@alphafold3; @rosettafold3; @boltz1; @chai1; @protenix_v1], or the recurrent
folding trunk in ESMFold and ESMFold2 [@esm2; @esmc]. From the pairwise map, the
network outputs a distogram, giving a probability distribution over physical
distances for every residue pair. Every step in the trunk is differentiable and
executes in a single forward pass [@boltz1], so errors measured against a target
distogram can flow backward directly through the trunk [@alphafold2]. In binder
design, this lets optimization algorithms adjust a sequence toward desired
interchain contacts in one pass without running an expensive 3D coordinate
sampler at every step [@boltzdesign1; @esmc].

Extending this pipeline from folding a single chain to co-folding a multi-chain
protein complex requires no architectural change to the trunk. Supplying
multiple interacting chains fills the same pairwise map with both intrachain and
interchain residue pairs, allowing the network to infer binding interfaces
alongside individual folds [@alphafold3].

### Stage 2: constructing 3D coordinates

A pairwise distance map still does not define atomic positions in
three-dimensional space. Stage 2 translates the trunk's per-residue and pairwise
representations into 3D coordinates through three main formalisms. Single-pass
regression, introduced in AlphaFold2's Invariant Point Attention (IPA) structure
module and adopted in ESMFold, models each amino acid as a rigid triangular
frame and arranges them into a folded backbone in one deterministic pass
[@alphafold2; @esm2]. This formulation delivers fast prediction, clean local
peptide geometry, and an unbroken differentiable path allowing errors on
predicted 3D coordinates to flow straight back to the sequence, a property later
exploited for gradient-based binder optimization [@alphafold2; @bindcraft].
Rigid frames are defined strictly for the 20 canonical amino acids, so IPA-based
models cannot be extended directly to modified or cyclized peptides, nor to
complexes containing non-protein partners such as nucleic acids or small
molecules.

To represent both proteins and non-protein partners within a single coordinate
module, AlphaFold3 replaced rigid frames with all-atom diffusion [@alphafold3],
a strategy adopted by RoseTTAFold3, Boltz, Chai-1, Protenix, and ESMFold2
[@rosettafold3; @boltz1; @chai1; @protenix_v1; @esmc]. Instead of placing
pre-built amino-acid frames, the module starts from a random cloud of individual
atoms and nudges every atom into its final 3D coordinates step by step
[@alphafold3]. Stochastic denoising draws a distribution of plausible structures
over multiple random seeds and relies on an internal confidence head to pick a
top prediction [@alphafold3]. This approach carries two main limitations. First,
iterative denoising typically requires hundreds to roughly 1,000 steps per
structure [@frameflow], making sampling slow and backpropagating coordinate
errors through the full denoising chain computationally impractical
[@boltzdesign1]. Second, allowing atoms to move without rigid residue templates
introduces physical-validity errors, including steric clashes and chirality
inversions documented on the PoseBusters benchmark [@posebusters; @alphafold3].
Current models address stereochemistry either at inference time through explicit
steering potentials during denoising, as in Boltz-1x [@boltz1], or during
training by encoding stereochemical geometry directly, as in RoseTTAFold3
[@rosettafold3].

Flow matching has recently emerged to ease diffusion's sampling cost by
recasting coordinate generation as an ordinary differential equation (ODE) that
follows straighter trajectories from the initial atom cloud to the folded
structure in far fewer steps. Introduced on protein monomers by FrameFlow
[@frameflow], this formalism has been extended to target-conditioned protein
complexes and D-peptides in models such as PPIFlow, OriginFlow, and D-Flow
[@ppiflow; @originflow; @dflow]. Reducing coordinate generation to a handful of
deterministic ODE steps can also make backpropagating coordinate errors through
all-atom structures tractable again [@pxdesign].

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

## 2. Design Workflows: Turning Predictors into Binder Generators

A structure predictor evaluates only one candidate sequence at a time, making
blind search over sequence space impossible. Current design pipelines therefore
repurpose co-folding models through three main routes conditioned on a target
structure (Fig 2). The first sketches a complementary three-dimensional binder
shape against the target and then uses a separate sequence-design model to pick
amino acids that fold into that shape (inverse folding). The second trains one
unified network to generate atomic coordinates and amino-acid identities
simultaneously. The third keeps a trained structure predictor frozen and
iteratively adjusts an initially random binder sequence until the predicted
complex scores as tightly folded and bound (gradient-based optimization). All
three routes feed into refolding-based filtering to score and select candidates
for wet-lab testing, as summarized in Table 1.

![Fig 2. Three de novo binder-design workflows.](fig2_design_workflows.svg)

**Fig 2. Three de novo binder-design workflows.** Conditioned on a target
structure, current design pipelines generate a bound binder structure and
sequence through three routes: (1) generate-and-filter pipelines denoise an
unlabeled three-dimensional binder before assigning its sequence via inverse
folding; (2) unified all-atom co-design models generate atomic coordinates and
amino-acid sequence together in one network; and (3) gradient-based optimization
updates a relaxed *L* × 20 sequence matrix by backpropagating a design loss
through a frozen structure predictor. All three workflows feed into candidate
filtering and wet-lab assays.

**Table 1. Representative Co-folding and Binder-Design Systems.**

| System                                                                             | Input trunk                                                 | Coordinate formalism                                    | Design workflow                                                                                            | Modalities                                                           | Openness                                    |
| ---------------------------------------------------------------------------------- | ----------------------------------------------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ------------------------------------------- |
| RFdiffusion + ProteinMPNN [@rfdiffusion; @proteinmpnn]                             | MSA (RoseTTAFold fine-tuned)                                | SE(3) frame diffusion                                   | Generate-and-filter (backbone diffusion, inverse folding, AF2 filter)                                      | Minibinders, protein scaffolds                                       | Open code and weights                       |
| RFdiffusion3 + LigandMPNN [@rfdiffusion3; @ligandmpnn]                             | Pre-trained 2-layer Pairformer (no RF predictor init)       | All-atom U-Net diffusion (100 steps)                    | Generate-and-filter (all-atom diffusion, inverse folding; AlphaDesign [@alphadesign] alternative)          | Minibinders, enzymes, ligand binders                                 | Published architecture                      |
| RFantibody [@rfantibody]                                                           | MSA (RoseTTAFold fine-tuned)                                | SE(3) frame diffusion                                   | Generate-and-filter (epitope-conditioned CDR diffusion, ProteinMPNN)                                       | VHHs, scFvs, mAbs                                                    | Published architecture                      |
| RFpeptides [@rfpeptides]                                                           | MSA (RFdiffusion with cyclic positional offset)             | SE(3) frame diffusion                                   | Generate-and-filter (cyclic diffusion, ProteinMPNN, AfCycDesign filter)                                    | Macrocyclic peptides                                                 | Published architecture                      |
| PPIFlow [@ppiflow]                                                                 | Structure-conditioned flow network                          | ODE flow matching                                       | Generate-and-filter (flow-matching generation, inverse folding)                                            | Protein–protein binders                                              | Published architecture                      |
| PXDesign-d / PXDesign-h [@pxdesign]                                                | MSA (Protenix Pairformer)                                   | DiT Cartesian diffusion (d) / 2-step ODE (h)            | Generate-and-filter (d) or end-to-end backpropagation (h)                                                  | Minibinders                                                          | Open Protenix platform                      |
| Protenix-v2 [@protenix_v2]                                                         | MSA (Pairformer)                                            | All-atom diffusion                                      | Generate-and-filter (diffusion generation, confidence ranking)                                             | Minibinders, VHHs, Fv, mAbs                                          | Open Protenix platform                      |
| BoltzGen [@boltzgen]                                                               | MSA (Pairformer)                                            | All-atom diffusion                                      | Unified joint prediction and design with Boltz-2 refolding filter                                          | Minibinders, peptides, VHHs (excludes full mAbs)                     | Open weights, training code, and data (MIT) |
| BoltzProt-1 [@boltzprot1]                                                          | MSA (Pairformer)                                            | All-atom diffusion                                      | Refined BoltzGen generator ranked by BoltzPPI binding classifier                                           | VHHs, protein binders                                                | Commercial API only (weights closed)        |
| BindCraft / AfCycDesign [@bindcraft; @afcycdesign]                                 | MSA trunk (AF2 / AF2-Multimer, single-seq binder)           | Single-pass IPA regression                              | Full-network backpropagation (BindCraft adds ProteinMPNN surface redesign; AfCycDesign adds cyclic offset) | Minibinders (BindCraft); macrocycles (AfCycDesign)                   | Open code (ColabDesign / AF2 weights)       |
| BoltzDesign1 / RFOptimization [@boltzdesign1; @rfoptimization]                     | MSA (Boltz-1 or RF3 Pairformer)                             | Diffusion bypassed (distogram and confidence gradients) | Continuous sequence relaxation (BoltzDesign1) or discrete mutation search (RFOptimization)                 | Minibinders, cyclic peptides, ligand binders                         | Open code on MIT/BSD predictor weights      |
| Germinal / mBER [@germinal; @mber]                                                 | MSA trunk (AF2-Multimer) + IgLM or ESM-2 prior              | Single-pass IPA regression                              | Backpropagation regularized by live IgLM (Germinal) or static ESM-2 (mBER) priors                          | scFvs and VHHs (Germinal); VHHs (OpenGerminal [@opengerminal]; mBER) | Open code (OpenGerminal Apache-2.0)         |
| ESMC / ESMFold2 [@esmc]                                                            | PLM trunk (6B ESMC, optional MSA)                           | Sliding-window atom-attention diffusion                 | Native single-sequence backpropagation through PLM and folding trunk distogram                             | Minibinders, scFvs                                                   | Biohub / EvolutionaryScale release          |
| AlphaProteo / Chai-2 / Latent-X1 & X2 [@alphaproteo; @chai2; @latentx1; @latentx2] | Undisclosed (Chai-2 folding module resembles hybrid Chai-1) | Undisclosed generative architectures                    | Published wet-lab campaigns with confidence and self-consistency filtering                                 | Minibinders, macrocycles, VHHs, scFvs                                | Undisclosed generative architectures        |

### Structure generation with inverse folding

The most widely adopted binder-design pipeline decouples geometry generation
from sequence assignment, operating without backpropagation during design.
RFdiffusion popularized this generate-and-filter workflow by fine-tuning
RoseTTAFold predictor weights to denoise three-dimensional residue frames
against a fixed target protein, relying on RoseTTAFold's coordinate track to
condition on its structure [@rfdiffusion]. Because the model outputs only a
sequence-free backbone, an inverse-folding network such as ProteinMPNN next
assigns compatible amino-acid sequences to the generated geometry
[@proteinmpnn]. Candidates are then refolded in complex with the target using
AlphaFold-Multimer or chain-break-adapted AlphaFold2 and triaged on confidence
and self-consistency thresholds [@rfdiffusion]. AlphaProteo illustrates typical
cutoffs by requiring an interchain predicted aligned error (iPAE) below 10 Å, a
binder-aligned RMSD below 1 Å, and a per-residue confidence (pLDDT) above 80
[@alphaproteo]. Clearing these computational filters does not guarantee wet-lab
success. As the ProteinMPNN authors noted, high native sequence recovery on
offline fixed-backbone benchmarks does not necessarily predict whether a
designed sequence will fold accurately [@proteinmpnn]. Likewise, the in silico
success rates frequently quoted for backbone generators measure self-consistency
with a refolding predictor, not experimental target engagement [@rfdiffusion].

Targeted architectural modifications extend this decoupled workflow to new
modalities and scales. RFdiffusion3 moved away from fine-tuning a RoseTTAFold
predictor altogether, instead pre-training a compact 168-million-parameter
all-atom transformer U-Net modeled on AlphaFold3's diffusion module using PDB
structures and AlphaFold2-predicted models [@rfdiffusion3]. By trimming its
Pairformer trunk from 48 to 2 layers and sampling in 100 steps, RFdiffusion3
runs roughly an order of magnitude faster than earlier releases and pairs with
LigandMPNN in place of ProteinMPNN whenever non-protein atoms such as ligands,
nucleic acids, or metal ions are present [@rfdiffusion3; @ligandmpnn]. For
specialized topologies like head-to-tail macrocycles, RFpeptides adds a cyclic
relative positional encoding to RFdiffusion and RoseTTAFold2 [@rfpeptides].
After inverse folding and filtering with cyclic AlphaFold2 (AfCycDesign)
[@afcycdesign], RFpeptides yielded binders against all four targets from fewer
than 20 synthesized peptides per target, supported by experimental crystal
structures [@rfpeptides]. Related variants in Table 1 explore alternative
inverse-folding architectures in AlphaDesign [@alphadesign], adapt backbone
generation for antibody loops in RFantibody [@rfantibody], replace frame
representations with Cartesian diffusion transformers in PXDesign-d [@pxdesign],
or adopt ODE flow matching for backbone generation in PPIFlow [@ppiflow].

### Unified prediction-and-design all-atom models

A second workflow eliminates the handoff between geometry generators and
inverse-folding models by training a single all-atom diffusion network jointly
for structure prediction and de novo sequence–structure generation. BoltzGen
exemplifies this unified approach under a fully reproducible MIT release
providing model weights, training code, and datasets [@boltzgen]. Conditioned on
a target, BoltzGen simultaneously generates atomic coordinates and amino-acid
identities for masked binder chains, covering peptides, minibinders, and
nanobodies, though full-antibody design was not demonstrated [@boltzgen]. It
matches the structure-prediction accuracy of Boltz-2 on the same benchmark test
set, yet its design pipeline relies on Boltz-2 to refold and filter generated
candidates [@boltzgen]. Commercial systems such as Chai-2 and Latent-X may use
related co-design strategies internally, but their generative architectures
remain undisclosed [@chai2; @latentx1; @latentx2]. BoltzGen therefore stands as
the clearest open representative of this class, while its successor BoltzProt-1
is offered through a commercial API [@boltzprot1].

Joint all-atom training also exposes how generative diffusion models memorize
biases in the Protein Data Bank. The BoltzGen authors documented that at
designed binder lengths between 73 and 76 residues, structural diversity
collapses as the model overwhelmingly samples ubiquitin, an artifact traced to
more than 900 ubiquitin entries in the PDB [@boltzgen]. More broadly, the
authors caution that even unified all-atom design is neither "zero-shot" nor
"plug-and-play" in practice, recommending manual inspection and iterative reruns
over unexamined automated selection [@boltzgen].

### Gradient-based sequence optimization

The third workflow turns a frozen structure predictor into a generator via
gradient descent, often termed hallucination or model inversion. Because
discrete residue identities cannot be differentiated, the binder sequence is
relaxed into a continuous probability distribution over the 20 amino acids at
each of *L* positions, represented as an *L* × 20 weight matrix. At each
optimization step, this soft sequence is passed alongside the target through the
differentiable predictor to compute a design loss favoring confident folding and
tight interchain contacts. Gradients of that loss flow backward through the
network to update the sequence weights, nudging each position toward amino acids
that improve the predicted complex. To obtain a discrete sequence, a
temperature-annealing schedule gradually sharpens these distributions over
iterations until each position commits to a one-hot residue, a strategy
popularized by ColabDesign [@colabdesign].

When the predictor uses a single-pass IPA regression module, gradients propagate
cleanly from predicted three-dimensional coordinates and confidence heads back
to the input sequence [@alphafold2]. BindCraft exploits this full-network
differentiability in AlphaFold-Multimer, cycling randomly among its five
independently trained models between iterations to curb overfitting
[@bindcraft]. It sharpens the binder sequence over four stages, annealing
continuous amino-acid weights into discrete residues with a straight-through
step that sends one-hot sequences forward and continuous gradients backward,
before a final mutation-refinement step [@bindcraft]. A ProteinMPNN variant then
redesigns non-interface residues to improve stability and solubility
[@bindcraft]. A notable mechanistic feature of BindCraft is that it repredicts
the target structure at every optimization step, permitting induced-fit
rearrangements ranging from 0.5 to 5.5 Å Cα RMSD [@bindcraft]. For cyclic
peptides, AfCycDesign applies a cyclic relative positional offset to
AlphaFold2's peptide chain while keeping the target linear, yielding eight
monomer crystal structures within 1.0 Å of design, though its MDM2 and Keap1
binders relied on motif grafting rather than de novo hallucination
[@afcycdesign]. However, both BindCraft and AfCycDesign rely on MSA-trained
AlphaFold2 models for invented binder chains that lack evolutionary alignments,
forcing optimization into the predictor's weakest, MSA-free regime
\[@alphafold2; @bindcraft; @afcycdesign\].

Adapting gradient optimization to diffusion-based co-folders requires
circumventing the cost of differentiating through hundreds of denoising steps
[@boltzdesign1]. Two solutions have proved effective. The first computes
gradients exclusively from the differentiable trunk's distogram and confidence
heads while placing a stop-gradient on the diffusion module to block
backpropagation through iterative denoising. BoltzDesign1 applies this strategy
to Boltz-1's 64-bin Pairformer distogram, optimizing the pairwise distance
distribution from which diffusion samples; on 212 BindCraft binders, Pairformer
contacts recovered reference interface contacts on 76% of designs
[@boltzdesign1]. ESMFold2 applies the same distogram-gradient strategy through
its native single-sequence PLM trunk, invoking the diffusion and confidence
modules only at the end to score interface predicted TM-score (ipTM) [@esmc].
The second solution preserves coordinate-level backpropagation by replacing
iterative diffusion with a few-step deterministic decoder. Built on the open
AlphaFold3-style predictor Protenix, PXDesign-h substitutes a differentiable
two-step ODE sampler for its 200-step diffusion module and optimizes against
five ensemble models resampled at each step [@pxdesign].

Optimizing a sequence solely for high predicted confidence can produce unnatural
amino-acid compositions that exploit a single predictor's blind spots rather
than genuinely folding and binding. To prevent such adversarial designs, recent
gradient methods add language-model priors or restrict search to discrete
mutations. Native PLM trunks such as ESMC guide designed sequences toward
natural protein statistics during backpropagation [@esmc]. For MSA-based
predictors, external language models can provide a similar guardrail: Germinal
combines live gradients from an antibody language model (IgLM) and
AlphaFold-Multimer [@germinal], whereas mBER incorporates fixed sequence
preferences from ESM-2 [@mber]. Taking a complementary route, RFOptimization
avoids continuous sequence relaxation altogether [@rfoptimization]. It keeps
sequences strictly discrete, using RoseTTAFold3 gradients only to propose
single-point mutations that are accepted or rejected iteratively. To curb
predictor-specific overfitting, it interleaves Boltz refolding with LigandMPNN
resampling while holding out AlphaFold3 as an independent check
[@rfoptimization].

## 3. Candidate Selection and Experimental Evidence

### Candidate selection and filtering limits

Evaluating a structure predictor against an experimentally solved reference
relies on external geometric metrics such as DockQ interface scores [@dockq] and
atomic RMSD [@kabsch]. De novo binders have no experimental structure before
synthesis, so every design workflow depends on internal self-consistency checks
and model-estimated confidence scores to select candidates for wet-lab testing.
Standard filters pair self-consistency RMSD between generated and refolded
coordinates with pLDDT [@alphafold2], ipTM, and iPAE [@alphafold_multimer].
Recent pipelines also adopt ipSAE, which restricts ipTM to interchain residue
pairs below a PAE threshold so disordered tails or chain trimming do not dilute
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
related failure mode for antibodies: a predictor can model the CDR-H3 binding
loop accurately and still dock the antibody at the wrong site, with per-sample
confidence scores failing to separate near-native poses from misdocked decoys
[@foldbench].

Second, confidence filters enrich active pools on unseen de novo designs
[@mber], but their accuracy in predicting wet-lab binding varies sharply from
target to target. Overath et al. quantified this spread by re-scoring 3,766
experimentally tested designs against 15 targets from six campaigns through a
uniform pipeline [@overath_meta]. They evaluated each filter using average
precision, a ranking metric from 0 to 1 that summarizes precision over all score
cutoffs and reaches 1.0 only when every true binder outranks every nonbinder
[@overath_meta]. AlphaFold3 ipSAE performed best overall with a median average
precision of 0.54, yet per-target values ranged from roughly 0.1 on IL10Ra and a
peptide-MHC complex to 1.0 on LTK [@overath_meta]. Both extremes occurred on
targets with only two or three true binders, where moving a single molecule
shifts the score dramatically, alongside differences in source assays and older
design models [@overath_meta]. Consistent with this target dependence, many
experimental nonbinders in the Germinal antibody campaign cleared the same ipSAE
cutoff as validated binders [@germinal], and PXDesign found that Protenix and
AlphaFold2 filters selected largely different subsets of true positives with no
universal threshold [@pxdesign]. This spread reflects both overfitting to common
interface motifs in structural training sets and genuine biophysical differences
between protein surfaces.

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
instead of genuinely novel de novo solutions.

### Reading wet-lab campaigns critically

Recent experimental campaigns spanning minibinders, nanobodies, antibodies, and
macrocyclic peptides have shown that computational de novo design can recover
nanomolar and occasionally picomolar binders from modest synthesis budgets.
Table 2 summarizes representative studies by modality alongside their target
scope, testing budgets, hit criteria, and main caveats. No two campaigns share a
target panel, assay format, or positivity threshold, so headline hit rates act
as context-dependent demonstrations instead of direct head-to-head rankings.

**Table 2. Representative Wet-Lab De Novo Binder Campaigns and Assay Context.**

| System                                                     | Target scope and selection                                                            | Designs tested per target                          | Assay and hit criterion                                                                                                                                | Key caveats                                                                                                               |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| **Minibinders**                                            |                                                                                       |                                                    |                                                                                                                                                        |                                                                                                                           |
| RFdiffusion [@rfdiffusion]                                 | 5 author-selected targets                                                             | 95/target (475 pooled)                             | Single-point BLI at 10 µM ≥ 50% positive control; 19% pooled, best 28 nM (influenza HA)                                                                | Single assay; AlphaProteo yeast-display re-test recovered lower rates at 10–20× lower target concentration [@alphaproteo] |
| AlphaProteo [@alphaproteo]                                 | 8 author-selected targets                                                             | 54–172/target                                      | Yeast-display flow cytometry > 0.2 (1.3 for IL-17A); 9–88% on 7 targets, 0/54 TNFα, best 82 pM (IL-7Rα)                                                | Undisclosed generative architecture; single display format for hit calls                                                  |
| BindCraft [@bindcraft]                                     | 12 author-selected targets                                                            | 6–53/target                                        | SPR binding observed (no numeric cutoff); 10–100% (mean 46.3%), best < 1 nM (PD-1), 5 nM (CbAgo)                                                       | PD-1 sub-nM hit measured as bivalent Fc fusion (avidity); single assay format                                             |
| PXDesign (PXDesign-d) [@pxdesign]                          | 6 author-selected targets                                                             | 10–17/target                                       | BLI > 0.06 nm at 1 µM then $K_D$ < 1,000 nM; 20–73% on 5 targets, 0/16 TNFα                                                                            | Expression attrition shifts rates (PD-L1: 72.7% tested vs. 47.1% sent); wet-lab tested diffusion mode only                |
| ESMFold2 campaign [@esmc]                                  | 5 author-selected targets (minibinders and scFvs)                                     | 84/cohort                                          | BLI stringent (0.25–0.4 nm) and inclusive (> 0.1 nm); mean 70.0% minibinders (best 68 pM), 21.0% scFvs                                                 | Author-selected targets; best-hit target not stated in text                                                               |
| **Nanobodies and antibodies**                              |                                                                                       |                                                    |                                                                                                                                                        |                                                                                                                           |
| RFantibody [@rfantibody]                                   | 4 targets (yeast display); 3 targets (SPR)                                            | 9,000/target (display); 95/target (SPR)            | Yeast display or single-concentration SPR; 0–2% confirmed hit rate, best 78 nM (HA), 1.4 µM (RSV site III)                                             | Authors note library screening remains necessary given current success rates                                              |
| BoltzGen / BoltzProt-1 [@boltzgen; @boltzprot1]            | 9 novel targets (\<30% PDB identity, BoltzGen); 10 low-homology targets (BoltzProt-1) | 15/target                                          | BoltzGen: sensorgram or ≥ 300% control (6/9 targets, best 6.1 nM VHH); BoltzProt-1: flipped orientation + vendor confirmation (8.0% vs. 3.3% BoltzGen) | BoltzProt-1 separates orthogonal confirmation from screening hits and is API-only (weights closed)                        |
| Chai-2 [@chai2]                                            | 52 novel targets (scFv/VHH); 5 targets (minibinders)                                  | ≤ 20/target/format (Ab); 20–25 (minibinders)       | BLI > 0.1 nm and > 300% background; 16% combined Ab (26/52 targets), 68% minibinders (best 18.3 pM)                                                    | Undisclosed generative architecture; avidity flagged on EFNA5 scFv and 4/10 minibinder affinities                         |
| Protenix-v2 [@protenix_v2]                                 | Novelty-filtered soluble panel + 4 GPCRs                                              | 16–30/target (GPCRs); figure-only (soluble)        | BLI > background + 0.05 nm; binders on all soluble targets (2–48%), GPCR VHH-Fc 16–88%, mAb 0–50%                                                      | Manually chosen in-stock targets and epitopes; bivalent VHH-Fc avidity (including 112 pM GPRC5D)                          |
| Germinal / mBER [@germinal; @mber]                         | 4 VHH + 2 scFv targets (Germinal); 145 of 436 targets, random hotspots (mBER)         | 43–101 ordered (Germinal); 1,153,241 pooled (mBER) | Germinal: split-luciferase + BLI (or SPR + BLI for Fab, best 170 nM VHH); mBER: phage enrichment (median ~0.4%, up to 38% ipTM-filtered)               | Germinal VHH rates use BLI sub-denominators; mBER reports phage enrichment without affinity quantification                |
| **Macrocyclic peptides**                                   |                                                                                       |                                                    |                                                                                                                                                        |                                                                                                                           |
| RFpeptides [@rfpeptides]                                   | 4 author-selected targets                                                             | 6–14 tested (of 11–27 selected)                    | SPR single-cycle kinetics at 100 µM (no numeric cutoff); 2–4 hits/target, best 6 nM (GABARAP), crystal structures                                      | Synthesis attrition (14/27 MCL-1, 11/26 RbtA tested); single assay format                                                 |
| Latent-X1 / Latent-X2 (macrocycles) [@latentx1; @latentx2] | 3 targets, 2 RFpeptides-matched (X1); 2 targets (X2)                                  | 11–17 of 30 submitted (X1); 10/target (X2)         | SPR measurable signal (X1: 91–100%, best 5.35 µM); BLI > 0.1 nm and kinetics (X2: 9/10 PHD2, 8/10 K-Ras G12D, best 1.54 nM)                            | Undisclosed architecture; synthesis attrition in X1; single assay format                                                  |

Experimental protocols explain much of the apparent spread in published hit
rates and affinities (Table 2). Hit definitions vary widely, and quoted yields
reflect primary or confirmed in vitro binding, not lead-stage viability. Several
studies call binders from a single permissive screen, such as qualitative
surface plasmon resonance (SPR) signals without a numeric cutoff \[@bindcraft;
@rfpeptides; @latentx1\] or small biolayer interferometry (BLI) shifts near
background [@protenix_v2; @pxdesign; @chai2]. Requiring orthogonal confirmation
in a second assay lowers validated counts substantially. For example,
BoltzProt-1 separates initial screening hits from binders verified by reversing
sensor orientation and re-testing at an external vendor [@boltzprot1], and
Germinal checked its antigen-binding fragment (Fab) hits with both SPR and BLI
[@germinal]. Apparent affinities are also inflated by multivalent avidity when
binders are assayed as dimeric Fc fusions or on dense sensor surfaces, a caveat
flagged on picomolar and sub-nanomolar hits in Protenix-v2, BindCraft, and
Chai-2 [@protenix_v2; @bindcraft; @chai2]. Denominator choices matter just as
much: excluding constructs that fail chemical synthesis or protein expression
raises reported yields sharply in cyclic-peptide campaigns \[@rfpeptides;
@latentx1\] and protein screens alike [@pxdesign]. Even identical molecules
shift when re-tested under different laboratory protocols. AlphaProteo's
yeast-display re-test of RFdiffusion's full published panels at 10- to 20-fold
lower target concentrations cut hit rates roughly in half on IL-7Rα and to zero
on TrkA [@alphaproteo; @rfdiffusion], and Latent-X1 measured RFpeptides' two top
macrocycles 4.4- to 5-fold weaker in its own SPR assay [@latentx1; @rfpeptides].

Target and epitope curation introduce an equally large swing. Most campaigns
test small panels of author-selected targets and epitopes, yet binding
difficulty varies sharply even on a single protein: two epitopes on AMBP in
Protenix-v2 yielded 4% and 48% hit rates [@protenix_v2]. On randomly sampled
exposed hotspots in mBER's million-scale VHH screen, median per-design hit rates
dropped to roughly 0.4%, two orders of magnitude below curated small-panel
reports, even though its best individual sites reached 38% after ipTM filtering
[@mber]. With assay choices and target selection shaping outcomes so strongly,
wet-lab claims from commercial platforms whose architectures, weights, and
filtering pipelines are withheld cannot be independently audited
[@bender_perspective]. This applies to AlphaProteo, Chai-2, Latent-X1 and
Latent-X2, and API-only BoltzProt-1 \[@alphaproteo; @chai2; @latentx1;
@latentx2; @boltzprot1\], as well as unpublished models such as IsoDDE known
only from third-party scaling plots [@opendde]. Even under standardized assays
and open benchmarks, primary hit rate would still be an incomplete criterion in
drug discovery. Once a workflow delivers confirmed binders within manageable
testing budgets, raising average hit rates brings diminishing returns. Campaign
success turns on finding at least one candidate suited for lead optimization,
making it more practical to combine complementary pipelines that recover
distinct sets of true binders [@pxdesign] than to rely on a single headline
rate.

## 4. From In Vitro Binding Hits to Drug Leads

### The translational gap

Nearly every de novo binder-design study frames its work around therapeutic
discovery, aiming to accelerate drug development, engineer species
cross-reactivity, or block clinically relevant interactions \[@boltzgen; @chai2;
@bindcraft; @latentx2; @mber\]. Reviewing a decade of artificial intelligence in
pharmaceutical research, Bender et al. draw a useful distinction between model
validation and process validation [@bender_perspective]. Model validation
measures performance on an isolated task, such as accurately predicting complex
structures or raising in vitro hit rates, whereas process validation asks
whether those outputs yield viable leads and reduce clinical failure
[@bender_perspective]. Public databases already contain more than $10^6$
bioactive small molecules compared with roughly $10^3$ marketed drugs, a
reminder that confirming target binding in a biophysical assay is only the first
step toward a peptide or protein therapeutic [@bender_perspective].

Clinical translation simultaneously demands high expression, solubility, thermal
stability, low self-association, minimal immunogenicity, suitable
pharmacokinetics, and the intended functional modulation beyond passive binding
[@bender_perspective; @latentx2]. The blinded AIntibody challenge offered a
concrete illustration of this trade-off: on its out-of-library engineering task,
30.4% of computational designs did not bind, and the highest-affinity binder in
the competition (2.9 pM) failed to elute from a hydrophobic interaction
chromatography (HIC) column, indicating poor developability [@aintibody].
Despite these requirements, nearly all open generative frameworks optimize and
filter exclusively for predicted binding geometry, leaving developability and
immunogenicity to downstream screening.

Early results from closed platforms suggest that joint optimization of binding
and drug-like properties is achievable. Latent-X2, for instance, reports de novo
macrocycles and antibodies whose developability and low-immunogenicity profiles
match or exceed approved therapeutics, including binders on 9 of 18 antibody
targets down to 26.2 pM [@latentx2]. Its architecture is withheld, so
independent researchers cannot examine how those competing objectives are
balanced [@latentx2]. Beyond co-optimizing these properties inside de novo
generators, binder discovery does not have to start solely from a blank slate.
Studying natural peptides offers a complementary source of starting points,
because evolution has already selected them to modulate biological pathways
inside living cells. For example, the majority of the viral peptide–host protein
interfaces involve targets of known disease relevance [@vinland].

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
co-folding models, such as Boltz-2's affinity head, have so far succeeded on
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
pipelines typically design directly against predicted target models, though how
reliably this works is largely untested, a caveat Germinal raised after
designing against AlphaFold3 predictions [@germinal]. In such cases, engineering
stabilized target mutants to enable experimental structure determination can
serve as a practical upstream step before launching a binder campaign. Flexible
loops and intrinsically disordered regions pose a deeper challenge because they
lack a single fixed conformation in solution, whereas PDB-trained co-folders
produce static snapshots and can hallucinate artificial secondary structure in
unstructured stretches unless mitigated during training [@alphafold3]. Recent
campaigns have begun targeting flexible extracellular loops on G protein-coupled
receptors (GPCRs) [@protenix_v2] and disordered regions of proteins such as
NPM1. On NPM1, BoltzGen observed live-cell nucleolar co-localization for 1 of 5
designed peptides, which does not confirm direct binding to the disordered
region [@boltzgen]. Overall, reliable design against dynamic or structurally
uncharacterized proteins remains an open problem.

### Blinded prospective benchmarks for de novo design

Beyond these technical challenges, the field still lacks a standardized, blinded
prospective wet-lab benchmark for target-conditioned de novo binder design.
Structure prediction matured rapidly around shared blind assessments such as
CASP and unified benchmark suites like FoldBench [@foldbench], where models are
scored under common protocols on held-out experimental structures. De novo
binder evaluation is harder to standardize because every proposed sequence must
be synthesized, expressed, and assayed physically, leaving the field dependent
on disconnected, self-selected campaigns. Independent replication of entire
campaigns is rare, with AlphaProteo's re-testing of RFdiffusion's full panels as
a notable exception [@alphaproteo; @rfdiffusion], and retrospective
meta-analyses such as Overath et al. standardize computational scoring without
removing assay heterogeneity among source studies [@overath_meta]. The AIntibody
challenge proved that unified wet-lab benchmarking involving 29 organizations is
feasible, combining uniform affinity kinetics with a five-assay developability
panel [@aintibody]. However, that benchmark was narrow in scope, testing
library-conditioned antibody optimization against the well-characterized
SARS-CoV-2 receptor-binding domain rather than target-conditioned de novo design
spanning diverse modalities [@aintibody]. Extending blinded, multi-group
prospective testing to novel targets and uncurated epitopes for peptides,
minibinders, and antibodies is the logical next step. Pairing those trials with
full reporting of ordered constructs, orthogonal binding confirmation, measured
affinities, and developability profiles will shift benchmarking from raw
screening hit rates toward outcomes that matter for lead discovery.

## Conclusions

AI-based methods now make it practical to generate workable de novo peptides,
minibinders, and antibodies computationally. This rapidly evolving landscape
spans several distinct architectural families, each built on different choices
for evolutionary inputs and three-dimensional structure generation. On
well-characterized targets with experimental structures, multiple approaches
routinely yield nanomolar in vitro binders from modest synthesis budgets.
Securing target engagement, however, is only the opening step; none of these
architectures solves the harder problem of advancing a hit into a viable drug
candidate.

For drug discovery, the decisive question is no longer which model posts the
highest primary hit rate. Published hit rates depend heavily on assay format,
avidity, and target curation, so they rarely identify a single best tool, and
finding one candidate suited for lead optimization matters far more than raising
an average screening yield. What limits practical impact today is quantitative
selection: current confidence filters cannot calculate protein–protein binding
affinity ($K_D$) reliably, and their accuracy fluctuates sharply from one target
to another. Until scoring catches up with structure generation, discovery teams
gain more from combining complementary workflows than from relying on any single
method.

Beyond candidate scoring, the gap between an in vitro binder and a therapeutic
stems from how narrowly current design problems are framed. Most successful
campaigns start from static experimental structures and optimize for binding
geometry alone, leaving flexible or uncharacterized targets out of reach and
deferring biological function, developability, and immunogenicity to downstream
screening. Progress toward viable leads will depend on bringing conformational
dynamics and drug-like properties into design, paired with openly shared
architectures and blinded, multi-target prospective benchmarks to establish
which methods genuinely generalize. In its current state, computational de novo
design is best seen as an evolving complement to experimental protein
engineering and drug development, with much of its translational promise still
ahead.

## References

All inline citations use verified Pandoc keys resolving to the repository BibTeX
catalog for compilation into numbered Vancouver-style references upon manuscript
submission.
