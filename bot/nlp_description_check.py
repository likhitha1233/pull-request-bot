import nltk
try:
    nltk.data.find("tokenizers/punkt")
except LookupError:
    nltk.download("punkt")

from textblob import TextBlob



def analyze_text_quality(text):
    if not text.strip():
        return "⚠️ No content to analyze."

    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    subjectivity = blob.sentiment.subjectivity
    word_count = len(blob.words)

    feedback = []

    if word_count < 5:
        feedback.append("🟠 Very short. Please provide more context.")
    else:
        if subjectivity > 0.6:
            feedback.append("🟡 The text is too subjective. Consider being more factual.")
        else:
            feedback.append("✅ Tone is objective.")

        if polarity < -0.2:
            feedback.append("🟥 The tone seems negative.")
        elif polarity > 0.5:
            feedback.append("🟢 The tone is very positive.")
        else:
            feedback.append("🟡 The tone is neutral.")

    return "\n".join(feedback)
