# AI-Driven Design of Protein-Based Binders: Architectural Landscape and Experimental Reality

*Draft Review Manuscript prepared for PLOS Computational Biology. Authors,
affiliations, and required journal statements to be finalized prior to
submission.*

## Introduction

Protein-based binders form a major class of modern therapeutics, spanning linear
and macrocyclic peptides, compact de novo proteins (minibinders), and antibody
formats such as nanobodies (VHHs), single-chain variable fragments (scFvs), and
monoclonal antibodies (mAbs). By contacting extended molecular surfaces with
high selectivity, these modalities address biological targets beyond the reach
of small-molecule drugs. Conventional discovery obtains them by screening vast
random display libraries or immunizing animals, a process that must be repeated
for each new target and offers limited control over the binding site.

Recent breakthroughs in artificial intelligence have opened a computational
alternative by bringing protein structure prediction to near-experimental
accuracy. AlphaFold2 marked this turning point at CASP14, using coevolutionary
signals in multiple sequence alignments (MSAs) to predict single-chain folds to
a median Cα root-mean-square deviation (RMSD) of 0.96 Å at 95% residue coverage
[@alphafold2]. AlphaFold3 subsequently extended this framework to complexes
containing proteins, nucleic acids, small-molecule ligands, and ions,
establishing biomolecular co-folding as a general modeling paradigm
[@alphafold3]. With reliable complex prediction in hand, the field has moved
quickly to the inverse challenge: repurposing these neural architectures to
generate de novo binders against specific targets. Generative and filtering
pipelines now narrow experimental testing from thousands or millions of variants
in empirical screens and early computational campaigns [@chai2; @rfantibody] to
tens of synthesized designs per target \[@chai2; @rfpeptides; @boltzgen;
@protenix_v2\].

Moving from complex prediction to de novo binder generation draws on the same
core architecture. Supplying the sequences of all interacting chains asks the
network to predict the three-dimensional complex, whereas leaving the binder
chain masked or initialized as noise asks the same model to generate a
complementary partner [@rfdiffusion; @boltzgen]. What differs sharply in
practice is search and validation. Evaluating a structure predictor starts from
a given natural sequence whose predicted geometry can be scored purely in silico
against a held-out crystal or cryo-electron microscopy structure in the Protein
Data Bank (PDB). In de novo design, the sequence itself is unknown and must be
discovered from a combinatorial space of $20^L$ possibilities for a chain of
length *L* without evolutionary alignments or a pre-existing experimental
reference. Confirming binding therefore requires synthesizing and assaying
candidates in a wet laboratory.

Written from a drug-discovery and protein-engineering perspective, this review
maps how AI structure-prediction and generative models are adapted into
workflows for de novo design of protein-based binders. Instead of ranking
competing tools, it traces how architectural choices produce distinct pipelines
and assesses why computational filters and published hit rates offer an
incomplete guide to selecting candidates or methods. The final section examines
the challenges separating in vitro binding hits from viable drug leads, from
quantitative binding-affinity prediction and dynamic targets to developability
and prospective validation.

## 1. Co-folding Architectures and Mechanistic Trade-offs

Co-folding models predict how interacting protein chains fold and assemble into
a three-dimensional complex, splitting that task into two stages (Fig 1). In
Stage 1, a reasoning trunk infers which residues sit close together in space
from evolutionary information supplied either as a multiple sequence alignment
(MSA) or through a protein language model (PLM), outputting a map of predicted
residue–residue distances. In Stage 2, a coordinate module turns those predicted
spatial relationships into explicit atomic positions, either placing rigid
amino-acid backbones in a single pass or sculpting all atoms step by step out of
random noise. These two architectural choices govern inference speed, chemical
scope, and how readily a predictor can be adapted for binder design.

![Fig 1. Two-stage co-folding architecture.](fig1_cofolding_architecture.svg)

**Fig 1. Two-stage co-folding architecture.** Modern co-folding models split
structure prediction into a single-pass reasoning trunk (Stage 1) and a
coordinate-generation module (Stage 2). Evolutionary inputs enter either through
database multiple sequence alignment (MSA) retrieval or through a protein
language model (PLM) operating on single sequences. The trunk builds per-residue
(1D) and pairwise (2D) representations alongside a binned pairwise distogram,
feeding either single-pass rigid-frame regression (IPA) or iterative all-atom
diffusion.

### The two-stage co-folding pipeline

