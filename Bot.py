# =========================================
# Telegram Diet Bot + Zarinpal Payment
# Python 3.13 | Pydroid3 | PTB 21.x
# =========================================

import logging, requests
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ConversationHandler, ContextTypes, CallbackQueryHandler, filters
)

# ---------- CONFIG ----------
BOT_TOKEN = "توکن_ربات"
MERCHANT_ID = "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
AMOUNT = 280000  # تومان
CALLBACK_URL = "https://example.com/verify"  # فعلاً نمایشی

# ---------- LOG ----------
logging.basicConfig(level=logging.INFO)

# ---------- STATES ----------
HEIGHT, WEIGHT, AGE, GENDER, PLAN, PREMIUM = range(6)

# ---------- UTIL ----------
def normalize_number(text):
    persian = "۰۱۲۳۴۵۶۷۸۹"
    english = "0123456789"
    for p, e in zip(persian, english):
        text = text.replace(p, e)
    return text.strip()

def calculate_bmi(weight, height):
    h = height / 100
    return round(weight / (h * h), 1)

def bmi_status(bmi):
    if bmi < 18.5: return "کمبود وزن"
    if bmi < 25: return "نرمال"
    if bmi < 30: return "اضافه وزن"
    return "چاقی"

# ---------- DIETS ----------
def free_diet(status):
    return f"""
🥗 رژیم رایگان ۷ روزه
وضعیت شما: {status}

صبحانه: تخم‌مرغ + نان سبوس‌دار
ناهار: غذای کم‌چرب
شام: سالاد

🔒 برای رژیم حرفه‌ای ۱۴ یا ۳۰ روزه پرداخت لازم است
"""

def premium_diet(days, status):
    return f"""
🔥 رژیم حرفه‌ای {days} روزه
وضعیت: {status}

✔️ برنامه روزبه‌روز
✔️ تنوع غذایی
✔️ کاهش وزن اصولی
✔️ توصیه ورزشی

(نمونه)
روز 1:
صبحانه: شیر + خرما
ناهار: مرغ + برنج قهوه‌ای
شام: سوپ

روز 2:
...

موفق باشی 🌱
"""

# ---------- ZARINPAL ----------
def create_payment_link(description):
    data = {
        "merchant_id": MERCHANT_ID,
        "amount": AMOUNT * 10,  # ریال
        "description": description,
        "callback_url": CALLBACK_URL
    }
    r = requests.post(
        "https://api.zarinpal.com/pg/v4/payment/request.json",
        json=data
    )
    res = r.json()
    if res["data"]["code"] == 100:
        authority = res["data"]["authority"]
        return f"https://www.zarinpal.com/pg/StartPay/{authority}"
    return None

# ---------- HANDLERS ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("قد (سانتی‌متر):")
    return HEIGHT

async def get_height(update, context):
    try:
        context.user_data["height"] = int(normalize_number(update.message.text))
        await update.message.reply_text("وزن (کیلوگرم):")
        return WEIGHT
    except:
        return HEIGHT

async def get_weight(update, context):
    try:
        context.user_data["weight"] = int(normalize_number(update.message.text))
        await update.message.reply_text("سن:")
        return AGE
    except:
        return WEIGHT

async def get_age(update, context):
    context.user_data["age"] = int(normalize_number(update.message.text))
    await update.message.reply_text(
        "جنسیت:",
        reply_markup=ReplyKeyboardMarkup([["مرد","زن"]], resize_keyboard=True)
    )
    return GENDER

async def get_gender(update, context):
    h = context.user_data["height"]
    w = context.user_data["weight"]
    bmi = calculate_bmi(w, h)
    status = bmi_status(bmi)
    context.user_data["status"] = status

    await update.message.reply_text(free_diet(status))

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔒 رژیم ۱۴ روزه – ۲۸۰ هزار", callback_data="14")],
        [InlineKeyboardButton("🔒 رژیم ۳۰ روزه – ۲۸۰ هزار", callback_data="30")]
    ])
    await update.message.reply_text(
        "برای دریافت رژیم حرفه‌ای انتخاب کن:",
        reply_markup=keyboard
    )
    return PREMIUM

async def premium_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    days = query.data
    context.user_data["days"] = days

    link = create_payment_link(f"رژیم حرفه‌ای {days} روزه")
    if link:
        await query.message.reply_text(
            f"💳 پرداخت {AMOUNT:,} تومان\n"
            f"پس از پرداخت برگرد و دکمه بررسی پرداخت را بزن\n\n{link}"
        )
    else:
        await query.message.reply_text("❌ خطا در اتصال به درگاه")

    return ConversationHandler.END

# ---------- MAIN ----------
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            HEIGHT: [MessageHandler(filters.TEXT, get_height)],
            WEIGHT: [MessageHandler(filters.TEXT, get_weight)],
            AGE: [MessageHandler(filters.TEXT, get_age)],
            GENDER: [MessageHandler(filters.TEXT, get_gender)],
            PREMIUM: [CallbackQueryHandler(premium_choice)]
        },
        fallbacks=[]
    )

    app.add_handler(conv)
    print("🤖 Bot running with payment...")
    app.run_polling()

if __name__ == "__main__":
    main()
