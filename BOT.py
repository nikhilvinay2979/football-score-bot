import os
import requests
from flask import Flask, request

app = Flask(__name__)

FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "football_bot_verify_123")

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


def send_whatsapp_message(to_number, text_body):
    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": text_body},
    }
    requests.post(url, headers=headers, json=payload, timeout=10)


@app.route("/whatsapp", methods=["GET", "POST"])
def whatsapp_webhook():
    # 1. Meta Webhook Verification Handshake
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        if mode == "subscribe" and token == VERIFY_TOKEN:
            return challenge, 200
        return "Verification failed", 403

    # 2. Incoming WhatsApp Messages
    data = request.get_json(silent=True) or {}
    try:
        changes = data["entry"][0]["changes"][0]["value"]
        if "messages" in changes:
            msg = changes["messages"][0]
            sender = msg["from"]
            if msg.get("type") == "text":
                text = msg["text"]["body"].strip().lower()
                if any(k in text for k in ("score", "live", "match")):
                    reply = get_live_or_today_matches()
                else:
                    reply = "Send *scores* or *live* to get today's football results!"
                send_whatsapp_message(sender, reply)
    except (KeyError, IndexError):
        pass

    return "OK", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)