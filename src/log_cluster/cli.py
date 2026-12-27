"""CLI: `log-cluster cluster| summarise`. Exit 0 ok, 1 error."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .cluster import cluster_lines
from .report import render_json, render_markdown


def _read(paths: list[str]) -> list[str]:
    lines: list[str] = []
    for path in paths:
        if path == "-":
            lines.extend(sys.stdin.read().splitlines())
        else:
            lines.extend(Path(path).read_text(encoding="utf-8", errors="replace").splitlines())
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="log-cluster",
        description="Cluster log/error lines by failure signature.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_cluster = sub.add_parser("cluster", help="cluster log files, write reports")
    p_cluster.add_argument("files", nargs="+", help="log files, or - for stdin")
    p_cluster.add_argument("--out", help="Markdown report path")
    p_cluster.add_argument("--json", help="JSON report path")
    p_cluster.add_argument("--min-count", type=int, default=1)

    p_sum = sub.add_parser("summarise", help="print top clusters to stdout")
    p_sum.add_argument("files", nargs="+", help="log files, or - for stdin")
    p_sum.add_argument("--top", type=int, default=10)
    p_sum.add_argument("--min-count", type=int, default=1)

    args = parser.parse_args(argv)
    try:
        result = cluster_lines(_read(args.files), min_count=args.min_count)
    except OSError as exc:
        print(f"log-cluster: {exc}", file=sys.stderr)
        return 1

    if args.command == "cluster":
        if args.out:
            Path(args.out).write_text(render_markdown(result), encoding="utf-8")
        if args.json:
            Path(args.json).write_text(render_json(result), encoding="utf-8")
        if not args.out and not args.json:
            print(render_markdown(result))
        else:
            print(f"{result.total_lines} lines -> {len(result.clusters)} clusters")
    else:
        print(f"{result.total_lines} lines -> {len(result.clusters)} clusters")
        for c in result.clusters[: args.top]:
            print(f"{c.count:>6}  {c.severity:<8}  {c.fingerprint}  {c.signature}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
