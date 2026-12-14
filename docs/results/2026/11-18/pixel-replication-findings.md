# Pixel replication changes the frozen visual decision

Version: `ae07/pixel-replication/1.0.0`. Wider research goal: active.

All 256 previously exposed source images remain in a 1,024-row schedule at
replication factors 1, 2, 4 and 8. Each original intensity is repeated in a
constant square block and the declared pixel pitch is divided by that factor.
Field of view and underlying digital information are unchanged. No new camera,
optical resolving power, specimen, defect label or observation is introduced.

The frozen detector's visual flags rise from 80 to 107, 151 and 152 among the
same 256 cases: 27, 71 and 72 extra flags, with none removed. Its fixed visual
threshold remains 0.3145833333. For example, test-000-1 changes from 0.2388888889
to 0.4777777778 under twofold replication and crosses that threshold. The
image-plane bounding extent of that replicated indication has not increased.
These are representation-induced decision changes, not newly found defects or
improved sensitivity. No source labels enter this study or its audit.

## Two different pixel dependencies

The original feature divides bounding length by 18 pixels and discards components
with fewer than three pixels. Replication multiplies length by k and component
area by k². Normalizing only length leaves the area filter dependent on the
representation. This control changes candidate geometry in eight eligible cases
and maximum score in six, by at most 0.0340277778. It changes no visual flags
in these source cases. An authored two-pixel counterexample does change its flag,
so that observed zero is not a general invariance property.

The length-and-area control uses the source reference pitch, preserving both
normalized length and the three-reference-pixel area threshold. It retains exact
scores, candidate geometry and image-plane candidate extents in all 920 eligible
case/factor combinations. This is an authored normalization control, not a newly
calibrated detector. It has not replaced the historical API or packet generator.

| Replication factor | Native flags, all 256 | Native flags, matched 230 | Length-only flags, matched 230 | Length-and-area flags, matched 230 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 80 | 70 | 70 | 70 |
| 2 | 107 | 96 | 70 | 70 |
| 4 | 151 | 136 | 70 | 70 |
| 8 | 152 | 137 | 70 | 70 |

The metric controls are unavailable in 26 source cases: 23 have no scale and
three have mismatched image configuration. A usable scale here means only that
the authored scale/calibration/configuration fields meet the declared predicate;
it does not authenticate metrology or remove other incompleteness, quality or
OOD limitations. The [matched readback](pixel-replication-matched-readback.json)
preserves the common 230-case denominator. Counts across different denominators
must not be interpreted as a detector-quality comparison.

All 256 cases pass the existing identity-bound source admission; there are no
foreign-identity source refusals in this particular matrix. That does not test
physical identity authentication. Existing foreign-telemetry counterexamples and
their source-bound successor remain unchanged.

## Verification and applicability

The [protocol](../../../../successors/pixel-replication-v1/protocol.json) and
[source binding](../../../../successors/pixel-replication-v1/source-binding.json)
precede the first capture. The latter reopens 901 immutable bindings, including
the 896-file native freeze. It hashes label provenance without parsing labels
for inference. The [derivation](../../../../successors/pixel-replication-v1/reference.md)
explains the four-connected geometry, median/contrast invariance and the scale
normalizers. Array descendants retain original campaign and specimen lineage;
they do not create new evaluation units or a new train/test partition.

The [study](../../../../successors/pixel-replication-v1/results/study.json)
passes all 1,024 rows, 256 full native visual-prediction parities and 1,406
invariance assertions. The [separate audit](../../../../successors/pixel-replication-v1/results/independent.json)
rebuilds 22,282,240 derived pixels, independently segments all 1,024 arrays with
union-find, checks 2,160 rational component scores, 2,864 threshold signs and
120 aggregate fields, and verifies 920 normalized geometry pairs. No threshold
sign is unresolved at the declared guard. Shared source admission, PGM decoding,
metric admission, JSON encoding and written definitions remain explicit.

Sixteen authored controls pass on each existing Python 3.11/3.12 runtime. All
four exact study/audit replays reproduce the accepted hashes. Analysis/CSV
readback passes on both runtimes. Five new FND envelopes and fifteen in-memory
integrity forgeries are checked; FND is metadata/raw integrity, not physical truth.

The current native main-v2 baseline also passes: 26 unit tests, all 1,280 replay
slots and packets, analysis/delivery/export readback, 166 Decimal size checks,
three packet-claim tamper refusals, the 432-case/55,296-pair split audit and
16 native FND envelopes. The original candidate's failed sensitivity target
remains historical. Archived pilot/main-v1 extraction and copied gitless source
export/fresh installation remain unexecuted under the failed Storage Guard;
current-source replay is not archived-source or installation proof.

The [complete CSV](pixel-replication-matrix.csv), [analysis](pixel-replication-analysis.json)
and [verification](pixel-replication-verification.json) preserve all denominators
and bindings. No interpolation, real optical change, sensor noise, blur,
anisotropic/perspective calibration or real crack-size uncertainty is covered.
The next measurement question is whether authenticated camera/scale and optical
transfer data support a physical acquisition model. Representative specimens,
physical POD, human review and inspection/maintenance authority remain absent.
No source data, frozen outcome, threshold, split, publication, infrastructure or
recovered-laptop work is changed.
