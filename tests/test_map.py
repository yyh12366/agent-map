import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent_map.scan import demo, scan
from fixture import populate


class MapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "agent_map", *args],
                              capture_output=True, text=True)

    def test_inventory(self):
        populate(self.home)
        with patch("agent_map.scan.subprocess.run", side_effect=AssertionError):
            report = scan(self.home)
        self.assertEqual(report["skipped"], 0)
        lanes = report["lanes"]
        self.assertEqual([l["nodes"][1] for l in lanes],
                         ["Claude Code", "Codex", "Cursor", "Shared tools", "Automation"])
        self.assertEqual([l["nodes"][2] for l in lanes[:4]], ["MCP entries · 1"] * 4)
        self.assertEqual(lanes[-1]["notes"][0], "cron 2 · launchd 1 · systemd 2")
        self.assertEqual(report["links"], [[12, 1], [12, 4], [12, 7]])

    def test_no_sensitive_output(self):
        secret = populate(self.home)
        html, data = self.home / "out.html", self.home / "out.json"
        result = self.cli("--root", self.home, "-o", html, "--json", data)
        self.assertEqual(result.returncode, 0)
        page = html.read_text(encoding="utf-8")
        payload = data.read_text(encoding="utf-8")
        self.assertIn(payload.strip(), page)
        self.assertEqual(json.loads(payload), scan(self.home))
        bad = re.compile(r"sk-[A-Za-z0-9_-]{20,}|[\w.+-]+@[\w.-]+\.\w+|"
                         r"\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b(?:\.\d+)?|canary", re.I)
        self.assertRegex(secret, bad)
        for output in (page, payload, result.stdout, result.stderr):
            self.assertNotRegex(output, bad)
            self.assertNotIn(str(self.home), output)
            for part in secret.split()[:3]:
                self.assertNotIn(part, output)

    def test_untrusted_input(self):
        (self.home / ".mcp.json").write_text("{bad")
        (self.home / ".claude.json").write_bytes(b"\xff")
        (self.home / "mcp.json").symlink_to(self.home / ".mcp.json")
        report = scan(self.home)
        self.assertEqual(report["lanes"], [])
        self.assertEqual(report["skipped"], 3)

    def test_no_overwrite(self):
        original = self.home / "report"
        original.write_text("keep")
        self.assertNotEqual(self.cli("--demo", "-o", original).returncode, 0)
        self.assertEqual(original.read_text(), "keep")

    def test_demo_routes(self):
        report = demo()
        self.assertEqual(len(report["lanes"]), 5)
        for a, b in report["links"]:
            self.assertNotEqual(a // 3, b // 3)
            self.assertEqual(a % 3 + 1, b % 3)
            self.assertTrue(0 <= a < 15 and 0 <= b < 15)


if __name__ == "__main__":
    unittest.main()
