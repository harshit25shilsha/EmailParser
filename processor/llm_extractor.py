 # LLM step
from groq import Groq
import json
import re
from config import GROQ_API_KEY, GROQ_MODEL

client = Groq(api_key=GROQ_API_KEY)

def extract_with_llm(subject, clean_body, attachment_names):

    prompt = f"""
You are an email analysis assistant.
Analyze the email below and return ONLY a valid JSON object.
No explanation, no extra text, no markdown, just pure JSON.

Subject: {subject}
Attachments: {', '.join(attachment_names) if attachment_names else 'None'}
Body: {clean_body[:400]}

Return exactly this JSON structure:
{{
  "category": "one of: invoice, support, meeting, report, notification, other",
  "priority": "one of: high, medium, low",
  "project_name": "project name if found, else null",
  "action_required": "what needs to be done, else null",
  "key_entities": ["list of important names, companies or products"],
  "summary": "one sentence summary of the email"
}}
"""

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400
        )

        raw = response.choices[0].message.content.strip()

        raw = re.sub(r'^```json|^```|```$', '', raw, flags=re.MULTILINE).strip()

        llm_result = json.loads(raw)

        return llm_result

    except json.JSONDecodeError:
        print("Warning: LLM did not return valid JSON. Returning defaults.")
        return {
            "category": "other",
            "priority": "medium",
            "project_name": None,
            "action_required": None,
            "key_entities": [],
            "summary": "Could not process this email."
        }

    except Exception as e:
        print(f"LLM Error: {e}")
        return {
            "category": "other",
            "priority": "medium",
            "project_name": None,
            "action_required": None,
            "key_entities": [],
            "summary": "Error occurred during LLM processing."
        }