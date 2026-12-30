# log-cluster — cluster log lines by failure signature

Thousands of log lines usually mean a handful of distinct failures repeated.
**log-cluster** masks the variable parts of each line (timestamps, UUIDs,
IPs (v4/v6), emails, quoted values, paths, hex, numbers), fingerprints the remaining signature, and
groups repeats with counts, severity, first/last seen, and a representative
sample — so you read 5 failures, not 5,000 lines.

Standalone extraction of the log-clustering idea used in
[Anexo - Debug Agent](https://github.com/infy-z/anexo-debug-agent).
Zero dependencies, no API keys, Python 3.10+.

## Install

```bash
pip install .
```

## Quickstart

```bash
log-cluster summarise examples/sample.log --top 3
# 18 lines -> 5 clusters
#      8  ERROR     ...  db connection refused host <ip> retry <n>
#      5  WARN      ...  slow query took <n>ms on <path>
#      3  ERROR     ...  payment gateway timeout after <n>s for order <n>

log-cluster cluster app.log --out report.md --json report.json
cat app.log | log-cluster cluster - --min-count 2
```

Terminal output is light green — Doom green — when you run it in a
terminal. Piped output and report files stay plain, `NO_COLOR` is
respected, and `--color always|never` overrides either way.

Input can be plain text, JSONL (`message`/`msg`/`event`, `level`/`severity`,
`timestamp`/`time`/`ts`), or a mix of both — the same failure in text and
JSONL form clusters together. Severity (`TRACE`…`CRITICAL`) is extracted per
line; each cluster reports its highest severity and per-severity counts.

## Library use

```python
from log_cluster import cluster_lines, normalise, fingerprint

result = cluster_lines(open("app.log"))
for c in result.clusters:
    print(c.count, c.severity, c.fingerprint, c.signature)
```

## How it works

1. **Normalise** — ordered masking rules replace timestamps (`<ts>`), UUIDs,
   emails, URLs, IPs, Windows/Unix paths, hex literals/blobs, and numbers
   (including unit-suffixed values like `250ms`) with placeholders.
2. **Fingerprint** — first 12 hex chars of the signature's SHA-256: a short,
   stable ID you can quote in tickets and alerts.
3. **Cluster** — group by signature; track count, severity, first/last seen
   (when timestamps are present), and the first raw line as a sample.
4. **Report** — Markdown table + samples, or JSON for tooling.

## Limitations, stated plainly

- Heuristic normalisation, not ML: lines cluster when their wording matches
  after masking. Reworded messages for the same root cause stay separate;
  over-masked lines can merge distinct failures. It is a triage aid, not a
  root-cause engine.
- First/last seen rely on parseable ISO-8601 timestamps in the line or JSON.
- Multi-line stack traces are treated line by line; pre-join them if needed.
- Samples are raw lines: review reports before sharing if your logs contain
  secrets or personal data.

## Development

```bash
python -m unittest discover -s tests -v   # 23 tests
```

CI runs the test suite and a CLI smoke test on Python 3.10–3.12.

## License

MIT — see [LICENSE](LICENSE).
