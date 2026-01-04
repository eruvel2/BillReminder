"""Email parsing utilities using Gemini AI."""
import re
from datetime import datetime
from typing import Optional, Dict, Any
from google import genai
from google.genai import types
from config import config
import logging

logger = logging.getLogger(__name__)

# Configure Gemini client
client = genai.Client(api_key=config.google.ai_api_key)

def is_bill_email(email_subject: str, email_body: str) -> bool:
    """
    Determine if an email is a bill using Gemini AI.
    
    Args:
        email_subject: Email subject line
        email_body: Email body text
        
    Returns:
        True if the email appears to be a bill, False otherwise
    """
    try:
        prompt = f"""Analyze this email and determine if it is a bill or invoice that requires payment.

Subject: {email_subject}

Body:
{email_body[:2000]}  # Limit body length

Respond with ONLY "YES" if this is a bill/invoice that requires payment, or "NO" if it is not.
Do not include any explanation, just YES or NO."""

        response = client.models.generate_content(
            model='models/gemini-2.5-flash',
            contents=prompt
        )
        result = response.text.strip().upper()
        
        return result == "YES"
    except Exception as e:
        logger.error(f"Error checking if email is bill: {e}")
        return False

def extract_bill_details(email_subject: str, email_body: str, email_date: datetime) -> Optional[Dict[str, Any]]:
    """
    Extract bill details from email using Gemini AI.
    
    Args:
        email_subject: Email subject line
        email_body: Email body text
        email_date: Date the email was received
        
    Returns:
        Dictionary with bill details or None if extraction fails
    """
    try:
        prompt = f"""Extract bill/invoice details from this email. Return the information in this exact format:

VENDOR: [company/vendor name]
AMOUNT: [dollar amount as number only, no $ symbol]
DUE_DATE: [due date in YYYY-MM-DD format]
ACCOUNT_NUMBER: [account number if present, or NONE]
DESCRIPTION: [brief description of the bill]

Subject: {email_subject}

Body:
{email_body[:3000]}

Email Date: {email_date.strftime('%Y-%m-%d')}

If you cannot find a specific field, use "UNKNOWN" for text fields or estimate based on context.
For DUE_DATE, if not explicitly stated, estimate based on typical billing cycles (usually 15-30 days from email date).
"""

        response = client.models.generate_content(
            model='models/gemini-2.5-flash',
            contents=prompt
        )
        result_text = response.text.strip()
        
        # Parse the response
        details = {}
        for line in result_text.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip()
                
                if key == 'vendor':
                    details['vendor_name'] = value
                elif key == 'amount':
                    # Extract numeric value
                    amount_match = re.search(r'[\d,]+\.?\d*', value.replace(',', ''))
                    if amount_match:
                        details['amount'] = float(amount_match.group())
                elif key == 'due_date':
                    try:
                        details['due_date'] = datetime.strptime(value, '%Y-%m-%d')
                    except ValueError:
                        # Default to 30 days from email date
                        from datetime import timedelta
                        details['due_date'] = email_date + timedelta(days=30)
                elif key == 'account_number':
                    details['account_number'] = value if value != 'NONE' and value != 'UNKNOWN' else None
                elif key == 'description':
                    details['description'] = value
        
        # Validate required fields
        if 'vendor_name' in details and 'amount' in details and 'due_date' in details:
            return details
        else:
            logger.warning(f"Missing required fields in bill extraction: {details}")
            return None
            
    except Exception as e:
        logger.error(f"Error extracting bill details: {e}")
        return None

def clean_email_body(raw_body: str) -> str:
    """
    Clean email body text by removing HTML tags and extra whitespace.
    
    Args:
        raw_body: Raw email body (may contain HTML)
        
    Returns:
        Cleaned text
    """
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', raw_body)
    
    # Decode common HTML entities
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

def is_payment_confirmation_email(email_subject: str, email_body: str) -> bool:
    """
    Determine if an email is a payment confirmation or scheduled payment notification.
    
    Args:
        email_subject: Email subject line
        email_body: Email body text
        
    Returns:
        True if the email is a payment confirmation, False otherwise
    """
    try:
        prompt = f"""Analyze this email and determine if it is a payment confirmation or scheduled payment notification for a bill.

This includes:
- Bank payment confirmations
- Credit card payment confirmations
- Bill pay service confirmations
- Scheduled payment notifications
- Auto-pay confirmations
- "Payment processed" emails

Subject: {email_subject}

Body:
{email_body[:2000]}

Respond with ONLY "YES" if this is a payment confirmation or scheduled payment, or "NO" if it is not.
Do not include any explanation, just YES or NO."""

        response = client.models.generate_content(
            model='models/gemini-2.5-flash',
            contents=prompt
        )
        result = response.text.strip().upper()
        
        return result == "YES"
    except Exception as e:
        logger.error(f"Error checking if email is payment confirmation: {e}")
        return False

def extract_payment_confirmation_details(email_subject: str, email_body: str, email_date: datetime) -> Optional[Dict[str, Any]]:
    """
    Extract payment details from a payment confirmation email.
    
    Args:
        email_subject: Email subject line
        email_body: Email body text
        email_date: Date the email was received
        
    Returns:
        Dictionary with payment details or None if extraction fails
    """
    try:
        prompt = f"""Extract payment confirmation details from this email. Return the information in this exact format:

PAYEE: [company/vendor name that was paid]
AMOUNT: [dollar amount as number only, no $ symbol]
PAYMENT_DATE: [date payment was made or scheduled in YYYY-MM-DD format]
PAYMENT_METHOD: [method like "Bank Account", "Credit Card", "Check", etc.]
CONFIRMATION_NUMBER: [confirmation/transaction number if present, or NONE]

Subject: {email_subject}

Body:
{email_body[:3000]}

Email Date: {email_date.strftime('%Y-%m-%d')}

If you cannot find a specific field, use "UNKNOWN" for text fields.
For PAYMENT_DATE, if not explicitly stated, use the email date.
"""

        response = client.models.generate_content(
            model='models/gemini-2.5-flash',
            contents=prompt
        )
        result_text = response.text.strip()
        
        # Parse the response
        details = {}
        for line in result_text.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip()
                
                if key == 'payee':
                    details['payee_name'] = value
                elif key == 'amount':
                    # Extract numeric value
                    amount_match = re.search(r'[\d,]+\.?\d*', value.replace(',', ''))
                    if amount_match:
                        details['amount'] = float(amount_match.group())
                elif key == 'payment_date':
                    try:
                        details['payment_date'] = datetime.strptime(value, '%Y-%m-%d')
                    except ValueError:
                        details['payment_date'] = email_date
                elif key == 'payment_method':
                    details['payment_method'] = value if value != 'UNKNOWN' else None
                elif key == 'confirmation_number':
                    details['confirmation_number'] = value if value != 'NONE' and value != 'UNKNOWN' else None
        
        # Validate required fields
        if 'payee_name' in details and 'amount' in details:
            return details
        else:
            logger.warning(f"Missing required fields in payment confirmation extraction: {details}")
            return None
            
    except Exception as e:
        logger.error(f"Error extracting payment confirmation details: {e}")
        return None