Modern protein structure prediction rests on the principle that correlated
mutations between positions in an MSA reflect spatial proximity in the folded
protein [@alphafold2]. Most contemporary co-folding models build on this
principle through a two-stage pipeline (Fig 1). In the first stage, a deep
sequence-to-pairwise reasoning trunk transforms sequence and evolutionary inputs
into single-residue and pairwise representations. Examples include the Evoformer
in AlphaFold2 [@alphafold2], the simplified Pairformer shared by AlphaFold3,
Boltz, Chai-1, Protenix, and RoseTTAFold3 \[@alphafold3; @boltz1; @chai1;
@protenix_v1; @rosettafold3\], and the recurrent folding trunk in ESMFold and
ESMFold2 [@esm2; @esmc]. A linear projection on the pairwise representation
predicts a distogram, giving a probability distribution over binned physical
distances for every residue pair, typically 2 to 22 Å in 64 bins. For binder
design, the entire trunk is differentiable and executes in a single forward pass
for a given complex [@boltz1], so the distogram can serve both as a training
loss and as a smooth surrogate objective during sequence optimization
[@alphafold2; @boltzdesign1; @esmc]. In the second stage, a dedicated coordinate
module converts these learned representations into explicit atomic positions.
This two-stage layout contrasts with notable alternative architectures. Early
RoseTTAFold propagated parallel one-dimensional sequence, two-dimensional
pairwise distance, and three-dimensional coordinate tracks throughout the
network, allowing spatial motifs and target geometry to be supplied as input
coordinates [@rosettafold; @rosettafold2]. ESM3 takes a different route,
encoding sequence, structure, and function as discrete tokens within a
multimodal masked language model so that any track can be prompted or generated
jointly [@esm3].

### Evolutionary inputs: multiple sequence alignments versus protein language models

How evolutionary information enters the trunk creates a central mechanistic
divide in binder design. Standard MSA-based co-folders, including AlphaFold2,
AlphaFold3, RoseTTAFold3, Boltz, and Protenix, retrieve homologous sequences
from large databases at inference time \[@alphafold2; @alphafold3;
@rosettafold3; @boltz1; @protenix_v1\]. Database retrieval is discrete,
non-differentiable, and undefined for a synthetic binder sequence with no
natural homologs. Consequently, whenever an MSA-trained model evaluates or
optimizes a de novo binder chain, that chain must run in single-sequence mode
(without an MSA), even if the target protein carries a deep alignment. Both the
AlphaFold2 and AlphaFold3 studies report that shallow-MSA and single-sequence
inputs represent their weakest accuracy regime [@alphafold2; @alphafold3].

Replacing database lookups with a protein language model (PLM) embeds
evolutionary statistics into network weights learned from billions of natural
sequences. ESM-2 and ESMFold established that single-sequence structure
prediction without MSAs or templates is feasible, initially trading lower
accuracy than AlphaFold2 for substantially faster inference [@esm2]. Recent
scaling of this approach has closed much of that gap for complex interfaces.
ESMC is a PLM trained on roughly 2.8 billion sequences, whose frozen
6-billion-parameter representations drive ESMFold2 through 48 recurrent
pair-state folding layers (24 in ESMFold2-Fast) and a sliding-window
atom-attention diffusion transformer [@esmc]. In single-sequence mode, ESMFold2
matches MSA-enabled AlphaFold3 on antibody–antigen structure prediction, a
parity confirmed by independent AtlasFold benchmarks [@atlasfold], while
retaining an optional detachable MSA encoder for unusually high-perplexity
sequences [@esmc]. For binder design, this architecture provides a clear
advantage: because a PLM expects single sequences natively, gradients from the
folding trunk and distogram can propagate all the way back through the PLM into
the input sequence representation without pushing the designed chain outside its
training distribution [@esmc].

Hybrid architectures bridge these two input modes. Chai-1 incorporates both an
MSA track and a PLM track that can operate independently or jointly, alongside
optional experimental contact or pocket restraints [@chai1]. On antibody–protein
interfaces, where natural cross-chain coevolution is weak, single-sequence
Chai-1 matches its MSA-enabled mode and outperforms MSA-driven
AlphaFold-Multimer v2.3 [@chai1]. Taken together, these results explain why
single-sequence PLM trunks are particularly well suited to designed peptides,
minibinders, and antibody loops whose sequences lack paired evolutionary
alignments.

### Coordinate-generation strategies and physical stereochemistry

