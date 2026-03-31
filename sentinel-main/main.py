from fastapi import FastAPI, Header, HTTPException, Depends
import os
from dotenv import load_dotenv
from datetime import datetime
import requests
import json
import re

# Telegram
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

# Groq AI
from groq import AsyncGroq

# 🔐 Load env
load_dotenv()

app = FastAPI(title="Sentinel AI Backend")

API_KEY = os.getenv("API_KEY", "munchmate_secure_key_456")

def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized")

@app.get("/")
def health():
    return {"status": "Sentinel running", "time": datetime.now().isoformat()}

@app.post("/order", dependencies=[Depends(verify_api_key)])
def process_order(order: dict):
    return {"status": "success", "received_order": order}

# =========================
# ⚙️ CONFIG
# =========================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MUNCHMATE_URL = "http://127.0.0.1:8000"
MUNCHMATE_API_KEY = "munchmate-secret-123"

groq_api_key = os.getenv("GROQ_API_KEY")
client = AsyncGroq(api_key=groq_api_key)

# =========================
# 🧠 FALLBACK PARSER
# =========================
def fallback_parser(user_text, menu):
    text = user_text.lower()

    items = [item for item in menu if item.lower() in text]

    return {
        "items": list(set(items)),
        "payment_method": "cod" if "cash" in text else "upi",
        "address": "Mumbai"
    }

# =========================
# 🧠 SAFE JSON PARSER
# =========================
def extract_json(ai_output, user_text, menu):
    try:
        cleaned = re.sub(r"```json|```", "", ai_output.strip())
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            return json.loads(match.group())
    except Exception as e:
        logger.warning(f"AI parse failed: {e}")

    return fallback_parser(user_text, menu)

# =========================
# 🔥 INTENT DETECTION
# =========================
def is_menu_request(text: str):
    text = text.lower().strip()
    return (
        text == "menu"
        or "show menu" in text
        or "what can i order" in text
        or "what do you have" in text
    )

def is_order_intent(text: str):
    return any(word in text for word in ["order", "want", "give", "get"])

# =========================
# 🤖 MAIN HANDLER
# =========================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print("🔥 FINAL VERSION RUNNING 🔥")

    user_text = update.message.text
    text = user_text.lower().strip()

    logger.info(f"User message: {user_text}")

    try:
        # 🔹 GET MENU FROM BACKEND
        response = requests.get(f"{MUNCHMATE_URL}/menu")
        data = response.json()

        menu = data.get("menu", [])
        prices = data.get("prices", {})

        if not menu:
            await update.message.reply_text("❌ Menu not available")
            return

        # =========================
        # 📋 MENU REQUEST
        # =========================
        if is_menu_request(text):
            menu_text = "\n".join(
                [f"🍽️ {item} - ₹{prices.get(item, '')}" for item in menu]
            )

            await update.message.reply_text(
                f"📋 Available Menu:\n\n{menu_text}\n\n👉 Tell me what you want to order 😊"
            )
            return

        # =========================
        # ❓ NON-ORDER MESSAGE
        # =========================
        if not is_order_intent(text):
            await update.message.reply_text(
                "🤔 Type 'menu' to see items or tell me your order."
            )
            return

        # =========================
        # 🧠 AI PARSING
        # =========================
        prompt = f"""
Extract structured order.

User: "{user_text}"

Menu: {menu}

Return JSON:
{{
  "items": [],
  "payment_method": "",
  "address": ""
}}
"""

        chat_completion = await client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.1-8b-instant"
        )

        ai_output = chat_completion.choices[0].message.content
        logger.info(f"AI Output: {ai_output}")

        order_data = extract_json(ai_output, user_text, menu)

        # 🔥 FORCE DEFAULTS (IMPORTANT)
        order_data["payment_method"] = order_data.get("payment_method") or "cod"
        order_data["address"] = order_data.get("address") or "Mumbai"

        if not order_data.get("items"):
            await update.message.reply_text("❌ No valid items found.")
            return

        # =========================
        # 🍔 SEND TO BACKEND
        # =========================
        response = requests.post(
            f"{MUNCHMATE_URL}/order",
            json=order_data,
            headers={"x-api-key": MUNCHMATE_API_KEY},
            timeout=5
        )

        result = response.json()
        print("🔥 BACKEND RESPONSE:", result)

        if "order" not in result:
            await update.message.reply_text("❌ Backend error. Try again.")
            return

        order = result["order"]

        # =========================
        # 💰 BILL DISPLAY
        # =========================
        bill_text = ""

        if "item_prices" in order:
            for item, price in order["item_prices"].items():
                bill_text += f"🍽️ {item} - ₹{price}\n"
        else:
            bill_text = "🍽️ " + ", ".join(order.get("items", [])) + "\n"

        total = order.get("total_amount")

        # =========================
        # 📤 FINAL RESPONSE
        # =========================
        message = f"✅ Order placed successfully!\n\n{bill_text}\n"

        if total is not None:
            message += f"💰 Total Amount: ₹{total}\n\n"
        else:
            message += "💰 Total Amount: Not available\n\n"

        message += (
            f"💳 Payment: {order.get('payment_method', 'cod')}\n"
            f"📍 Address: {order.get('address', 'Mumbai')}\n\n"
            f"🆔 Order ID: {order.get('order_id', '')}"
        )

        await update.message.reply_text(message)

    except Exception as e:
        logger.error(str(e))
        await update.message.reply_text(f"❌ Error: {str(e)}")

# =========================
# 🚀 TELEGRAM BOT START
# =========================
def run_telegram_bot():
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token:
        raise Exception("❌ TELEGRAM_BOT_TOKEN missing")

    application = ApplicationBuilder().token(token).build()

    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    logger.info("🚀 Sentinel Bot Running")
    application.run_polling()

if __name__ == "__main__":
    run_telegram_bot()