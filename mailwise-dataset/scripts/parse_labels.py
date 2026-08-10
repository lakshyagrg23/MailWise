import json
import os
import glob

def parse():
    labels_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned', 'chatgpt_response.txt')
    emails_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned', 'sample_for_labeling.json')
    output_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'labeled', 'labeled_emails.json')
    
    if not os.path.exists(labels_path) or not os.path.exists(emails_path):
        print(f"Make sure you have saved the ChatGPT JSON response into {labels_path}")
        return
        
    with open(labels_path, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                labels = data
            elif isinstance(data, dict) and "responses" in data:
                labels = data["responses"]
            else:
                labels = []
        except json.JSONDecodeError:
            print(f"Error parsing JSON from {labels_path}")
            return
        
    with open(emails_path, 'r', encoding='utf-8') as f:
        emails = json.load(f)
                
    if not labels:
        print(f"No valid labels found in {labels_path}")
        return
        
    label_dict = {str(lbl['id']): lbl for lbl in labels}
    
    labeled_emails = []
    for email in emails:
        email_id = str(email['id'])
        if email_id in label_dict:
            label_data = label_dict[email_id]
            labeled_emails.append({
                "email": email,
                "label": label_data['category'],
                "confidence": label_data.get('confidence', 1.0),
                "reason": label_data.get('reason', '')
            })
            
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(labeled_emails, f, indent=4)
        
    print(f"Merged {len(labeled_emails)} labeled emails to {output_path} (from {len(labels)} total labels found).")

if __name__ == '__main__':
    parse()
