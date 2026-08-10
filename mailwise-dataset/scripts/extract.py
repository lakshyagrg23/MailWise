import os
import json
import base64
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

def get_gmail_service():
    token_path = os.path.join(os.path.dirname(__file__), '..', '.auth_token')
    if not os.path.exists(token_path):
        print(f"Error: Could not find {token_path}.")
        print("Please log into the web app once so the Node backend can save the OAuth token.")
        return None
        
    with open(token_path, 'r', encoding='utf-8') as f:
        access_token = f.read().strip()
        
    creds = Credentials(token=access_token)
    service = build('gmail', 'v1', credentials=creds)
    return service

def extract_body(payload):
    body = ""
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain':
                data = part['body'].get('data')
                if data:
                    body += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            elif 'parts' in part:
                body += extract_body(part)
    elif payload.get('mimeType') == 'text/plain':
        data = payload['body'].get('data')
        if data:
            body += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
    return body

def fetch_emails(max_results=1000):
    service = get_gmail_service()
    if not service:
        return

    print("Fetching emails from Gmail API...")
    try:
        results = service.users().messages().list(userId='me', maxResults=max_results).execute()
        messages = results.get('messages', [])
        
        if not messages:
            print('No messages found.')
            return

        raw_emails = []
        for i, msg in enumerate(messages):
            if i > 0 and i % 50 == 0:
                print(f"Processed {i} emails...")
                
            msg_data = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
            payload = msg_data.get('payload', {})
            headers = payload.get('headers', [])
            
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown Date')
            
            body = extract_body(payload)
            
            raw_emails.append({
                "id": msg['id'],
                "subject": subject,
                "sender": sender,
                "date": date,
                "body": body
            })
            
        output_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw', 'raw_emails.json')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(raw_emails, f, indent=4)
            
        print(f"Successfully exported {len(raw_emails)} emails to {output_path}")
        
    except Exception as error:
        print(f'An error occurred: {error}')

if __name__ == '__main__':
    # Adjust max_results as needed
    fetch_emails(max_results=500)
