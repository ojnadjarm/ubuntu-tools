# Invoicing: draft, issue and track the owner's freelance invoices (series YYYY-C-NN)

Index: the owner's invoices: draft, issue, list, paid, PDF with ONJ logo, series YYYY-C-NN, private ledger ~/invoices, Verifactu deadline 1 Jul 2027 (T134); skill /invoice · triggers: invoice, invoices, factura, facturas, bill, billing, monthly invoice, september invoice, ledger, paid, unpaid, iva, irpf, verifactu, autónomo, moodle invoice, pdf invoice · verified 2026-10-20

Skill `/invoice`; data private in `~/invoices/`. Issue only on the owner's word (`invoice issue <draft>`).
Records snapshot the client's billing data, so editing `clients.json` never changes old invoices.

## Pitfalls (measured)
- Verifactu (RD 1007/2023, AEAT FAQ checked 2026-09-28): self-made invoicing software is a SIF its developer must
  certify; applies in Catalonia and to foreign clients. RDL 15/2025: 1 Jan 2027 (IS taxpayers), **1 Jul 2027 for
  autónomos**. This CLI is fine until then, not after: then certified software (Invoice Ninja self-hosted has no Verifactu).
- A future date returns the latest ECB rate: re-run `new` on the issue day.
- Python's default User-Agent gets HTTP 403 from api.frankfurter.app; use `api.frankfurter.dev/v1` with a UA header.
- Bare `.quantize()` is half-even (10.05 x 2.5 billed 25.12): every amount rounds ROUND_HALF_UP. Decimal is not JSON-
  serialisable: amounts are stored as strings.
- Chrome needs its own `--user-data-dir` per run or it clashes with an open profile.

Code and tests: `~/.claude/skills/invoice/scripts/` (`selftest.sh`).
