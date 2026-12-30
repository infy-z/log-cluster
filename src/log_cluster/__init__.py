"""log-cluster: cluster log/error lines by failure signature.

Standalone extraction of the log-clustering idea used in Anexo - Debug
Agent: mask variable parts, fingerprint the signature, group repeats.
Zero dependencies, no API keys.
"""
from .cluster import Cluster, ClusterResult, Record, cluster_lines, parse_line
from .normalise import fingerprint, normalise

__version__ = "0.1.2"
__all__ = ["Cluster", "ClusterResult", "Record", "cluster_lines",
           "parse_line", "fingerprint", "normalise", "__version__"]
