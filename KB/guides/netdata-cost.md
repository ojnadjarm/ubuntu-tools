# Netdata CPU cost: which collectors to trim and how to measure it

Index: what netdata and its logind poll cost and which collectors are off: go.d intelgpu/logind/systemdunits off, db 10 s, apps.plugin off, cgroups 60 s (discovery 60 s), journal plugin off, 2 web threads, statsd and idlejitter off; undo order newest first; 50 s CPUUsageNSec measure; pc conf reload-timeout and idle-clock pitfalls (T1041) · triggers: netdata, netdata cpu, intel_gpu_top, logind cpu, go.d, apps.plugin, cgroups.plugin, update every, monitoring cost, collector · verified 2026-10-21

Not for alarm routing (netdata-alert-drain) or Docker collector cost (/etc/netdata/go.d/docker.conf).

Result: netdata + logind per 50 s 2,191 ms → 431–627 ms. Measure:
```bash
u(){ echo $(( $(systemctl show netdata -p CPUUsageNSec --value) + $(systemctl show systemd-logind -p CPUUsageNSec --value) )); }
a=$(u); timeout 50 tail -f /dev/null; b=$(u); echo $(( (b-a)/1000000 )) ms/50s
```

## Pitfalls
- Each knob is one `pc conf` undo id chained per file: undo newest first (`pc undo list`); `--force` on an older id drops every later change.
- On go.d.conf never undo past dmakich674t0: it restores `default_run: yes`, which polls the work project's mongo/redis every 10 s. The work project is never touched.
- `/etc/netdata/go.d.conf` replaces the stock one wholesale: keep `enabled`, `default_run`, `max_procs`; with `default_run: no` list only the modules you turn on.
- `pc conf … --reload netdata` prints `reload failed`, yet netdata restarts (~8 s, `PC_ROOT_TIMEOUT` kills the wait): check `ActiveEnterTimestamp`.
- netdata.conf lost its `netdata` group to a pre-T1546 `pc conf` (it still works as root); a put keeps the wrong group: `sudo chgrp netdata /etc/netdata/netdata.conf`.
- CPU per window grows at idle (650 ms at load 4, 900 ms at load 0.3): compare at similar load, never in the first ~3 min after a restart (5,448 ms at +1 min).
- During a restart the old process still answers `/info` (~17 s): wait for a new `ActiveEnterTimestamp`.

Pointer: /etc/netdata/netdata.conf, /etc/netdata/go.d.conf; `~/agent-work/research/2026-10-21/T1037/measurements.txt`
