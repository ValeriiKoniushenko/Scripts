#!/usr/bin/env python3
"""Check that changed C++ headers declare their CMake module after the license header."""

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from .utils import get_changed_files, get_target_branch, is_cpp_header

MODULE_LINE_RE = re.compile(r"// Module: \S.*")


def check_file(path: Path, header_lines: int) -> str | None:
    """Return an issue message, or None when the module line is valid.

    The module line is the first non-blank line after the first `header_lines`
    lines (project name, copyright and license).
    """
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as error:
        return f"cannot read file: {error}"

    index = header_lines
    while index < len(lines) and not lines[index].strip():
        index += 1

    if index >= len(lines) or MODULE_LINE_RE.fullmatch(lines[index]) is None:
        return (
            "missing `// Module: <cmake module>` line after the license header "
            f"(line {index + 1})"
        )
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="branch/ref to diff against")
    parser.add_argument("--files", nargs="+", help="explicit files; skips git diff")
    parser.add_argument("--exclude", action="append", default=[], metavar="PATH_PREFIX",
                        help="repository-relative path prefix to exclude; can repeat")
    parser.add_argument("--include", action="append", default=[], metavar="PATH_PREFIX",
                        help="only check headers under this prefix; can repeat")
    parser.add_argument("--license-lines", type=int, required=True,
                        help="number of license lines after the copyright line")
    parser.add_argument("--report-path", default="module-header-report.json")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    changed = get_changed_files(
        get_target_branch(args.base),
        args.files,
        args.verbose,
        tuple(args.exclude),
    )
    include = tuple(args.include)
    # Project name + copyright + license lines.
    header_lines = 2 + args.license_lines
    files = [
        file.path for file in changed
        if is_cpp_header(file.path)
        and ".generated." not in Path(file.path).name
        and (not include or file.path.startswith(include))
    ]

    issues = []
    for path in files:
        issue = check_file(Path(path), header_lines)
        if issue is not None:
            issues.append({"path": path, "line": 1, "message": issue})

    with open(args.report_path, "w") as report:
        json.dump({"issues": issues}, report, indent=2)

    if issues:
        for issue in issues:
            print(f"{issue['path']}:{issue['line']}: {issue['message']}", file=sys.stderr)
        return 1

    print(f"Checked {len(files)} changed header(s): module lines are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
