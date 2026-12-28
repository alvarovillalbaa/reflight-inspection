# Conditional photon information in the retained optical pairs

Last updated: 2026-11-20

Under the registered independent Poisson channel,all576known image pairs
cannot attain10%equal-prior binary error at100expected full-white photons per
pixel. At100million,322remain impossible by the information lower bound,
218have a sufficient ideal-count classifier-existence bound and36remain
inconclusive. These conclusions are conditional mathematical limits,not a
camera test or a claim about the native detector.

[Protocol](../../../../successors/photon-affinity-v1/protocol.json),
[derivation](../../../../successors/photon-affinity-v1/reference.md),
[freeze](../../../../successors/photon-affinity-v1/freeze.json),
[complete report](../../../../successors/photon-affinity-v1/results/study.json),
[independent audit](../../../../successors/photon-affinity-v1/results/audit.json),
[analysis](photon-affinity-analysis.json) and
[verification](photon-affinity-verification.json) preserve the exact bindings.

All576source ideal images,576pairs,2304exposure roles and6912target roles
remain. Every pair has a positive lower bound on squared root-intensity
distance. No photons are simulated or measured. For each pair,the complete
1024pixel count vector is observed,with independent means N*I_i/255.
Background240DN is included. N is expected photons at255DN per pixel;
it is neither total detected photons nor seconds. Linear radiometry and
independence are explicit assumptions. No crop normalization,background
subtraction,read noise,saturation or old deterministic DN rounding is applied.

Each row below has576pairs. Impossible means no rule on the ideal counts
can meet error<=alpha. Existence is a sufficient bound for the ideal Bayes
rule on all counts;it does not construct or qualify a downstream detector.
Inconclusive retains the gap between these two sufficient tests.

| Full-white expected photons/pixel | alpha | Impossible | Ideal-count existence | Inconclusive |
| --- | --- | --- | --- | --- |
| 100 | 1/100 | 576 | 0 | 0 |
| 100 | 1/20 | 576 | 0 | 0 |
| 100 | 1/10 | 576 | 0 | 0 |
| 10000 | 1/100 | 576 | 0 | 0 |
| 10000 | 1/20 | 576 | 0 | 0 |
| 10000 | 1/10 | 570 | 0 | 6 |
| 1000000 | 1/100 | 496 | 56 | 24 |
| 1000000 | 1/20 | 486 | 66 | 24 |
| 1000000 | 1/10 | 468 | 80 | 28 |
| 100000000 | 1/100 | 358 | 208 | 10 |
| 100000000 | 1/20 | 334 | 208 | 34 |
| 100000000 | 1/10 | 322 | 218 | 36 |

The total6912roles contain5914impossibility,836existence and162inconclusive
decisions. These repeat authored pairs/exposures/targets;they are not
independent specimens or population detection frequencies.

For the highest exposure and10%target,the full blur strata are:

| Scheme | Base variance | Pairs | Impossible | Ideal-count existence | Inconclusive |
| --- | --- | --- | --- | --- | --- |
| FIXED_GAUSSIAN | 1/16 | 72 | 18 | 54 | 0 |
| FIXED_GAUSSIAN | 1/4 | 72 | 0 | 72 | 0 |
| FIXED_GAUSSIAN | 1 | 72 | 8 | 56 | 8 |
| FIXED_GAUSSIAN | 4 | 72 | 48 | 0 | 24 |
| TRANSVERSE_VARIANCE_MATCHED | 1/16 | 72 | 36 | 36 | 0 |
| TRANSVERSE_VARIANCE_MATCHED | 1/4 | 72 | 68 | 0 | 4 |
| TRANSVERSE_VARIANCE_MATCHED | 1 | 72 | 72 | 0 | 0 |
| TRANSVERSE_VARIANCE_MATCHED | 4 | 72 | 72 | 0 | 0 |

The parent414equal deterministic-DN pairs remain equal in that old channel.
For those same pairs,the new ideal photon model at100million/10%gives
298impossible,100existence and16inconclusive roles. This is a channel
comparison,not a recovery of information from already rounded DN arrays.
No postquantization risk guarantee is issued. Impossibility survives common
hypothesis-independent postprocessing;existence need not survive it.

The source theory gives Poisson affinity exp(-N D/2) and the Bayes-risk
sandwich derived in the linked reference. Independent endpoint quotient,
root-certificate and positive-series exponential arithmetic contains every
primary distance,affinity and risk interval,and rechecks all6912decisions.
It reconstructs589824source pixels and compares589824pair-pixel roles.
Both methods share source Gaussian intervals and probability theory;
the parent Gaussian proof is reused,not recomputed. This is not a formal
proof checker or an independent physical observation.

Twenty-four analytic controls per Python runtime,four exact phase replays,
ten actual whole-report corruption refusals,five derived-only FNDartifacts
and15unit/hash/producer tamper refusals accompany the release. AllfourCSV
tables are read back cell by cell,including outward decimal risk displays.
Native checks preserve26units/runtime,1280packets,325incomplete packets,
640OOD packets,166Decimal size checks,432split cases and the first negative
detector outcome. These checks do not admit photon fixtures into native
features,calibration,labels or packets.

No physical radiometry,shot/read-noise law,scale,optics or material specimen
is calibrated. Each hypothesis pair fixes the other parameters;this is not
composite unknown-width inference,three-class classification,POD/a90/95,
confidence coverage or empirical native-detector performance. The next
physical step remains independently supported radiometry/optical response,
readout and representative specimens with qualified review. A mathematical
next step can quantify loss through a specified sensor quantizer,without
promoting the ideal-count existence bound.

Storage Guard failed with5.1GiBfree against34GiBrequired. No installation,
large source copy,gitless export or archived-source copy replay was attempted.
Evidence is bounded to16MiB. No hardware,external publication,operating
authority or recovered-laptop merge occurred. All old owner files except
README navigation retain hashes,byte lengths and nanosecond timestamps;
the23other repositories retain their states. The portfolio goal stays active.
