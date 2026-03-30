import os
import json
import base64
import requests
from msal import PublicClientApplication, SerializableTokenCache
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID      = os.getenv("Client_ID")
TENANT_ID      = "consumers"
SCOPES         = ["https://graph.microsoft.com/Mail.Read",
                  "https://graph.microsoft.com/Mail.ReadBasic"]
TOKEN_FILE     = "outlook_token.json"
ATTACHMENT_DIR = "attachments"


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
            if token_cache.has_state_changed:
                with open(TOKEN_FILE, "w") as f:
                    f.write(token_cache.serialize())
            return result["access_token"]

    result = app.acquire_token_interactive(scopes=SCOPES)
    if "access_token" in result:
        with open(TOKEN_FILE, "w") as f:
            f.write(token_cache.serialize())
        return result["access_token"]
    else:
        raise Exception(f"Auth failed: {result.get('error_description')}")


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
    attachment_paths = []

    if response.status_code != 200:
        return attachments, attachment_paths

    for att in response.json().get("value", []):
        filename = att.get("name", "unknown")
        att_type = att.get("@odata.type", "")
        if "#microsoft.graph.fileAttachment" in att_type:
            content   = base64.b64decode(att.get("contentBytes", ""))
            os.makedirs(ATTACHMENT_DIR, exist_ok=True)
            save_path = os.path.join(ATTACHMENT_DIR, filename)
            with open(save_path, "wb") as f:
                f.write(content)
            attachments.append(filename)
            attachment_paths.append(save_path)

    return attachments, attachment_paths


#===================== Main function that returns emails as a list =====================================
def fetch_outlook_emails(max_results=20):

    print("Connecting to Outlook...")
    token = get_access_token()
    print("Authenticated with Outlook!")

    url = (
        f"https://graph.microsoft.com/v1.0/me/messages"
        f"?$top={max_results}"
        f"&$orderby=receivedDateTime desc"
        f"&$select=subject,from,toRecipients,receivedDateTime,body,hasAttachments,id"
    )

    headers  = {"Authorization": f"Bearer {token}"}
    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        raise Exception(f"Failed to fetch emails: {response.text}")

    emails_raw = response.json().get("value", [])
    email_list = []

    for email_data in emails_raw:
        subject = email_data.get("subject", "(No Subject)")
        sender  = email_data.get("from", {}).get("emailAddress", {})
        sender  = f"{sender.get('name', '')} <{sender.get('address', '')}>"
        date    = email_data.get("receivedDateTime", "")
        body    = get_body(email_data)
        msg_id  = email_data.get("id", "")

        attachments = []
        attachment_paths = []

        if email_data.get("hasAttachments"):
            attachments, attachment_paths = get_attachments(token, msg_id)

        email_list.append({
            "subject"          : subject,
            "from"             : sender,
            "date"             : date,
            "body"             : body,
            "attachments"      : attachments,
            "attachment_paths" : attachment_paths
        })

    return email_list