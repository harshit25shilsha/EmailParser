 # Regex step
import re

def extract_with_regex(subject, attachment_names):

    results = {}

    # 1. Extract reference number
    ref_pattern = r'\b(INV|ORD|TKT|REF|PO|CASE)[-#]?\s*(\d{3,10})\b'
    ref_match = re.search(ref_pattern, subject, re.IGNORECASE)

    if ref_match:
        results["reference_number"] = f"{ref_match.group(1).upper()}-{ref_match.group(2)}"
    else:
        results["reference_number"] = None

    # 2. Extract date
    date_pattern = r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b'
    date_match = re.search(date_pattern, subject)

    if date_match:
        results["date_found"] = date_match.group()
    else:
        results["date_found"] = None

    # 3. Extract money amount
    amount_pattern = r'[\$₹€£]\s?[\d,]+(\.\d{2})?'
    amount_match = re.search(amount_pattern, subject)

    if amount_match:
        results["amount"] = amount_match.group()
    else:
        results["amount"] = None

    # 4. Extract email address from subject
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    email_match = re.search(email_pattern, subject)

    if email_match:
        results["email_in_subject"] = email_match.group()
    else:
        results["email_in_subject"] = None

    # 5. Attachment file names
    results["attachment_names"] = attachment_names

    # 6. Attachment file types
    attachment_types = []

    for name in attachment_names:
        ext_match = re.search(r'\.(\w+)$', name)
        if ext_match:
            attachment_types.append(ext_match.group(1).lower())

    # Remove duplicates
    results["attachment_types"] = list(set(attachment_types))

    return results
