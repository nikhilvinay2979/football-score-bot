import os
import requests
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse

app = Flask(__name__)

FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY")
HEADERS = {"X-Auth-Token": FOOTBALL_API_KEY}

def get_live_or_today_matches():
    url = "https://api.football-data.org/v4/matches"
    res = requests.get(url, headers=HEADERS, timeout=10)
    if res.status_code != 200:
        return "Could not fetch matches right now. Try again shortly."
    
    matches = res.json().get("matches", [])
    if not matches:
        return "No major matches scheduled today."

    lines = ["*Today's Football Scores:*\n"]
    for m in matches[:12]:  # Keep message concise for WhatsApp
        home = m["homeTeam"]["shortName"] or m["homeTeam"]["name"]
        away = m["awayTeam"]["shortName"] or m["awayTeam"]["name"]
        status = m["status"]
        score = m["score"]["fullTime"]
        h_goals = score["home"] if score["home"] is not None else "-"
        a_goals = score["away"] if score["away"] is not None else "-"
        lines.append(f"• {home} *{h_goals} - {a_goals}* {away} ({status})")
    
    return "\n".join(lines)

@app.route("/whatsapp", methods=["POST"])
def whatsapp_webhook():
    incoming_msg = request.values.get("Body", "").strip().lower()
    resp = MessagingResponse()
    msg = resp.message()

    if "score" in incoming_msg or "live" in incoming_msg or "match" in incoming_msg:
        msg.body(get_live_or_today_matches())
    else:
        msg.body("Send *scores* or *live* to get today's football results!")

    return str(resp)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)