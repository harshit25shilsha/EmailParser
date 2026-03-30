import json
import os
from config import OUTPUT_FILE, SUPPORTED_ATTACHMENTS

from processor.html_cleaner import clean_email_body, extract_tables_from_html
from processor.regex_extractor import extract_with_regex
from processor.llm_extractor import extract_with_llm

from attachment_reader.pdf_reader import read_pdf
from attachment_reader.word_reader import read_word
from attachment_reader.excel_reader import read_excel, get_excel_summary


def read_attachment(file_path):
    ext = file_path.split(".")[-1].lower()
    if ext not in SUPPORTED_ATTACHMENTS:
        print(f"Skipping unsupported file type: {ext}")
        return ""
    if ext == "pdf":
        return read_pdf(file_path)
    elif ext == "docx":
        return read_word(file_path)
    elif ext == "xlsx":
        return read_excel(file_path)
    return ""


def process_email(email):
    print("\n" + "="*50)
    print(f"Processing: {email['subject']}")
    print("="*50)

    clean_body = clean_email_body(email["body"])
    tables     = extract_tables_from_html(email["body"])

    regex_results = extract_with_regex(
        subject          = email["subject"],
        attachment_names = email["attachments"]
    )

    llm_results = extract_with_llm(
        subject          = email["subject"],
        clean_body       = clean_body,
        attachment_names = email["attachments"]
    )

    attachment_contents = {}
    for attachment_path in email.get("attachment_paths", []):
        content   = read_attachment(attachment_path)
        if content:
            file_name = os.path.basename(attachment_path)
            attachment_contents[file_name] = content[:500]

    final_result = {
        "email_subject"      : email["subject"],
        "from"               : email["from"],
        "date"               : email["date"],
        "reference_number"   : regex_results["reference_number"],
        "date_found"         : regex_results["date_found"],
        "amount"             : regex_results["amount"],
        "attachment_names"   : regex_results["attachment_names"],
        "attachment_types"   : regex_results["attachment_types"],
        "category"           : llm_results["category"],
        "priority"           : llm_results["priority"],
        "project_name"       : llm_results["project_name"],
        "action_required"    : llm_results["action_required"],
        "key_entities"       : llm_results["key_entities"],
        "summary"            : llm_results["summary"],
        "attachment_contents": attachment_contents,
        "tables_in_body"     : tables
    }

    return final_result


def process_all_emails(email_list):
    all_results = []

    for index, email in enumerate(email_list):
        print(f"\nEmail {index + 1} of {len(email_list)}")
        try:
            result = process_email(email)
            all_results.append(result)
        except Exception as e:
            print(f"Error: {email['subject']} → {e}")
            all_results.append({
                "email_subject": email["subject"],
                "error": str(e)
            })

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=4, ensure_ascii=False)
        
    print(f"\nDone! Results saved to {OUTPUT_FILE}")
    return all_results


if __name__ == "__main__":

    # ── Choose your email source ──────────────────
    print("Select email source:")
    print("1 - Gmail")
    print("2 - Outlook")
    choice = input("Enter 1 or 2: ").strip()

    if choice == "1":
        from email_reader.gmail_reader import fetch_gmail_emails
        emails = fetch_gmail_emails(max_results=5)

    elif choice == "2":
        from email_reader.outlook_reader import fetch_outlook_emails
        emails = fetch_outlook_emails(max_results=5)

    else:
        print("Invalid choice. Exiting.")
        exit()

    # ── Run your pipeline ─────────────────────────
    results = process_all_emails(emails)

    # ── Print summary ─────────────────────────────
    print("\n" + "="*50)
    print("SUMMARY")
    print("="*50)
    for result in results:
        print(f"\nSubject  : {result.get('email_subject')}")
        print(f"Category : {result.get('category')}")
        print(f"Priority : {result.get('priority')}")
        print(f"Summary  : {result.get('summary')}")
        