import os, json, requests, msal
from dotenv import load_dotenv
from msal import PublicClientApplication, SerializableTokenCache  # ← fixed import
from bs4 import BeautifulSoup

load_dotenv()
CLIENT_ID      = os.getenv("Client_ID")
TENANT_ID      = "consumers"
SCOPES         = ["https://graph.microsoft.com/Mail.Read",
                  "https://graph.microsoft.com/Mail.ReadBasic"]
TOKEN_FILE     = "outlook_token.json"
ATTACHMENT_DIR = "attachments"
MAX_EMAILS     = 20


# ── 1. Authenticate ──────────────────────────────────────────
def get_access_token():
    token_cache = SerializableTokenCache()  # ← fixed, no more msal.SerializableTokenCache

    # Load saved token if exists
    if os.path.exists(TOKEN_FILE):
        token_cache.deserialize(open(TOKEN_FILE, "r").read())

    # Always pass cache when creating app
    app = PublicClientApplication(
        CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{TENANT_ID}",
        token_cache=token_cache   # ← cache passed here from start
    )

    # Try silent login first
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if result and "access_token" in result:
            print("✅ Logged in silently using saved token")
            _save_token_cache(token_cache, TOKEN_FILE)
            return result["access_token"]

    # First time — open browser
    result = app.acquire_token_interactive(
        scopes=SCOPES
    )

    if "access_token" in result:
        _save_token_cache(token_cache, TOKEN_FILE)  # ← saves token.json
        print("✅ Authenticated with Outlook!")
        return result["access_token"]
    else:
        raise Exception(f"❌ Auth failed: {result.get('error_description')}")


def _save_token_cache(cache, filepath):
    if cache.has_state_changed:
        with open(filepath, "w") as f:
            f.write(cache.serialize())
        print(f"💾 Token saved to {filepath}")  # ← confirmation message


# ── 2. Get Email Body ─────────────────────────────────────────
def get_body(email_data):
    body         = email_data.get("body", {})
    content_type = body.get("contentType", "text")
    content      = body.get("content", "")
    if content_type == "html":
        return BeautifulSoup(content, "html.parser").get_text(separator="\n").strip()
    return content.strip()


# ── 3. Download Attachments ───────────────────────────────────
def get_attachments(token, message_id):
    import base64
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
            attachments.append({
                "filename": filename,
                "saved_at": save_path,
                "size"    : len(content)
            })
    return attachments


# ── 4. Fetch Emails ───────────────────────────────────────────
def fetch_emails(token, max_results=MAX_EMAILS):
    headers  = {"Authorization": f"Bearer {token}"}
    url      = (
        f"https://graph.microsoft.com/v1.0/me/messages"
        f"?$top={max_results}"
        f"&$orderby=receivedDateTime desc"
        f"&$select=subject,from,toRecipients,receivedDateTime,body,hasAttachments"
    )
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        raise Exception(f"❌ Failed to fetch emails: {response.text}")
    return response.json().get("value", [])


# ── 5. Main ───────────────────────────────────────────────────
def main():
    token  = get_access_token()
    emails = fetch_emails(token)

    print(f"\n📬 Found {len(emails)} emails\n")

    for i, email_data in enumerate(emails, 1):
        subject   = email_data.get("subject", "(No Subject)")
        sender    = email_data.get("from", {}).get("emailAddress", {})
        sender    = f"{sender.get('name', '')} <{sender.get('address', '')}>"
        to        = email_data.get("toRecipients", [{}])
        recipient = to[0].get("emailAddress", {}).get("address", "") if to else ""
        date      = email_data.get("receivedDateTime", "")
        body      = get_body(email_data)
        msg_id    = email_data.get("id", "")

        attachments = []
        if email_data.get("hasAttachments"):
            attachments = get_attachments(token, msg_id)

        print(f"{'='*60}")
        print(f"📧 Email #{i}")
        print(f"  From       : {sender}")
        print(f"  To         : {recipient}")
        print(f"  Subject    : {subject}")
        print(f"  Date       : {date}")
        print(f"  Body       : {body[:300]}{'...' if len(body) > 300 else ''}")
        if attachments:
            print(f"  Attachments:")
            for att in attachments:
                print(f"    📎 {att['filename']} → {att['saved_at']}")
        print()


if __name__ == "__main__":
    main()