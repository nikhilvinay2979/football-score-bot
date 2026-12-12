import os
from datetime import datetime, timedelta, timezone
import requests
from flask import Flask, request

app = Flask(__name__)

FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")

FOOTBALL_HEADERS = {"X-Auth-Token": FOOTBALL_API_KEY}
IST = timezone(timedelta(hours=5, minutes=30))


def get_live_or_today_matches():
    if not FOOTBALL_API_KEY:
        return "FOOTBALL_API_KEY is missing in Render Environment variables."

    now_utc = datetime.now(timezone.utc)
    date_from = now_utc.strftime("%Y-%m-%d")
    date_to = (now_utc + timedelta(days=1)).strftime("%Y-%m-%d")

    url = f"https://api.football-data.org/v4/matches?dateFrom={date_from}&dateTo={date_to}"
    res = requests.get(url, headers=FOOTBALL_HEADERS, timeout=10)

    if res.status_code != 200:
        return f"API Error ({res.status_code}): Check your FOOTBALL_API_KEY in Render."

    matches = res.json().get("matches", [])
    if not matches:
        return (
            f"No Tier-1 matches found for {date_from} to {date_to} UTC.\n"
            "(Free API covers PL, La Liga, Serie A, Bundesliga, Ligue 1, UCL, etc.)"
        )

    lines = ["*Football Scores & Upcoming Fixtures (IST):*\n"]
    for m in matches[:15]:
        comp = m.get("competition", {}).get("code", "")
        home = m["homeTeam"]["shortName"] or m["homeTeam"]["name"]
        away = m["awayTeam"]["shortName"] or m["awayTeam"]["name"]
        status = m["status"]
        score = m["score"]["fullTime"]

        if status in ("TIMED", "SCHEDULED"):
            utc_dt = datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00"))
            ist_str = utc_dt.astimezone(IST).strftime("%d %b, %I:%M %p")
            lines.append(f"• [{comp}] {home} vs {away} — *{ist_str} IST*")
        else:
            h_goals = score["home"] if score["home"] is not None else 0
            a_goals = score["away"] if score["away"] is not None else 0
            lines.append(f"• [{comp}] {home} *{h_goals} - {a_goals}* {away} ({status})")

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
@app.route("/health", methods=["GET"])
def health_check():
    return "OK", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)