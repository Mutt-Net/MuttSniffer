import requests

TELEGRAM_BOT_TOKEN = ""
TELEGRAM_CHAT_ID = ""


def configure(token: str, chat_id: str) -> None:
    global TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    TELEGRAM_BOT_TOKEN = token
    TELEGRAM_CHAT_ID = chat_id


def send_telegram(message: str) -> None:
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print(f"[TELEGRAM NOT CONFIGURED] {message}")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
        }, timeout=10)
        r.raise_for_status()
    except Exception as e:
        print(f"[TELEGRAM ERROR] {e}")


def format_car_alert(car_data: dict) -> str:
    badge = "🟢 FRESH" if car_data.get("fresh") else "🔵 NEW"
    return (
        f"🚗 <b>NEW VAG AT U-PICK-IT</b> {badge}\n\n"
        f"<b>{car_data['title']}</b>\n"
        f"{car_data.get('details', '')}\n\n"
        f"🔗 {car_data['url']}\n\n"
        f"📍 Row Ash, Botley Rd, Shedfield SO32 2HL\n"
        f"⏰ Mon-Fri 8:30-6, Sat 8:30-4, Sun 9:30-1"
    )
