import json
import os
import random

def format_instruction(variant):
    categories_str = ""
    for idx, c in enumerate(variant['presented_categories'], 1):
        categories_str += f"{idx}. {c['name']}\n   - {c['description']}\n\n"
        
    user_content = f"Categories:\n{categories_str}\nEmail:\nSubject: {variant['email'].get('subject', '')}\nBody: {variant['email'].get('body', '')}"
    
    return {
        "messages": [
            {
                "role": "system",
                "content": "You are an expert email classifier.\nChoose exactly one category from the provided category list.\nRespond with ONLY the category name.\nDo not explain your answer."
            },
            {
                "role": "user",
                "content": user_content
            },
            {
                "role": "assistant",
                "content": variant['target_answer']
            }
        ]
    }

def build():
    input_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'final', 'variants.json')
    train_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'final', 'train_dataset.jsonl')
    val_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'final', 'val_dataset.jsonl')
    
    if not os.path.exists(input_path):
        print(f"Missing {input_path}")
        return
        
    with open(input_path, 'r', encoding='utf-8') as f:
        variants = json.load(f)
        
    # Group by email_id for strict split
    grouped = {}
    for v in variants:
        eid = v['email_id']
        if eid not in grouped:
            grouped[eid] = []
        grouped[eid].append(v)
        
    email_ids = list(grouped.keys())
    random.shuffle(email_ids)
    
    # 90% train, 10% val
    split_idx = int(len(email_ids) * 0.9)
    train_ids = email_ids[:split_idx]
    val_ids = email_ids[split_idx:]
    
    train_samples = [format_instruction(v) for eid in train_ids for v in grouped[eid]]
    val_samples = [format_instruction(v) for eid in val_ids for v in grouped[eid]]
    
    random.shuffle(train_samples)
    random.shuffle(val_samples)
    
    with open(train_path, 'w', encoding='utf-8') as f:
        for sample in train_samples:
            f.write(json.dumps(sample) + "\n")
            
    with open(val_path, 'w', encoding='utf-8') as f:
        for sample in val_samples:
            f.write(json.dumps(sample) + "\n")
            
    print(f"Dataset built! Train: {len(train_samples)} samples, Val: {len(val_samples)} samples.")
    print(f"Split based on {len(train_ids)} train unique emails and {len(val_ids)} val unique emails.")

if __name__ == '__main__':
    build()