The second major architectural choice governs how trunk representations become
atomic coordinates, trading off inference speed, chemical generality, and
end-to-end differentiability. Single-pass coordinate regression, introduced in
AlphaFold2's Invariant Point Attention (IPA) structure module and adopted in
ESMFold, updates rigid residue frames in one forward pass [@alphafold2; @esm2].
Because coordinates are regressed through a shallow, deterministic module rather
than over hundreds of iterative steps, gradients from three-dimensional
geometric and confidence losses propagate cleanly back to the input sequence
[@alphafold2; @bindcraft]. However, frame-based IPA modules are tailored to
canonical amino-acid backbones and do not naturally generalize to arbitrary
non-protein atoms or unusual covalent chemistries.

To unify proteins, nucleic acids, small molecules, ions, and modified or
cyclized peptides within one coordinate head, AlphaFold3 replaced IPA with an
iterative all-atom diffusion module that transforms Gaussian noise into atomic
coordinates along a stochastic differential equation trajectory [@alphafold3].
Subsequent all-atom co-folders, including Boltz, Chai-1, Protenix, RoseTTAFold3,
and ESMFold2, adopted variants of this diffusion formalism \[@boltz1; @chai1;
@protenix_v1; @rosettafold3; @esmc\]. Unlike single-pass regression, stochastic
diffusion samples a distribution of plausible structures instead of outputting
one deterministic pose. In practice, co-folders run multiple model seeds and
draw a batch of diffusion samples per trunk pass before using an internal
confidence head to select a top-ranked prediction, for example five seeds with
five samples each in standard AlphaFold3 inference [@alphafold3]. These gains in
chemical generality come at two practical costs for binder design. First,
iterative denoising is slow, often requiring hundreds to roughly 1,000 forward
passes per generated structure [@frameflow]. Second, unrolling those denoising
steps to compute sequence gradients is computationally impractical, breaking the
simple end-to-end backpropagation path available in IPA regression models
[@boltzdesign1].

Flow matching addresses the sampling bottleneck by formulating coordinate
generation as an ordinary differential equation (ODE) with straighter transport
trajectories requiring far fewer integration steps. On unconditional protein
monomers, FrameFlow recast frame diffusion as flow matching and reported twofold
higher designability at five times fewer timesteps [@frameflow].
Target-conditioned flow models, including PPIFlow, OriginFlow, and D-Flow,
extend these faster trajectories to protein–protein interfaces \[@ppiflow;
@originflow; @dflow\]. Beyond faster sampling, few-step ODE decoders can restore
end-to-end differentiability through all-atom coordinates [@pxdesign].

Predicting free three-dimensional coordinates in all-atom diffusion models also
introduces physical-validity errors that rigid amino-acid frames largely
avoided. Because bond geometry and handedness are learned from data rather than
fixed by residue templates, AlphaFold3 reported occasional steric clashes and a
4.4% chirality violation rate on the PoseBusters physical-plausibility benchmark
[@posebusters] for protein–ligand complexes, despite penalizing such violations
when ranking its sampled structures [@alphafold3]. Two strategies address this
limitation. Boltz-1x applies explicit steering potentials during denoising to
suppress clashes and inverted stereocenters [@boltz1]. RoseTTAFold3 instead
encodes stereochemistry during training to avoid perturbing inference
trajectories, achieving 1.74 Å mean backbone RMSD on mixed L/D peptides compared
with 1.88 Å for AlphaFold3 and 2.24 Å for Boltz-1x [@rosettafold3].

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

Evaluating a structure predictor against an experimentally solved reference uses
external accuracy metrics, such as DockQ interface scores [@dockq] and atomic
RMSD [@kabsch]. As de novo binders lack an experimental structure, every design
workflow relies on internal self-consistency checks and model-estimated
confidence scores to select the small subset of candidates ordered for wet-lab
testing. Standard filters combine self-consistency RMSD between generated and
refolded coordinates with pLDDT [@alphafold2], ipTM, and iPAE
[@alphafold_multimer]. Recent pipelines increasingly adopt ipSAE, which
restricts ipTM to interchain residue pairs below a fixed PAE threshold so that
disordered tails or arbitrary chain trimming do not dilute interface scores
[@ipsae]. Yet structure-prediction confidence heads are trained on solved bound
complexes to estimate coordinate error, not to distinguish binders from
nonbinders or predict affinity. High structural confidence therefore does not
guarantee wet-lab binding on unseen designs. Three lines of evidence show why
these scores fall short for candidate selection.

