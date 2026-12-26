"""Small GitHub issue-comment client for the pull request bot."""

import os
import time

import requests

DEFAULT_BASE_URL = "https://api.github.com"
RETRY_STATUS_CODES = (429,)


class GitHubAPIError(RuntimeError):
    """Raised when the GitHub API returns an error or retries run out."""

    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


class GitHubAPI:
    """Minimal GitHub REST client: list, create and update issue comments."""

    def __init__(
        self,
        token=None,
        base_url=DEFAULT_BASE_URL,
        max_retries=3,
        timeout=30,
        backoff=1.0,
        sleep=time.sleep,
    ):
        self.token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        if not self.token:
            raise GitHubAPIError("GITHUB_TOKEN is not set")
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.timeout = timeout
        self.backoff = backoff
        self._sleep = sleep
        self._session = requests.Session()

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
        }

    @staticmethod
    def _short_body(response):
        try:
            data = response.json()
        except ValueError:
            return (response.text or "")[:200]
        if isinstance(data, dict) and data.get("message"):
            return str(data["message"])
        return str(data)[:200]

    def _request_with_retries(self, method, url, **kwargs):
        delay = self.backoff
        last_status = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self._session.request(
                    method, url, headers=self._headers(), timeout=self.timeout, **kwargs
                )
            except requests.RequestException as exc:
                raise GitHubAPIError(
                    f"{method} {url} failed: {exc.__class__.__name__}"
                ) from None
            last_status = response.status_code
            if 200 <= response.status_code < 300:
                if response.status_code == 204 or not response.content:
                    return None
                return response.json()
            if response.status_code in RETRY_STATUS_CODES or 500 <= response.status_code < 600:
                if attempt == self.max_retries:
                    break
                self._sleep(delay)
                delay *= 2
                continue
            raise GitHubAPIError(
                f"{method} {url} failed with HTTP {response.status_code}: "
                f"{self._short_body(response)}",
                status_code=response.status_code,
            )
        raise GitHubAPIError(
            f"{method} {url} failed after {self.max_retries} tries "
            f"(last HTTP {last_status})",
            status_code=last_status,
        )

    def list_comments(self, repo, pull_number):
        comments = []
        page = 1
        while True:
            url = f"{self.base_url}/repos/{repo}/issues/{pull_number}/comments"
            batch = self._request_with_retries(
                "GET", url, params={"per_page": 100, "page": page}
            )
            if not batch:
                break
            comments.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return comments

    def create_comment(self, repo, pull_number, body):
        url = f"{self.base_url}/repos/{repo}/issues/{pull_number}/comments"
        return self._request_with_retries("POST", url, json={"body": body})

    def update_comment(self, repo, comment_id, body):
        url = f"{self.base_url}/repos/{repo}/issues/comments/{comment_id}"
        return self._request_with_retries("PATCH", url, json={"body": body})
