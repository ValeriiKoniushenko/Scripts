import sys
import tempfile
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.ci.gitea.check_module_header import check_file  # noqa: E402

HEADER = "// Nexium\n// Copyright 2018-2026 Holder\n//\n// License\n"
HEADER_LINES = 4


class CheckModuleHeaderTests(unittest.TestCase):
    def check(self, body: str) -> str | None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "File.h"
            path.write_text(HEADER + body, encoding="utf-8")
            return check_file(path, HEADER_LINES)

    def test_valid_module_line(self):
        self.assertIsNone(self.check("\n// Module: Nexium::Editor\n\n#pragma once\n"))

    def test_private_suffix_is_valid(self):
        self.assertIsNone(self.check("\n// Module: Nexium::Editor (private)\n\n#pragma once\n"))

    def test_missing_module_line(self):
        self.assertIsNotNone(self.check("\n#pragma once\n"))

    def test_empty_module_name(self):
        self.assertIsNotNone(self.check("\n// Module:\n\n#pragma once\n"))

    def test_header_only_file(self):
        self.assertIsNotNone(self.check(""))


if __name__ == "__main__":
    unittest.main()
