# Security policy

EvalEscrow is pre-release research software, not a hardened sandbox or
production security service. Only the latest development version is maintained.

## Reporting concerns

Do not publish credentials, private inputs, or a live target's sensitive
details. If private vulnerability reporting is enabled for the GitHub
repository, use it. Otherwise open a minimal public issue requesting a private
reporting channel without sensitive technical details.

## Trust boundary

The evaluator and reviewer are trusted. The approval key, authoritative ledger,
holdout labels, salt and evaluator configuration must be independently protected.
The included subprocess demonstration runs as a single OS user and does not
establish filesystem isolation. The loopback HTTP adapter is not production-ready.
Do not expose it directly to the Internet.

A local receipt hash chain is not a substitute for a trusted external anchor.
The package does not prevent research outside the controlled gateway, establish
statistical validity, or prove the claimed model produced the submitted predictions.
See README.md for additional limitations.
