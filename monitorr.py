
import os
import json
import time
import re
import requests

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}/"
STATE_FILE = "state.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"
}

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"users": {}, "status": {}, "offset": 0}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def send(chat, message):
    requests.post(
        API + "sendMessage",
        data={"chat_id": chat, "text": message},
        timeout=20
    )

def check_instagram(username):
    try:
        response = requests.get(
            f"https://www.instagram.com/{username}/",
            headers=HEADERS,
            timeout=20,
            allow_redirects=True
        )

        if response.status_code in (404, 410):
            return False

        if response.status_code != 200:
            return None

        html = response.text.lower()

        unavailable = [
            "sorry, this page isn't available",
            "the link you followed may be broken",
            "page isn't available"
        ]

        if any(word in html for word in unavailable):
            return False

        if "profilepage_" in html:
            return True

        return None

    except requests.RequestException:
        return None

def valid_username(name):
    return bool(re.fullmatch(r"[a-zA-Z0-9._]{1,30}", name))

def main():
    state = load_state()

    # دریافت پیام‌های تلگرام
    try:
        result = requests.get(
            API + "getUpdates",
            params={"offset": state["offset"], "timeout": 0},
            timeout=20
        ).json()
    except Exception:
        return

    for update in result.get("result", []):
        state["offset"] = update["update_id"] + 1

        msg = update.get("message", {})
        chat = str(msg.get("chat", {}).get("id", ""))
        command = msg.get("text", "").strip()

        if not chat:
            continue

        if command == "/start":
            state["users"].setdefault(chat, [])
            send(chat,
                 "ربات پایش اینستاگرام فعال شد!\n\n"
                 "/add username - افزودن پیج\n"
                 "/list - نمایش پیج‌ها\n"
                 "/remove username - حذف پیج")

        elif command.startswith("/add "):
            name = command.split(maxsplit=1)[1].replace("@", "").strip()

            if not valid_username(name):
                send(chat, "آیدی معتبر نیست.")
                continue

            names = state["users"].setdefault(chat, [])

            if name in names:
                send(chat, "این پیج قبلاً اضافه شده.")
                continue

            names.append(name)

            current = check_instagram(name)
            if current is not None:
                state["status"][name] = current

            send(chat, f"پیج @{name} به فهرست اضافه شد.")

        elif command == "/list":
            names = state["users"].get(chat, [])
            send(chat, "\n".join("@" + n for n in names)
                 if names else "هنوز پیجی اضافه نکردی.")

        elif command.startswith("/remove "):
            name = command.split(maxsplit=1)[1].replace("@", "").strip()
            names = state["users"].get(chat, [])

            if name in names:
                names.remove(name)
                send(chat, f"پیج @{name} حذف شد.")
            else:
                send(chat, "این پیج در فهرستت نیست.")

    # بررسی همه پیج‌ها
    for chat, names in state["users"].items():
        for name in names:
            current = check_instagram(name)
            previous = state["status"].get(name)

            if current is True and previous is False:
                send(chat, f"خبر خوب! احتمالاً پیج @{name} دوباره فعال شده است.")

            if current is not None:
                state["status"][name] = current

            time.sleep(2)

    save_state(state)

if __name__ == "__main__":
    main()
