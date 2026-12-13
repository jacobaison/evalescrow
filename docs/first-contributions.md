# First contribution opportunities

EvalEscrow is an experimental toolkit. We are looking for practical feedback
and contributions rather than vanity metrics. Run the 60-second demo in the
README and tell us what you need to integrate it into your research workflow.

## 1. Feedback: try a real evaluation workflow
**Skills:** Python or applied ML · **Difficulty:** beginner

Try the gateway with a small non-sensitive classification dataset. Document
the workflow, what was easy or confusing, and what would prevent adoption.
Do not upload private labels or signing keys.

**Acceptance:** a reproducible, public or synthetic example, observed behavior,
and at least one specific usability observation. Negative results are welcome.

## 2. Make the gateway easier to configure
**Skills:** Python, JSON · **Difficulty:** beginner/intermediate

Propose a documented JSON schema for the frozen gateway protocol and a
small validation example aligned with the existing implementation.

**Acceptance:** schema covers current fields, valid and invalid examples,
and tests confirm no change to authorization or trial-budget semantics.

## 3. Experiment tracker integration
**Skills:** Python, ML experiment tracking · **Difficulty:** intermediate

Prototype exporting aggregate receipts to a local JSON/CSV tracker or
an optional existing experiment-tracking tool. Keep the trusted receipt
journal authoritative and do not export private labels or authentication keys.

**Acceptance:** synthetic demo, no mandatory new runtime dependency, and
tests confirming the export cannot alter the original receipt.

Please discuss a proposal in an issue before investing heavily in an
implementation. See CONTRIBUTING.md and SECURITY.md for scope and safety.
