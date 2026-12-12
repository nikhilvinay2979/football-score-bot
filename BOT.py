import os
import requests
from flask import Flask, request

app = Flask(__name__)

FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")

FOOTBALL_HEADERS = {"X-Auth-Token": FOOTBALL_API_KEY}


def get_live_or_today_matches():
    url = "https://api.football-data.org/v4/matches"
    res = requests.get(url, headers=FOOTBALL_HEADERS, timeout=10)
    if res.status_code != 200:
        return "Could not fetch matches right now. Try again shortly."

    matches = res.json().get("matches", [])
    if not matches:
        return "No major matches scheduled today."

    lines = ["*Today's Football Scores:*\n"]
    for m in matches[:12]:
        home = m["homeTeam"]["shortName"] or m["homeTeam"]["name"]
        away = m["awayTeam"]["shortName"] or m["awayTeam"]["name"]
        status = m["status"]
        score = m["score"]["fullTime"]
        h_goals = score["home"] if score["home"] is not None else "-"
        a_goals = score["away"] if score["away"] is not None else "-"
        lines.append(f"• {home} *{h_goals} - {a_goals}* {away} ({status})")

    return "\n".join(lines)


def send_telegram_message(chat_id, text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
    }
    requests.post(url, json=payload, timeout=10)


@app.route("/telegram", methods=["POST"])
def telegram_webhook():
    update = request.get_json(silent=True) or {}
    message = update.get("message")
    if message and "text" in message:
        chat_id = message["chat"]["id"]
        text = message["text"].strip().lower()

        if any(k in text for k in ("score", "live", "match")):
            reply = get_live_or_today_matches()
        elif text == "/start":
            reply = "Welcome! Send *scores* or *live* to get today's football results."
        else:
            reply = "Send *scores* or *live* to get today's football results!"

        send_telegram_message(chat_id, reply)

    return "OK", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)