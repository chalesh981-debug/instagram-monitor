
import requests
import time
import json
import os

TOKEN = os.environ.get("BOT_TOKEN")
API = f"https://api.telegram.org/bot{TOKEN}/"
USERS_FILE = "usernames.json"

def load_users():
    try:
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f)

def send(chat_id, message):
    requests.post(API + "sendMessage", data={
        "chat_id": chat_id,
        "text": message
    })

def check_instagram(username):
    url = f"https://www.instagram.com/{username}/"
    try:
        r = requests.get(url, headers={
            "User-Agent": "Mozilla/5.0"
        }, timeout=15)
        if r.status_code == 404:
            return False
        if r.status_code == 200:
            text = r.text.lower()
            if "sorry, this page isn't available" in text:
                return False
            return True
    except:
        pass
    return None

offset = 0
users = load_users()
last_status = {}

print("Instagram Monitor Started")

while True:
    try:
        updates = requests.get(
            API + "getUpdates",
            params={"offset": offset, "timeout": 20},
            timeout=25
        ).json()

        for update in updates.get("result", []):
            offset = update["update_id"] + 1
            msg = update.get("message", {})
            chat_id = str(msg.get("chat", {}).get("id", ""))
            command = msg.get("text", "").strip()

            if command == "/start":
                send(chat_id,
                     "ربات پایش اینستاگرام فعال شد!\n"
                     "/add username برای افزودن پیج\n"
                     "/list نمایش پیج‌ها\n"
                     "/remove username حذف پیج")

            elif command.startswith("/add "):
                username = command.split(maxsplit=1)[1].replace("@", "").strip()
                users.setdefault(chat_id, [])
                if username not in users[chat_id]:
                    users[chat_id].append(username)
                    save_users(users)
                    send(chat_id, f"پیج @{username} اضافه شد.")

            elif command == "/list":
                names = users.get(chat_id, [])
                send(chat_id, "\n".join("@" + n for n in names)
                     if names else "لیست خالی است.")

            elif command.startswith("/remove "):
                username = command.split(maxsplit=1)[1].replace("@", "").strip()
                users.setdefault(chat_id, [])
                if username in users[chat_id]:
                    users[chat_id].remove(username)
                    save_users(users)
                    send(chat_id, f"@{username} حذف شد.")

        for chat_id, names in users.items():
            for username in names:
                status = check_instagram(username)

                if status is True and last_status.get(username) is False:
                    send(chat_id,
                         f"احتمالاً پیج @{username} دوباره فعال شده است!")

                if status is not None:
                    last_status[username] = status

    except Exception as e:
        print("Error:", e)

    time.sleep(300)
