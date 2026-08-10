import json
import os
import random

def generate_variants():
    input_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'verified', 'verified_emails.json')
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'categories.json')
    output_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'final', 'variants.json')
    
    if not os.path.exists(input_path):
        print(f"Missing {input_path}")
        return
        
    with open(input_path, 'r', encoding='utf-8') as f:
        emails = json.load(f)
        
    with open(config_path, 'r', encoding='utf-8') as f:
        categories_config = json.load(f)
        
    concept_map = {c['concept']: c['variants'] for c in categories_config}
    all_concepts = list(concept_map.keys())
    
    VARIANTS_PER_EMAIL = 8
    
    final_variants = []
    
    for email_item in emails:
        target_concept = email_item['label']
        if target_concept not in concept_map:
            continue
            
        for _ in range(VARIANTS_PER_EMAIL):
            # Pick a target variant formulation
            target_variant = random.choice(concept_map[target_concept])
            
            # Pick distractors (e.g., 3-4 other concepts)
            other_concepts = [c for c in all_concepts if c != target_concept]
            distractor_concepts = random.sample(other_concepts, min(3, len(other_concepts)))
            
            distractor_variants = [random.choice(concept_map[dc]) for dc in distractor_concepts]
            
            # Shuffle all presented categories
            presented_categories = [target_variant] + distractor_variants
            random.shuffle(presented_categories)
            
            final_variants.append({
                "email_id": email_item['email']['id'],
                "email": email_item['email'],
                "presented_categories": presented_categories,
                "target_answer": target_variant['name']
            })
            
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(final_variants, f, indent=4)
        
    print(f"Generated {len(final_variants)} variants from {len(emails)} emails.")

if __name__ == '__main__':
    generate_variants()
