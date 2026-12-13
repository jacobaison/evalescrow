# Verification record — 2026-12-13

Source and workflow commit: aefe2e5cb714d18cd4b1d8c9777130ab04e12171.
Private development GitHub Actions run: 49151545442.

All four jobs passed:
- Python 3.9: tests and both demos.
- Python 3.11: tests and both demos.
- Python 3.12: tests and both demos.
- Docker container boundary test.

The earlier run (49151357030) passed the Docker check but failed to install Python
3.9 on Ubuntu 26.04. The test matrix was pinned to Ubuntu 22.04 and fail-fast
disabled; the subsequent full run succeeded.

The Docker test verifies read-only access to public task data and lack of access
to evaluator configuration and receipt storage by the agent container, no external
network interface, no Docker socket, one authorized aggregate evaluation in the
evaluator container, and refusal of replay and excessive trials. The trusted
operator and Docker host remain trusted, and this is not a comprehensive security
audit or proof of protection against all container escapes. No public release or
external adoption is claimed.

The successful run emitted non-blocking deprecation warnings for the Node.js 20
runtime used by the GitHub Actions dependencies. Upgrade and revalidate those
actions before a future production deployment.

## Final pre-release validation

Tested source and workflow commit: 7a3b1e8efb5ea8b4a384d5effc3e6a4e6034370f.
Private development GitHub Actions run: 49153523292.

All five jobs passed: Python 3.9, 3.11, 3.12 (42 tests each, mandatory HTTP
integration and both demonstrations), independent Docker boundary, and
distribution build/installation smoke test. The latter builds an sdist and
wheel, checks their contents and metadata, installs the wheel in an isolated
virtual environment, verifies no unsatisfied runtime dependencies, and runs a
journal lifecycle outside the source checkout.

The CI workflow pins the updated GitHub Actions dependencies to their release
commit SHA, uses read-only repository permissions, and disables persisted
checkout credentials. This supersedes the earlier Node.js deprecation warning
configuration. The project remains experimental; verification does not imply
production security or scientific validity.

## EvalEscrow naming and package migration

The project and package were renamed from ResearchGov to EvalEscrow before
public release. The existing protocol-v1 cryptographic domain tags were retained
to avoid invalidating earlier private receipts. The prior CI environment variable
is accepted for compatibility. No external users or published packages were
affected.

Rebranded private development source commit: 999c34f0fbc7cf798b70262862d0883514bca937.
Private development GitHub Actions run: 49154142278.
All five jobs passed again, including all three Python versions, container
isolation, and the newly named wheel/source build and isolated install.

The owner elected to preserve the private development history separately before the public release. The public repository starts with a clean source snapshot and a GitHub no-reply commit identity rather than publishing personal-email commit metadata.

## Clean release repository validation

Source and workflow commit: acf9ea4e1b94f5018947f06f554cfdd1378fa6f8.
GitHub Actions: https://github.com/jacobaison/evalescrow/actions/runs/49155548190.

The release snapshot was independently revalidated in the clean repository:
all five jobs passed, covering Python 3.9, 3.11 and 3.12, the container boundary,
and source/wheel building and isolated installation. The original development
history is preserved privately, and the clean repository uses no-reply
commit identities. No PyPI upload is included in this release.
