import yaml
import os

def load_config():
    config_path = os.path.join(".github", "pr-bot-config.yml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def check_pr(pr, config):
    messages = []

    # ✅ Title
    title = pr.get("title", "")
    if len(title.strip()) < config["min_title_length"]:
        messages.append("🔴 PR title is too short.")
    elif not any(word in title.lower() for word in config["required_keywords_in_title"]):
        messages.append("🔴 PR title should use verbs like 'fix', 'add', etc.")
    else:
        messages.append("🟢 PR title is good.")

    # ✅ Description
    description = pr.get("description", "")
    if len(description.strip()) < config["min_description_length"]:
        messages.append("🔴 PR description is missing or too short.")
    else:
        messages.append("🟢 PR description is good.")

    # ✅ Reviewers
    if config["require_reviewers"]:
        reviewers = pr.get("reviewers", [])
        if not reviewers:
            messages.append("🔴 No reviewers assigned.")
        else:
            messages.append("🟢 Reviewers assigned.")

    # ✅ Labels
    if config["require_labels"]:
        labels = pr.get("labels", [])
        if not labels:
            messages.append("🔴 No labels attached.")
        else:
            messages.append("🟢 Labels look good.")

    return messages


# 🔍 Testing it locally (you can remove this in final version)
if __name__ == "__main__":
    config = load_config()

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
        results = check_pr(pr, config)
        for msg in results:
            print(msg)
