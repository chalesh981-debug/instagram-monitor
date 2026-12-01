
import requests
import json
import os
import time

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}/"
STATE_FILE = "state.json"

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"users": {}, "status": {}, "offset": 0}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def send(chat_id, message):
    requests.post(API + "sendMessage",
                  data={"chat_id": chat_id, "text": message},
                  timeout=20)

def check_instagram(username):
    try:
        r = requests.get(
            f"https://www.instagram.com/{username}/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15
        )
        if r.status_code == 404:
            return False
        if r.status_code == 200:
            html = r.text.lower()
            if "profilepage_" in html:
                return True
        return None
    except requests.RequestException:
        return None

def main():
    state = load_state()

    updates = requests.get(
        API + "getUpdates",
        params={"offset": state["offset"], "timeout": 10},
        timeout=20
    ).json()

    for update in updates.get("result", []):
        state["offset"] = update["update_id"] + 1
        msg = update.get("message", {})
        chat = str(msg.get("chat", {}).get("id", ""))
        cmd = msg.get("text", "").strip()

        if not chat:
            continue

        if cmd == "/start":
            send(chat, "ربات فعال است!\n/add username\n/list\n/remove username")

        elif cmd.startswith("/add "):
            name = cmd.split(maxsplit=1)[1].replace("@", "").strip()
            state["users"].setdefault(chat, [])
            if name not in state["users"][chat]:
                state["users"][chat].append(name)
                send(chat, f"@{name} اضافه شد.")

        elif cmd == "/list":
            names = state["users"].get(chat, [])
            send(chat, "\n".join("@" + n for n in names)
                 if names else "لیست خالی است.")

        elif cmd.startswith("/remove "):
            name = cmd.split(maxsplit=1)[1].replace("@", "").strip()
            names = state["users"].get(chat, [])
            if name in names:
                names.remove(name)
                state["status"].pop(name, None)
                send(chat, f"@{name} حذف شد.")

    for chat, names in state["users"].items():
        for name in names:
            current = check_instagram(name)
            previous = state["status"].get(name)

            if current is True and previous is False:
                send(chat, f"احتمالاً پیج @{name} دوباره فعال شده!")

            if current is not None:
                state["status"][name] = current

            time.sleep(2)

    save_state(state)

if __name__ == "__main__":
    main()
