import re
import requests
import yaml
import os

def get_changed_files(pr_number):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files"

    headers = {"Authorization": f"token {token}"}
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        return [file["filename"] for file in response.json()]
    else:
        print(f"❌ Failed to get changed files: {response.status_code}")
        return []

def suggest_reviewers(files_changed, config):
    reviewers_map = config.get("reviewers_by_path", {})
    suggested_reviewers = set()

    for file in files_changed:
        for pattern, reviewers in reviewers_map.items():
            if re.match(pattern, file):
                suggested_reviewers.update(reviewers)

    return list(suggested_reviewers)

def suggest_labels(files_changed, config):
    label_map = config.get("label_by_path", {})
    suggested_labels = set()

    for file in files_changed:
        for pattern, labels in label_map.items():
            if re.match(pattern, file):
                suggested_labels.update(labels)

    return list(suggested_labels)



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

def assign_labels(pr_number, labels):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")
    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/labels"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    data = {
        "labels": labels
    }

    response = requests.post(url, headers=headers, json=data)

    if response.status_code in [200, 201]:
        print(f"✅ Successfully assigned labels: {labels}")
    else:
        print(f"❌ Failed to assign labels: {response.status_code}")
        print(response.text)


def assign_reviewers(pr_number, reviewers):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/requested_reviewers"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    data = {
        "reviewers": reviewers
    }

    response = requests.post(url, headers=headers, json=data)

    if response.status_code == 201:
        print(f"✅ Successfully assigned reviewers: {reviewers}")
    else:
        print(f"❌ Failed to assign reviewers: {response.status_code}")
        print(response.text)

def fetch_pr_details(pr_number):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    # Get PR title, body, reviewers
    pr_url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    pr_resp = requests.get(pr_url, headers=headers)

    # Get labels (issues API)
    issue_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}"
    issue_resp = requests.get(issue_url, headers=headers)

    pr_data = {
        "title": "",
        "description": "",
        "reviewers": [],
        "labels": []
    }

    if pr_resp.status_code == 200:
        pr_json = pr_resp.json()
        pr_data["title"] = pr_json.get("title", "")
        pr_data["description"] = pr_json.get("body", "")
        pr_data["reviewers"] = [r["login"] for r in pr_json.get("requested_reviewers", [])]
    else:
        print(f"❌ Failed to fetch PR details: {pr_resp.status_code}")

    if issue_resp.status_code == 200:
        issue_json = issue_resp.json()
        pr_data["labels"] = [l["name"] for l in issue_json.get("labels", [])]
    else:
        print(f"❌ Failed to fetch PR labels: {issue_resp.status_code}")

    return pr_data



if __name__ == "__main__":
    config = load_config()

    

    pr_number = os.getenv("PR_NUMBER")
    if not pr_number:
        pr_number = os.getenv("GITHUB_REF", "").split("/")[-1]

    changed_files = get_changed_files(pr_number)
    suggested_reviewers = suggest_reviewers(changed_files, config)
    suggested_labels = suggest_labels(changed_files, config)

    print("📁 Files changed:", changed_files)
    print("👥 Suggested reviewers:", suggested_reviewers)
    print("🏷 Suggested labels:", suggested_labels)

    if suggested_reviewers:
        assign_reviewers(pr_number, suggested_reviewers)
    
    if suggested_labels:
        try:
            assign_labels(pr_number, suggested_labels)
        except Exception as e:
            print(f"⚠️ Could not assign labels automatically: {e}")

    pr_data = fetch_pr_details(pr_number)



    # Run checks
    results = check_pr(pr_data, config)
    for msg in results:
        print(msg)
        