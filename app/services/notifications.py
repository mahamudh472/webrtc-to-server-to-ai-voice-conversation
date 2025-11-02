from typing import Dict, Any, Optional
from app.core.config import settings


async def send_summary_email(to_email: str, subject: str, summary: Dict[str, Any]):
    """Send summary via SendGrid. Replace with actual SendGrid code."""
    if not settings.SENDGRID_API_KEY:
        # Not configured; in development we just log or no-op
        print("SENDGRID_API_KEY not set; skipping email")
        return
    # TODO: implement SendGrid send using sendgrid.SendGridAPIClient


async def send_summary_sms(to_number: str, body: str):
    """Send summary via Twilio SMS. Replace with actual Twilio code."""
    if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN:
        print("Twilio credentials not set; skipping SMS")
        return
    # TODO: implement Twilio REST client SMS send
