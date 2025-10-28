import streamlit as st
import re
from datetime import datetime

# --- Configuration & Initialization ---

# Set the page layout and title
st.set_page_config(layout="wide", page_title="Email Monitoring Simulator")

# Initialize session state to store the email log if it doesn't exist
if 'email_log' not in st.session_state:
    st.session_state.email_log = []

# --- Monitoring Logic Functions ---

# Define constants for monitoring
SIZE_THRESHOLD_MB = 10
FINANCIAL_WORDS = ['invoice', 'payment', 'wire transfer', 'thousand', 'million', 'billion', 'account number', 'routing']
# Regex patterns
PHONE_PATTERN = re.compile(r'\(?\b\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b')
FINANCIAL_PATTERN = re.compile(r'[$€£]\d+([,.]\d+)*|\b\d+([,.]\d+)*\s*(USD|EUR|GBP)\b')
NUMBER_PATTERN = re.compile(r'\b\d{5,}\b') # Detect long numbers (like account numbers)

def analyze_email(email_data):
    """
    Runs all monitoring checks on the email data.
    Returns a list of strings describing any flags.
    """
    flags = []
    body = email_data['body']
    
    # 1. Check Attachment Size
    if email_data['attachment_size_mb'] > SIZE_THRESHOLD_MB:
        flags.append(f"Large Attachment: {email_data['attachment_size_mb']} MB (Threshold: {SIZE_THRESHOLD_MB} MB)")

    # 2. Check for Image Attachments
    if email_data['has_image']:
        flags.append("Image Detected: An image file was attached.")

    # 3. Check for Financial Details (e.g., $1,200)
    if FINANCIAL_PATTERN.search(body):
        flags.append("Financial Details: Currency symbols or amounts detected.")
    
    # 4. Check for Phone Numbers
    if PHONE_PATTERN.search(body):
        flags.append("Sensitive Data: Phone number detected in body.")
        
    # 5. Check for long numbers (account numbers, etc.)
    if NUMBER_PATTERN.search(body):
        flags.append("Sensitive Data: Long number sequence (e.g., account number) detected.")

    # 6. Check for financial keywords (Numbers in words, etc.)
    for word in FINANCIAL_WORDS:
        if word in body.lower():
            flags.append(f"Keyword Detected: The word '{word}' was found.")
            break # Only flag once for keywords
            
    return flags

# --- User Interface ---

# Sidebar Navigation
st.sidebar.title("App Navigation")
view = st.sidebar.radio(
    "Choose your view:",
    ("Employee: Prepare Email", "Manager: Monitoring Dashboard"),
    label_visibility="collapsed"
)

# --- View 1: Employee Email Preparation ---
if view == "Employee: Prepare Email":
    st.title("📧 Employee: Prepare Email")
    st.markdown("Draft and 'send' a simulated email for monitoring.")

    # Use a form for the email composition
    with st.form("email_form", clear_on_submit=True):
        from_email = st.text_input("From:", "employee@acme.com")
        to_email = st.text_input("To:", "client@example.com")
        subject = st.text_input("Subject:")
        body = st.text_area("Email Body:", height=250, placeholder="Type your email content here...")
        
        st.divider()
        
        # Simulated attachment controls
        uploaded_files = st.file_uploader(
            "Upload Attachments:", 
            accept_multiple_files=True,
            help="This is used to check for image file types."
        )
        attachment_size_mb = st.slider(
            "Simulated Total Attachment Size (MB):", 
            min_value=0, 
            max_value=50, 
            value=2,
            help="Simulate the total size of all attachments."
        )
        
        # Submit Button
        submitted = st.form_submit_button("Send Email for Monitoring")

    if submitted:
        # Check if any uploaded files are images
        has_image = False
        if uploaded_files:
            for file in uploaded_files:
                if file.type.startswith("image/"):
                    has_image = True
                    break
        
        # Create the email data package
        email_data = {
            "from_email": from_email,
            "to_email": to_email,
            "subject": subject,
            "body": body, # This will NOT be saved in the log for the manager
            "attachment_size_mb": attachment_size_mb,
            "has_image": has_image,
            "timestamp": datetime.now()
        }
        
        # Analyze the email
        flags = analyze_email(email_data)
        
        # Create log entry
        log_entry = {
            "from_email": from_email,
            "to_email": to_email,
            "subject": subject if subject else "(No Subject)",
            "timestamp": email_data['timestamp'].strftime("%Y-%m-%d %H:%M:%S"),
            "status": "FLAGGED" if flags else "Clear",
            "flags": flags
        }
        
        # Add to the beginning of the log (newest first)
        st.session_state.email_log.insert(0, log_entry)
        
        # Show success message
        st.success("✅ Email sent for monitoring!")
        st.info("Switch to the 'Manager: Monitoring Dashboard' to see the result.")


# --- View 2: Manager Monitoring Dashboard ---
elif view == "Manager: Monitoring Dashboard":
    st.title("📊 Manager: Monitoring Dashboard")
    st.markdown("View the log of monitored emails and any 'Red Flag' alerts. **Email bodies are not shown.**")

    if not st.session_state.email_log:
        st.info("No emails have been monitored yet.")
    else:
        # Display the log, newest first
        for i, entry in enumerate(st.session_state.email_log):
            st.divider()
            
            # Show status with an icon
            if entry['status'] == "FLAGGED":
                status_color = "red"
                status_icon = "🚩"
            else:
                status_color = "green"
                status_icon = "✅"
            
            # Create columns for layout
            col1, col2 = st.columns([1, 4])
            
            with col1:
                st.markdown(f"### {status_icon} :__{entry['status']}__")
            
            with col2:
                st.markdown(f"**From:** `{entry['from_email']}`")
                st.markdown(f"**To:** `{entry['to_email']}`")
                st.markdown(f"**Subject:** {entry['subject']}")
                st.caption(f"Time: {entry['timestamp']}")
            
            # If flagged, show an expander with details
            if entry['status'] == "FLAGGED":
                with st.expander("Show Alert Details"):
                    for flag in entry['flags']:
                        st.warning(f"- {flag}")
