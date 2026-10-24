import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock


sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.ci.gitea.gitea_client import GiteaClient  # noqa: E402


def make_client(reviews):
    client = GiteaClient.__new__(GiteaClient)
    client.owner, client.repo = "o", "r"
    client._user_id = 1
    client._trace = client._debug = client._warn = MagicMock()
    calls = []

    def request(method, path, payload=None):
        calls.append((method, path))
        return reviews if method == "GET" else {}

    client._request = request
    return client, calls


class PurgeCiReviewsTests(unittest.TestCase):
    def test_removes_all_ci_reviews_and_keeps_manual_ones(self):
        reviews = [
            {"id": 1, "user": {"id": 1}, "body": "x\n<!-- ci:copyright -->"},
            {"id": 2, "user": {"id": 1}, "body": "x\n<!-- ci:tidy -->", "dismissed": True},
            {"id": 3, "user": {"id": 1}, "body": "my own comment"},
            {"id": 4, "user": {"id": 2}, "body": "<!-- ci:tidy -->"},
        ]
        client, calls = make_client(reviews)
        self.assertEqual(client.purge_ci_reviews(5), 2)
        deleted = [path for method, path in calls if method == "DELETE"]
        self.assertEqual(
            deleted,
            ["/repos/o/r/pulls/5/reviews/1", "/repos/o/r/pulls/5/reviews/2"],
        )


if __name__ == "__main__":
    unittest.main()
