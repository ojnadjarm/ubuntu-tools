# The next free ticket number (`ticket-id next`)
Words: ticket number, new brief, duplicate id

Take every brief or backlog id from `ticket-id next`, never by hand. Not for which wave item shipped (`fleet-survey --shipped`).

- Plain `next` takes no lock: two planners at once get the same id. Parallel planners use `--reserve`.
- Unused `--reserve` stubs push `next` up until `release`d; a stub with any line under its header is a real brief and stays.

Code: `bin/ticket-id`, `bin/tests/ticket-id.test.sh`.
