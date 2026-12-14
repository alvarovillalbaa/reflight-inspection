# Existing maintenance workflow integration

Last updated: 2026-11-05

This boundary is file-only and advisory. An operator's existing approved process
retains asset configuration, procedures, inspection applicability, qualified
reviewer identity and every maintenance/release decision. The research packet
never supplies a release decision. Do not connect its route to aircraft controls.

1. Export one component's evidence and as-of service/replacement history. Bind
   original image/telemetry hashes, units, acquisition metadata and coverage.
2. Ingest one case with the CLI or `evidence.load_case`. Missing/corrupt identity
   or hashes fails ingestion; missing coverage/configuration/calibration or
   uncertainty remains visible and requires review.
3. Use `triage.predict` with a versioned frozen model; `packet.packet` emits a
   template with findings, applicable confidence semantics and missing evidence.
4. Validate the bound packet using `packet.validate_packet`. Store its digest in
   an external immutable repository if tamper authenticity is required: the local
   hash chain detects changes against an existing anchor, not a malicious rewrite
   of an entire unanchored history.
5. A research reviewer may append `investigate`, `request_evidence` or
   `research_review_complete` through `packet.record_review`. It requires the
   original pending packet and preserves previous event hashes; revisions and
   subsequent inspections create a new case/packet, never replace the old one.
6. A separate authorized maintenance system decides any operational disposition.
   Even complete evidence and no detected anomaly do not confer clearance.

FND-01 `artifact`, `dataset`, `experiment` and `result` envelopes bind the payload
bytes and metadata. AI-03 can ingest synthetic error cases; AI-01 can evaluate
matched results; AI-02 can audit the example packet's evidence-grounding boundary.
These are compatible handoff files, not claims that those consumers were run.
Optional upstream AE-01/02 component cards, AE-05 health alerts and AE-06 telemetry
models require an explicit version/digest and technology/configuration check.
No optional upstream artifacts are imported in this study. No sibling is changed.

## GFRP projected area evidence

The [prefix analysis](../../successors/gfrp-prefix-area-v1/README.md)
uses the optional AE-05 research payload in a separate study. Its
protocol pins the producer version and digests. Admission checks the
specimen, cycles, span, units and accumulated uncertainty parameters
before computing scalar interval consequences. Each recorded path
uses observations up to the associated issue cycle.
[Producer artifact](../../../propulsion-durability/successors/crack-front-pair-bounds-v1/README.md) ·
[Consumer verification](../results/2026/11-26/gfrp-prefix-area-verification.json)
