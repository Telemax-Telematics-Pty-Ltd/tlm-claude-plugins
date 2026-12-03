"""Tests for report.mjs (the before/after report page). The generator is Node; these run it as a child process."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.mjs")
NODE = shutil.which("node")

REPORT = {
    "title": "TLM-1: list <revamp>",
    "ticket": {"id": "TLM-1", "url": "https://app.clickup.com/t/abc"},
    "branch": "feat/tlm-1-x",
    "commit": "abc1234",
    "environments": [{"name": "Before", "text": "staging"}, {"name": "After", "text": "local"}],
    "cases": [
        {"id": "TC-01", "title": "Columns match the design", "captions": ["Expected: 7 columns", "Data: A & B"],
         "verdict": {"before": "not found", "after": "pass"}, "image": "tc-01.png"},
        {"id": "TC-02", "title": "Plan does not overlap", "captions": ["Expected: no overlap"],
         "verdict": {"before": "fail", "after": "fail"}, "image": "tc-02.png",
         "extras": [{"src": "tc-02-zoom.png", "caption": "Zoom: Plan column"}]},
    ],
    "defects": [{"id": "D1", "title": "Plan collapses", "case": "TC-02"}],
    "questions": ["Fallback to coordinates?"],
}


@unittest.skipUnless(NODE, "node is not installed")
class ReportTests(unittest.TestCase):
    def build(self, report):
        tmp = tempfile.mkdtemp(prefix="ba-report-")
        self.addCleanup(shutil.rmtree, tmp)
        for name in ("tc-01.png", "tc-02.png", "tc-02-zoom.png"):
            with open(os.path.join(tmp, name), "wb") as f:
                f.write(b"png")
        with open(os.path.join(tmp, "report.json"), "w") as f:
            json.dump(report, f)
        run = subprocess.run([NODE, SCRIPT, "report.json", "--out", "out"], cwd=tmp, capture_output=True, text=True)
        return tmp, run

    def test_writes_the_page_and_copies_every_image(self):
        tmp, run = self.build(REPORT)
        self.assertEqual(0, run.returncode, run.stderr)
        with open(os.path.join(tmp, "out", "report.html")) as f:
            html = f.read()
        images = sorted(os.listdir(os.path.join(tmp, "out", "img")))
        self.assertEqual(3, len(images))
        for name in images:
            self.assertIn("img/" + name, html)
        for case in REPORT["cases"]:
            self.assertIn('data-case="%s"' % case["id"], html)
            self.assertIn(case["title"], html)
        self.assertIn("TLM-1: list &lt;revamp&gt;", html)
        self.assertIn("Totals (2 cases)", html)
        self.assertIn("<h2>Defects</h2>", html)
        self.assertIn("<h2>Open questions</h2>", html)

    def test_has_the_modal_viewer_navigation_and_zoom(self):
        tmp, run = self.build(REPORT)
        with open(os.path.join(tmp, "out", "report.html")) as f:
            html = f.read()
        for needle in ('role="dialog" aria-modal="true"', 'id="viewer-prev"', 'id="viewer-next"', 'id="viewer-close"',
                       "ArrowRight", "ArrowLeft", "Escape", 'id="viewer-lens"', 'id="viewer-in"', 'id="viewer-out"',
                       'id="viewer-side"', "1 / 3"):
            self.assertIn(needle, html)
        self.assertNotIn("<script src=", html)

    def test_refuses_a_report_without_cases(self):
        _, run = self.build({"title": "t", "cases": []})
        self.assertNotEqual(0, run.returncode)
        self.assertIn("case", run.stderr)


if __name__ == "__main__":
    unittest.main()
