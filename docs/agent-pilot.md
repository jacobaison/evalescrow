# Coding-agent pilot, 2026-12-13

The current ChatGPT coding agent served as the candidate researcher. A local
operator script generated 24 labeled training examples and 12 unlabeled test
feature vectors from a randomly selected linear binary classification rule.
Only the public task JSON was displayed to the researcher during candidate
selection; hidden labels and keys were not read into the conversation.
The agent inferred a threshold rule, wrote a fixed prediction vector and
submitted it through the existing trusted-worker interface.

The local operator simulated approval; there was no independent human reviewer.
This is one illustrative model-generated submission, not an independent efficacy
benchmark, a replication study, or evidence of external adoption.

Observed results:
- Authorized candidate: 12/12 correct (aggregate binary accuracy 1.0).
- Changed predictions under the original approval: refused.
- Exact replay after acceptance: refused.
- Second separately signed registered candidate: refused (budget 1).

The same OS user controlled the researcher and evaluator processes, so this
does not demonstrate isolation against malicious code with host-level access.
Docker is not installed locally; macOS sandbox-exec was denied by the host even
for a benign command. An independently controlled container test is supplied
in integrations/docker_boundary.py and CI; subsequent GitHub Actions verification passed (see validation.md).
It is a mount-isolation test, not a comprehensive security assessment.

No private dataset, key, salt, receipt database, or study fixture is distributed.
No additional paid model API call was made. No proprietary trading code was used.
