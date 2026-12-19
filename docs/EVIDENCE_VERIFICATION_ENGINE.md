# Scientific evidence snapshot and verification engine

The remetheon.research.evidence_engine module records caller-supplied source
bytes as versioned snapshots and supports human-authored evidence assessments.
It deliberately performs no network request and no filesystem read. A caller
must obtain and supply the bytes through a separately reviewed acquisition
process.

## Capture and versioning

EvidenceSnapshot records a unique version ID, source URI, media type,
caller-supplied capture time, metadata, exact byte length, and SHA-256 digest.
Content is limited to 4 MiB. Supported URI schemes are HTTP, HTTPS, URN, and
DOI; accepting a URI does not dereference or validate it. Multiple version IDs
can represent successive captures of one source. compare reports whether
source URIs and content digests match.

## Human assessment

assess requires a captured version, reviewer label, review time, relevance
decision, scope, and limitations. It can preserve references to conflicting
captured versions. Assessments remain reviewer-supplied and are stored with
epistemic_status=NOT_ASSESSED; no claim or hypothesis is promoted.

## Security and non-claims

- No URL fetching, redirects, DNS resolution, arbitrary file reads, or source
  acquisition occurs in this module.
- Caller-supplied timestamps, URI, media type, metadata, and reviewer labels
  are not authenticated.
- SHA-256 identifies supplied bytes; it does not prove source authenticity,
  publication status, completeness, or that the bytes came from the URI.
- A content match is not evidence of scientific correctness or relevance.
- Relevance and limitation assessments are human-entered, not independently
  validated or calibrated.
- The engine is in-memory only. It is not yet serialized into the persistent
  research store, and does not provide a database, access control, signatures,
  encryption, or multi-user concurrency.
- Do not submit confidential or sensitive source material without an approved
  data-handling path.

Run tests with python -m unittest tests.test_evidence_engine -v.
