# pull-request-bot

A small GitHub Actions bot that checks a pull request and posts **one** comment.
On later pushes or edits it updates the same comment instead of adding a new one.

## What it does

1. Reads the `pull_request` event JSON from `GITHUB_EVENT_PATH` (or `--event-file PATH`).
2. Applies four simple checks to the pull request.
3. Builds a comment that starts with the hidden marker `<!-- pr-bot -->`.
4. Lists the issue comments on the pull request:
   - if a comment starts with the marker, it updates that comment;
   - otherwise it creates one new comment.
5. If the GitHub API answers `403` (fork pull requests get a read-only
   `GITHUB_TOKEN`), it prints a notice and exits with code 0.

## Checks

These are the only rules, taken from `bot/reviewer.py`:

| Check | Rule | When it fails |
| --- | --- | --- |
| Title | Title must have at least 10 characters (after trim) and contain `fix`, `add`, `update` or `remove` (case-insensitive). | `🔴 PR title is too short.` or `🔴 PR title should use verbs like 'fix', 'add', etc.` |
| Description | Pull request body must have at least 15 characters (after trim). | `🔴 PR description is missing or too short.` |
| Reviewers | `requested_reviewers` must not be empty. | `🔴 No reviewers assigned.` |
| Labels | `labels` must not be empty. | `🔴 No labels attached.` |

Each passing check prints its own `🟢` line.

## How to use it

Copy these into your repository:

- `.github/workflows/pr-reviewer.yml`
- `bot/` (`bot/reviewer.py`, `bot/github_api.py`)
- `requirements.txt`

No secrets to configure. The workflow uses the built-in `secrets.GITHUB_TOKEN`
with `permissions: pull-requests: write` and `contents: read`. It runs on
`pull_request` events: `opened`, `edited`, `synchronize` and `ready_for_review`.

## Example output

Real output of:

```
python bot/reviewer.py --event-file examples/sample_event.json --dry-run
```

```
<!-- pr-bot -->
### PR review bot

- 🟢 PR title is good.
- 🟢 PR description is good.
- 🟢 Reviewers assigned.
- 🟢 Labels look good.
```

The dry run prints the comment and does not call the GitHub API.

## Limitations

- The checks are simple rules only (title, description, reviewers, labels).
  There is no code analysis.
- Pull requests from forks get a read-only token, so the bot cannot comment on
  them. It prints a notice and exits with code 0.
- The workflow has not been run on a live pull request yet. Tests use mocks
  and make no network calls.

## Development

```
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
python bot/reviewer.py --event-file examples/sample_event.json --dry-run
```

`requirements.txt` has `requests` only. `requirements-dev.txt` adds `pytest`.
The test suite mocks all network calls.

## License

MIT. See `LICENSE`.
