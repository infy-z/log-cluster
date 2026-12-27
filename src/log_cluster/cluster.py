"""Parse log lines (text or JSONL) and cluster them by failure signature."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from .normalise import fingerprint, normalise

_SEVERITY_ALIASES = {
    "TRACE": "TRACE", "DEBUG": "DEBUG", "INFO": "INFO",
    "WARN": "WARN", "WARNING": "WARN",
    "ERROR": "ERROR", "ERR": "ERROR",
    "CRITICAL": "CRITICAL", "FATAL": "CRITICAL",
}
_SEVERITY_RANK = {"UNKNOWN": 0, "TRACE": 1, "DEBUG": 2, "INFO": 3,
                  "WARN": 4, "ERROR": 5, "CRITICAL": 6}
_SEVERITY_RE = re.compile(
    r"\b(TRACE|DEBUG|INFO|WARN|WARNING|ERROR|ERR|CRITICAL|FATAL)\b", re.IGNORECASE)
_TS_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?")


@dataclass
class Record:
    message: str
    severity: str = "UNKNOWN"
    timestamp: str | None = None
    raw: str = ""


@dataclass
class Cluster:
    signature: str
    fingerprint: str
    count: int = 0
    severity: str = "UNKNOWN"
    first_seen: str | None = None
    last_seen: str | None = None
    sample: str = ""
    severities: dict[str, int] = field(default_factory=dict)


@dataclass
class ClusterResult:
    total_lines: int
    clusters: list[Cluster]


def _severity(value: object) -> str:
    return _SEVERITY_ALIASES.get(str(value).strip().upper(), "UNKNOWN")


def parse_line(line: str) -> Record:
    """Parse one text or JSONL log line into a Record."""
    text = line.strip()
    if text.startswith("{"):
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, dict):
            message = str(obj.get("message") or obj.get("msg")
                          or obj.get("event") or text)
            severity = _severity(obj.get("level") or obj.get("severity") or "")
            if severity == "UNKNOWN":
                m = _SEVERITY_RE.search(message)
                severity = _severity(m.group(1)) if m else "UNKNOWN"
            ts = obj.get("timestamp") or obj.get("time") or obj.get("ts")
            return Record(message=message, severity=severity,
                          timestamp=str(ts) if ts else None, raw=text)
    m = _SEVERITY_RE.search(text)
    ts = _TS_RE.search(text)
    return Record(message=text,
                  severity=_severity(m.group(1)) if m else "UNKNOWN",
                  timestamp=ts.group(0) if ts else None, raw=text)


def cluster_lines(lines, min_count: int = 1) -> ClusterResult:
    """Cluster an iterable of raw log lines by normalised signature."""
    groups: dict[str, Cluster] = {}
    total = 0
    for line in lines:
        if not str(line).strip():
            continue
        total += 1
        rec = parse_line(str(line))
        signature = normalise(rec.message)
        # Strip leading timestamp/severity so text and JSONL forms of the
        # same failure cluster together; severity is tracked separately.
        signature = re.sub(r"^(?:<ts>\s*)?(?:TRACE|DEBUG|INFO|WARN|WARNING|ERROR|ERR|CRITICAL|FATAL)?\s*",
                           "", signature, flags=re.IGNORECASE)
        cluster = groups.get(signature)
        if cluster is None:
            cluster = Cluster(signature=signature,
                              fingerprint=fingerprint(signature),
                              sample=rec.raw)
            groups[signature] = cluster
        cluster.count += 1
        cluster.severities[rec.severity] = cluster.severities.get(rec.severity, 0) + 1
        if _SEVERITY_RANK[rec.severity] > _SEVERITY_RANK[cluster.severity]:
            cluster.severity = rec.severity
        if rec.timestamp:
            if cluster.first_seen is None:
                cluster.first_seen = rec.timestamp
            cluster.last_seen = rec.timestamp
    clusters = [c for c in groups.values() if c.count >= min_count]
    clusters.sort(key=lambda c: (-c.count, c.signature))
    return ClusterResult(total_lines=total, clusters=clusters)
