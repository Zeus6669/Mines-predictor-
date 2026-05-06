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

# --- ENV VARIABLES ---
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
PORT = int(os.environ.get("PORT", 10000))

if not TOKEN:
    raise ValueError("❌ TELEGRAM_BOT_TOKEN is missing")

if not WEBHOOK_URL:
    raise ValueError("❌ WEBHOOK_URL is missing")

# --- USER STATE ---
user_state = {}

# --- HELPERS ---
def generate_grid(mines: int) -> str:
    grid = list(range(25))
    mine_positions = random.sample(grid, mines)

    result = ["❌" if i in mine_positions else "✅" for i in grid]
    rows = [result[i:i+5] for i in range(0, 25, 5)]
    return "\n".join("".join(row) for row in rows)


def generate_seed():
    return ''.join(random.choices('abcdef0123456789', k=16))


# --- HANDLERS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    user_state[user_id] = {"step": "seed"}

    await update.message.reply_text(
        "🎯 Welcome to Mines Predictor\n\n"
        "Enter your Client Seed:"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.strip()

    if user_id not in user_state:
        return

    step = user_state[user_id].get("step")

    # STEP 1: CLIENT SEED
    if step == "seed":
        user_state[user_id]["seed"] = text
        user_state[user_id]["step"] = "mines"

        await update.message.reply_text(
            "💣 Enter number of mines (1–24):"
        )

    # STEP 2: MINES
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
                f"✅ Setup Complete\n\n"
                f"🎲 Seed: {user_state[user_id]['seed']}\n"
                f"💣 Mines: {mines}\n\n"
                f"Click below to generate prediction",
                reply_markup=keyboard
            )

        except:
            await update.message.reply_text("❌ Please enter a valid number (1–24)")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if user_id not in user_state:
        return

    data = query.data

    # 🔮 GENERATE PREDICTION
    if data == "predict":
        mines = user_state[user_id]["mines"]
        grid = generate_grid(mines)

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔁 New Prediction", callback_data="new")],
            [InlineKeyboardButton("🎲 Change Seed", callback_data="change_seed")]
        ])

        await query.message.reply_text(
            f"🔮 Prediction:\n\n{grid}",
            reply_markup=keyboard
        )

    # 🔁 NEW PREDICTION
    elif data == "new":
        mines = user_state[user_id]["mines"]
        grid = generate_grid(mines)

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔁 New Prediction", callback_data="new")],
            [InlineKeyboardButton("🎲 Change Seed", callback_data="change_seed")]
        ])

        await query.message.reply_text(
            f"🔮 New Prediction:\n\n{grid}",
            reply_markup=keyboard
        )

    # 🎲 CHANGE SEED
    elif data == "change_seed":
        new_seed = generate_seed()
        user_state[user_id]["seed"] = new_seed

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔮 Prediction", callback_data="predict")]
        ])

        await query.message.reply_text(
            f"🎲 New Client Seed:\n{new_seed}",
            reply_markup=keyboard
        )


# --- MAIN ---
if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("🚀 Bot is running on webhook...")

    # Health check route (prevents Render issues)
async def health(request):
    return web.Response(text="OK")

app.web_app.add_routes([web.get("/", health)])

app.run_webhook(
    listen="0.0.0.0",
    port=PORT,
    url_path=TOKEN,  # 🔥 THIS FIXES THE 404
    webhook_url=f"{WEBHOOK_URL}/{TOKEN}",
)
