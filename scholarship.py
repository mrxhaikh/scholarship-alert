
import os
import re
import time
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from twilio.rest import Client

URL = "https://jamiatulamaihind.org/form/"
FLAG = Path("alert_sent.txt")

client = Client(
    os.environ["TWILIO_API_KEY"],
    os.environ["TWILIO_API_SECRET"],
    os.environ["TWILIO_ACCOUNT_SID"]
)

def send_whatsapp(message):
    msg = client.messages.create(
        from_=os.environ["WHATSAPP_FROM"],
        to=os.environ["WHATSAPP_TO"],
        body=message,
        status_callback=""
    )

    for _ in range(12):
        result = client.messages(msg.sid).fetch()
        status = result.status

        print(f"Message status: {status}")

        if status in ("delivered", "read"):
            print("WhatsApp message delivered!")
            return

        if status in ("failed", "undelivered", "canceled"):
            raise RuntimeError(
                f"Message failed: {status}, "
                f"Error code: {result.error_code}, "
                f"Error: {result.error_message}"
            )

        time.sleep(5)

    raise RuntimeError("Delivery not confirmed")

def check_scholarship():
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
        if FLAG.exists():
            print("Alert already sent.")
            return

        send_whatsapp(
            "🎓 Jamiat Scholarship 2026-27 Update!\n\n"
            "Website par naye session ka mention mila hai.\n"
            "Form availability verify karein:\n"
            + URL
        )

        FLAG.write_text("sent", encoding="utf-8")
    else:
        print("New scholarship update not found.")

if __name__ == "__main__":
    if os.getenv("TEST_MODE") == "true":
        send_whatsapp(
            "Scholarship Alert System: Test successful!"
        )
    else:
        check_scholarship()
