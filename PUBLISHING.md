# Initial release checklist

EvalEscrow is currently in the owner's private repository. The public release
must be an explicitly approved visibility change. Review the MIT license and
copyright attribution; the owner must agree before making the repository public.

## Before release

- [x] Repository created privately; source and CI pushed.
- [x] Core tests and synthetic demos on Python 3.9, 3.11 and 3.12.
- [x] Container-boundary verification on GitHub Actions.
- [x] Review tracked files for private inputs, keys, trading code and hidden fixtures.
- [x] Confirm clean distribution build and installed-wheel smoke check in CI.
- [x] Owner selected EvalEscrow as the public project name; preliminary trademark and PyPI checks completed; definitive clearance and namespace reservation are not established.
- [x] Owner approved MIT license and public repository visibility; preserve private development history separately.
- [ ] After approval: create the experimental v0.3.0 GitHub pre-release.
- [ ] Enable private vulnerability reporting if available.
- [ ] Collect user feedback and genuine external integrations before applying for Codex for OSS.

No PyPI publication is planned for the initial GitHub-only release.
