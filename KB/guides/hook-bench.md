# Time the tool-call hooks
Words: slow hooks, hook latency

Every hook runs on each tool call: time it with `hook-bench -n 50` before and after a change.

- A bare `python3 -IS -c pass` costs ~8 ms here: a python hook starts there; gate on bytes before `import json`.

Code: `bin/hook-bench`, `bin/tests/hook-bench.test.sh`.
