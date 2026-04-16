"""
Notification service.
• Push – Expo Push API (works for React Native with expo-notifications)
• SMS  – Twilio (optional, set env vars)
"""

import httpx
import os

TWILIO_SID   = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM  = os.getenv("TWILIO_FROM_NUMBER", "")


async def send_push_notification(device_token: str, alert_id: str, victim_name: str):
    """Send Expo push notification to a rescue team member."""
    if not device_token or device_token.startswith("expo_token"):
        print(f"[Notify] Skipping push (dev token) for alert {alert_id}")
        return

    payload = {
        "to": device_token,
        "title": "🚨 SOS Alert Received",
        "body": f"Victim: {victim_name} — Alert #{alert_id}. Tap to view route.",
        "data": {"alert_id": alert_id},
        "sound": "default",
        "priority": "high",
    }
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.post("https://exp.host/--/api/v2/push/send", json=payload)
            print(f"[Notify] Push sent: {resp.status_code}")
    except Exception as e:
        print(f"[Notify] Push failed: {e}")


async def send_sms(to_number: str, message: str):
    """Send SMS via Twilio."""
    if not all([TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM]):
        print(f"[Notify] SMS skipped (no Twilio config). Would send to {to_number}: {message}")
        return
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_SID}/Messages.json",
                auth=(TWILIO_SID, TWILIO_TOKEN),
                data={"From": TWILIO_FROM, "To": to_number, "Body": message},
            )
            print(f"[Notify] SMS sent: {resp.status_code}")
    except Exception as e:
        print(f"[Notify] SMS failed: {e}")