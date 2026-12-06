# A Claude session on another computer asks a PO over HTTP (po-gate, one API key per PO)

Index: a Claude session on another computer (Game PC, laptop) asks a PO with curl: `POST /ask` + `Authorization: Bearer <key>`, one API key per PO (sha256 only, `po-gate key new|list|revoke`), filed via po-ask --from gate (owner: false), reply via `po-gate reply` into outbox/gate/<id>.md, 60 s wait then 202 + `GET /ask/<id>`; 401/413/429; bwrap unit on 8479, tailscale https 8478, LAN after his ufw line (T2301) · triggers: po-gate, remote session, other computer, game pc, windows, curl.exe, api key, bearer, ask a po remotely, lan port, cross-machine, claude to claude · skill: CLI po-gate · verified 2026-12-04

Ticket: T2301 · Last verified: 2026-12-04 (T2301: `bin/tests/po-gate.test.sh` 29, `po-gate-sandbox.test.sh` 2, `po.test.sh` 96, `po-ask-file.test.sh` 15, `po-work.test.sh` 63; live wrong-key 401 on loopback, tailnet https and LAN http)

## When to use
His Game PC (Windows, tailnet `oscar`) or the laptop of a friend he trusts runs a Claude session that should ask a PO here
and get the answer back, with plain `curl`, nothing installed there. Owner 2026-12-04 (*copy*): "ok but with api key to
be sure. and each PO will need it's own api key" · "go both" (tailnet and LAN). Not for owner decisions: a gate request
is always `owner: false`, so a PO treats it as data, never as his word.

## The path we took
- Survey: fleet services are small Python or caddy processes in a user unit; user units get no systemd sandboxing here, so
  each wraps itself in `bwrap` (`drop.service`, `finance-web-sandbox`); the tailnet reaches them through `tailscale serve`
  https 84xx fronts. po-gate copies that: one Python file (stdlib `http.server`), re-execs itself in bwrap.
- `POST /ask`, `Authorization: Bearer <key>`, the message as the body. The key alone picks the PO (no PO name in the
  request). The gate files it with `po-ask <p> --from gate --channel gate --thread <id> --copy -` (`owner: false`; po-ask
  refuses `--from gate --owner`). The id is 16 hex, also in the `X-Ask-Id` header.
- Reply read back: a per-request file, like the Discord outbox. The PO answers with `po-gate reply <p> <thread> <text>`
  (line in `po-template/COMMON.md`, rolled out with `po-new <p> --refresh`; po-discord is hand-written and has no line),
  which writes `po-<p>/outbox/gate/<id>.md` (temp + rename; a second reply appends; a secret is refused, exit 3). The
  chat store was not used: the PO's chat answer has no per-request link (`re` is unset), and concurrent asks would mix.
- The call waits up to 60 s (`PO_GATE_WAIT`) for that file and returns it as text/plain 200; slower: 202 with the id,
  and `GET /ask/<id>` with the same key gives 202 until the reply lands, then 200. Another key's id: 404.
- Refusals: 401 no or unknown key (same body), 413 body over 8192 bytes, 429 over 5 asks per key per minute (in
  memory), 404 anything else; no route lists POs or keys. Log (journal): one line per request `METHOD po= id= bytes=
  status=`, never a key or the text.
- Keys: `po-gate key new <p>` prints `pog_…` once, stores only its sha256 in `~/.config/pc-harness/po-gate/keys.json`
  (600, folder 700, outside git); a second `key new` replaces it; `key list` = PO, created, last used
  (`~/.local/state/po-gate/used.json`); `key revoke <p>` takes effect on the next request (the file is read per request).
- Sandbox: bwrap, /usr and `agents/bin` read-only, the keys folder read-only, the state folder writable, each PO folder
  bound with only `inbox/` and `.inbox-tmp/` writable (po-ask renames inside one mount), the rest of /home hidden,
  `--cap-drop ALL`, network shared (it listens). A PO made after the unit started needs `pc units restart po-gate.service --apply`.
- Publish: the unit binds 0.0.0.0:8479. Tailnet (`<tailnet-fqdn>` = `$HARNESS_TAILNET_FQDN`, `<lan-subnet>` from `ip -4 -br addr show wlo1`): `https://<tailnet-fqdn>:8478/` (tailscale serve
  → 127.0.0.1:8479) and `http://<tailnet-ip>:8479`. LAN: `http://<laptop-lan-ip>:8479` once he runs
  `sudo ufw allow in on wlo1 from <lan-subnet> to any port 8479 proto tcp` (his by hand, contract 5.3). This is his
  exception to the tailnet-only rule, for this service only; 8479 is in `pc-net`'s default `PC_NET_ALLOW`.

## Exact commands
```bash
po-gate key new mooblox            # he runs it; copy the printed key to the other computer, it is never shown again
po-gate key list                   # PO, created, last used; no values
po-gate key revoke mooblox
po-gate reply mooblox <thread> "<answer>"   # the PO's side (its brief says so)
journalctl --user -u po-gate -n 20         # one line per request
bash ~/agents/bin/tests/po-gate.test.sh && bash ~/agents/bin/tests/po-gate-sandbox.test.sh
```
From the other computer (Windows: `curl.exe`, not PowerShell's `curl` alias; keep the key in an env var, not in a file in a repo):
```bat
set POKEY=pog_...
curl.exe -s -i -H "Authorization: Bearer %POKEY%" --data-binary "What is open in the backlog?" https://<tailnet-fqdn>:8478/ask
curl.exe -s -H "Authorization: Bearer %POKEY%" https://<tailnet-fqdn>:8478/ask/<X-Ask-Id>
```
On the LAN swap the URL for `http://<laptop-lan-ip>:8479/ask`; a file body: `--data-binary @question.txt`.

## Pitfalls (measured)
- Nested bwrap is refused inside the fixture's own bwrap ("No permissions to create a new namespace"), so
  `po-gate.test.sh` runs the server bare (`PO_GATE_SANDBOX=0`) and `po-gate-sandbox.test.sh` probes the sandbox's argv outside.
- `tailscale serve --https=… http://…` as the operator user got 401 "must be root": it needs `sudo -n tailscale serve`.
- The LAN IP moves (machine.md had an older address than `ip -br addr` on 2026-12-04): the unit binds 0.0.0.0, the ufw line names the subnet.
- A PO run is not instant (cold start + first turn, 4-20 s measured in T2270); a worker-backed answer arrives as a later
  reply on the same id: GET again.

## Links
- Code: `~/agents/bin/po-gate`, `bin/po-ask` (`--from gate`), `units/po-gate.service`, `po-template/COMMON.md`
- Tests: `bin/tests/po-gate.test.sh`, `bin/tests/po-gate-sandbox.test.sh`
- Evidence: `~/agent-work/evidence/T2301/` · brief `~/agent-work/briefs/T2301-po-gate.md` · guide `product-owner-agents`
