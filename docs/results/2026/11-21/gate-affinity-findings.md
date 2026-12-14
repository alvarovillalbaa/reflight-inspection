# Tighter finite binary-gate certificates without background collision sums

All 836 accepted raw-count target roles now have strictly smaller sufficient
uniform gate budgets under the Bernoulli affinity theorem. On the unchanged
41,472-role grid, certificates increase from 1,038 to 2,672: 1,634 previously
open roles are resolved. All 37,976 impossibilities remain and 824 roles remain
open. These are sufficient bounds for testing known pairs; they do not measure
detector performance or identify optimal actual gate counts.

The [accepted study](../../../../successors/gate-affinity-v1.0.2/results/study.json)
retains all 576 known pairs, 589,824 pixel roles, 414 old DN aliases, 2,304 exposure
roles and 6,912 threshold cards. Four reference exposures, three error targets and
six gate counts match the old study exactly. Ideal gray intensities, including
the background, remain unchanged. The old raw, necessary-gate and collision proofs are
reused as pinned evidence rather than rerun as new physical confirmation.

For reference exposure E=100,000,000 and 10% equal-prior error, the 218 accepted
raw-existence pairs now have sufficient counts between 8,660,223 and 403,571,443.
The old collision sufficient counts ranged from 45,179,233,385,079,634,553 to
246,459,985,698,414,496,936. These ranges compare two conservative proofs on
the same roles; neither gives exact required hardware resources or the optimal
Bayes gate count. Reference exposure is full-white expected photons per pixel,
not total detected crop photons, physical exposure time or frame rate.

The new [derivation](../../../../successors/gate-affinity-v1/reference.md)
maps each Bernoulli square-root vector to a unit-circle angle. With
`D=sum(sqrt(a)-sqrt(b))^2`, an intensity cap M, and
`h(z)=z/(exp(z)-1)`,it proves
`Rbinary<=exp(-E*D*h(E*M/N)/2)/2`. Identical background pixels contribute
zero to D;adding them within the same cap does not enlarge this bound.
The earlier whole-background collision union would grow with those pixels.

All 836 resource brackets are adjacent integers. Their upper endpoints satisfy
the sufficient theorem and their lower endpoints fail that theorem's exact
criterion. Lower endpoints do not establish actual testing impossibility.
The independent readback also checks coherence with the old necessary-gate
cards; necessary and sufficient bounds remain distinct. Neither optimal nor
adaptive schedules are inferred from the uniform-schedule result.

The primary computes source maxima by axis separation. The independent audit
enumerates every pixel interval with integer numerators,checks the contraction
and resource endpoints with a separately written positive exponential series,
and verifies the three log intervals through six exponential comparisons.
It does not import the primary logarithm series or mathematical kernel.
Every matched grid comparison is rebuilt. Source,Fraction arithmetic,IO and
written theory are shared;this is not a formal proof checker or independent
human/physical review. Twenty-seven current authored T2 controls pass per runtime.

Four exact study/audit replays pass on Python 3.11 and 3.12. Nineteen complete
report corruptions are refused, including a coherently rehashed zero-risk row.
Eight derived FND artifacts pass 24 tamper refusals and three source-graph
refusals. Five summary CSV tables retain 10,489 rows and 105,558 cells, alongside
the complete 41,472-row decision tape. These checks establish their stated
arithmetic and interchange boundaries.

Two refused attempts remain. The first protocol stored10^24as a floating JSON
token;the strict integer check rejected it. Version1.0.1restored the intended
integer but its utility adapter omitted the hashing namespace. The
[1.0.2deviation](../../../../successors/gate-affinity-v1.0.2/deviation.md)
retains both failures and the API-admission regression. No accepted report
exists in those earlier versions. Mathematical functions,source values,error
targets,gate values and numerical tolerances are unchanged. Failed computations
are exposed development evidence,not independent confirmation.

The [owner receipt](gate-affinity-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-21/gate-affinity-verification.json)
bind local replay,interchange,CSV and preservation checks. Native preservation
retains26tests per runtime,1,280main packets,325incomplete and640out-of-domain
packets,166Decimal size checks,432split-audit cases and16current FNDenvelopes.
The old detector's negative sensitivity finding and strict3.11analysis failure
remain unretired. Archived-source pilot/main extraction and fresh exports or
installations remain storage-gated.

Physical radiometry,dark/read noise,dead time,afterpulsing,readout timing,
representative specimens and composite unknown-width inference remain open.
The gate counts may still be impractical and no sensor feasibility is established.
There is no native classifier or packet improvement,POD,width validation,
maintenance/flight clearance,new measurement or independent physical data.
No publication,hardware operation or recovered-laptop merge occurred. The
complete portfolio goal remains active across the independent repositories.
