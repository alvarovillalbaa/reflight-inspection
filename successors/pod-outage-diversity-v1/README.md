# Distinct channel-outage pairs by specimen

On the frozen NASA signal-response example in [Appendix B](https://ntrs.nasa.gov/citations/20220013822),
the 80 printed Table B.3 and B.4 IDs each have ten readings at one site.
The [joint-quorum study](../pod-joint-quorum-v1/README.md) certified the
combination of the original four- and five-vote rules under a panel-wide
omitted pair. This successor allows the missing pair to vary by specimen.
The calibration offsets still apply to the same channels throughout the panel.

For a fixed calibration state, each of the 45 omitted pairs determines a
set of specimens the rule would refer. Given at most *k* pairs, every specimen
in the union can take one pair that refers it. Every other specimen can
take any selected pair. The exact maximum is therefore the largest union
over at most *k* sets. Sets contained in another set can be replaced without
increasing the pair count. The unrestricted case takes the full union.
The flawed stratum is a scoring subset. Neither frozen vote rule nor the
combiner reads the labels.

The runner enumerates stable integer-tick vote states of both potentially
shifted channels. In each state they use their nearest-to-zero offsets, so
the state enters the frontier at its smallest feasible radius. The audit
uses the probes on both sides of the vote cutoffs, packed vote tallies and
a separate bounded union algorithm. The capture records omitted pairs by
specimen ID and the audit checks each against the original readings.

```sh
python3 -B successors/pod-outage-diversity-v1/run_outage_diversity.py seal
python3 -B successors/pod-outage-diversity-v1/run_outage_diversity.py capture --freeze-sha256 FREEZE_PIN
python3 -B tools/check_outage_diversity_export.py --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN --replay-python PYTHON_311 --audit-python PYTHON_312
```

Seal and capture are exclusive writes. Use the existing pins to replay or
audit an existing first capture. The archived signals are simulated and the
outage model gives worst-case counts under its stated limits.
