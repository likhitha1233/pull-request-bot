import requests
import os
from textblob import TextBlob

def fetch_pr_comments(pr_number):
    repo = os.getenv("GITHUB_REPOSITORY")
    token = os.getenv("GITHUB_TOKEN")
    headers = {"Authorization": f"token {token}"}
    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    response = requests.get(url, headers=headers)
    return [comment["body"] for comment in response.json() if "body" in comment]

def analyze_sentiment(comment):
    blob = TextBlob(comment)
    polarity = blob.sentiment.polarity  # -1 (negative) to +1 (positive)
    
    if polarity < -0.3:
        return f"⚠️ Toxic or harsh comment detected: \"{comment}\" (polarity: {polarity})"
    elif polarity > 0.5:
        return f"✅ Positive and constructive comment: \"{comment}\""
    else:
        return f"ℹ️ Neutral comment: \"{comment}\""
