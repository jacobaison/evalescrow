# EvalEscrow: competitive positioning and v0.2 acceptance plan
Date: 2026-12-13

## Decision
Narrow from a general research journal to an independent, fail-closed evaluation gateway for agent-assisted research. Do not build another experiment tracker, full AI scientist, or statistical test library. The v0.1 journal remains useful as supporting infrastructure, not the differentiation.

## Evidence
- PNAS study, The more you automate, the less you see: Hidden pitfalls of autonomous AI scientists (https://pmc.ncbi.nlm.nih.gov/articles/PMC13663820/): documents procedural failures in two autonomous research systems; manuscript-only auditing accuracy 53.7%, full-record auditing 81.5%. This is research evidence of the problem, not demand or a result of EvalEscrow.
- preregister (https://pypi.org/project/preregister/): frozen plans, statistical gates, ledger, tracker integration. Its stated limitations include private unregistered experiments and untrusted run metadata. Strong direct competitor; potential integration.
- XScientist (https://arxiv.org/abs/2607.12301): control plane, research artifact history, failed branches, reproducibility and integrity gates. Substantial overlap; avoid rebuilding an entire research operating system.
- Inspect AI (https://inspect.aisi.org.uk/approval.html): tool-level approval and sandbox integration. Potential integration or alternative enforcement substrate.
- OSF (https://help.osf.io/article/330-create-a-preregistration): timestamped plans and embargoed registrations.
- MLflow (https://mlflow.org/docs/latest/ml/tracking/), DVC (https://doc.dvc.org/user-guide/experiment-management): execution tracking and reproducibility.
- Codabench (https://docs.codabench.org/latest/Organizers/Benchmark_Creation/Competition-Creation-Form/): competition evaluation infrastructure. Hidden evaluations with submission quotas are not novel; the proposed distinction is a small reusable agent-oriented gate outside a competition platform.
- SciIntegrity-Bench (https://arxiv.org/abs/2605.10246): tests scientific misconduct scenarios; possible later benchmark inspiration, not a current integration.

These are documentation-level findings, not hands-on comparative product tests. Novelty and demand remain hypotheses.

## Proposed first audience
Developers of local coding/research agents and small ML evaluation teams who have a frozen confirmatory dataset, do not want to operate a leaderboard service, and need to keep evaluation decisions separate from the agent.

## Minimal differentiated release
A trusted evaluator holds hidden labels and an independently approved protocol. The untrusted agent submits predictions (never arbitrary code) tied to a registered submission ID and an approved candidate digest. The evaluator uses a fixed metric, consumes an authorization transactionally, records the outcome, and responds according to an explicit feedback policy. A successful evaluation must be distinguishable from a refusal or crash; retries cannot silently reset the budget. Reviewer and evaluator trust assumptions must be explicit. A separate principal must control the holdout, ledger and approval key.

Do not claim sandboxing from Python alone. A real test will use process isolation with different OS principals or separate containers/hosts and a restricted submission interface. The researcher must not have access to raw labels, evaluator secrets, writable policy or the trusted journal. Approval must be bound to the exact protocol and candidate, with replay protection. Unauthenticated identities, self-reported predictions provenance and local timestamps are not proof.

## Release gate
1. Demonstration of valid registered submission and reproducible receipt.
2. Reject missing/invalid approval, wrong candidate, expired/reused grant, unregistered submission and protocol changes.
3. Exactly one of concurrent requests wins when only one slot remains.
4. Rejected/failed execution and crash semantics documented; no hidden second scored attempt.
5. Hidden labels cannot be read through the submission interface; test cross-principal filesystem denial in the actual deployed isolation configuration.
6. Frozen metric cannot be substituted; output is constrained to configured aggregate feedback and never includes labels or per-item correctness unless explicitly approved.
7. Independent journal verification against a separately retained trusted head; acknowledge undetectable private experiments outside this gateway.
8. Compare against ungated repeated testing with a deterministic synthetic example; run one actual agent integration before public release.
9. User interviews: at least five target developers, two willing to try the prototype, one successful external integration. These are validation targets, not present adoption metrics.

## Demonstration target
Given 20 independent null tests at nominal alpha 0.05, unrestricted repeated testing with selective reporting yields at least one false positive with probability 1 - 0.95^20 = 64.15%. One preregistered test at the same calibrated alpha yields 5%. This is an illustrative statistical model, not a claim that all repeated tests are independent or that a gateway automatically ensures valid inference. Exploration is permitted; only confirmatory scoring is independently gated.

## Not in scope for v0.2
Agent orchestration UI, general security policy engine, arbitrary-code execution service, new statistical library, vendor APIs, financial datasets, or public publication without owner review. Investigate integrations before duplicating preregister, Inspect AI or MLflow.
