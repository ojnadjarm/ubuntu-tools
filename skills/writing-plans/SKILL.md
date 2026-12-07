---
name: writing-plans
description: Write the implementation plan before touching code. Use for a spec or requirements for a multi-step task.
---

# Writing Plans

Plan for an engineer with zero context on this codebase and shaky test design: every file to touch, the code, the
tests, how to run them. DRY, YAGNI, TDD.

Save to `~/agent-work/research/YYYY-MM-DD/<ticket>/<ticket>-plan.md` unless the brief names a location.

## Before the tasks

- Several independent subsystems: one plan each; each yields working, testable software on its own.
- Map the files first: one clear responsibility each, focused over large, files that change together live together;
  in an existing codebase follow its patterns (split an unwieldy file only when you touch it).
- A task is the smallest unit with its own test cycle that a reviewer could reject while approving its neighbour:
  fold setup, config, scaffolding and docs into the task that needs them. A step is one 2-5 minute action
  (write the failing test, see it fail, minimal code, see it pass).

## Plan Document Header

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** implement one task per request, then stop. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

**Spec:** [path to the spec/design doc this plan implements — the plan
argues from the spec, so the spec travels with it; executors read both]

## Global Constraints

[The spec's project-wide requirements — version floors, dependency limits,
naming and copy rules, platform requirements — one line each, with exact
values copied verbatim from the spec. Every task's requirements implicitly
include this section.]

## Review Focus

[The five input classes or failure modes the spec implies but no task's
tests exercise that are most likely to bite a person using this software
— one line each, naming the input or condition and the behavior a
reasonable person would expect, most likely first. The spec is a vision
document: it says what the software must do, not everything it will
meet, and its silence on an input is not permission for that input to
break the program. Write the list here, once, with the spec in front of
you. Then, for each line, add the test that pins it to the task that
owns the code, in that task's own step style.]

---
```

## Task Structure

````markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`

**Interfaces:**
- Consumes: [what this task uses from earlier tasks — exact signatures]
- Produces: [what later tasks rely on — exact function names, parameter
  and return types. A task's implementer sees only their own task; this
  block is how they learn the names and types neighboring tasks use.]

- [ ] **Step 1: Write the failing test**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL with "function not defined"

- [ ] **Step 3: Write minimal implementation**

```python
def function(input):
    return expected
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/path/test.py::test_name -v`
Expected: PASS
````

## No placeholders

`plan-lint <plan>` catches TBD/TODO, "implement later", "fill in details", "similar to Task N". Also never: "add
error handling" or "handle edge cases" without the code, "write tests" without the test code, a step that says what
without showing how, a type or function no task defines.

## Self-review (yourself, not a subagent)

1. Spec coverage: every requirement points at a task; add the missing tasks.
2. Type consistency: names and signatures in later tasks match earlier ones (`clearLayers()` vs `clearFullLayers()` is a bug).
3. Review Focus: the five uncovered inputs most likely to bite go in that section, each with its test in the owning
   task; an empty section means you checked.

Fix inline, no second review.

## Handoff

Stop after the plan; report its path in at most six lines. The plan approves the document, not the build:
implementation waits for an explicit "implement it", one task per request.
