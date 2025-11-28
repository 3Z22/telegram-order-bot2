import sqlite3
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# إنشاء قاعدة البيانات
conn = sqlite3.connect("orders.db", check_same_thread=False)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT UNIQUE,
    email TEXT,
    code TEXT,
    used INTEGER DEFAULT 0
)
""")
conn.commit()

# تخزين حالة المستخدم
session = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    session[chat_id] = {"step": "await_order"}
    await update.message.reply_text("أرسل رقم الطلب.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    text = update.message.text.strip()

    state = session.get(chat_id)

    # ========== المرحلة 1: استلام رقم الطلب ==========
    if state and state["step"] == "await_order":
        session[chat_id]["order_id"] = text
        session[chat_id]["step"] = "await_email"
        await update.message.reply_text("تمام، الآن أرسل البريد الإلكتروني.")
        return

    # ========== المرحلة 2: استلام البريد الإلكتروني ==========
    if state and state["step"] == "await_email":
        order_id = session[chat_id]["order_id"]
        email = text

        # تحقق إذا تم إصدار كود سابقاً
        cur.execute("SELECT code FROM orders WHERE order_id = ?", (order_id,))
        exists = cur.fetchone()

        if exists:
            await update.message.reply_text(f"⚠️ تم إصدار كود سابقًا لهذا الطلب:\nالكود: {exists[0]}")
        else:
            import random
            code = str(random.randint(100000, 999999))

            cur.execute("INSERT INTO orders(order_id, email, code, used) VALUES (?, ?, ?, 1)",
                        (order_id, email, code))
            conn.commit()

            await update.message.reply_text(
                f"✅ تم إصدار الكود لرقم الطلب {order_id}:\nالكود: {code}"
            )

        session.pop(chat_id, None)
        return

TOKEN = "8272692116: AAFTeXAIDUiIWpXr4pAZ_duy3J8x4FaU6ZE"

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT, handle_message))
app.run_polling()
