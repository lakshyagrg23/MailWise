import json
import os

def generate():
    input_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned', 'sample_for_labeling.json')
    output_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned', 'prompts')
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'categories.json')
    
    if not os.path.exists(input_path) or not os.path.exists(config_path):
        print("Missing required files.")
        return
        
    with open(input_path, 'r', encoding='utf-8') as f:
        emails = json.load(f)
        
    with open(config_path, 'r', encoding='utf-8') as f:
        categories_config = json.load(f)
        
    categories_str = ""
    for idx, c in enumerate(categories_config, 1):
        concept = c['concept']
        desc = c['variants'][0]['description']
        categories_str += f"{idx}. {concept}\n   - {desc}\n\n"
        
    os.makedirs(output_dir, exist_ok=True)
    
    batch_size = 30
    batches = [emails[i:i + batch_size] for i in range(0, len(emails), batch_size)]
    
    for batch_idx, batch in enumerate(batches, 1):
        prompt = f"""You are an expert email classifier.
Choose exactly one category from the provided category list.
Respond with ONLY the category name.
Do not explain your answer.

Categories:
{categories_str}

Here are {len(batch)} emails.

Return JSON only.
For every email return an array of objects:
[
  {{
    "id": "<email_id>",
    "category": "<chosen_concept>",
    "confidence": 0.99,
    "reason": "<short reason>"
  }}
]

"""
        for email in batch:
            prompt += f"--- Email ID: {email['id']} ---\n"
            prompt += f"Subject: {email.get('subject', '')}\n"
            prompt += f"Body: {email.get('body', '')[:1000]}\n\n"
            
        output_path = os.path.join(output_dir, f'chatgpt_prompt_{batch_idx}.txt')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(prompt)
            
    print(f"Generated {len(batches)} prompt batches (size {batch_size}) saved to {output_dir}")
    print("Copy the contents of each file and paste into ChatGPT.")
    print("Please save all corresponding JSON responses into the 'mailwise-dataset/data/cleaned/responses/' folder (e.g., response_1.json, etc.).")

if __name__ == '__main__':
    generate()
