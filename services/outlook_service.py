# services/outlook_service.py
import os, json, time, requests, base64
from datetime import datetime, timezone
from msal import PublicClientApplication, SerializableTokenCache
from dotenv import load_dotenv
from bs4 import BeautifulSoup

load_dotenv()
CLIENT_ID      = os.getenv("Client_ID")
TENANT_ID      = "consumers"
SCOPES         = ["https://graph.microsoft.com/Mail.Read",
                  "https://graph.microsoft.com/Mail.ReadBasic"]
TOKEN_FILE     = "outlook_token.json"
LAST_RUN_FILE  = "outlook_last_run.json"
ATTACHMENT_DIR = "attachments/outlook"


# ── Auth ──────────────────────────────────────────────────────
def get_access_token():
    token_cache = SerializableTokenCache()
    if os.path.exists(TOKEN_FILE):
        token_cache.deserialize(open(TOKEN_FILE, "r").read())

    app = PublicClientApplication(
        CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{TENANT_ID}",
        token_cache=token_cache
    )

    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if result and "access_token" in result:
            _save_cache(token_cache)
            return result["access_token"]

    result = app.acquire_token_interactive(scopes=SCOPES)
    if "access_token" in result:
        _save_cache(token_cache)
        return result["access_token"]
    raise Exception(f"Auth failed: {result.get('error_description')}")

def _save_cache(cache):
    if cache.has_state_changed:
        with open(TOKEN_FILE, "w") as f:
            f.write(cache.serialize())

def is_authenticated():
    return os.path.exists(TOKEN_FILE)


# ── Helpers ───────────────────────────────────────────────────
def get_body(email_data):
    body         = email_data.get("body", {})
    content_type = body.get("contentType", "text")
    content      = body.get("content", "")
    if content_type == "html":
        return BeautifulSoup(content, "html.parser").get_text(separator="\n").strip()
    return content.strip()

def get_attachments(token, message_id):
    headers     = {"Authorization": f"Bearer {token}"}
    url         = f"https://graph.microsoft.com/v1.0/me/messages/{message_id}/attachments"
    response    = requests.get(url, headers=headers)
    attachments = []
    if response.status_code != 200:
        return attachments
    for att in response.json().get("value", []):
        filename = att.get("name", "unknown")
        att_type = att.get("@odata.type", "")
        if "#microsoft.graph.fileAttachment" in att_type:
            content   = base64.b64decode(att.get("contentBytes", ""))
            os.makedirs(ATTACHMENT_DIR, exist_ok=True)
            save_path = os.path.join(ATTACHMENT_DIR, filename)
            with open(save_path, "wb") as f:
                f.write(content)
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
        json.dump({'last_run': datetime.now(timezone.utc).isoformat()}, f)


# ── Fetch & Parse ─────────────────────────────────────────────
def fetch_emails(max_results=50, only_new=False):
    token    = get_access_token()
    headers  = {"Authorization": f"Bearer {token}"}
    last_run = get_last_run() if only_new else None

    if last_run and only_new:
        url = (
            f"https://graph.microsoft.com/v1.0/me/messages"
            f"?$top={max_results}"
            f"&$orderby=receivedDateTime desc"
            f"&$filter=receivedDateTime gt {last_run}"
            f"&$select=subject,from,toRecipients,receivedDateTime,body,hasAttachments"
        )
    else:
        url = (
            f"https://graph.microsoft.com/v1.0/me/messages"
            f"?$top={max_results}"
            f"&$orderby=receivedDateTime desc"
            f"&$select=subject,from,toRecipients,receivedDateTime,body,hasAttachments"
        )

    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch: {response.text}")

    emails        = response.json().get("value", [])
    parsed_emails = []

    for email_data in emails:
        sender    = email_data.get("from", {}).get("emailAddress", {})
        to        = email_data.get("toRecipients", [{}])
        attachments = []
        if email_data.get("hasAttachments"):
            attachments = get_attachments(token, email_data.get("id", ""))

        parsed_emails.append({
            "id":          email_data.get("id", ""),
            "subject":     email_data.get("subject", "(No Subject)"),
            "sender":      f"{sender.get('name', '')} <{sender.get('address', '')}>",
            "recipient":   to[0].get("emailAddress", {}).get("address", "") if to else "",
            "date":        email_data.get("receivedDateTime", ""),
            "body":        get_body(email_data),
            "attachments": attachments
        })

    if only_new:
        save_last_run()

    return parsed_emails