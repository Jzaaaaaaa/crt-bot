"""
CRT Alert Server
รับ Webhook จาก TradingView แล้วส่งข้อความสวยๆ เข้า Telegram

ติดตั้ง:
    pip install flask requests

รัน:
    python server.py

Deploy ฟรีได้ที่:
    - https://railway.app
    - https://render.com
    - https://fly.io
"""

from flask import Flask, request, jsonify
import requests
import json
from datetime import datetime
import pytz

app = Flask(__name__)

# ══════════════════════════════════════════════════
#  CONFIG — ใส่ค่าของตัวเอง
# ══════════════════════════════════════════════════
TELEGRAM_BOT_TOKEN = "8404978855:AAG_RDi2ejSZMmtqHYCCENpd4H_cdDFymwA"       # จาก @BotFather
TELEGRAM_CHAT_ID   = "5701988732"         # จาก @userinfobot หรือ channel id
WEBHOOK_SECRET     = "crt_secret_2024"      # ใส่ใน TradingView Webhook URL

# Timezone ไทย
TH_TZ = pytz.timezone("Asia/Bangkok")


# ══════════════════════════════════════════════════
#  FORMAT ข้อความ Telegram
# ══════════════════════════════════════════════════
def format_message(data: dict) -> str:
    direction  = data.get("direction", "?")
    phase      = data.get("phase", "?")
    symbol     = data.get("symbol", "?")
    tf         = data.get("tf", "?")
    trend      = data.get("trend", "?")
    entry_ready= data.get("entry_ready", False)
    price      = data.get("price", 0)
    crt_high   = data.get("crt_high", 0)
    crt_low    = data.get("crt_low", 0)
    crt_mid    = data.get("crt_mid", 0)
    rng        = data.get("range", 0)
    pos_pct    = data.get("pos_pct", 0)
    nearby     = data.get("nearby", "-")
    now        = datetime.now(TH_TZ).strftime("%d/%m/%Y %H:%M")

    # Emoji ตาม direction
    dir_emoji  = "🟢" if direction == "BUY" else "🔴"
    dir_arrow  = "📈" if direction == "BUY" else "📉"

    # Phase label
    phase_map = {
        "Sweep_High":  "💧 Liquidity Sweep (High)",
        "Sweep_Low":   "💧 Liquidity Sweep (Low)",
        "CHoCH_Entry": "🔄 CHoCH → Entry Signal",
    }
    phase_label = phase_map.get(phase, phase)

    # Entry conditions checklist
    swept      = "✅" if "Sweep" in phase or entry_ready else "⏳"
    reversal   = "✅" if entry_ready else "⏳"
    conditions = "✅ ครบ — พร้อมเข้า!" if entry_ready else "⏳ รอ CHoCH ยืนยัน"

    # SL/TP จาก nearby
    sl_tp = nearby.replace("_", "  ").replace(":", ": ")

    msg = f"""
{dir_emoji} *CRT ALERT — {symbol}*
━━━━━━━━━━━━━━━━━━━
{dir_arrow} *Direction:* `{direction}`
📊 *Model:* CRT {tf}
🕐 *Phase:* {phase_label}
📉 *Trend Bias:* `{trend}`

💹 *Price Levels*
├ CRT High:  `{crt_high}`
├ 50% Mid:   `{crt_mid}`
├ CRT Low:   `{crt_low}`
├ Range:     `{rng} pts`
└ Position:  `{pos_pct}% of range`

💰 *Current Price:* `{price}`

🔍 *Conditions*
├ Liquidity Swept:  {swept}
├ Reversal (CHoCH): {reversal}
└ Entry Ready:      {conditions}

📌 *Nearby Levels*
`{sl_tp}`

⏰ {now} (TH)
━━━━━━━━━━━━━━━━━━━
""".strip()

    return msg


# ══════════════════════════════════════════════════
#  ส่ง Telegram
# ══════════════════════════════════════════════════
def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    resp = requests.post(url, json=payload, timeout=10)
    return resp.json()


# ══════════════════════════════════════════════════
#  WEBHOOK ENDPOINT
# ══════════════════════════════════════════════════
@app.route(f"/webhook/{WEBHOOK_SECRET}", methods=["POST"])
def webhook():
    try:
        # รับ JSON จาก TradingView
        raw = request.get_data(as_text=True)
        print(f"[IN] {raw}")

        data = json.loads(raw)
        msg  = format_message(data)

        # ส่ง Telegram
        result = send_telegram(msg)
        print(f"[TG] {result}")

        return jsonify({"status": "ok"}), 200

    except Exception as e:
        print(f"[ERR] {e}")
        return jsonify({"status": "error", "msg": str(e)}), 400


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "running"}), 200


# ══════════════════════════════════════════════════
#  RUN
# ══════════════════════════════════════════════════
if __name__ == "__main__":
    print("🚀 CRT Alert Server running...")
    print(f"📡 Webhook URL: http://YOUR_DOMAIN/webhook/{WEBHOOK_SECRET}")
    app.run(host="0.0.0.0", port=8080, debug=False)
