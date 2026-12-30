# EvalEscrow

**Experimental · v0.3.0**

[![Tests](https://github.com/jacobaison/evalescrow/actions/workflows/ci.yml/badge.svg)](https://github.com/jacobaison/evalescrow/actions/workflows/ci.yml) [![MIT license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Give your research agent one approved shot at a held-out test set and keep a receipt of what it submitted.**

An agent can explore hundreds of experimental variations and report only the winner. EvalEscrow gives researchers a common protocol for registering a hypothesis and trial budget, recording approval, checking input identities, and preserving results and failed attempts.

## Try it in 60 seconds

No API key, account, data download or runtime dependencies are required.
Use Python 3.9+ and Git:

```sh
git clone https://github.com/jacobaison/evalescrow.git
cd evalescrow
python3 -m examples.gateway_demo
```

Expected output:

```text
Authorized submission: aggregate accuracy 75%
Duplicate submission: refused
Second registered, signed candidate: refused (budget exhausted)
```

The demo uses synthetic data. It exercises the actual confirmatory gateway
in a separate process, but is not itself an OS-isolation test.

Try the [Iris walkthrough](docs/iris-holdout.md) to train a small classifier,
submit a predictions file and inspect a real-data evaluation receipt.

For a cooperative research journal, run `python3 -m examples.demo`.
Run all tests with `python3 -m unittest discover -s tests -v`.
To install the library in an isolated Python environment, run
`python -m pip install .` from the source checkout.

## How it works

```mermaid
flowchart LR
  A[Research agent] -->|Candidate predictions| B[Trusted reviewer]
  B -->|Bound approval| C[Independent evaluator]
  D[Protected holdout] --> C
  C -->|One authorized aggregate score| A
  C --> E[Receipt ledger]
```

The evaluator checks the exact approved prediction digest, expiry, one-use
authorization and trial budget. Deploy it in a separate trust domain; the
library alone is not a sandbox.

## Example: validate a support-agent prompt change

A support team reviews 50 traces and finds that its agent sometimes promises a
refund before checking eligibility. It revises the prompt using those traces.
Before tuning, the evaluator sets aside 20 other cases and keeps their expected
refund decisions private.

After choosing a prompt, the team runs it on the 20 held-out cases and exports a
candidate JSON file. The file has a `description` identifying the prompt and a
`predictions` array in holdout order, with `1` for approve and `0` for deny.
A reviewer authorizes that exact predictions file. EvalEscrow compares it with
the private labels and records an aggregate score in a receipt. For example, 18
correct decisions yield a score of 0.90. With a one-submission budget, a new
candidate submitted after seeing that score is refused under the same protocol.

The [Iris walkthrough](docs/iris-holdout.md) runs this same file handoff,
approval, scoring, and budget check with a small public dataset.

## Help shape EvalEscrow

![Iris demo output showing a receipt with 20 out of 20 correct predictions and the second submission refused](docs/evalescrow-iris-preview.png)

Where, if anywhere, would you use this in your evaluation workflow?

We're looking for early users working on AI agents, ML experiments, or
reproducibility. Try the [Iris walkthrough](docs/iris-holdout.md) with the included example or your own predictions. Did you get a receipt? If anything stopped you, which step? [Share your result in a GitHub issue](https://github.com/jacobaison/evalescrow/issues/new?title=Iris%20walkthrough%20feedback).

See [first contribution opportunities](docs/first-contributions.md).

## API

```python
from evalescrow import Journal, fingerprint

j = Journal("experiment.sqlite")
protocol_hash = j.freeze({
    "hypothesis": "The candidate improves the preregistered metric",
    "metric": "accuracy",
    "decision_rule": "Improvement of at least 0.02 on fixed benchmark",
    "trials": ["candidate-v1"],
    "budget": 1,
    "inputs": {"benchmark": fingerprint("benchmark.csv")},
})
# A cooperative workflow should obtain a genuine independent human decision.
j.approve("reviewer identifier", protocol_hash)
j.start("candidate-v1", {"benchmark": "benchmark.csv"})
# Run the actual experiment separately; report the evidence, even on failure.
j.finish("candidate-v1", "completed", {"accuracy": 0.83})
head = j.close("Trial completed; evaluate evidence against decision rule")
report = j.report(expected_head=head)
```

## Invariants

- Exactly one frozen protocol per journal.
- Trial starts require recorded approval of that protocol.
- Trial identifiers must be preregistered; each can start only once.
- Starts consume budget, including experiments later marked failed or aborted.
- Input bytes are fingerprinted before a start.
- SQLite immediate transactions prevent concurrent starts exceeding the budget.
- Completed, failed and aborted trials preserve nonempty evidence.
- A journal cannot close while trials are running.
- The event chain verifies modifications and missing interior events; retain the head outside the journal to detect tail deletion.

## Important limitations

This is an experimental **cooperative workflow**, not a secure sandbox, access-control system, statistical validator, or proof of research truth. The reviewer identifier is self-reported. Agents with direct filesystem access can run unrecorded experiments, rewrite the database, or read holdouts without this library. Fingerprints do not eliminate time-of-check/time-of-use races. A malicious writer can recompute a hash chain; keep trusted head receipts separately. The library does not calculate statistical significance, validate decision rules, or ensure scientific reproducibility. It does not automatically execute experiments. A crash after starting consumes the attempt; explicitly record failure or abortion before closing. Store sensitive evidence outside the journal and reference it by digest where appropriate.

No trading data, credentials, external APIs, or proprietary strategies are included.

## Intended users

AI-assisted researchers, quantitative researchers, ML engineers and evaluation teams who want a lightweight preregistration and trial ledger, independent of a particular experiment tracker.

## Roadmap (remaining work)

1. Collect feedback from five researchers and demonstrate one real workflow outside synthetic examples.
2. Add a CLI and protocol schema with a small integration example for an existing experiment tracker.
3. Add independent reviewer identity, atomic input snapshots and external receipt anchoring.
4. Expand holdout governance beyond the fixed binary-classification gateway.
5. Document statistical policy hooks and test independently controlled execution.

## Project status

Experimental, pre-release prototype. The package name is a working title, not a verified namespace. This pre-release includes an MIT license, validated demonstrations and an independently exercised container configuration. No real-world adoption, hardened production security or statistical validity is claimed. The package is not published to PyPI.

## v0.2 — confirmatory evaluation gateway

The new gateway is a separate subsystem from the cooperative v0.1 journal.
Run the synthetic separate-process demonstration:

```sh
python3 -B -m examples.gateway_demo
python3 -B -m unittest discover -s tests -v
```

A trusted operator freezes a binary-classification protocol including a salted
holdout commitment, allowed trial IDs and maximum submission count. A trusted
reviewer authenticates an approval with HMAC-SHA256, binding it to the protocol,
trial, claimed candidate identifier, exact prediction vector digest, expiration
and random nonce. The evaluator accepts data, never arbitrary code. A SQLite
transaction verifies existing receipts and consumes the authorization while
committing exactly one aggregate accuracy receipt. Replay, changed predictions,
and exhausted budgets are refused. A committed attempt remains consumed if
the response is lost; a pre-commit failure produces no score and can be retried
while the approval remains valid. An administrator may inspect receipts and
retain a head hash independently. The public interface has no label or history
endpoint.

**Threat model:** reviewer and evaluator are trusted. They share a secret
approval key (at least 32 cryptographically random bytes); this is not a public-key
signature or independent reviewer identity proof. A candidate identifier is a
reviewer-approved assertion, not proof that a specific model produced the
predictions. The holdout salt and labels must remain private. A new database or
rewound database can bypass local counters if the trusted storage boundary
fails. Retain the authoritative database and external head in the trusted domain.
Protect evaluator configuration, storage and key with different OS principals
or a separate host/container; do not give the researcher arbitrary commands
or filesystem access in that domain. The included worker is a transport demo
under the same OS principal; mode 0600 alone does not isolate same-user agents.
The loopback HTTP adapter is experimental and lacks TLS, robust DoS controls,
and production authentication beyond scoped approvals. It must not be exposed
to the internet. Study size may be inferred, and aggregate scores leak limited
information; use a tightly controlled global budget and avoid registering
multiple studies on the same holdout without accounting for them. The metric is
fixed to binary accuracy; statistical validity still requires appropriate design.
No production security or real-world adoption is claimed.

Local verification: the separate-process demo and HTTP integration test passed. External anchoring across deployments has not been verified.

## v0.3 — agent integration pilot

The operator can generate a synthetic study with public training examples and
unlabeled test features while retaining labels and approval keys separately.
See [the pilot report](docs/agent-pilot.md).

```sh
python3 -B -m integrations.blind_study prepare /tmp/evalescrow-study
# A researcher sees public/task.json and produces a candidate.json with:
# description (string) and predictions (12 binary integers in test order).
# The trusted operator reviews the candidate and executes:
python3 -B -m integrations.blind_study evaluate /tmp/evalescrow-study --candidate /tmp/evalescrow-study/public/candidate.json
```

On a Docker-enabled trusted host, run the actual mount-boundary integration test:
```sh
python3 -B -m integrations.docker_boundary
```
The project was previously developed privately under the name ResearchGov. The protocol-v1 cryptographic tags remain unchanged for compatibility.

This uses a no-network, read-only agent container with only public data mounted,
and a separate evaluator container with only the private study volume mounted.
The Docker daemon and host operator are trusted. Do not grant the agent access
to either. The container boundary test passed on GitHub Actions; see [validation results](docs/validation.md). It was not run locally on the current Mac.
