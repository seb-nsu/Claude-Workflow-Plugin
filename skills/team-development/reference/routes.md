# Routes for refactoring and performance

Two kinds of work need a different start than a new feature. For both it is
not enough to write tests for the new thing: a refactor is precisely not supposed to change the behaviour,
and a performance improvement can only be proven with a measurement.

Applies to `team-development` and `small-change`. The team lead names the route in the
shared brief (`Route: refactor` or `Route: performance`) and to the human before the start in
one sentence. A story does not mix the routes with a new feature: refactor and new
feature are separate slices with separate commits, the refactor first.

## Refactor: pin down the behaviour first

A refactor (moving code, merging, splitting, renaming, swapping a dependency)
has a single criterion: **The observable behaviour stays the same.**

1. **Find the places.** List every place the refactor touches and its callers (code graph
   via `workflow:graph`, otherwise search). What hangs there belongs in the brief.
2. **Characterisation tests.** The `test-author` writes tests that pin down today's behaviour,
   even where it looks odd: normal cases, edge cases, error paths,
   outputs word for word (golden files), side effects such as written files or
   outside calls. Unlike otherwise, these tests are **green on the old state**.
   If there is no way to test (code cannot be called), it names the smallest seam a
   test would need; the team lead decides with the human.
3. **Counter-check.** The `test-author` shows for at least one test per touched place
   that it fires: in a throwaway copy of the project outside the working folder
   change a value in the code, test red. In the project itself it changes no code, not even
   briefly (write access only for tests). A test that stays green with wrong behaviour
   pins down nothing.
4. **A commit of its own** with the characterisation tests, before any change to the code.
5. **Refactor.** The `implementer` rebuilds; nobody changes the characterisation tests. If
   one turns red, that is a change of behaviour: stop and show the human. If the
   human wants the change, it becomes a story of its own with a criterion of its own.
6. **Acceptance.** The characterisation tests are unchanged and green (`weaknesses.py`
   shows every change to them). Odd behaviour that the tests pin down is listed as an
   open question in the pull request, not as a silent correction.

## Performance: measure before, measure the same way after

A performance improvement (load time, response time, memory, throughput) is only as good
as its measurement. Without a number before and a number after under equal conditions there is
no evidence.

1. **Criterion with a number.** The criterion names metric, target value and condition, for
   example "p95 of the response time of /reports below 1 s with 20 concurrent requests
   on the test data set". If the number is missing, the team lead clarifies it with the human
   before anything is changed.
2. **Measure command.** A command that prints the metric: `measure_command` in
   `.claude/workflow.json`, otherwise in the shared brief. It runs locally or against a
   test environment released for this purpose, never against production.
3. **Measure before.** On the starting state at least five runs after a warm-up run,
   same machine, same data, same build mode. Recorded are median, spread
   (smallest and largest value), commit, command and conditions in
   `evidence/shared/measurement-before.md`. If the measurement spreads so much that the target value
   disappears in it, first make the measurement stable.
4. **Cause before change.** First measure where the time goes (profiler, query plan,
   network waterfall), then change. A guess without a measurement is a hypothesis in
   the sense of `workflow:debugging` and is checked on its own.
5. **Function stays.** The existing tests stay green; where the behaviour is touched,
   the refactor route also applies.
6. **Measure the same way after.** The same command, the same conditions, the same number of
   runs, in `measurement-after.md`. An improvement only counts if it is larger than
   the spread of both measurements. The pull request names both numbers side by side.
7. **Acceptance.** Acceptance measures once more itself (skill `team-acceptance`). If the module
   `ops` is switched on, the `performance-benchmarker` checks the setup and evaluation of the
   measurement.
