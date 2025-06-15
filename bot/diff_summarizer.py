from transformers import pipeline

# Load once when the module is used
summarizer = pipeline("summarization", model="facebook/bart-large-cnn")

def summarize_diff(diff_text):
    if not diff_text.strip():
        return "⚠️ No content provided for summarization."

    try:
        summary = summarizer(diff_text[:1024], max_length=100, min_length=20, do_sample=False)
        return summary[0]['summary_text']
    except Exception as e:
        return f"❌ Summarization failed: {e}"
