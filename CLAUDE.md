# CLAUDE.md

The project context for every agent lives in AGENTS.md, so it only has to be kept up to date in one place:

@AGENTS.md

## For Claude Code

- Before saying a change is done, run the checks for what you touched (see *Commands* in AGENTS.md). For a new page or
  flow, that includes the browser tests.
- Match the patterns of the nearest existing feature. Test runs are the best example of something that belongs to a
  product: `TestRunService`, `test_run_api_view.py`, `TestRunList.vue` / `TestRunPage.vue`, `testRuns.spec.ts`, and
  `e2e/test_test_runs.py`.
