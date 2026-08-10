import streamlit as st
import json
import os

st.set_page_config(page_title="MailWise Dataset Review", layout="wide")

def load_data():
    input_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'labeled', 'labeled_emails.json')
    if not os.path.exists(input_path):
        st.error(f"Cannot find {input_path}")
        return []
    with open(input_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_config():
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'categories.json')
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    return [c['concept'] for c in config]

def save_data(data):
    output_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'verified', 'verified_emails.json')
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)

if 'emails' not in st.session_state:
    st.session_state.emails = load_data()
    st.session_state.current_index = 0
    st.session_state.concepts = load_config()

emails = st.session_state.emails
idx = st.session_state.current_index

if idx >= len(emails):
    st.success("All emails reviewed! Saving final dataset...")
    save_data(emails)
    st.stop()

email_item = emails[idx]
email = email_item['email']
pred_label = email_item['label']
confidence = email_item.get('confidence', 1.0)
reason = email_item.get('reason', '')

st.title(f"Review Email {idx + 1} of {len(emails)}")

st.subheader("Email Content")
st.text(f"Subject: {email.get('subject', '')}")
st.text_area("Body:", email.get('body', ''), height=300, disabled=True)

st.subheader("Prediction")
st.write(f"**ChatGPT Label:** {pred_label} (Confidence: {confidence})")
st.write(f"**Reason:** {reason}")

st.subheader("Action")

col1, col2 = st.columns([1, 2])
with col1:
    if st.button("✓ Correct (Accept)", use_container_width=True, type="primary"):
        st.session_state.current_index += 1
        st.rerun()

with col2:
    new_label = st.selectbox("Change Category", st.session_state.concepts, index=st.session_state.concepts.index(pred_label) if pred_label in st.session_state.concepts else 0)
    if st.button("Update & Next", use_container_width=True):
        st.session_state.emails[idx]['label'] = new_label
        st.session_state.current_index += 1
        st.rerun()

if st.button("Save Progress"):
    save_data(st.session_state.emails)
    st.success("Progress saved!")
