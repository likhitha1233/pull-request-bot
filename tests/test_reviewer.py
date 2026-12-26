import json
from pathlib import Path

import pytest

import bot.reviewer as reviewer
from bot.github_api import GitHubAPIError

SAMPLE_EVENT = Path(__file__).resolve().parent.parent / "examples" / "sample_event.json"
SECRET = "super-secret-token-xyz-123"

GOOD_PR = {
    "title": "Fix bug in login",
    "description": "Fixes a crash when the user logs in without a password.",
    "reviewers": ["alice"],
    "labels": ["bug"],
}


@pytest.fixture(autouse=True)
def dummy_token(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "test-token-not-real")


class FakeAPI:
    def __init__(self, comments=None, error=None, created_id=100):
        self.comments = comments or []
        self.error = error
        self.created_id = created_id
        self.listed = []
        self.created = []
        self.updated = []

    def list_comments(self, repo, number):
        self.listed.append((repo, number))
        if self.error:
            raise self.error
        return self.comments

    def create_comment(self, repo, number, body):
        self.created.append((repo, number, body))
        return {"id": self.created_id}

    def update_comment(self, repo, comment_id, body):
        self.updated.append((repo, comment_id, body))
        return {"id": comment_id}


def install_fake_api(monkeypatch, api):
    monkeypatch.setattr(reviewer, "GitHubAPI", lambda *a, **k: api)


# --- check rules: good and bad input for each rule ---


def test_title_too_short_is_flagged():
    assert "🔴 PR title is too short." in reviewer.check_pr({**GOOD_PR, "title": "bug"})


def test_title_without_action_verb_is_flagged():
    messages = reviewer.check_pr({**GOOD_PR, "title": "Login page rewrite"})
    assert "🔴 PR title should use verbs like 'fix', 'add', etc." in messages


def test_title_good_is_green():
    assert "🟢 PR title is good." in reviewer.check_pr(GOOD_PR)


def test_description_missing_or_short_is_flagged():
    assert "🔴 PR description is missing or too short." in reviewer.check_pr(
        {**GOOD_PR, "description": "short"}
    )


def test_description_good_is_green():
    assert "🟢 PR description is good." in reviewer.check_pr(GOOD_PR)


def test_missing_reviewers_is_flagged():
    assert "🔴 No reviewers assigned." in reviewer.check_pr({**GOOD_PR, "reviewers": []})


def test_reviewers_present_is_green():
    assert "🟢 Reviewers assigned." in reviewer.check_pr(GOOD_PR)


def test_missing_labels_is_flagged():
    assert "🔴 No labels attached." in reviewer.check_pr({**GOOD_PR, "labels": []})


def test_labels_present_is_green():
    assert "🟢 Labels look good." in reviewer.check_pr(GOOD_PR)


# --- event parsing ---


def test_sample_event_is_parsed_into_pr_dict():
    payload = json.loads(SAMPLE_EVENT.read_text(encoding="utf-8"))
    assert reviewer.pr_from_event(payload) == {
        "title": "Fix crash when PR body is empty",
        "description": "Fixes a crash in the review bot when the pull request body is empty.",
        "reviewers": ["example-reviewer"],
        "labels": ["bug"],
    }


def test_event_without_pull_request_raises():
    with pytest.raises(ValueError, match="pull_request"):
        reviewer.pr_from_event({"action": "opened"})


# --- comment create / update ---


def test_existing_marker_comment_is_updated_not_duplicated(monkeypatch, capsys):
    api = FakeAPI(
        comments=[
            {"id": 1, "body": "human comment"},
            {"id": 55, "body": "<!-- pr-bot -->\nold review"},
        ]
    )
    install_fake_api(monkeypatch, api)
    rc = reviewer.main(["--event-file", str(SAMPLE_EVENT)])
    assert rc == 0
    assert api.created == []
    assert len(api.updated) == 1
    repo, comment_id, body = api.updated[0]
    assert repo == "example-owner/pull-request-bot"
    assert comment_id == 55
    assert body.startswith("<!-- pr-bot -->")
    assert "Updated existing bot comment 55" in capsys.readouterr().out


def test_no_marker_comment_is_created_once(monkeypatch, capsys):
    api = FakeAPI(comments=[{"id": 1, "body": "human comment"}])
    install_fake_api(monkeypatch, api)
    rc = reviewer.main(["--event-file", str(SAMPLE_EVENT)])
    assert rc == 0
    assert api.updated == []
    assert len(api.created) == 1
    repo, number, body = api.created[0]
    assert repo == "example-owner/pull-request-bot"
    assert number == 42
    assert body.startswith("<!-- pr-bot -->")
    assert "Created bot comment 100" in capsys.readouterr().out


def test_dry_run_prints_comment_and_posts_nothing(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)

    def fail(*args, **kwargs):
        raise AssertionError("API must not be called in dry run")

    monkeypatch.setattr(reviewer, "GitHubAPI", fail)
    rc = reviewer.main(["--event-file", str(SAMPLE_EVENT), "--dry-run"])
    out = capsys.readouterr().out
    assert rc == 0
    assert out.startswith("<!-- pr-bot -->")
    assert "🟢 PR title is good." in out


def test_forbidden_403_prints_notice_and_exits_zero(monkeypatch, capsys):
    api = FakeAPI(
        error=GitHubAPIError("GET ... failed with HTTP 403: Resource not accessible", status_code=403)
    )
    install_fake_api(monkeypatch, api)
    rc = reviewer.main(["--event-file", str(SAMPLE_EVENT)])
    out = capsys.readouterr()
    assert rc == 0
    assert "403" in out.out and "read-only GITHUB_TOKEN" in out.out
    assert api.created == [] and api.updated == []


def test_server_error_exits_nonzero(monkeypatch, capsys):
    api = FakeAPI(
        error=GitHubAPIError("POST ... failed with HTTP 500: boom", status_code=500)
    )
    install_fake_api(monkeypatch, api)
    rc = reviewer.main(["--event-file", str(SAMPLE_EVENT)])
    captured = capsys.readouterr()
    assert rc == 1
    assert "HTTP 500" in captured.err


def test_token_never_appears_in_output(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_TOKEN", SECRET)
    api = FakeAPI()
    install_fake_api(monkeypatch, api)
    assert reviewer.main(["--event-file", str(SAMPLE_EVENT)]) == 0
    assert reviewer.main(["--event-file", str(SAMPLE_EVENT), "--dry-run"]) == 0
    api_err = FakeAPI(error=GitHubAPIError("HTTP 403 read-only", status_code=403))
    install_fake_api(monkeypatch, api_err)
    assert reviewer.main(["--event-file", str(SAMPLE_EVENT)]) == 0
    captured = capsys.readouterr()
    assert SECRET not in captured.out
    assert SECRET not in captured.err


def test_event_path_from_environment(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(SAMPLE_EVENT))
    rc = reviewer.main(["--dry-run"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "<!-- pr-bot -->" in out


def test_missing_event_path_exits_nonzero(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)
    rc = reviewer.main([])
    captured = capsys.readouterr()
    assert rc == 1
    assert "GITHUB_EVENT_PATH" in captured.err
