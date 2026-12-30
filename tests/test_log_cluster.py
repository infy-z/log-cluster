import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from log_cluster import cluster_lines, fingerprint, normalise, parse_line
from log_cluster.cli import GREEN, RESET, _use_color, main
from log_cluster.report import render_json, render_markdown


class NormaliseTests(unittest.TestCase):
    def test_timestamps_and_numbers_collapse(self):
        a = normalise("2026-12-27T10:15:30Z ERROR request 123 failed after 250ms")
        b = normalise("2026-12-27T11:02:01Z ERROR request 987 failed after 40ms")
        self.assertEqual(a, b)
        self.assertIn("<ts>", a)
        self.assertIn("<n>", a)

    def test_uuid_ip_email_hex_collapse(self):
        a = normalise("user a@b.com from 10.0.0.1 id 550e8400-e29b-41d4-a716-446655440000 token 0xdeadbeef")
        b = normalise("user x@y.org from 192.168.1.9 id 6ba7b810-9dad-11d1-80b4-00c04fd430c8 token 0x1234abcd")
        self.assertEqual(a, b)

    def test_paths_collapse(self):
        a = normalise("ERROR cannot open /var/log/app/worker-1.log")
        b = normalise("ERROR cannot open /srv/data/other/file.txt")
        self.assertEqual(a, b)
        self.assertIn("<path>", a)

    def test_ipv6_and_quoted_values_collapse(self):
        a = normalise("ERROR connect [2001:db8::1]:5432 for user 'alice smith' denied")
        b = normalise('ERROR connect [fe80::1ff:fe23:4567]:6432 for user "bob jones" denied')
        self.assertEqual(a, b)
        self.assertIn("<ip>", a)
        self.assertIn("<str>", a)

    def test_signed_scientific_and_grouped_numbers_collapse(self):
        pairs = [
            ("WARN delta=-42 rows", "WARN delta=17 rows"),
            ("WARN temp -5C rising", "WARN temp 31C rising"),
            ("ERROR took 1.2e3 ms", "ERROR took 5e2 ms"),
            ("INFO scanned 1,000 rows", "INFO scanned 250 rows"),
        ]
        for a, b in pairs:
            self.assertEqual(normalise(a), normalise(b), (a, b))

    def test_different_errors_stay_different(self):
        self.assertNotEqual(
            normalise("ERROR database connection refused"),
            normalise("ERROR disk quota exceeded"),
        )

    def test_fingerprint_stable_and_short(self):
        sig = normalise("ERROR request 1 failed")
        self.assertEqual(fingerprint(sig), fingerprint(sig))
        self.assertEqual(len(fingerprint(sig)), 12)


class ParseTests(unittest.TestCase):
    def test_severity_extraction_text(self):
        self.assertEqual(parse_line("2026-12-27 ERROR boom").severity, "ERROR")
        self.assertEqual(parse_line("[warn] slow query").severity, "WARN")
        self.assertEqual(parse_line("just a line").severity, "UNKNOWN")

    def test_jsonl_line(self):
        rec = parse_line(json.dumps(
            {"timestamp": "2026-12-27T10:00:00Z", "level": "error",
             "message": "db timeout after 30s"}))
        self.assertEqual(rec.severity, "ERROR")
        self.assertEqual(rec.timestamp, "2026-12-27T10:00:00Z")
        self.assertIn("db timeout", rec.message)

    def test_blank_lines_skipped_by_cluster(self):
        result = cluster_lines(["", "  ", "ERROR boom 1"])
        self.assertEqual(result.total_lines, 1)


