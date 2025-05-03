# bot/description_llm_feedback.py

import openai
import os

openai.api_key = os.getenv("OPENAI_API_KEY")

def get_smart_description_feedback(description):
    if not description.strip():
        return "⚠️ No PR description provided to analyze."

    prompt = (
        "You are a code review assistant. Analyze the following GitHub pull request description:\n\n"
        f"\"\"\"\n{description}\n\"\"\"\n\n"
        "Give concise feedback on:\n"
        "1. Clarity: Is it easy to understand?\n"
        "2. Completeness: Does it explain what the PR changes and why?\n"
        "3. Context: Is any background info or motivation missing?\n"
        "4. Grammar/tone: Any writing issues?\n"
        "End with improvement suggestions if needed."
    )

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300,
        )
        return response["choices"][0]["message"]["content"].strip()

    except Exception as e:
        return f"❌ Error fetching feedback: {e}"
