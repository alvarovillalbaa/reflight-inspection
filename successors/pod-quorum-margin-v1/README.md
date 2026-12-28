# Decision margins under missing readings and bounded signal error

Keep the four whole-specimen folds and all 80 sites of NASA's
simulated ten-inspector example. Evaluate each quorum from one
through ten and allow up to zero, one, two or three unavailable
readings per site. Apply a symmetric error radius to the
recorded amplitudes. A threshold and radius use the printed
0.1-unit signal grid. This is a sensitivity to errors after
recording. [NASA/TM-20220013822](https://ntrs.nasa.gov/citations/20220013822)

Under a strict threshold comparison, an observed signal greater
than the threshold even at its lower endpoint gives a definite
positive vote. A signal whose upper endpoint exceeds the
threshold gives a possible vote. Unavailable readings contribute
only possible votes. Refer when definite votes meet the quorum,
and return a negative result when possible votes cannot reach it.
Any other outcome remains unresolved. Require a decision to hold
for every omission mask in the stated allowance.

Compare the original 1% training threshold with a new threshold
calibrated only on the other folds. To guarantee a referral after
any (m) omissions at quorum (k), the ((k+m))th largest
flawed-site signal must still exceed the threshold after a
downward error. To guarantee a negative decision, the
((k-m))th largest clean-site signal must stay at or below
the threshold after an upward error. If either rank falls
outside the ten readings, training cannot meet both requirements.
Keep the 200 signal-unit threshold floor.

In each training fold maximize the symmetric radius for these
two guarantees and choose the smallest threshold attaining it.
Retain failed training roles as unresolved. Evaluate the learned
thresholds on held-out sites at zero error and at each fold's
training radius. Separately report the largest symmetric radius
at which the fixed, already fitted thresholds preserve all held-out
labels. That last radius describes the archived outcomes.

The audit enumerates every allowed omission set, reconstructs
training threshold intervals and verifies all held-out states.
Only the calibration calculation consumes training labels.
These are exact guarantees for the simulated signals and
declared perturbations. Physical sensor errors, site-level
detection probability and procedure qualification remain open.
