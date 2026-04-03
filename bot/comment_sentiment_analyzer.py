import requests
import os
from textblob import TextBlob

def fetch_pr_comments(pr_number):
    try:
        repo = os.getenv("GITHUB_REPOSITORY")
        if not repo or '/' not in repo:
            print("❌ Invalid GITHUB_REPOSITORY format")
            return []
            
        token = os.getenv("GITHUB_TOKEN")
        if not token or len(token) < 10:
            print("❌ Invalid or missing GITHUB_TOKEN")
            return []
            
        headers = {"Authorization": f"token {token}"}
        url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            return [comment["body"] for comment in response.json() if "body" in comment]
        else:
            print(f"❌ Failed to fetch comments: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Error fetching PR comments: {e}")
        return []

def analyze_sentiment(comment):
    blob = TextBlob(comment)
    polarity = blob.sentiment.polarity  # -1 (negative) to +1 (positive)
    
    if polarity < -0.3:
        return f"⚠️ Toxic or harsh comment detected: \"{comment}\" (polarity: {polarity})"
    elif polarity > 0.5:
        return f"✅ Positive and constructive comment: \"{comment}\""
    else:
        return f"ℹ️ Neutral comment: \"{comment}\""
