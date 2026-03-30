# test_gmail.py
import os, base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from email.header import decode_header
from bs4 import BeautifulSoup

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# ── 1. Authenticate ──────────────────────────────────────────
def get_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as f:
            f.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds)

# ── 2. Decode headers (subject, from, to) ────────────────────
def decode_str(value):
    if not value:
        return ""
    decoded, charset = decode_header(value)[0]
    if isinstance(decoded, bytes):
        return decoded.decode(charset or 'utf-8', errors='ignore')
    return decoded

# ── 3. Extract body from Gmail API message ───────────────────
def get_body(payload):
    body_text = ""
    if "parts" in payload:
        for part in payload["parts"]:
            mime = part.get("mimeType", "")
            data = part.get("body", {}).get("data", "")
            if mime == "text/plain" and data:
                body_text = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                break
            elif mime == "text/html" and data:
                html = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                body_text = BeautifulSoup(html, "html.parser").get_text()
    else:
        data = payload.get("body", {}).get("data", "")
        if data:
            body_text = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
    return body_text.strip()

# ── 4. Extract attachments ───────────────────────────────────
def get_attachments(service, msg_id, payload):
    attachments = []
    parts = payload.get("parts", [])
    for part in parts:
        filename = part.get("filename")
        if filename:
            att_id = part["body"].get("attachmentId")
            if att_id:
                att = service.users().messages().attachments().get(
                    userId="me", messageId=msg_id, id=att_id
                ).execute()
                data = base64.urlsafe_b64decode(att["data"])
                os.makedirs("attachments", exist_ok=True)
                save_path = os.path.join("attachments", filename)
                with open(save_path, "wb") as f:
                    f.write(data)
                attachments.append({"filename": filename, "saved_at": save_path})
    return attachments

# ── 5. Main: Fetch + Parse + Print ──────────────────────────
def main():
    service = get_service()
    print("✅ Authenticated with Gmail!\n")

    results = service.users().messages().list(userId='me', maxResults=5).execute()
    messages = results.get('messages', [])

    for i, msg_ref in enumerate(messages, 1):
        msg = service.users().messages().get(
            userId='me', id=msg_ref['id'], format='full'
        ).execute()

        headers = {h['name']: h['value'] for h in msg['payload']['headers']}

        subject     = decode_str(headers.get("Subject", "(No Subject)"))
        sender      = headers.get("From", "")
        recipient   = headers.get("To", "")
        date        = headers.get("Date", "")
        body        = get_body(msg['payload'])
        attachments = get_attachments(service, msg['id'], msg['payload'])

        print(f"{'='*60}")
        print(f"📧 Email #{i}")
        print(f"  From    : {sender}")
        print(f"  To      : {recipient}")
        print(f"  Subject : {subject}")
        print(f"  Date    : {date}")
        print(f"  Body    : {body[:300]}{'...' if len(body) > 300 else ''}")
        if attachments:
            print(f"  Attachments:")
            for att in attachments:
                print(f"    📎 {att['filename']} → saved at {att['saved_at']}")
        print()

if __name__ == "__main__":
    main()


# ---

# ## Your Minimal File Structure
# ```
# email-parser/
# ├── credentials.json    ← Downloaded from Google Cloud (Step 2a)
# └── test_gmail.py       ← The only file you write
# ```

# After running, it auto-creates:
# ```
# ├── token.json          ← Auto-generated on first run
# └── attachments/        ← Attachments saved here