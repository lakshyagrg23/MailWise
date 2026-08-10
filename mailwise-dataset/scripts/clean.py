import json
import re
import os

def redact_pii(text: str) -> str:
    if not isinstance(text, str):
        return ""
        
    # Redact Email Addresses
    text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[EMAIL]', text)
    
    # Redact Phone Numbers (basic international/national patterns)
    text = re.sub(r'\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}', '[PHONE]', text)
    
    # Redact Long Numeric IDs / Tracking Numbers (6+ digits)
    text = re.sub(r'\b\d{6,20}\b', '[ID_NUMBER]', text)
    
    # Redact Currency / Amounts
    text = re.sub(r'(\$|₹|EUR|USD)\s?\d+(?:,\d+)*(?:\.\d+)?', '[AMOUNT]', text)
    
    # Redact URLs while preserving domain structure if needed
    text = re.sub(r'https?://\S+', '[LINK]', text)
    
    # Strip excessive newlines and whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = text.strip()
    
    return text

def clean_emails(input_path, output_path):
    if not os.path.exists(input_path):
        print(f"Error: {input_path} not found.")
        return

    with open(input_path, 'r', encoding='utf-8') as f:
        emails = json.load(f)

    cleaned_emails = []
    for email in emails:
        cleaned_body = redact_pii(email.get("body", ""))
        cleaned_subject = redact_pii(email.get("subject", ""))
        
        cleaned_emails.append({
            "id": email.get("id"),
            "subject": cleaned_subject,
            "body": cleaned_body,
            "sender": email.get("sender"),
            "date": email.get("date")
        })

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(cleaned_emails, f, indent=4)

    print(f"Cleaned {len(cleaned_emails)} emails. Saved to {output_path}")

if __name__ == "__main__":
    input_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw', 'raw_emails.json')
    output_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned', 'cleaned_emails.json')
    clean_emails(input_file, output_file)
