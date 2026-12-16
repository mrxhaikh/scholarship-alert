
import os
import re
import time
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from twilio.rest import Client

URL = "https://jamiatulamaihind.org/form/"

TELEGRAM_FLAG = Path("telegram_sent.txt")
WHATSAPP_FLAG = Path("whatsapp_sent.txt")


def send_telegram(message):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": message
        },
        timeout=30
    )

    if not response.ok or not response.json().get("ok"):
        raise RuntimeError("Telegram delivery failed")

    print("Telegram message sent successfully!")


def send_whatsapp(message):
    client = Client(
        os.environ["TWILIO_API_KEY"],
        os.environ["TWILIO_API_SECRET"],
        os.environ["TWILIO_ACCOUNT_SID"]
    )

    msg = client.messages.create(
        from_=os.environ["WHATSAPP_FROM"],
        to=os.environ["WHATSAPP_TO"],
        body=message,
        status_callback=""
    )

    for _ in range(12):
        result = client.messages(msg.sid).fetch()

        print(f"WhatsApp status: {result.status}")

        if result.status in ("delivered", "read"):
            print("WhatsApp message delivered!")
            return

        if result.status in (
            "failed", "undelivered", "canceled"
        ):
            raise RuntimeError(
                f"WhatsApp error: {result.error_code}"
            )

        time.sleep(5)

    raise RuntimeError("WhatsApp delivery not confirmed")


def notify(message, test=False):
    failures = []

    channels = [
        ("Telegram", send_telegram, TELEGRAM_FLAG),
        ("WhatsApp", send_whatsapp, WHATSAPP_FLAG)
    ]

    for name, sender, flag in channels:
        if not test and flag.exists():
            print(f"{name} alert already sent.")
            continue

        try:
            sender(message)

            if not test:
                flag.write_text("sent", encoding="utf-8")

        except Exception as e:
            print(f"{name} failed: {type(e).__name__}")
            failures.append(name)

    if failures:
        raise RuntimeError(
            "Notification failed: " + ", ".join(failures)
        )


def check_scholarship():
    if TELEGRAM_FLAG.exists() and WHATSAPP_FLAG.exists():
        print("Both scholarship alerts already sent.")
        return

    print("Checking Jamiat Scholarship website...")

    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(["script", "style"]):
        tag.decompose()

    text = soup.get_text(" ", strip=True).lower()

    pattern = r"2026\s*[-–—/]\s*(?:2027|27)\b"

    if re.search(pattern, text) and "scholarship" in text:

        message = (
            "🎓 JAMIAT SCHOLARSHIP 2026-27\n\n"
            "🔔 New scholarship update detected!\n\n"
            "Maulana Hussain Ahmad Madani Scholarship\n"
            "Session: 2026-2027\n\n"
            "Official website par form verify karein:\n"
            f"{URL}\n\n"
            "Powered by Wafa Scholarship Alert"
        )

        notify(message)

    else:
        print("New scholarship update not found.")


if __name__ == "__main__":

    if os.getenv("TEST_MODE", "").lower() == "true":

        notify(
            "✅ WAFA SCHOLARSHIP ALERT\n\n"
            "Notification test successful!\n\n"
            "Jamiat Scholarship 2026-27\n"
            "Automatic checking: Every 30 minutes\n"
            "WhatsApp + Telegram Alert System",
            test=True
        )

    else:
        check_scholarship()