class ClusterTests(unittest.TestCase):
    LINES = [
        "2026-12-27T10:00:00Z ERROR db connection refused host 10.0.0.1 retry 1",
        "2026-12-27T10:01:00Z ERROR db connection refused host 10.0.0.2 retry 2",
        "2026-12-27T10:02:00Z ERROR db connection refused host 10.0.0.3 retry 3",
        "2026-12-27T10:03:00Z WARN slow query took 900ms",
        "2026-12-27T10:04:00Z WARN slow query took 1200ms",
        "2026-12-27T10:05:00Z INFO startup complete",
    ]

    def test_groups_counts_and_order(self):
        result = cluster_lines(self.LINES)
        self.assertEqual(result.total_lines, 6)
        self.assertEqual(len(result.clusters), 3)
        top = result.clusters[0]
        self.assertEqual(top.count, 3)
        self.assertEqual(top.severity, "ERROR")
        self.assertIn("db connection refused", top.signature)

    def test_first_last_seen_and_sample(self):
        top = cluster_lines(self.LINES).clusters[0]
        self.assertEqual(top.first_seen, "2026-12-27T10:00:00Z")
        self.assertEqual(top.last_seen, "2026-12-27T10:02:00Z")
        self.assertIn("10.0.0.1", top.sample)

    def test_min_count_filter(self):
        result = cluster_lines(self.LINES, min_count=2)
        self.assertEqual(len(result.clusters), 2)

    def test_jsonl_and_text_mix(self):
        lines = self.LINES[:1] + [json.dumps(
            {"level": "error",
             "message": "db connection refused host 10.9.9.9 retry 9"})]
        result = cluster_lines(lines)
        self.assertEqual(len(result.clusters), 1)
        self.assertEqual(result.clusters[0].count, 2)


class ReportTests(unittest.TestCase):
    def test_markdown_report(self):
        md = render_markdown(cluster_lines(ClusterTests.LINES))
        self.assertIn("6 lines", md)
        self.assertIn("3 clusters", md)
        self.assertIn("db connection refused", md)

    def test_json_report_round_trip(self):
        data = json.loads(render_json(cluster_lines(ClusterTests.LINES)))
        self.assertEqual(data["total_lines"], 6)
        self.assertEqual(data["clusters"][0]["count"], 3)
        self.assertIn("fingerprint", data["clusters"][0])


class CliTests(unittest.TestCase):
    def test_cluster_command_writes_reports(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "app.log"
            src.write_text("\n".join(ClusterTests.LINES), encoding="utf-8")
            out = Path(tmp) / "report.md"
            js = Path(tmp) / "report.json"
            code = main(["cluster", str(src), "--out", str(out), "--json", str(js)])
            self.assertEqual(code, 0)
            self.assertIn("3 clusters", out.read_text(encoding="utf-8"))
            self.assertEqual(json.loads(js.read_text(encoding="utf-8"))["total_lines"], 6)

    def test_summarise_command(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "app.log"
            src.write_text("\n".join(ClusterTests.LINES), encoding="utf-8")
            self.assertEqual(main(["summarise", str(src), "--top", "2"]), 0)

    def test_missing_file_is_error_exit_1(self):
        self.assertEqual(main(["cluster", "/nonexistent/nope.log"]), 1)

    def _run_summarise(self, extra):
        import contextlib
        import io
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "app.log"
            src.write_text("\n".join(ClusterTests.LINES), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = main(["summarise", str(src), "--top", "2", *extra])
            return code, buf.getvalue()

    def test_color_always_is_light_green(self):
        code, out = self._run_summarise(["--color", "always"])
        self.assertEqual(code, 0)
        self.assertIn(GREEN, out)
        self.assertIn(RESET, out)
        self.assertEqual(GREEN, "\033[92m")

    def test_color_never_and_auto_pipe_are_plain(self):
        for extra in (["--color", "never"], []):
            code, out = self._run_summarise(extra)
            self.assertEqual(code, 0)
            self.assertNotIn("\033[", out)

    def test_no_color_env_disables_auto(self):
        import os
        from unittest import mock

        class FakeTTY:
            def isatty(self):
                return True

        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertFalse(_use_color("auto", FakeTTY()))
            self.assertTrue(_use_color("always", FakeTTY()))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(_use_color("auto", FakeTTY()))
            self.assertFalse(_use_color("never", FakeTTY()))

    def test_report_files_stay_uncoloured(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "app.log"
            src.write_text("\n".join(ClusterTests.LINES), encoding="utf-8")
            out = Path(tmp) / "report.md"
            js = Path(tmp) / "report.json"
            code = main(["cluster", str(src), "--out", str(out),
                         "--json", str(js), "--color", "always"])
            self.assertEqual(code, 0)
            self.assertNotIn("\033[", out.read_text(encoding="utf-8"))
            self.assertNotIn("\033[", js.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
