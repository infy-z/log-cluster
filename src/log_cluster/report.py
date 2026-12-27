"""Markdown and JSON reports for clustering results."""
from __future__ import annotations

import json

from .cluster import ClusterResult


def render_markdown(result: ClusterResult) -> str:
    lines = [
        "# log-cluster report",
        "",
        f"{result.total_lines} lines -> {len(result.clusters)} clusters",
        "",
        "| # | Count | Severity | Fingerprint | First seen | Last seen | Signature |",
        "|---|------:|----------|-------------|------------|-----------|-----------|",
    ]
    for i, c in enumerate(result.clusters, 1):
        sig = c.signature.replace("|", "\\|")
        lines.append(
            f"| {i} | {c.count} | {c.severity} | `{c.fingerprint}` "
            f"| {c.first_seen or '-'} | {c.last_seen or '-'} | {sig} |")
    lines += ["", "## Representative samples", ""]
    for i, c in enumerate(result.clusters, 1):
        lines.append(f"{i}. `{c.fingerprint}` x{c.count} — {c.sample}")
    lines.append("")
    return "\n".join(lines)


def render_json(result: ClusterResult) -> str:
    data = {
        "total_lines": result.total_lines,
        "cluster_count": len(result.clusters),
        "clusters": [
            {
                "fingerprint": c.fingerprint,
                "signature": c.signature,
                "count": c.count,
                "severity": c.severity,
                "severities": c.severities,
                "first_seen": c.first_seen,
                "last_seen": c.last_seen,
                "sample": c.sample,
            }
            for c in result.clusters
        ],
    }
    return json.dumps(data, indent=2) + "\n"
