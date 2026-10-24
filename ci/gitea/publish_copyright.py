#!/usr/bin/env python3
"""Publish copyright-style check results as a Gitea PR review and commit status."""

import argparse
import json
import sys

from .gitea_client import GiteaClient, classified_review_body, review_marker


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-path", default="copyright-report.json")
    parser.add_argument("--check-name", default="copyright",
                        help="check identifier used for the review marker and commit status")
    parser.add_argument("--description", default="copyright violation(s)",
                        help="noun phrase describing one violation in messages")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        with open(args.report_path) as report:
            issues = json.load(report)["issues"]
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"[{args.check_name}] cannot read report: {error}", file=sys.stderr)
        return 1

    marker = review_marker(args.check_name)
    pr_number = GiteaClient.resolve_pr_number()
    sha = GiteaClient.resolve_sha() or ""
    if args.dry_run:
        print(f"[dry-run] would publish {len(issues)} {args.description}")
        return 0

    client = GiteaClient.from_env()
    if client is None:
        print(f"[{args.check_name}] Gitea client is not configured", file=sys.stderr)
        return 1

    if pr_number is not None:
        try:
            client.dismiss_previous_reviews(pr_number, marker=marker)
            if issues:
                details = "\n".join(
                    f"- `{issue['path']}:{issue['line']}` — {issue['message']}"
                    for issue in issues
                )
                client.create_review(
                    pr_number,
                    body=classified_review_body(
                        (
                            f"{args.check_name} check found {len(issues)} violation(s).\n\n"
                            f"{details}"
                        ),
                        "error",
                    ),
                    marker=marker,
                )
        except Exception as error:
            print(f"[{args.check_name}] failed to publish PR review: {error}", file=sys.stderr)
            return 1

    if sha:
        try:
            client.publish_check(
                sha,
                "failure" if issues else "success",
                args.check_name,
                (
                    f"{len(issues)} {args.description}"
                    if issues
                    else f"{args.check_name} clean"
                ),
            )
        except Exception as error:
            print(
                f"[{args.check_name}] failed to publish optional commit status: {error}",
                file=sys.stderr,
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
