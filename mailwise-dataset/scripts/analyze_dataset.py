import json
import os
from collections import Counter

def analyze():
    train_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'final', 'train_dataset.jsonl')
    val_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'final', 'val_dataset.jsonl')
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'categories.json')
    
    variant_to_concept = {}
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            for c in config:
                for v in c['variants']:
                    variant_to_concept[v['name']] = c['concept']
    
    total_emails = 0
    total_body_len = 0
    total_categories = 0
    total_chars = 0
    
    category_counts = Counter()
    
    for path in [train_path, val_path]:
        if not os.path.exists(path):
            continue
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                data = json.loads(line)
                
                assistant_msg = next(m['content'] for m in data['messages'] if m['role'] == 'assistant')
                user_msg = next(m['content'] for m in data['messages'] if m['role'] == 'user')
                
                full_text = " ".join([m['content'] for m in data['messages']])
                total_chars += len(full_text)
                
                if "Body: " in user_msg:
                    body = user_msg.split("Body: ", 1)[1]
                    total_body_len += len(body)
                
                # Count categories (each category has a bullet point '   - ')
                num_cats = user_msg.count("\n   -")
                total_categories += num_cats
                
                concept = variant_to_concept.get(assistant_msg, assistant_msg)
                category_counts[concept] += 1
                
                total_emails += 1
                
    if total_emails == 0:
        print("No data found.")
        return
        
    avg_body = total_body_len / total_emails
    avg_cats = total_categories / total_emails
    avg_tokens = (total_chars / 4.0) / total_emails
    
    print(f"Total examples analyzed: {total_emails}")
    print(f"Average email body length (chars): {avg_body:.1f}")
    print(f"Average number of categories per prompt: {avg_cats:.1f}")
    print(f"Average tokens per example (est. chars/4): {avg_tokens:.1f}")
    print("\nCategory distribution:")
    for cat, count in category_counts.most_common():
        print(f"{cat:<15} {count}")

if __name__ == '__main__':
    analyze()