As described in Section 1, co-folding predictors sample a pool of candidate
structures for each input and rely on internal confidence scores to pick a top
prediction, but even on known complexes those heads routinely fail to rank the
most accurate pose first. Evaluating seven predictors on FoldBench, a benchmark
of experimentally solved complexes [@foldbench], AtlasFold compared each model's
top-ranked prediction against the best structure generated in the same run and
found a consistent selection gap [@atlasfold]. Specifically, confidence ranking
missed an acceptable pose (DockQ > 0.23) already present among the generated
samples on 11 to 21% of antibody–antigen complexes (4.5% for Boltz-1) and 3 to
8% of general protein–protein interfaces [@atlasfold]. The FoldBench study
itself documented a closely related failure mode for antibodies: a predictor can
model the key CDR-H3 binding loop accurately while docking the antibody at the
wrong site, and per-sample confidence scores do not reliably distinguish
near-native poses from misdocked decoys [@foldbench].

On unseen de novo designs, confidence filters enrich candidate pools [@mber],
but their accuracy in predicting wet-lab binding fluctuates sharply from one
target to another. Overath et al. quantified this spread by re-scoring 3,766
experimentally tested designs against 15 targets from six published campaigns
through a uniform pipeline [@overath_meta]. Judged by average precision, a
0-to-1 ranking score where 1.0 means every true binder outranks every nonbinder,
AlphaFold3 ipSAE proved the strongest individual metric with a median of 0.54
[@overath_meta]. Per-target values still stretched from near 0.1 on IL10Ra and a
peptide-MHC complex to 1.0 on LTK, where all three true binders ranked at the
top. Both extremes occurred on targets with only two or three positives,
amplifying statistical variance alongside heterogeneous source assays and older
design models [@overath_meta]. In the Germinal antibody campaign, many
nonbinders still cleared the same ipSAE threshold as validated binders
[@germinal]. On a shared experimental benchmark, PXDesign further showed that
Protenix and AlphaFold2 selected largely different subsets of true binders, with
no single cutoff maximizing accuracy for every target [@pxdesign]. Such sharp
target dependence points to both overfitting to interface motifs common in
structural training sets and genuine biophysical differences between protein
surfaces.

Replacing structure-prediction confidence with a binary classifier trained to
predict whether two proteins bind can substantially raise wet-lab hit rates on
the same candidate pool. In a controlled comparison on 10 low-homology targets
with a budget of 15 nanobody designs per target, BoltzProt-1 drew from the same
BoltzGen candidate pools and replaced BoltzGen's confidence scores with BoltzPPI
[@boltzprot1]. Supervised on general PDB and patent-derived complexes as
positives and synthetic protein pairs as negatives, BoltzPPI requires no known
binders against the query target, preserving de novo design on unseen proteins
[@boltzprot1]. Changing only this ranking step more than doubled confirmed
binders from 3.3% (5/150) to 8.0% (12/150), expanding target coverage from 2 to
3 of the 10 targets [@boltzprot1]. Candidate ranking therefore shapes
experimental yield independently of the generative architecture, though a
classifier trained on solved complexes may still favor familiar interface
geometries over genuinely novel binding sites.

### Reading wet-lab campaigns critically

Recent experimental campaigns spanning compact minibinders, nanobodies,
antibodies, and cyclic peptides have shown that computational de novo design can
routinely produce nanomolar and occasionally picomolar binders from modest
synthesis budgets. Table 2 compiles representative studies grouped by modality
alongside their target scope, number of designs tested, binding criteria, and
key caveats. Because no two de novo campaigns share a common target panel, assay
format, or positivity threshold, headline hit rates should be read as
context-dependent demonstrations rather than head-to-head rankings.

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

