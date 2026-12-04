import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.ci.gitea import check_clang_tidy  # noqa: E402
from scripts.ci.gitea.utils import ChangedFile  # noqa: E402


class IgnoredChecksTests(unittest.TestCase):
    def run_main(self, *diagnostics: str, fail_on: str = "error") -> tuple[int, list[dict]]:
        """Run main() over canned clang-tidy output; return (exit code, report)."""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "example.cpp"
            source.write_text("int main() {}\n")
            report = Path(tmp) / "report.json"
            stdout = "\n".join(f"{source}:{line}" for line in diagnostics)
            result = check_clang_tidy.TidyResult(str(source), ["clang-tidy"], 1, stdout, "")
            argv = [
                "check_clang_tidy", "--build-dir", tmp,
                "--fail-on", fail_on, "--report-path", str(report), "--no-gitea",
            ]
            changed = [ChangedFile(str(source), [(1, 1)])]
            code = 0
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(check_clang_tidy, "get_changed_files", return_value=changed), \
                    mock.patch.object(check_clang_tidy, "run_clang_tidy", return_value=result), \
                    contextlib.redirect_stdout(io.StringIO()):
                try:
                    check_clang_tidy.main()
                except SystemExit as e:
                    code = e.code
            return code, json.loads(report.read_text())

    def test_clang_diagnostic_error_is_neither_reported_nor_fatal(self):
        for suffix in ("", ",-warnings-as-errors"):
            for fail_on in ("error", "warning"):
                with self.subTest(suffix=suffix, fail_on=fail_on):
                    code, issues = self.run_main(
                        f"1:1: error: unknown type name 'x' [clang-diagnostic-error{suffix}]",
                        fail_on=fail_on,
                    )
                    self.assertEqual(code, 0)
                    self.assertEqual(issues, [])

    def test_other_errors_still_fail_next_to_an_ignored_one(self):
        code, issues = self.run_main(
            "1:1: error: unknown type name 'x' [clang-diagnostic-error]",
            "1:1: error: use after move [bugprone-use-after-move,-warnings-as-errors]",
        )
        self.assertEqual(code, 1)
        self.assertEqual(
            [issue["check_name"] for issue in issues],
            ["bugprone-use-after-move,-warnings-as-errors"],
        )

    def test_other_clang_diagnostics_are_still_reported(self):
        code, issues = self.run_main("1:1: warning: unused [clang-diagnostic-unused-variable]")
        self.assertEqual(code, 0)
        self.assertEqual(len(issues), 1)


if __name__ == "__main__":
    unittest.main()
