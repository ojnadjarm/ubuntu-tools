# <Title: the task in the words an agent would search for>

Index: <what it does> · triggers: <search words> · verified <YYYY-MM-DD>  (INDEX.md row; `guide index --write`)

Ticket: T<nn> · Last verified: <YYYY-MM-DD> by <how: test run, command, measurement>

## When to use
<One or two lines: the situation this guide answers. Also: when NOT to use it, and what to use instead.>

## The path we took
<What existed, what was chosen, why; the architecture in a few lines or a table.>

## Exact commands
```bash
<copy-pasteable commands, in order, with the real paths>
```
<Machine values (hosts, tailnet names, IPs, MACs, home paths, users, passwords) only as placeholders: `<tailnet-fqdn>`, `<lan-ip>`, `~`, `$HOME`; the real ones live in config.env. `bin/tests/no-machine-values.test.sh` must pass.>

## Pitfalls (measured)
- <What went wrong or nearly did, with the number that proves it: timings, sizes, error rates, counts.>
<New CLI in ~/agents/bin: run `~/agents/install.sh --links` or live sessions get "command not found" (T287: brief-lint and claims, 2026-10-18; `bin/tests/bin-links.test.sh` fails while one is unlinked).>

## Links
- Code: <paths>
- Tests: <paths and how to run them>
- Design / results: <research paths>
