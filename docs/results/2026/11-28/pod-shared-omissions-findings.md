# Common missing channels in the simulated NASA panel

With a bias of **+100 signal units** in the same two channels, a
common omission mask leaves at most **seven of 40** clean sites
unresolved under the four-vote rule and **six of 40** under the
five-vote rule. Both maxima match the earlier model in which
omissions could vary by site while the biased channels were shared.
[NASA/TM-20220013822, Tables B.3 and B.4](https://ntrs.nasa.gov/citations/20220013822) ·
[Preceding calibration comparison](../11-27/pod-coherent-calibration-findings.md)

Over the complete printed grid, sharing the omissions changes the
maximum loss of correct decisions only for positive offsets under
the five-vote rule. With two shifted channels, the largest reduction
is **two sites**. With three shifted channels, it is **one site**.
All other compared loss curves are unchanged.

| Rule, two positively shifted channels | Unresolved at +100 units | Maximum unresolved | First offset attaining the maximum |
| --- | ---: | ---: | ---: |
| Four votes | 7 | 40 | +187.4 |
| Five votes | 6 | 13 | +150.9 |

Neither quorum produces a wrong definitive decision with two
shifted channels at any tested magnitude. With three affected
channels, the first wrong definitive decisions stay at the
inherited offsets. The worst counts remain unchanged throughout
the grid. For a fixed panel of complete votes, missing readings widen
the set of possible results. Observing every channel is still an
allowed configuration and attains the worst definitive error count.
[Exact step curves and mask witnesses](../../../../successors/pod-shared-omissions-v1/results/study.json)

The isolated audit reread all 800 printed signals and independently
evaluated **25,816,560** panel mask pairs at threshold crossings and
adjacent ticks. It also checked every one of the 168 retained
checkpoint witnesses against literal votes.
[Method](../../../../successors/pod-shared-omissions-v1/README.md) ·
[Verification](pod-shared-omissions-verification.json)

The result describes shared omissions and calibration shifts in the
same simulated worked example. Physical detection probability and
the frequency of these error patterns remain unresolved.
