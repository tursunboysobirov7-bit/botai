import os
import telebot
import requests
import json
import random
import threading

# ==================== TOKEN VA API ====================
# To'g'ridan-to'g'ri yozish yoki Render Environment variables ishlatish mumkin
TELEGRAM_BOT_TOKEN = os.environ.get("8290284488:AAGi9qwk6zbvS0KNsWCAFgCNohnFaDJ-VKY") or "BU_YERGA_TELEGRAM_TOKENINGNI_QOY"
AI_API_KEY = os.environ.get("AIzaSyBvmnPOP4OTYTijUocpran0amSiGK0XiaU") or "BU_YERGA_AI_STUDIO_API_KEYINGNI_QOY"

if not TELEGRAM_BOT_TOKEN or not AI_API_KEY:
    raise ValueError("TELEGRAM_BOT_TOKEN yoki AI_API_KEY o'rnatilmagan!")

bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)

# ==================== FLASK ====================
try:
    import importlib
    # Tekshiradi: Flask o'rnatilganmi, agar o'rnatilmagan bo'lsa app = None bo'ladi
    if importlib.util.find_spec("flask") is not None:
        flask = importlib.import_module("flask")
        Flask = flask.Flask
        app = Flask(__name__)
    else:
        app = None  # Flask bo'lmasa ishlamaydi, lekin bot ishlaydi
except Exception:
    app = None

# ==================== FOYDALANUVCHI KONTEXT ====================
user_context = {}

# ==================== /start ====================
@bot.message_handler(commands=['start'])
def start_cmd(message):
    name = getattr(message.from_user, "first_name", None) or "foydalanuvchi"
    bot.reply_to(message, f"👋 Salom, {name}! Qanday yordam bera olaman?")

# ==================== /help ====================
@bot.message_handler(commands=['help'])
def help_cmd(message):
    text = (
        "📘 Yordam:\n"
        "/start - Botni ishga tushirish\n"
        "/help - Yordam olish\n"
        "/about - Bot haqida\n"
        "/clear - Chatni tozalash\n"
        "/mood - AI kayfiyatini bilish\n"
        "/quote - Motivatsion so‘z aytish\n\n"
        "Savolingizni yozing — men sun’iy intellekt yordamchisi sifatida javob beraman 🤖"
    )
    bot.reply_to(message, text)

# ==================== /about ====================
@bot.message_handler(commands=['about'])
def about_cmd(message):
    bot.reply_to(
        message,
        "🤖 Bu bot AI Studio tomonidan yaratilgan sun’iy intellekt yordamchisi.\n"
        "Yaratuvchi: Mahmudjonov\n"
        "Versiya: 2.0"
    )

# ==================== /clear ====================
@bot.message_handler(commands=['clear'])
def clear_cmd(message):
    user_id = message.from_user.id
    user_context[user_id] = []
    bot.reply_to(message, "🧹 Chat tozalandi! Yangi savolingizni yozing.")

# ==================== /mood ====================
@bot.message_handler(commands=['mood'])
def mood_cmd(message):
    moods = ["😊 Juda yaxshi kayfiyatda!", "🤖 Ishlayapman!", "🙃 Yengil holatda!", "😎 Ajoyib kun!", "💭 O‘ylayapman..."]
    bot.reply_to(message, f"Bugungi AI kayfiyati: {random.choice(moods)}")

# ==================== /quote ====================
@bot.message_handler(commands=['quote'])
def quote_cmd(message):
    quotes = [
        "“Hech qachon taslim bo‘lma!” 💪",
        "“Harakat qilgan inson — g‘olib.” 🚀",
        "“Orzular — bu kelajakni yaratadi.” 🌟",
        "“Muvaffaqiyat — qat’iyatli insonlarga nasib etadi.” 🔥"
    ]
    bot.reply_to(message, random.choice(quotes))

# ==================== AI CHAT ====================
@bot.message_handler(func=lambda message: True)
def ai_chat(message):
    user_id = message.from_user.id
    user_text = message.text or ""

    if user_id not in user_context:
        user_context[user_id] = []

    user_context[user_id].append({"role": "user", "content": user_text})
    bot.send_chat_action(message.chat.id, 'typing')

    ai_text = "Kechirasiz, AI javob bera olmadi 😔"
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {AI_API_KEY}"
        }

        data = {
            "model": "gemini-2.0-flash",
            "messages": [
                {"role": "system", "content": "Siz foydalanuvchiga o‘zbek tilida aniq, qisqa va do‘stona tarzda javob beradigan yordamchisiz."},
                *user_context[user_id][-5:]
            ]
        }

        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={AI_API_KEY}",
            headers=headers,
            json=data,
            timeout=15
        )
        if response.status_code == 200:
            res_json = response.json()
            try:
                ai_text = res_json["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError, TypeError):
                ai_text = res_json.get("output", {}).get("text") or "Kechirasiz, AI javob bera olmadi 😔"
        else:
            ai_text = "Kechirasiz, server bilan aloqa uzildi 😔"

    except requests.RequestException:
        ai_text = "Kechirasiz, so'rov yuborishda xatolik yuz berdi. Iltimos, qayta urinib ko'ring."
    except Exception:
        ai_text = "Kutilmagan xatolik yuz berdi 😔"

    user_context[user_id].append({"role": "assistant", "content": ai_text})
    bot.reply_to(message, ai_text)

# ==================== FLASK HEALTH ENDPOINT ====================
if app is not None:
    @app.route("/")
    def index():
        return "Bot is running ✅", 200

def run_flask():
    if app is None:
        return
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)

def run_bot():
    bot.polling(non_stop=True)

# ==================== ISHGA TUSHURISH ====================
if __name__ == "__main__":
    if app is not None:
        t = threading.Thread(target=run_flask)
        t.daemon = True
        t.start()
    run_bot()