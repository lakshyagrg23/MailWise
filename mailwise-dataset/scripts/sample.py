import json
import os
import random
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans

def filter_emails(emails):
    filtered = []
    # Simple heuristic to remove extremely short/useless emails like OTPs
    for email in emails:
        body = email.get("body", "").lower()
        subject = email.get("subject", "").lower()
        
        # Skip empty
        if len(body) < 10 and len(subject) < 5:
            continue
            
        # Skip OTPs and basic spam
        if "otp" in subject or "one time password" in subject or "password reset" in subject:
            continue
            
        filtered.append(email)
    return filtered

def cluster_and_sample(emails, sample_size=300):
    if len(emails) <= sample_size:
        return emails
        
    print(f"Clustering {len(emails)} emails into {sample_size} clusters to ensure diversity...")
    # Combine subject and body for embedding
    texts = [f"{e.get('subject', '')} {e.get('body', '')}"[:500] for e in emails]
    
    # Use a small fast model
    model = SentenceTransformer('all-MiniLM-L6-v2')
    embeddings = model.encode(texts, show_progress_bar=True)
    
    # Cluster
    kmeans = KMeans(n_clusters=sample_size, random_state=42, n_init=10)
    kmeans.fit(embeddings)
    
    # Sample one from each cluster (closest to center or random, we'll just pick first we see per cluster for simplicity)
    sampled = []
    seen_clusters = set()
    
    # Shuffle to pick random representatives from each cluster
    indices = list(range(len(emails)))
    random.shuffle(indices)
    
    for idx in indices:
        cluster_id = kmeans.labels_[idx]
        if cluster_id not in seen_clusters:
            sampled.append(emails[idx])
            seen_clusters.add(cluster_id)
            if len(sampled) == sample_size:
                break
                
    return sampled

def process():
    input_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned', 'cleaned_emails.json')
    output_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned', 'sample_for_labeling.json')
    
    if not os.path.exists(input_path):
        print(f"Error: {input_path} not found. Run clean.py first.")
        return
        
    with open(input_path, 'r', encoding='utf-8') as f:
        emails = json.load(f)
        
    filtered = filter_emails(emails)
    print(f"Filtered {len(emails)} emails down to {len(filtered)} useful emails.")
    
    sampled = cluster_and_sample(filtered, sample_size=300)
    print(f"Sampled {len(sampled)} diverse emails.")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(sampled, f, indent=4)
        
if __name__ == "__main__":
    process()
