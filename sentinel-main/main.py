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

# =========================
# 🔐 FASTAPI (optional)
# =========================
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
# 🤖 TELEGRAM BOT
# =========================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 🔗 MunchMate config
MUNCHMATE_URL = "http://127.0.0.1:8000"
MUNCHMATE_API_KEY = "munchmate-secret-123"

# 🧠 Groq client
groq_api_key = os.getenv("GROQ_API_KEY")
client = AsyncGroq(api_key=groq_api_key)

# =========================
# 🧠 FALLBACK PARSER
# =========================
def fallback_parser(user_text, menu):
    text = user_text.lower()

    items = [item for item in menu if item.lower() in text]
    payment_method = "cod" if "cash" in text else "upi"
    address = "Mumbai" if "mumbai" in text else "Unknown"

    return {
        "items": items,
        "payment_method": payment_method,
        "address": address
    }

# =========================
# 🧠 AI ORDER HANDLER
# =========================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print("🔥 HANDLE_MESSAGE RUNNING 🔥")
    user_text = update.message.text

    logger.info(f"User message: {user_text}")

    try:
        # 🔹 Step 1: Get menu
        menu_response = requests.get(f"{MUNCHMATE_URL}/menu")
        menu = menu_response.json().get("menu", [])

        if not menu:
            await update.message.reply_text("❌ Menu not available")
            return

        # 🔹 Step 2: Strong AI prompt
        prompt = f"""
You are a strict JSON generator.

User request: "{user_text}"

Menu: {menu}

Extract:
- items (ONLY from menu)
- payment_method (cod, upi, card, online)
- address

Rules:
- Return ONLY JSON
- No explanation
- No extra text

Example:
{{
  "items": ["Pizza"],
  "payment_method": "cod",
  "address": "Mumbai"
}}
"""

        chat_completion = await client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.1-8b-instant"
        )

        ai_output = chat_completion.choices[0].message.content
        logger.info(f"AI Output: {ai_output}")

        # 🔥 FIXED JSON EXTRACTION
        cleaned_output = ai_output.strip()

        # Remove markdown blocks
        cleaned_output = re.sub(r"```json|```", "", cleaned_output)

        # Extract JSON
        json_match = re.search(r"\{[\s\S]*\}", cleaned_output)

        if json_match:
            json_text = json_match.group()
            try:
                order_data = json.loads(json_text)
            except Exception as e:
                logger.warning(f"JSON parse failed: {str(e)}")
                order_data = fallback_parser(user_text, menu)
        else:
            logger.warning("No JSON found in AI output")
            order_data = fallback_parser(user_text, menu)

        # 🔹 Step 4: Validate items
        if not order_data.get("items"):
            await update.message.reply_text(
                "❌ I couldn't find those items in the menu.\n\nTry: Pizza, Burger, Dosa"
            )
            return

        # 🔹 Step 5: Place order
        response = requests.post(
            f"{MUNCHMATE_URL}/order",
            json=order_data,
            headers={"x-api-key": MUNCHMATE_API_KEY},
            timeout=5
        )

        result = response.json()

        # 🔹 Step 6: Reply
        await update.message.reply_text(
            f"✅ Order placed successfully!\n\n"
            f"🍽️ Items: {', '.join(order_data['items'])}\n"
            f"💳 Payment: {order_data['payment_method']}\n"
            f"📍 Address: {order_data['address']}\n\n"
            f"🆔 Order ID: {result['order']['order_id']}"
        )

    except Exception as e:
        logger.error(f"Error: {str(e)}")
        await update.message.reply_text(f"❌ Error: {str(e)}")

# =========================
# 🚀 TELEGRAM START
# =========================

def run_telegram_bot():
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token:
        raise Exception("❌ TELEGRAM_BOT_TOKEN missing")

    application = (
        ApplicationBuilder()
        .token(token)
        .build()
    )

    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    logger.info("🚀 Sentinel AI Bot started")
    application.run_polling()

# =========================
# 🚀 START
# =========================

if __name__ == "__main__":
    run_telegram_bot()