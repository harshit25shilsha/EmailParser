import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY         = os.getenv("GROQ_API_KEY")
GROQ_MODEL           = "llama-3.3-70b-versatile"
SUPPORTED_ATTACHMENTS = ["pdf", "docx", "xlsx"]
OUTPUT_FILE          = "output/results.json"