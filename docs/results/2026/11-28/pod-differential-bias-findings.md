# Simultaneous ambiguity under separate inspector offsets

With a ±100-unit calibration allowance in the simulated NASA
inspection panel, opposite errors in two channels can leave
**two clean and two flawed sites unresolved simultaneously**
under the four-vote rule. Under the five-vote rule, the maximum
that can be reached in both groups at once is **one in each group**.
A single identical offset leaves unresolved sites in one group at
a time. Every definitive decision is correct over the full tested
grid with up to two omitted channels.
[NASA/TM-20220013822, Tables B.3 and B.4](https://ntrs.nasa.gov/citations/20220013822)

| Rule, ±100 signal units | Maximum total, equal offsets | Maximum total, independent offsets | Simultaneous maximum in each group | Sum of separately maximized groups |
|---|---:|---:|---:|---:|
| Four votes | 7 | 7 | 2 each | 9 |
| Five votes | 6 | 6 | 1 each | 8 |

The four-vote witness shifts the fourth inspector channel by
**+98.8** and the sixth by **−69.7** signal units and omits the
first and seventh channels throughout the panel. The five-vote
witness uses the third and tenth channels at **+28.5** and
**−15.5**, with the first and fifth omitted. The same offsets
and omissions apply to every site.

Across all 3,001 radii through ±300 units, separate offsets increase
the maximum total by at most one site. The four-vote difference is
three versus two sites at radii **40.0–55.0**. The five-vote
difference is two versus one at radii **28.5–48.0**. Summing the
separately maximized groups can overstate the attainable combined
count by up to two sites for either rule. By ±300 units, the joint
maxima are **40** with four votes and **13** with five votes.
[Prior separate maxima](pod-shared-omissions-findings.md) ·
[Exact steps and mask witnesses](../../../../successors/pod-differential-bias-v1/results/study.json)

The independent audit reread all 800 printed signals. It evaluated
7,991,959 assignments of independent vote states and 942,928
equal-shift probes, verified twenty complete curves, and replayed
all 140 checkpoint witnesses. The isolated tree reproduced the
result byte for byte. The findings quantify review workload in a
simulated panel. Physical detection probability and the frequency
of simultaneous calibration errors require measurements.
[Method](../../../../successors/pod-differential-bias-v1/README.md) ·
[Verification](pod-differential-bias-verification.json)
