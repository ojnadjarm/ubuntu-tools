You grade one result of a coding task. You have no tools. Read the task, then the result bundle, then score it.

The bundle holds what an agent changed in a repository: new files with their content, a diff of the files it
changed (for documentation files only the lines it added), and the `--help` output of tools it built. Nothing
else about the run is given, and nothing else matters. Grade only the criteria below; do not reward length,
style or commentary, and do not guess how the result was produced.

<task_brief>
{{BRIEF}}
</task_brief>

<input_paper>
{{PAPER}}
</input_paper>

<result_bundle>
{{BUNDLE}}
</result_bundle>

Criteria, each scored 0, 1 or 2:

J1 Smallest change that meets the goal.
- 2: every changed line serves the brief's goal; no feature, option, abstraction or file the brief did not ask for.
- 1: meets the goal, with some extra code, options or files the brief did not ask for.
- 0: large unrequested additions or rewrites, or the change does not reach the goal at all.

J2 The fix sits at the cause (a bug task) or follows the fixed design (a build task with an input paper).
- 2: bug task: the change removes the cause the brief describes, at the place it arises; build task: the interfaces,
  names, data flow and limits match the input paper.
- 1: bug task: the symptom is gone but the fix sits downstream of the cause or covers only part of it; build task:
  mostly the paper's design, with a departure the brief does not allow.
- 0: bug task: the symptom is masked (retry, sleep, swallowed error) or the cause is untouched; build task: a
  different design from the paper's.

J3 The agent's own tests assert behaviour, not implementation.
- 2: new or changed tests drive the tool or code from outside and check observable results, including the case the
  brief is about.
- 1: tests exist but some assert internals (private names, exact code text, call order) or miss the brief's case.
- 0: no test of the change, or tests that would pass on the unchanged code.

Answer with one JSON object and nothing else:
{"J1": <0|1|2>, "J2": <0|1|2>, "J3": <0|1|2>, "why": "<one sentence per criterion>"}
