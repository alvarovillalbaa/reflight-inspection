# First definitive errors in the simulated inspection panel

With up to **two shifted channels**, none of the four rules
can make a definitive error at any integer offset radius in
the 80-specimen simulated panel, for zero through four
missing channels. The third shifted channel changes that.
With exactly two missing readings, the existing joint rule
can first miss a flaw at **60.4 signal units**. Requiring
agreement between both quorums raises that threshold to
**93.2 units**.
[NASA/TM-20220013822, Appendix B](https://ntrs.nasa.gov/citations/20220013822) ·
[Earlier two-channel workload study](pod-outage-diversity-findings.md)

| Rule | First false positive | First false negative |
|---|---:|---:|
| Four-vote | 77.5 | 53.7 |
| Five-vote | 61.5 | 79.5 |
| Joint | 61.5 | 60.4 |
| Agreement only | 89.7 | 93.2 |

The table uses up to three shifted channels and exactly
two omissions. Values are first attaining radii in printed
signal units. With two omissions and up to four shifted
channels, the agreement-only thresholds fall to 77.5 for
a false positive and 79.5 for a false negative. The joint
thresholds fall to 60.5 and 53.7, respectively.
[All 440 thresholds and attaining witnesses](../../../../successors/pod-first-definitive-error-v1.0.1/results/study.json)

At zero calibration bias and three missing readings,
requiring agreement raises worst-case review from **2 to 7**
specimens under either shared or specimen-specific omissions.
For four missing readings the shared maximum rises from 14
to 42, and the specimen-specific maximum from 17 to 42.
With zero, one or two missing readings, both rules resolve
all specimens at zero bias. These workload maxima describe
the zero-bias setting.

The independent audit proves 136 thresholds unattainable
and replays 304 finite witnesses using a shared omission mask
and constant channel offsets across the full panel. It sweeps
all literal vote transitions and checks both error directions.
The first audit exposed a Boolean-label bug in the audit and
the nominal site-specific class totals. Version 1.0.1 corrects
those counts and retains the original result. All first-error
thresholds and witnesses reproduce unchanged.
[Verification](pod-first-definitive-error-verification.json) ·
[Preserved capture and deviation](../../../../successors/pod-first-definitive-error-v1.0.1/deviation.json)

The panel and channel faults are simulated. Physical probability
of detection, observed instrument failure rates and review
outcomes remain unmeasured.
