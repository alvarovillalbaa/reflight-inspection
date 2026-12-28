# Withheld-site threshold comparison on a crossed NDE example

The [protocol](protocol.json) uses the printed numeric signals in
Tables B.3 and B.4 of NASA/TM-20220013822 as a benchmark for split
admission and threshold calibration. The [source receipt](source.json)
binds the original PDF. The example illustrates the analysis across
inspection methods. Each specimen code stays in one held-out fold.
[NASA report](https://ntrs.nasa.gov/citations/20220013822)

The original tables can be decoded from the two page text layouts with
`python3 -B extract.py --check` and the installed Poppler `pdftotext`.
The frozen study itself uses the retained numeric CSV and Python's
standard library. Replay offline using
`python3 -B run.py replay --freeze-sha256 SHA256` with the digest in
the [verification receipt](../../docs/results/2026/11-25/pod-crossed-review-verification.json).
