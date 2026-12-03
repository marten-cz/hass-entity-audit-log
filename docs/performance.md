# Performance

Measured on 2026-12-02 with `tests/bench_performance.py` on a 3-core QEMU x86_64
virtual machine (ext4), Python 3.14, Home Assistant 2026.10.4 test instance. The
machine also ran unrelated workloads (1-minute load average about 5.5 when the
run began), so treat figures as indicative. **No Raspberry Pi was measured**;
expect it to be several times slower.

## Event processing

| Workload | Result |
|---|---|
| Ignored sensor telemetry (20 000 events) | about 10 µs extra CPU per event |
| Burst of 5 000 user commands, each with a state change | about 0.8 ms extra CPU per command; 1 200 commands/s; none dropped |
| Final flush after the burst | 0.16 s |
| Memory with 2 000 pending commands (the hard cap) | about 10 MB held, 19 MB peak, 5 MB after expiry (caches) |

CPU figures are differences against the same workload without the integration;
memory tracing was active during the audited burst, which inflates its CPU cost.
The burst ran far above normal household activity. Memory was measured with
`tracemalloc` (Python allocations only).

## Storage and queries (500 000 records)

Insert: about 21 000 records/s in batches of 200. Size: 420 MB with minimal
synthetic records (840 bytes each); records produced by the engine in the burst
test took about 1.5 KB each.

| Query (median of 3) | ms |
|---|---|
| Page of today's records | 0.8 |
| Page 1 / page 200, all time | 5 / 9 |
| One entity | 1.2 |
| One user, 30 days | 1.5 |
| Attribute filter, today | 2.1 |
| Text search, today / all time | 1.8 / 204 |
| Related events | 0.1 |
| Overview, today / 30 days | 28 / 97 |
| Entities view, all time | 54 |
| Users view, all time | 182 |
| Filter choices | 3 |

All queries run off the event loop with a 15 second limit. Ordinary pages use
indexes (checked by a test with `EXPLAIN QUERY PLAN`); counting an unfiltered
result still walks an index. Text search scans the selected time range.

## Reproduce

```bash
pytest tests/bench_performance.py -s -o python_files='bench_*.py' --show-capture=no
```
