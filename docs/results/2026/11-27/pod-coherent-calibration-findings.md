# Shared calibration shifts and missing inspection readings

In the **simulated NASA panel**, neither fixed quorum can give a
definitive wrong decision when at most **two inspector channels**
share a signed additive offset, even with up to two readings
missing at each site. Some previously guaranteed correct
decisions become unresolved. This result covers every offset
magnitude on the printed signal grid.
[NASA/TM-20220013822, Tables B.3 and B.4](https://ntrs.nasa.gov/citations/20220013822) ·
[Earlier omission margins](pod-quorum-margin-findings.md)

At **+100 signal units** on two channels, the four-vote rule
loses guaranteed negative decisions on at most **7 of 40**
clean sites when the channels are shared. The site-by-site
envelope reaches **34 of 40** when each site may choose its own
two affected channels. The corresponding five-vote counts are
**6 and 15**. Neither coherent case gives a definitive wrong
decision at that offset.

| Fixed rule | First wrong negative with three channels biased downward | First wrong referral with three channels biased upward |
| --- | ---: | ---: |
| Four votes, trained for decision margin | −53.7 signal units | +77.5 signal units |
| Five votes, inherited threshold | −79.5 signal units | +61.5 signal units |

The thresholds give the first offset at which a wrong definite
decision can occur under some allowed omission mask. This
includes the complete panel. Three shifted channels never
guarantee a wrong decision for every allowed omission mask
in either rule. The four-vote rule loses its first correct
guarantee at +15.6 on a clean site. The five-vote rule loses its
first at −8.3 on a flawed site with two affected channels.

The audit checks the exact steps from literal signal thresholds
and all omission masks for each possible complete-panel vote
count. All thresholds come from the previously fitted specimen
folds. The modeled offsets are shared across sites. Actual sensor
calibration, physical detection probability and qualification
remain unresolved.
[Frozen method](../../../../successors/pod-coherent-calibration-v1/README.md) ·
[Exact curves](../../../../successors/pod-coherent-calibration-v1/results/study.json) ·
[Verification](pod-coherent-calibration-verification.json)
