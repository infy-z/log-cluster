# log-cluster report

18 lines -> 5 clusters

| # | Count | Severity | Fingerprint | First seen | Last seen | Signature |
|---|------:|----------|-------------|------------|-----------|-----------|
| 1 | 8 | ERROR | `59d51a1559f6` | 2026-12-27T10:01:00Z | 2026-12-27T10:08:00Z | db connection refused host <ip> retry <n> |
| 2 | 5 | WARN | `363a814c6c78` | 2026-12-27T10:11:00Z | 2026-12-27T10:15:00Z | slow query took <n>ms on <path> |
| 3 | 3 | ERROR | `4c01a8f960c8` | 2026-12-27T10:21:00Z | 2026-12-27T10:23:00Z | payment gateway timeout after <n>s for order <n> |
| 4 | 1 | INFO | `22fd52fa7472` | 2026-12-27T10:31:00Z | 2026-12-27T10:31:00Z | health check ok |
| 5 | 1 | INFO | `02353d19d764` | 2026-12-27T10:30:00Z | 2026-12-27T10:30:00Z | startup complete |

## Representative samples

1. `59d51a1559f6` x8 — 2026-12-27T10:01:00Z ERROR db connection refused host 10.0.0.1 retry 1
2. `363a814c6c78` x5 — 2026-12-27T10:11:00Z WARN slow query took 937ms on /var/log/app/worker-1.log
3. `4c01a8f960c8` x3 — {"timestamp": "2026-12-27T10:21:00Z", "level": "error", "message": "payment gateway timeout after 21s for order 1001"}
4. `22fd52fa7472` x1 — 2026-12-27T10:31:00Z INFO health check ok
5. `02353d19d764` x1 — 2026-12-27T10:30:00Z INFO startup complete
