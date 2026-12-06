"""Static guard for the independent Master recovery branch.

This is not an execution sandbox or an audiovisual quality certification.
"""
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
MOTION_REFERENCE = re.compile(r"anato[\s_./-]*motion", re.IGNORECASE)


class ProductionIsolationTests(unittest.TestCase):
    def test_no_sibling_motion_skill(self):
        for entry in SKILL.parent.iterdir():
            if entry.is_dir():
                self.assertIsNone(
                    MOTION_REFERENCE.search(entry.name),
                    f"Experimental Motion skill must not be installed alongside Master: {entry}",
                )

    def test_no_explicit_motion_references_in_production_code(self):
        files = sorted((SKILL / "scripts").rglob("*.py"))
        self.assertTrue(files, "Production scripts missing")
        files.append(SKILL / "requirements.txt")
        for path in files:
            with self.subTest(path=path.relative_to(SKILL)):
                self.assertIsNone(
                    MOTION_REFERENCE.search(path.read_text(encoding="utf-8")),
                    f"Explicit experimental Motion reference: {path}",
                )


if __name__ == "__main__":
    unittest.main()
