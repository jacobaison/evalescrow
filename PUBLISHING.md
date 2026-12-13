# Initial release checklist

Initial release preparation and validation checklist. The owner approved the MIT license and public visibility, with private development history kept separate.

## Before release

- [x] Clean repository created privately; source and CI pushed with no-reply commits.
- [x] Core tests and synthetic demos on Python 3.9, 3.11 and 3.12.
- [x] Container-boundary verification on GitHub Actions.
- [x] Review tracked files for private inputs, keys, trading code and hidden fixtures.
- [x] Confirm clean distribution build and installed-wheel smoke check in CI.
- [x] Owner selected EvalEscrow as the public project name; preliminary trademark and PyPI checks completed; definitive clearance and namespace reservation are not established.
- [x] Owner approved MIT license and public repository visibility; preserve private development history separately.
- [x] Owner approved publishing the experimental v0.3.0 GitHub pre-release.
- [ ] Enable private vulnerability reporting if available.
- [ ] Collect user feedback and genuine external integrations before applying for Codex for OSS.

No PyPI publication is planned for the initial GitHub-only release.
