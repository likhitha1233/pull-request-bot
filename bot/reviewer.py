#!/usr/bin/env python3
"""Pull request review bot: applies simple checks and posts one comment."""

import argparse
import json
import os
import sys
from pathlib import Path

try:
    from bot.github_api import GitHubAPI, GitHubAPIError
except ImportError:  # allow running as `python bot/reviewer.py`
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from bot.github_api import GitHubAPI, GitHubAPIError

COMMENT_MARKER = "<!-- pr-bot -->"


def check_pr(pr):
    messages = []

    # Title
    title = pr.get("title", "")
    if len(title.strip()) < 10:
        messages.append("🔴 PR title is too short.")
    elif not any(word in title.lower() for word in ["fix", "add", "update", "remove"]):
        messages.append("🔴 PR title should use verbs like 'fix', 'add', etc.")
    else:
        messages.append("🟢 PR title is good.")

    # Description
    description = pr.get("description", "")
    if len(description.strip()) < 15:
        messages.append("🔴 PR description is missing or too short.")
    else:
        messages.append("🟢 PR description is good.")

    # Reviewers
    reviewers = pr.get("reviewers", [])
    if not reviewers:
        messages.append("🔴 No reviewers assigned.")
    else:
        messages.append("🟢 Reviewers assigned.")

    # Labels
    labels = pr.get("labels", [])
    if not labels:
        messages.append("🔴 No labels attached.")
    else:
        messages.append("🟢 Labels look good.")

    return messages


def pr_from_event(payload):
    """Convert a GitHub pull_request event payload to the dict check_pr expects."""
    pull = payload.get("pull_request")
    if not isinstance(pull, dict):
        raise ValueError("event file has no pull_request object")
    reviewers = [
        (item.get("login") or item.get("name") or "")
        for item in (pull.get("requested_reviewers") or [])
        if isinstance(item, dict)
    ]
    labels = [
        (item.get("name") if isinstance(item, dict) else str(item))
        for item in (pull.get("labels") or [])
    ]
    return {
        "title": pull.get("title") or "",
        "description": pull.get("body") or "",
        "reviewers": [r for r in reviewers if r],
        "labels": [l for l in labels if l],
    }


def build_comment(messages):
    lines = [COMMENT_MARKER, "### PR review bot", ""]
    lines.extend(f"- {message}" for message in messages)
    return "\n".join(lines) + "\n"


def find_bot_comment(comments):
    for comment in comments or []:
        body = comment.get("body") or ""
        if body.lstrip().startswith(COMMENT_MARKER):
            return comment
    return None


def load_event(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check a pull request and post or update one bot comment."
    )
    parser.add_argument(
        "--event-file",
        help="Path to a GitHub pull_request event JSON file "
        "(default: GITHUB_EVENT_PATH).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the comment and post nothing.",
    )
    args = parser.parse_args(argv)

    event_path = args.event_file or os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        print(
            "Error: no event JSON. Set GITHUB_EVENT_PATH or pass --event-file PATH.",
            file=sys.stderr,
        )
        return 1
    try:
        payload = load_event(event_path)
        pr = pr_from_event(payload)
    except (OSError, ValueError) as exc:
        print(f"Error: cannot read event file {event_path}: {exc}", file=sys.stderr)
        return 1

    comment = build_comment(check_pr(pr))
    if args.dry_run:
        print(comment, end="")
        return 0

    repo = (payload.get("repository") or {}).get("full_name") or os.environ.get(
        "GITHUB_REPOSITORY"
    )
    number = payload.get("number") or (payload.get("pull_request") or {}).get("number")
    if not repo or not number:
        print(
            "Error: event file has no repository full_name or pull request number.",
            file=sys.stderr,
        )
        return 1
    if not os.environ.get("GITHUB_TOKEN"):
        print("Error: GITHUB_TOKEN is not set.", file=sys.stderr)
        return 1

    try:
        api = GitHubAPI()
        existing = find_bot_comment(api.list_comments(repo, number))
        if existing:
            api.update_comment(repo, existing["id"], comment)
            print(f"Updated existing bot comment {existing['id']} on {repo}#{number}.")
        else:
            created = api.create_comment(repo, number, comment)
            comment_id = (created or {}).get("id")
            print(f"Created bot comment {comment_id} on {repo}#{number}.")
    except GitHubAPIError as exc:
        if exc.status_code == 403:
            print(
                "Notice: the GitHub API returned 403. Pull requests from forks get a "
                "read-only GITHUB_TOKEN, so the bot cannot comment. Skipping."
            )
            return 0
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
