from textblob import TextBlob

def analyze_sentiment(comment):
    blob = TextBlob(comment)
    polarity = blob.sentiment.polarity  # -1 (negative) to +1 (positive)
    
    if polarity < -0.3:
        return f"⚠️ Toxic or harsh comment detected: \"{comment}\" (polarity: {polarity})"
    elif polarity > 0.5:
        return f"✅ Positive and constructive comment: \"{comment}\""
    else:
        return f"ℹ️ Neutral comment: \"{comment}\""
