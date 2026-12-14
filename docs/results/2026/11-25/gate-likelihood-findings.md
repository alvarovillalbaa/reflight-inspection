# Likelihood-ratio limits for known inspection-image pairs

This study reopens the 814 decisions left unresolved by the
adaptive-affinity analysis. The cohort uses the same two known
synthetic intensity arrays, equal priors and pathwise resources.
The new analysis evaluates a lower bound for the raw Poisson
count error and an interval for a likelihood-ratio test with
uniform one-bit gates.
[Earlier adaptive grid](adaptive-gates-findings.md) ·
[Model and mathematical derivation](../../../../successors/gate-likelihood-v1/README.md)

Raw counts at the full exposure can simulate any admitted
adaptive binary history. A sufficiently large raw error lower
bound therefore excludes the target for every admitted policy.
The uniform gate classifier supplies a constructive existence
certificate when its error upper bound meets the target. A
uniform error lower bound applies to the design that spends
the full budget equally over all K gates. The exposure ceiling
also permits shorter gates.

The probability intervals use Berry–Esseen bounds with
directed arithmetic. The audit computes alternative moment
expressions at finer precision and checks the full decision
tape. When uniform gates are deeply saturated, the common
all-click transcript supplies a direct error lower bound.
[Berry–Esseen constant](https://www.mathnet.ru/eng/ia252) ·
[Binary Poisson imaging context](https://arxiv.org/abs/1106.0954)

The full-budget likelihood analysis resolves 534 of the 814
open decisions. Raw-count risk excludes 274 targets under all
admitted policies. The uniform likelihood-ratio test certifies
260 targets as attainable. Its full-budget design misses the
target in all 280 decisions left open by this first pass.

The second stage transfers existing certificates over nested
resource ceilings and error targets. It also evaluates a frozen
finite set of shorter gate exposures for the remaining cases.
[Exposure-ceiling proof and probes](../../../../successors/gate-budget-closure-v1/README.md)

## Results over all 41,472 roles

| Disposition | Earlier adaptive analysis | Full-budget likelihood | Exposure allowed up to the ceiling |
| --- | ---: | ---: | ---: |
| Target impossible | 37,986 | 38,260 | 38,260 |
| Uniform design meets the target | 2,672 | 2,932 | 3,146 |
| Unresolved | 814 | 280 | 66 |

Together the two stages resolve **748 of 814** formerly open
decisions. The 202 transferred certificates come from designs
using one million total full-white expected photons per pixel
with one million gates. They also satisfy the budgets allowing
up to 100 million full-white expected photons per pixel.
Twelve further certificates at that larger budget use 1.25
million or 1.50 million total reference exposure and one
million gates. In the full-budget uniform design, the same
gate count instead makes individual gates nearly always click.

The 66 remaining cases all allow one million gates. Thirty-two
have an exposure ceiling of one million and 34 have a ceiling
of 100 million. Full-budget uniform schedules miss the targets
in all 66. The finite shorter-gate search supplies no witness
for these cases, and their optimal adaptive risk remains open.

The first audit checks 208 raw-count and 460 uniform risk
intervals. The second checks 202 certificate transfers and 504
shortened uniform designs. Each audit opens all 41,472 roles.
Both studies, decision tapes and audits replay byte for byte
on Python 3.11 and 3.12.

These are ideal-channel results for fixed known alternatives.
Physical radiometry, unknown-defect performance and maintenance
release remain open.

[Exact study](../../../../successors/gate-likelihood-v1/results/study.json) ·
[Full decision tape](../../../../successors/gate-likelihood-v1/results/decisions.csv.gz) ·
[Likelihood audit](../../../../successors/gate-likelihood-v1/results/audit.json) ·
[Exposure-ceiling study](../../../../successors/gate-budget-closure-v1/results/study.json) ·
[Exposure-ceiling tape](../../../../successors/gate-budget-closure-v1/results/decisions.csv.gz) ·
[Exposure-ceiling audit](../../../../successors/gate-budget-closure-v1/results/audit.json) ·
[Verification](gate-likelihood-verification.json)
