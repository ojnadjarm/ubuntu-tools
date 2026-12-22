# Which lines of FOLLOWUPS.md are done, due or open
Words: followups, seeds

`shipped?` is a hint: read the named history line before striking; strike only the shipped sentence
(`- ~~<text>~~ (shipped T<n>, checked T<you>)`). Give a seed a date (`due 10-21`) or it is never due.
Inside a `check:` use `$(…)`, never backticks: `le $(cpu '/cpp-hot\.') 250`.
Not for backlog items: `fleet-survey --shipped`. Status rules, `check:` syntax and helpers: `followups --help`.

Code: `bin/followups`, `bin/tests/followups.test.sh`.
