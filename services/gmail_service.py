# services/gmail_service.py
import os, base64, json, time
from datetime import datetime
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from email.header import decode_header
from bs4 import BeautifulSoup

SCOPES         = ['https://www.googleapis.com/auth/gmail.readonly']
CREDENTIALS    = 'credentials.json'
TOKEN_FILE     = 'token.json'
LAST_RUN_FILE  = 'gmail_last_run.json'
ATTACHMENT_DIR = 'attachments/gmail'


# ── Auth ──────────────────────────────────────────────────────
def get_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS, SCOPES)
            creds = flow.run_local_server(port=8080, prompt='consent')
        with open(TOKEN_FILE, 'w') as f:
            f.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds)

def is_authenticated():
    return os.path.exists(TOKEN_FILE)


# ── Helpers ───────────────────────────────────────────────────
def decode_str(value):
    if not value:
        return ""
    decoded, charset = decode_header(value)[0]
    if isinstance(decoded, bytes):
        return decoded.decode(charset or 'utf-8', errors='ignore')
    return decoded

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

def get_attachments(service, msg_id, payload):
    attachments = []
    for part in payload.get("parts", []):
        filename = part.get("filename")
        if filename:
            att_id = part["body"].get("attachmentId")
            if att_id:
                att = service.users().messages().attachments().get(
                    userId="me", messageId=msg_id, id=att_id
                ).execute()
                data = base64.urlsafe_b64decode(att["data"])
                os.makedirs(ATTACHMENT_DIR, exist_ok=True)
                save_path = os.path.join(ATTACHMENT_DIR, filename)
                with open(save_path, "wb") as f:
                    f.write(data)
                attachments.append({"filename": filename, "saved_at": save_path})
    return attachments


# ── Last Run ──────────────────────────────────────────────────
def get_last_run():
    if os.path.exists(LAST_RUN_FILE):
        with open(LAST_RUN_FILE, 'r') as f:
            return json.load(f).get('last_run', None)
    return None

def save_last_run():
    with open(LAST_RUN_FILE, 'w') as f:
        json.dump({'last_run': int(time.time())}, f)


# ── Fetch & Parse ─────────────────────────────────────────────
def fetch_emails(max_results=50, only_new=False):
    service  = get_service()
    last_run = get_last_run() if only_new else None
    query    = ""

    if last_run and only_new:
        date_str = datetime.utcfromtimestamp(last_run).strftime('%Y/%m/%d')
        query    = f'after:{date_str}'

    results  = service.users().messages().list(
        userId='me', q=query, maxResults=max_results
    ).execute()
    messages = results.get('messages', [])

    parsed_emails = []
    for msg_ref in messages:
        msg     = service.users().messages().get(
            userId='me', id=msg_ref['id'], format='full'
        ).execute()
        headers     = {h['name']: h['value'] for h in msg['payload']['headers']}
        subject     = decode_str(headers.get("Subject", "(No Subject)"))
        sender      = headers.get("From", "")
        recipient   = headers.get("To", "")
        date        = headers.get("Date", "")
        body        = get_body(msg['payload'])
        attachments = get_attachments(service, msg['id'], msg['payload'])

        parsed_emails.append({
            "id":          msg['id'],
            "subject":     subject,
            "sender":      sender,
            "recipient":   recipient,
            "date":        date,
            "body":        body,
            "attachments": attachments
        })

    if only_new:
        save_last_run()

    return parsed_emails