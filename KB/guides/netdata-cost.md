# Which netdata collectors are off and why
Words: netdata cpu, collector

Not for alarm routing (netdata-alert-drain) or Docker collector cost (/etc/netdata/go.d/docker.conf).

Result: netdata + logind per 50 s 2,191 ms → 431–627 ms. Measure:
```bash
u(){ echo $(( $(systemctl show netdata -p CPUUsageNSec --value) + $(systemctl show systemd-logind -p CPUUsageNSec --value) )); }
a=$(u); timeout 50 tail -f /dev/null; b=$(u); echo $(( (b-a)/1000000 )) ms/50s
```

- Each knob is one `pc conf` undo id chained per file: undo newest first (`pc undo list`); `--force` on an older id drops every later change.
- On go.d.conf never undo past dmakich674t0: it restores `default_run: yes`, which polls the work project's mongo/redis every 10 s. The work project is never touched.
- `/etc/netdata/go.d.conf` replaces the stock one wholesale: keep `enabled`, `default_run`, `max_procs`; with `default_run: no` list only the modules you turn on.
- `pc conf … --reload netdata` prints `reload failed`, yet netdata restarts (~8 s, `PC_ROOT_TIMEOUT` kills the wait): check `ActiveEnterTimestamp`.

Code: /etc/netdata/netdata.conf, /etc/netdata/go.d.conf; `~/agent-work/research/2026-10-21/T1037/measurements.txt`
