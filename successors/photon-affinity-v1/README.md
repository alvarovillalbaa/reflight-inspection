# Photon-limited discrimination of the retained ideal image pairs

Last updated: 2026-11-20

This additive model sends each unchanged Gaussian ideal linear-gray image
through an authored independent Poisson channel. All576fixed pairs and four
full-white expected-photon exposures remain. It bounds equal-prior binary
Bayes error,with three registered targets. No photon realization is sampled.
Read the [protocol](protocol.json),[derivation](reference.md),
[source review](source-review.json),[source binding](source-binding.json) and
[freeze](freeze.json). Parent deterministic DN equality is a separate channel.

The [first report](results/study.json) retains every distance,affinity,risk
enclosure and decision. The [audit](results/audit.json) uses separate root,
distance and exponential arithmetic on the same frozen source enclosures.
It shares the probability theory and source Gaussian model;it is not a
formal proof checker or independent camera observation.

```sh
python3 -B -m unittest discover -s successors/photon-affinity-v1/tests/unit
python3 -B successors/photon-affinity-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python3 -B successors/photon-affinity-v1/audit.py replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

N is expected photons at255DN per pixel,not total counts,seconds or a measured
camera exposure. Background240DN is included. Raw ideal photon counts are
observed;the old deterministic rounding,read noise and saturation are absent.
Bounds concern each known pair,not unknown-parameter width recovery,physical
POD,calibrated defect probabilities or the native detector. Operating authority
is none. Parent artifacts,negative findings,labels,packets and thresholds stay
immutable. See [findings](../../docs/results/2026/11-20/photon-affinity-findings.md).
