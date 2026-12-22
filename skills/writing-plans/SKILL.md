---
name: writing-plans
description: Write the plan before the code. Use for a plan, a spec or an architecture he asks for, when the thing has several parts.
---

# writing-plans

The reader is a worker as able as you who has not seen this conversation. Give it what it cannot find out alone:

- the goal, why he wants it, and his words about it;
- what is in, what is out, and what is still open;
- the parts, the one job of each, and what passes between them;
- the decisions, with the reason, and what already exists that we reuse;
- the traps you found while reading the code;
- for each piece of work: what he will be able to see or do when it is finished, and the one check that shows it.

Leave out the code, a test for each step and anything the worker would decide just as well. Several independent things are
several plans.

Save it in `~/agent-work/research/<date>/<ticket>/<ticket>-plan.md`. Read it once as the worker: is anything he asked for
missing? Then stop. He approves the document first; the build starts on his word.
