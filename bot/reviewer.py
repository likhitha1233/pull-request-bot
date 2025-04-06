def check_pr(pr):
    messages = []

    title = pr.get("title", "")
    if len(title.strip()) < 10:
        messages.append("🔴 PR title is too short.")
    elif not any(word in title.lower() for word in ["fix", "add", "update", "remove"]):
        messages.append("🔴 PR title should use verbs like 'fix', 'add', etc.")
    else:
        messages.append("🟢 PR title is good.")

    description = pr.get("description", "")
    if len(description.strip()) < 15:
        messages.append("🔴 PR description is missing or too short.")
    else:
        messages.append("🟢 PR description is good.")

    reviewers = pr.get("reviewers", [])
    if not reviewers:
        messages.append("🔴 No reviewers assigned.")
    else:
        messages.append("🟢 Reviewers assigned.")

    labels = pr.get("labels", [])
    if not labels:
        messages.append("🔴 No labels attached.")
    else:
        messages.append("🟢 Labels look good.")

    return messages


# Test cases
test_prs = [
    {
        "title": "Fix bug in login",
        "description": "Fixes a crash when the user logs in without a password.",
        "reviewers": ["alice"],
        "labels": ["bug", "high priority"]
    },
    {
        "title": "bug",
        "description": "",
        "reviewers": [],
        "labels": []
    },
    {
        "title": "Add dark mode support",
        "description": "Dark mode was added across all screens.",
        "reviewers": [],
        "labels": ["feature"]
    }
]

for idx, pr in enumerate(test_prs, 1):
    print(f"\n=== Test PR {idx} ===")
    results = check_pr(pr)
    for msg in results:
        print(msg)
