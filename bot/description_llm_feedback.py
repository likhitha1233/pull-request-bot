from transformers import pipeline

# Load the summarizer model from Hugging Face
summarizer = pipeline("summarization", model="google/pegasus-xsum")

def get_smart_description_feedback(description: str) -> str:
    if not description.strip():
        return "⚠️ No PR description provided to analyze."

    # Ensure the text isn't too short or too long for the model
    if len(description) < 20:
        return "⚠️ Description too short to summarize meaningfully."
    elif len(description) > 1000:
        description = description[:1000]

    try:
        summary_output = summarizer(description, max_length=60, min_length=15, do_sample=False)
        summary_text = summary_output[0]['summary_text']
        return f"🧠 **LLM Feedback Summary:** {summary_text}"
    except Exception as e:
        return f"❌ Hugging Face model error: {str(e)}"


