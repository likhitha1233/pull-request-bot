import re
import requests
import yaml
import os
import json

from bot.code_quality_scorer import CodeQualityScorer
from bot.description_llm_feedback import get_smart_description_feedback
from bot.nlp_description_check import analyze_text_quality  # ✅ NEW
from bot.code_complexity_checker import analyze_complexity
from bot.comment_sentiment_analyzer import analyze_sentiment
from bot.diff_summarizer import summarize_diff


def fetch_pr_comments(pr_number):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")
    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        return [c["body"] for c in response.json()]
    else:
        print(f"❌ Failed to fetch PR comments: {response.status_code}")
        return []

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
    if not os.path.exists(config_path):
        print("⚠️ Config file not found!")
        return {}
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def check_pr(pr, config):
    messages = []

    title = pr.get("title", "")
    if len(title.strip()) < config.get("min_title_length", 5):
        messages.append("🔴 PR title is too short.")
    elif not any(word in title.lower() for word in config.get("required_keywords_in_title", [])):
        messages.append("🔴 PR title should include keywords like 'fix', 'add', etc.")
    else:
        messages.append("🟢 PR title looks good.")

    description = pr.get("description", "")
    if len(description.strip()) < config.get("min_description_length", 10):
        messages.append("🔴 PR description is missing or too short.")
    else:
        messages.append("🟢 PR description looks good.")

    if config.get("require_reviewers", False):
        reviewers = pr.get("reviewers", [])
        if not reviewers:
            messages.append("🔴 No reviewers assigned.")
        else:
            messages.append("🟢 Reviewers assigned.")

    if config.get("require_labels", False):
        labels = pr.get("labels", [])
        if not labels:
            messages.append("🔴 No labels assigned.")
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

    response = requests.post(url, headers=headers, json={"labels": labels})
    if response.status_code in [200, 201]:
        print(f"✅ Labels assigned: {labels}")
    else:
        print(f"❌ Failed to assign labels: {response.status_code} - {response.text}")

def assign_reviewers(pr_number, reviewers):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/requested_reviewers"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    response = requests.post(url, headers=headers, json={"reviewers": reviewers})
    if response.status_code == 201:
        print(f"✅ Reviewers assigned: {reviewers}")
    else:
        print(f"❌ Failed to assign reviewers: {response.status_code} - {response.text}")

def fetch_pr_details(pr_number):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    pr_url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    issue_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}"

    pr_data = {
        "title": "",
        "description": "",
        "reviewers": [],
        "labels": []
    }

    pr_resp = requests.get(pr_url, headers=headers)
    if pr_resp.status_code == 200:
        pr_json = pr_resp.json()
        pr_data["title"] = pr_json.get("title", "")
        pr_data["description"] = pr_json.get("body", "")
        pr_data["reviewers"] = [r["login"] for r in pr_json.get("requested_reviewers", [])]
    else:
        print(f"❌ Failed to fetch PR details: {pr_resp.status_code}")

    issue_resp = requests.get(issue_url, headers=headers)
    if issue_resp.status_code == 200:
        issue_json = issue_resp.json()
        pr_data["labels"] = [l["name"] for l in issue_json.get("labels", [])]
    else:
        print(f"❌ Failed to fetch PR labels: {issue_resp.status_code}")

    return pr_data

def post_comment_to_pr(pr_number, comment):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")

    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    response = requests.post(url, headers=headers, json={"body": comment})
    if response.status_code in [200, 201]:
        print("✅ Comment posted to PR.")
    else:
        print(f"❌ Failed to post comment: {response.status_code} - {response.text}")

if __name__ == "__main__":
    config = load_config()

    with open(os.getenv("GITHUB_EVENT_PATH"), "r") as f:
        event = json.load(f)

    pr_number = event["pull_request"]["number"]

    changed_files = get_changed_files(pr_number)
    print("📁 Changed files:", changed_files)

    scorer = CodeQualityScorer()
    code_text = ""
    for file in changed_files:
        if not file.endswith((".py", ".js", ".ts", ".java", ".cpp", ".c", ".rb")):
            print(f"⚠️ Skipping unsupported file: {file}")
            continue
        if not os.path.isfile(file):
            print(f"⚠️ Skipping non-file path: {file}")
            continue
        try:
            with open(file, "r", encoding="utf-8") as f:
                code_text += f"\n# File: {file}\n" + f.read()
        except Exception:
            print(f"⚠️ Skipping unreadable file: {file}")
            continue

    print(f"📁 Code to score: {code_text[:500]}...")
    if not code_text.strip():
        print("⚠️ No code to score. Exiting.")
        exit(0)

    # ✅ Step 1: Code Quality Score
    score = scorer.score(code_text)
    print(f"📊 Code Quality Score: {score:.2f}%")

    # ✅ Step 2: Summarize PR Diff
    from bot.diff_summarizer import summarize_diff
    summary = summarize_diff(code_text)
    print("📝 PR Summary:\n", summary)

    QUALITY_THRESHOLD = 10.0
    if score < QUALITY_THRESHOLD:
        print(f"❌ Score {score:.2f}% is below threshold. Failing workflow.")
        exit(1)

    # ✅ Step 3: Suggest reviewers and labels
    suggested_reviewers = suggest_reviewers(changed_files, config)
    suggested_labels = suggest_labels(changed_files, config)
    print("👥 Suggested reviewers:", suggested_reviewers)
    print("🏷 Suggested labels:", suggested_labels)

    if suggested_reviewers:
        assign_reviewers(pr_number, suggested_reviewers)
    if suggested_labels:
        assign_labels(pr_number, suggested_labels)

    pr_data = fetch_pr_details(pr_number)

    # ✅ Step 4: NLP title and description scoring
    from bot.nlp_description_check import analyze_text_quality
    title_quality = analyze_text_quality(pr_data["title"])
    description_quality = analyze_text_quality(pr_data["description"])
    print("🧠 PR Title Analysis:", title_quality)
    print("🧠 PR Description Analysis:", description_quality)

    # ✅ Step 5: Code complexity analysis
    from bot.code_complexity_checker import analyze_complexity
    print("🔍 Checking code complexity...")
    for file in changed_files:
        if file.endswith((".py", ".js", ".ts")) and os.path.isfile(file):
            for line in analyze_complexity(file):
                print(line)

    # ✅ LLM feedback (optional, or fallback to spaCy/TextBlob)
    from bot.description_llm_feedback import get_smart_description_feedback
    feedback = get_smart_description_feedback(pr_data["description"])
    print(f"🧠 LLM-based Feedback:\n{feedback}")
    post_comment_to_pr(pr_number, f"🤖 **AI Feedback on PR Description:**\n\n{feedback}")
    post_comment_to_pr(pr_number, f"📝 **Summary of PR Code Changes:**\n\n{summary}")

    # ✅ Basic quality check
    for message in check_pr(pr_data, config):
        print(message)

    # ✅ Final Step: Analyze PR comments
    from bot.comment_sentiment_analyzer import fetch_pr_comments, analyze_sentiment
    print("\n🧪 Analyzing PR Comments for Sentiment...")
    for c in fetch_pr_comments(pr_number):
        print(analyze_sentiment(c))