Three experimental factors explain much of the apparent spread in published hit
rates and affinities. Hit definitions and assay rigor vary widely, and reported
hits reflect primary or confirmed in vitro binding, not lead-stage viability.
Some studies call binders from a permissive primary screen alone, such as a
qualitative surface plasmon resonance (SPR) signal without a numeric cutoff
[@bindcraft; @rfpeptides; @latentx1] or a small single-point biolayer
interferometry (BLI) shift of 0.05 to 0.1 nm above background \[@protenix_v2;
@pxdesign; @chai2\]. Requiring confirmation in an independent assay lowers the
validated count: BoltzProt-1 separates initial screening hits from binders
verified by reversing sensor orientation and external vendor re-testing
[@boltzprot1], and Germinal checked antigen-binding fragment (Fab) hits with
both SPR and BLI [@germinal]. Multivalent avidity also overstates apparent
affinities when binders are tested as dimeric Fc fusions or under dense
sensor-immobilization setups that allow simultaneous multi-site engagement, a
caveat flagged on reported picomolar and sub-nanomolar hits in Protenix-v2,
BindCraft, and Chai-2 [@protenix_v2; @bindcraft; @chai2]. Finally, excluding
constructs that fail chemical synthesis or protein expression shrinks the
hit-rate denominator and inflates reported success rates. In practice,
cyclic-peptide campaigns such as RFpeptides and Latent-X1 often assayed only
about half of the sequences selected for synthesis [@rfpeptides; @latentx1], and
PXDesign showed on PD-L1 that omitting six poorly expressing designs raised its
hit rate from 47.1% of ordered constructs to 72.7% of those tested [@pxdesign].

Target and epitope selection biases are equally consequential. Most published
campaigns test a handful of targets and epitopes selected by the authors, yet
binding difficulty varies sharply between sites on a single protein: two
epitopes on the same antigen (AMBP) in Protenix-v2 produced 4% and 48% hit rates
[@protenix_v2]. The scale of this selection effect was quantified by mBER, which
designed more than 1.15 million unique VHHs against 436 human cell-surface
proteins (145 assayed by phage display without affinity measurement), aiming at
randomly sampled exposed hotspots [@mber]. On uncurated hotspots, mBER's median
per-design hit rate was roughly 0.4%, two orders of magnitude below curated
small-panel reports, while its best individual sites reached 7.5% overall and
38% (8/21) within an ipTM-filtered bin [@mber].

Even when identical molecules are re-tested in different laboratories, assay
conditions shift measured performance. In one example, AlphaProteo resynthesized
RFdiffusion's full published panels (including nonbinders) for yeast display at
10- to 20-fold lower target concentrations, and hit rates fell from 33% to 16%
on IL-7Rα and from 6% to 0% on TrkA [@alphaproteo; @rfdiffusion]. Similarly,
when Latent-X1 resynthesized RFpeptides' two best macrocycles and re-tested them
in its own SPR assay, the same peptides measured 4.4- to 5-fold weaker than
originally reported, shifting from 1.90 to 8.38 µM on MDM2 and from 2.0 to 10.0
µM on MCL-1 [@latentx1; @rfpeptides]. Alongside these experimental confounders,
several commercial systems keep their architectures, weights, and selection
pipelines undisclosed, placing their wet-lab claims outside independent
verification [@bender_perspective]. These include AlphaProteo, Chai-2, Latent-X1
and Latent-X2, and API-only BoltzProt-1 \[@alphaproteo; @chai2; @latentx1;
@latentx2; @boltzprot1\], as well as unpublished models such as IsoDDE, which is
known from third-party scaling plots alone [@opendde].

Even if assay protocols and target panels were fully standardized, primary hit
rate would still be an incomplete criterion for judging design workflows in drug
discovery. Once a pipeline delivers confirmed binders at manageable scale,
raising average hit rates brings diminishing returns. Campaign success instead
depends on identifying at least one candidate with the affinity, function, and
physicochemical properties needed to enter lead optimization. Given that
distinct architectures and refolding filters recover largely non-overlapping
sets of true binders [@pxdesign], combining complementary workflows is often
more practical than relying on a single method chosen by its headline hit rate.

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
step toward a viable peptide or protein therapeutic [@bender_perspective].

Clinical viability simultaneously demands high expression, solubility, thermal
stability, low self-association, minimal immunogenicity, suitable
pharmacokinetics, and the intended functional modulation beyond passive binding
[@bender_perspective; @latentx2]. The blinded AIntibody challenge offered a
concrete illustration of this trade-off: on its out-of-library engineering task,
30.4% of computational designs did not bind, and the highest-affinity binder in
the competition (2.9 pM) failed to elute from a hydrophobic interaction
chromatography (HIC) column, indicating poor developability [@aintibody].
Despite these requirements, nearly all open generative frameworks optimize and
filter exclusively for predicted binding geometry, leaving developability and
immunogenicity to downstream screening. Early results from closed platforms
suggest that joint optimization of binding and drug-like properties is
achievable. For example, Latent-X2 reports de novo macrocycles and antibodies
whose developability and low-immunogenicity profiles match or exceed approved
therapeutics, including binders on 9 of 18 antibody targets down to 26.2 pM
[@latentx2]. Yet because its architecture is withheld, independent researchers
cannot examine how those competing objectives are balanced [@latentx2].

