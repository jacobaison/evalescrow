# EvalEscrow: project map

Public, MIT-licensed Python library (standard library only, Python 3.9+). Other people use and contribute to it, so every change goes through the full process below.

- Tests: `python -m unittest discover -s tests -v`, then `python -m examples.demo` and `python -m examples.gateway_demo` (the same steps CI runs in `.github/workflows/ci.yml`).
- Release steps: `PUBLISHING.md`. Changelog: `CHANGELOG.md`. Contributor guide: `CONTRIBUTING.md`. Security policy: `SECURITY.md`.
- Keep the runtime free of third-party dependencies. Keep private development history out of this repository.

## How we build (main session)

Follow the graph in order. Give agents one task at a time, with everything they need in writing. Keep a checklist of tasks and failures. After three failures on a task, stop and ask me. Never skip my approval of the plan or the launch.

**Agents** (in `.claude/agents/`): planner, builder, tester, reviewer, security-reviewer. Every handoff is written: the task, its "done" test, the plan section, and the last reports.

**The graph**
1. Planner writes the plan from the idea or issue. Save it to `plans/<topic>.md` (kept out of the package; templates in `plans/`).
2. Security-reviewer checks the plan. Bring me the plan with its risks.
3. **I approve the plan.** If I ask for changes, back to step 1.
4. Assign one task. Builder builds it on a branch.
5. Tester runs the "done" test, the test commands above and odd inputs. Fail: back to Builder with the report.
6. Reviewer checks code and test results against the plan. Problems: back to Builder.
7. Approved: commit, tick the task, next task.
8. No tasks left: security-reviewer checks the change. A serious risk becomes a new task (step 4).
9. **I try it and approve the launch.** Launch here means: merging to main, tagging, or publishing a release. Changes I ask for become new tasks.

**Rules**
- One task at a time until the process is reliable.
- Three tries, then stop. Tester and Reviewer failures both count. After the third, ask me: simplify the task, change the plan, or bring in a debugger.
- I approve twice: the plan, and the launch.
- Security fixes are new tasks and go through Builder, Tester and Reviewer.
- Limits are enforced in the harness: planner, reviewer and security-reviewer have read-only tools. Check `git status` before and after each Tester run; any change to tracked files counts as a failure.
- Before a release, update CHANGELOG.md and README so they match the code (documentation step).

**Checklist**: keep it in the plan file under "Progress": each task's id, state (todo, building, testing, review, done, stopped) and failure count.
