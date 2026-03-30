import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from email.header import decode_header
from bs4 import BeautifulSoup

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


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
    attachment_paths = []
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
                attachments.append(filename)
                attachment_paths.append(save_path)

    return attachments, attachment_paths


# ==================== Main function that returns emails as a list ==================================
def fetch_gmail_emails(max_results=5):

    print("Connecting to Gmail...")
    service = get_service()
    print("Authenticated with Gmail!")

    results = service.users().messages().list(
        userId='me',
        maxResults=max_results
    ).execute()

    messages = results.get('messages', [])
    email_list = []

    for msg_ref in messages:
        msg = service.users().messages().get(
            userId='me',
            id=msg_ref['id'],
            format='full'
        ).execute()

        headers = {h['name']: h['value'] for h in msg['payload']['headers']}

        subject = decode_str(headers.get("Subject", "(No Subject)"))
        sender  = headers.get("From", "")
        date    = headers.get("Date", "")
        body    = get_body(msg['payload'])

        attachments, attachment_paths = get_attachments(
            service, msg['id'], msg['payload']
        )

        # Return email in the same format our pipeline expects
        email_list.append({
            "subject"          : subject,
            "from"             : sender,
            "date"             : date,
            "body"             : body,
            "attachments"      : attachments,
            "attachment_paths" : attachment_paths
        })

    return email_list