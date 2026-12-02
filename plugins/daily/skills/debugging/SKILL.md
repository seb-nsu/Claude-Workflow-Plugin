---
name: debugging
description: Finds the cause of a bug before anything is changed: a loop that shows the bug, hypotheses checked one by one, fix with a test. For bugs, red tests or crashes with an unclear cause and before every second fix attempt.
---

# Debugging

Guessing costs more than searching. No fix before the cause is proven.

## 1. Build the loop

Build a way that shows the bug with one command and can be repeated quickly. Before that,
do nothing else.

- Preferred: a failing test at the place where the bug becomes visible.
- Otherwise: a short script, a `curl`, a CLI call with fixed inputs, a comparison
  of two outputs, a test run in the browser with Playwright.
- Rare bugs: increase the repetitions (loop with 50 runs, fixed seed)
  until the bug shows up in most runs.

The loop must show the symptom the human described, not a similar one.
If no loop succeeds, stop and say what is missing (access, data, environment).

If there is a version in which it still worked, narrow it down with `git bisect run <loop>`.

## 2. Check hypotheses

1. Read the error message and the stack trace completely.
2. Write down three to five hypotheses, each with a prediction: "If X is the cause,
   then Y shows …".
3. Check one after the other, with one change or measurement per run. Targeted
   output at the boundaries (input, intermediate result, output) helps; mark it with
   a shared prefix so that it can be found and removed later.
4. Strike out and name refuted hypotheses. Fix nothing that is not confirmed.

After three unsuccessful rounds: stop and talk to the human. Often an
assumption about the structure is wrong then, not the code at the place under investigation.

## 3. Fix

1. Turn the loop into a permanent test if it is not one yet. It is red.
2. Fix the cause at the place where it arises, not where it shows.
3. Test green, then run the project's full check command.
4. Remove all output with the prefix from step 2.

## 4. Report

Cause in one sentence, evidence (test name), change, refuted hypotheses in one line.
If the cause was a pitfall that can come back, suggest a line for the CLAUDE.md.
