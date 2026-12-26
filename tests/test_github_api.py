import pytest

from bot.github_api import GitHubAPI, GitHubAPIError

TOKEN = "test-token-not-real"


class FakeResponse:
    def __init__(self, status_code, data=None, text=""):
        self.status_code = status_code
        self._data = data
        self.text = text
        self.content = b"x" if (data is not None or text) else b""

    def json(self):
        if self._data is None:
            raise ValueError("no json")
        return self._data


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if not self.responses:
            raise AssertionError("unexpected extra request")
        return self.responses.pop(0)


def make_api(responses):
    sleeps = []
    api = GitHubAPI(token=TOKEN, sleep=sleeps.append, backoff=1.0)
    session = FakeSession(responses)
    api._session = session
    return api, session, sleeps


def test_201_counts_as_success_without_retry():
    api, session, sleeps = make_api([FakeResponse(201, {"id": 7})])
    result = api.create_comment("owner/repo", 1, "hello")
    assert result == {"id": 7}
    assert len(session.calls) == 1
    assert sleeps == []


def test_500_then_201_retries_once():
    api, session, sleeps = make_api(
        [FakeResponse(500, {"message": "boom"}), FakeResponse(201, {"id": 9})]
    )
    result = api.create_comment("owner/repo", 1, "hello")
    assert result == {"id": 9}
    assert len(session.calls) == 2
    assert sleeps == [1.0]


def test_429_retries_then_succeeds():
    api, session, sleeps = make_api(
        [FakeResponse(429, {"message": "rate limit"}), FakeResponse(200, [{"id": 1}])]
    )
    comments = api.list_comments("owner/repo", 1)
    assert comments == [{"id": 1}]
    assert len(session.calls) == 2
    assert sleeps == [1.0]


def test_404_raises_clear_message_without_retry():
    api, session, sleeps = make_api([FakeResponse(404, {"message": "Not Found"})])
    with pytest.raises(GitHubAPIError, match="HTTP 404") as excinfo:
        api.create_comment("owner/repo", 1, "hello")
    assert excinfo.value.status_code == 404
    assert "Not Found" in str(excinfo.value)
    assert len(session.calls) == 1
    assert sleeps == []


def test_5xx_stops_after_three_tries():
    api, session, sleeps = make_api(
        [FakeResponse(500, {}), FakeResponse(502, {}), FakeResponse(503, {})]
    )
    with pytest.raises(GitHubAPIError, match="after 3 tries"):
        api.create_comment("owner/repo", 1, "hello")
    assert len(session.calls) == 3
    assert sleeps == [1.0, 2.0]


def test_update_comment_uses_patch_and_token_header():
    api, session, _ = make_api([FakeResponse(200, {"id": 5})])
    api.update_comment("owner/repo", 5, "new body")
    method, url, kwargs = session.calls[0]
    assert method == "PATCH"
    assert url.endswith("/repos/owner/repo/issues/comments/5")
    assert kwargs["json"] == {"body": "new body"}
    assert kwargs["headers"]["Authorization"] == f"Bearer {TOKEN}"


def test_error_message_never_contains_token():
    api, _, _ = make_api([FakeResponse(401, {"message": "Bad credentials"})])
    with pytest.raises(GitHubAPIError) as excinfo:
        api.create_comment("owner/repo", 1, "hello")
    assert TOKEN not in str(excinfo.value)
    assert "Bad credentials" in str(excinfo.value)
