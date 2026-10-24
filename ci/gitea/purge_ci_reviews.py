#!/usr/bin/env python3
"""Remove all reviews previously published by CI checks from the pull request."""

import argparse
import sys

from .gitea_client import GiteaClient


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    pr_number = GiteaClient.resolve_pr_number()
    if pr_number is None:
        print("[purge] not a pull request; nothing to remove")
        return 0
    if args.dry_run:
        print(f"[dry-run] would remove CI reviews from PR #{pr_number}")
        return 0

    client = GiteaClient.from_env()
    if client is None:
        print("[purge] Gitea client is not configured", file=sys.stderr)
        return 1

    try:
        removed = client.purge_ci_reviews(pr_number)
    except Exception as error:
        print(f"[purge] failed to remove previous CI reviews: {error}", file=sys.stderr)
        return 1

    print(f"[purge] removed {removed} previous CI review(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
