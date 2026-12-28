# Missing readings create uncertainty even when referral counts hold

In the simulated NASA panel, the prespecified three-vote rule still
referred all **40 flawed sites** and **none of the 40 unflawed sites**
under each of the **120** ways to remove three inspectors. Recalibration
with the available inspectors used the same floor of 200 and
recovered no additional referrals among the ten smallest flaws.
The primary improvement criterion was not met. [NASA worked example](https://ntrs.nasa.gov/citations/20220013822)

With three missing readings and a three-vote rule, even a site with
zero observed positives can still reach quorum. All 40 unflawed
sites were indeterminate under every mask. The four-vote comparison
also gave 40 definite flawed referrals and zero unflawed referrals
under every mask, and **7–14** unflawed sites were indeterminate.

| Missing readings | Unflawed indeterminate, three votes | Unflawed indeterminate, four votes |
| ---: | ---: | ---: |
| 0 | 0 | 0 |
| 1 | 0–1 | 0 |
| 2 | 9–15 | 0–1 |
| 3 | 40 | 7–14 |

If the missing set can differ by site, 15 distinct unflawed sites
can be indeterminate under the four-vote rule at three missing
readings. Under a single mask for the entire panel, the maximum is
14. Three votes leave all 40 indeterminate under either interpretation.
The two-vote comparison also keeps all flawed referrals. With three
readings absent it produces zero or one unflawed referral per fixed
mask and leaves 39 or 40 unflawed sites indeterminate.

Across all tested quorums and masks, 249 fitted thresholds dropped
below their full-panel counterpart. All were in the two-vote arm.
Every paired held-out flag stayed the same. The full-panel threshold
was the smallest common threshold satisfying the clean training budget
for all masks in each fold, for every evaluated quorum and absence count.
This calibration result applies to the training roster and site budget.
[Exact counts](../../../../successors/pod-missing-readings-v1/results/study.json)

The independent audit verified **42,240** held-out site-mask roles,
**2,112** threshold checks, and **278,640** hidden-vote completions.
The same 80 simulated sites recur across masks. Real outages,
independent physical specimens and detection-probability or procedure
qualification remain unverified. [Verification](pod-missing-readings-verification.json)