Beyond co-optimizing these properties inside de novo generators, binder
discovery does not have to start solely from a blank slate. Studying natural
peptides offers a complementary source of starting points, because evolution has
already selected them to modulate biological pathways inside living cells. For
example, the majority of the viral peptide–host protein interfaces involve
targets of known disease relevance [@vinland].

### Quantitative protein–protein affinity prediction

Both initial candidate prioritization and subsequent potency optimization are
held back by the same core modeling gap: quantitative binding-affinity ($K_D$)
prediction for protein–protein complexes is still unsolved. Current co-folding
confidence scores behave mainly as binary indicators of complex formation
instead of calibrated free-energy estimators, so they cannot separate weak
micromolar hits from nanomolar leads or guide affinity-maturing mutations.
BindCraft notes that AlphaFold2 ipTM separates binders from nonbinders without
predicting how tightly they bind [@bindcraft]. The same bottleneck appeared
among computational methods in the blinded AIntibody challenge, where only 1 of
26 participating groups outperformed random selection when ranking closely
related antibody clones sharing the same CDR-H3 loop by binding strength
[@aintibody]. Dedicated affinity-prediction modules added onto co-folding
models, such as Boltz-2's affinity head, have so far succeeded on small-molecule
free-energy benchmarks, but they are trained exclusively on single-protein
ligand assays and do not apply to multimeric protein–protein interactions
[@boltz2]. Consequently, potency ranking and affinity maturation continue to
depend on experimental kinetics after design.

### Targets without experimental structures and conformational dynamics

Current design workflows depend heavily on static, experimentally solved target
structures and struggle with flexible, uncharacterized, or intrinsically
disordered proteins. Nearly all successful wet-lab campaigns so far have started
from an experimental crystal or cryo-electron microscopy structure of the target
protein, or from a well-folded predicted domain \[@rfdiffusion; @bindcraft;
@rfpeptides; @latentx1\]. Where no experimental structure exists, reviewed
pipelines design directly against predicted target models instead of pursuing
upstream routes such as stabilizing mutants for crystallization. How reliably
that approach works is largely untested, a caveat Germinal raised after
designing against AlphaFold3 predictions [@germinal]. Flexible loops and
intrinsically disordered regions pose a deeper challenge because they lack a
single fixed conformation in solution, whereas PDB-trained co-folders produce
static snapshots and can hallucinate artificial secondary structure in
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
removing assay heterogeneity among source studies [@overath_meta]. The blinded
AIntibody challenge proved that unified wet-lab benchmarking involving 29
organizations is feasible, combining uniform affinity kinetics with a five-assay
developability panel [@aintibody]. However, that benchmark was narrow in scope,
testing library-conditioned antibody optimization against the well-characterized
SARS-CoV-2 receptor-binding domain rather than target-conditioned de novo design
spanning diverse modalities [@aintibody]. Extending multi-group blinded
prospective evaluation to novel targets and uncurated epitopes for peptides,
minibinders, and antibodies, with full reporting of ordered constructs,
independent binding confirmation, measured affinities, and developability
profiling, will shift evaluation from raw screening hit rates toward outcomes
that matter for lead discovery.

## Conclusions

AI has turned structure-based design of protein-based binders from a theoretical
goal into a working capability for peptides, minibinders, and antibodies. Even
so, the rapid pace of new model releases can obscure how early the field still
is. Several distinct model families, differing in how they draw on evolutionary
information and construct three-dimensional structures, can now produce
nanomolar in vitro binders against well-characterized targets with experimental
structures. Generating a plausible bound complex is only the opening step, and
none of these architectures has resolved the harder problem of turning a
computational hit into a viable drug candidate.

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

Looking ahead, the distance between an in vitro binder and a therapeutic points
to clear priorities for the field. Models will need to move beyond static
experimental structures to handle flexible or uncharacterized targets, and
design objectives will need to account for biological function, developability,
and immunogenicity alongside binding. At the same time, open architectures and
blinded, multi-target prospective studies that measure these lead-relevant
properties directly will give the community a clearer picture of which methods
genuinely generalize. In its current state, computational de novo design is best
seen as an evolving complement to experimental protein engineering and drug
development, with much of its translational promise still ahead.

## References

All inline citations use verified Pandoc keys resolving to the repository BibTeX
catalog for compilation into numbered Vancouver-style references upon manuscript
submission.
