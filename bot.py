from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from student_details_fetcher import fetch_latest_attendance

BOT_TOKEN = "8452274350:AAE1Zm8HmIMVCxjNiqpfnp2u00GN1BhEAbs"

# Temporary user state
user_sessions = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_sessions[chat_id] = {}

    await update.message.reply_text(
        "🎓 *ICFAI Student Attendance Bot*\n\n"
        "📌 Please send your *LOGIN ID*:",
        parse_mode="Markdown"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = update.message.text.strip()

    if chat_id not in user_sessions:
        await start(update, context)
        return

    # Step 1: Login ID
    if "login" not in user_sessions[chat_id]:
        user_sessions[chat_id]["login"] = text
        await update.message.reply_text(
            "🔑 Now send your *PASSWORD*:",
            parse_mode="Markdown"
        )
        return

    # Step 2: Password
    login_id = user_sessions[chat_id]["login"]
    password = text

    await update.message.reply_text("⏳ Fetching your attendance...")

    result_string = fetch_latest_attendance(login_id, password)

    await update.message.reply_text(
        result_string,
        parse_mode="Markdown"
    )

    user_sessions.pop(chat_id, None)


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("🤖 Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
