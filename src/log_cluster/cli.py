"""CLI: `log-cluster cluster|summarise`. Exit 0 ok, 1 error.

Terminal output is light green (Doom green) when stdout is a TTY.
Piped output, report files, and NO_COLOR stay plain; use
``--color always|never`` to override.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .cluster import cluster_lines
from .report import render_json, render_markdown

GREEN = "\033[92m"  # light green
RESET = "\033[0m"


def _use_color(mode: str, stream=None) -> bool:
    """Decide whether to colour terminal output.

    ``always`` forces colour, ``never`` disables it, and ``auto``
    (the default) colours only a real terminal and honours NO_COLOR.
    """
    if mode == "always":
        return True
    if mode == "never":
        return False
    if "NO_COLOR" in os.environ:
        return False
    stream = sys.stdout if stream is None else stream
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty())


def _paint(text: str, colour: bool) -> str:
    if not colour:
        return text
    return "\n".join(f"{GREEN}{line}{RESET}" if line else line
                     for line in text.split("\n"))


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
    p_cluster.add_argument("--color", choices=("auto", "always", "never"),
                           default="auto",
                           help="light-green terminal output (default: auto)")

    p_sum = sub.add_parser("summarise", help="print top clusters to stdout")
    p_sum.add_argument("files", nargs="+", help="log files, or - for stdin")
    p_sum.add_argument("--top", type=int, default=10)
    p_sum.add_argument("--min-count", type=int, default=1)
    p_sum.add_argument("--color", choices=("auto", "always", "never"),
                       default="auto",
                       help="light-green terminal output (default: auto)")

    args = parser.parse_args(argv)
    colour = _use_color(args.color)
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
            print(_paint(render_markdown(result), colour))
        else:
            print(_paint(
                f"{result.total_lines} lines -> {len(result.clusters)} clusters",
                colour))
    else:
        lines = [f"{result.total_lines} lines -> {len(result.clusters)} clusters"]
        for c in result.clusters[: args.top]:
            lines.append(
                f"{c.count:>6}  {c.severity:<8}  {c.fingerprint}  {c.signature}")
        print(_paint("\n".join(lines), colour))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
