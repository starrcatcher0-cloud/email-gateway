#!/usr/bin/env python3
"""
Email Gateway for Clawdbot
Polls Gmail inbox every 20 seconds and processes emails
"""

import os
import sys
import time
import imaplib
import email
from email.header import decode_header
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/root/clawd/email-gateway/config.env')

EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
IMAP_SERVER = 'imap.gmail.com'
POLL_INTERVAL = 20  # seconds

# Authorized senders whitelist (add your email here)
AUTHORIZED_SENDERS = [
    "thingsofwonder15@gmail.com",  # Owner's email - authorized for all commands
    # Add more authorized email addresses here, e.g.:
    # "you@yourdomain.com",
]

def is_authorized(sender):
    """Check if sender is in authorized list"""
    if not AUTHORIZED_SENDERS:
        return True  # Allow all if whitelist is empty
    
    # Extract email from "Name <email@domain.com>" format
    import re
    match = re.search(r'<([^>]+)>', sender)
    if match:
        sender_email = match.group(1).lower()
    else:
        sender_email = sender.lower()
    
    return sender_email in [e.lower() for e in AUTHORIZED_SENDERS]

def connect_to_gmail():
    """Connect to Gmail IMAP server"""
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        print(f"✅ Connected to Gmail: {EMAIL_ADDRESS}")
        return mail
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return None

def fetch_emails(mail):
    """Fetch unread emails from inbox"""
    try:
        mail.select('inbox')
        _, search_data = mail.search(None, 'UNSEEN')
        
        email_ids = search_data[0].split()
        
        if not email_ids:
            return []
        
        emails = []
        for e_id in email_ids:
            _, msg_data = mail.fetch(e_id, '(RFC822)')
            raw_email = msg_data[0][1]
            email_message = email.message_from_bytes(raw_email)
            
            # Decode subject
            subject, encoding = decode_header(email_message['Subject'])[0]
            if isinstance(subject, bytes):
                subject = subject.decode(encoding or 'utf-8')
            
            # Get sender
            from_addr = email_message['From']
            
            # Get body
            body = ""
            if email_message.is_multipart():
                for part in email_message.walk():
                    if part.get_content_type() == 'text/plain':
                        try:
                            body = part.get_payload(decode=True).decode('utf-8')
                            break
                        except:
                            pass
            else:
                try:
                    body = email_message.get_payload(decode=True).decode('utf-8')
                except:
                    pass
            
            emails.append({
                'id': e_id.decode(),
                'from': from_addr,
                'subject': subject,
                'body': body[:500]  # Limit body length
            })
        
        return emails
    except Exception as e:
        print(f"❌ Error fetching emails: {e}")
        return []

def process_email(email_data):
    """Process a single email"""
    print(f"\n📧 New Email from: {email_data['from']}")
    print(f"   Subject: {email_data['subject']}")
    
    # Check authorization
    if not is_authorized(email_data['from']):
        print(f"   ⚠️  REJECTED: Unauthorized sender")
        print(f"   🗑️  Email ignored and not processed")
        return
    
    print(f"   Body: {email_data['body'][:100]}...")
    print(f"   ✅ Authorized sender - processing...")
    
    # TODO: Integrate with Clawdbot to process the email
    # For now, just log it
    print("   [Would process with Clawdbot here]")

def main():
    print("🚀 Email Gateway Starting...")
    print(f"   Monitoring: {EMAIL_ADDRESS}")
    print(f"   Poll interval: {POLL_INTERVAL}s")
    print("   Press CTRL+C to exit\n")
    
    mail = connect_to_gmail()
    if not mail:
        sys.exit(1)
    
    try:
        while True:
            emails = fetch_emails(mail)
            
            if emails:
                print(f"\n📨 Found {len(emails)} new email(s)")
                for email_data in emails:
                    process_email(email_data)
            else:
                print(f"⏳ No new emails (checking again in {POLL_INTERVAL}s)")
            
            time.sleep(POLL_INTERVAL)
            
            # Reconnect if connection lost
            try:
                mail.noop()
            except:
                print("🔄 Reconnecting...")
                mail = connect_to_gmail()
                if not mail:
                    break
                    
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
    finally:
        try:
            mail.logout()
        except:
            pass

if __name__ == '__main__':
    main()
