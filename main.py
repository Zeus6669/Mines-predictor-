import os
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

TOKEN = "YOUR_BOT_TOKEN"
PORT = int(os.environ.get("PORT", 10000))
WEBHOOK_URL = "https://your-app.onrender.com"  # replace this

user_state = {}

# --- Helpers ---
def generate_grid(mines):
    grid = list(range(25))
    mine_positions = random.sample(grid, mines)

    result = ["❌" if i in mine_positions else "✅" for i in grid]
    rows = [result[i:i+5] for i in range(0, 25, 5)]
    return "\n".join("".join(row) for row in rows)

def new_seed():
    return ''.join(random.choices('abcdef0123456789', k=16))


# --- Handlers ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_state[update.effective_user.id] = {"step": "seed"}
    await update.message.reply_text("Enter your Client Seed:")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if user_id not in user_state:
        return

    step = user_state[user_id]["step"]

    if step == "seed":
        user_state[user_id]["seed"] = text
        user_state[user_id]["step"] = "mines"
        await update.message.reply_text("Enter number of mines (1–24):")

    elif step == "mines":
        try:
            mines = int(text)
            if not (1 <= mines <= 24):
                raise ValueError

            user_state[user_id]["mines"] = mines
            user_state[user_id]["step"] = "ready"

            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔮 Prediction", callback_data="predict")]
            ])

            await update.message.reply_text(
                f"Setup complete\nSeed: {user_state[user_id]['seed']}\nMines: {mines}",
                reply_markup=keyboard
            )
        except:
            await update.message.reply_text("Invalid number (1–24)")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    data = query.data

    if data == "predict":
        grid = generate_grid(user_state[user_id]["mines"])

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔁 New Prediction", callback_data="new")],
            [InlineKeyboardButton("🎲 Change Seed", callback_data="seed")]
        ])

        await query.message.reply_text(f"🔮 Prediction:\n\n{grid}", reply_markup=keyboard)

    elif data == "new":
        grid = generate_grid(user_state[user_id]["mines"])
        await query.message.reply_text(f"🔮 New Prediction:\n\n{grid}")

    elif data == "seed":
        new = new_seed()
        user_state[user_id]["seed"] = new
        await query.message.reply_text(f"New Seed: {new}")


# --- Run Webhook ---
if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(button_handler))

    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        webhook_url=f"{WEBHOOK_URL}/{TOKEN}",
    )
    