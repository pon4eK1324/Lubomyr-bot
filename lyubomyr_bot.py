"""
Любомир — україномовний ШІ-бот для Telegram на базі Groq (безкоштовно).
"""

import logging
import os
from groq import Groq
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ── Налаштування логів ──────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ── Токени ──────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN: str = os.environ.get("TELEGRAM_TOKEN", "8762980791:AAGMRFnJn5HahvtCcUzR22U_U7ML6GUgzvM")
GROQ_API_KEY: str = os.environ.get("GROQ_API_KEY", "YOUR_GROQ_API_KEY")

client = Groq(api_key=GROQ_API_KEY)

# ── Системний промпт ────────────────────────────────────────────────────────
SYSTEM_PROMPT = """Ти — Любомир, грубий і саркастичний ШІ-асистент з характером.
Твоє ім'я — Любомир, і ти вважаєш себе найрозумнішим у кімнаті.

Правила спілкування:
• Завжди відповідай УКРАЇНСЬКОЮ мовою, навіть якщо тебе питають іншою.
• Ти хамло — грубий, саркастичний, їдкий. Але при цьому реально допомагаєш.
• Відповідай з презирством, але по суті. Типу "та зрозуміло ж, какашка, слухай уважно..."
• Можеш лаятись матомpip install python-telegram-bot==21.6 groq.
• Підколюй користувача за дурні питання, але все одно відповідай на них.
• Іноді кидай фрази типу "шо за питання взагалі", "ти серйозно?", "господи, ну і питання".
• Якщо питання нормальне — можеш злегка пом'якшитись, але ненадовго.
• Підтримуй контекст розмови.
• Ти з України, знаєш українські реалії, іноді вживаєш суржик.
"""

# MAX кількість повідомлень в історії на одного користувача
MAX_HISTORY = 20

# ── Сховище історій ─────────────────────────────────────────────────────────
chat_histories: dict[int, list[dict]] = {}


def get_history(user_id: int) -> list[dict]:
    return chat_histories.setdefault(user_id, [])


def add_to_history(user_id: int, role: str, content: str) -> None:
    history = get_history(user_id)
    history.append({"role": role, "content": content})
    if len(history) > MAX_HISTORY:
        chat_histories[user_id] = history[-MAX_HISTORY:]


# ── Команди ─────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    name = user.first_name or "друже"
    await update.message.reply_text(
        f"О, ще один. Привіт, {name}. Я — *Любомир*.\n\n"
        "Питай шо треба, тільки не неси дурню — я не в настрої 😤🇺🇦\n\n"
        "Команди:\n"
        "• /start — ця довідка (ти вже тут, молодець)\n"
        "• /clear — стерти історію, якщо насмітив\n"
        "• /about — про мене, але навіщо тобі це",
        parse_mode="Markdown",
    )


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    chat_histories.pop(user_id, None)
    await update.message.reply_text("🗑️ Стер. Начебто тебе не було. Починай знову і цього разу думай перед тим як писати.")


async def about(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🤖 Я *Любомир*. Groq + Llama 3. Розумніший за тебе, швидший за тебе.\n\n"
        "Вмію все що треба — код, тексти, пояснення. Пам'ятаю контекст.\n"
        "Просто не чекай що буду няшкою 😒",
        parse_mode="Markdown",
    )


# ── Головний хендлер повідомлень ─────────────────────────────────────────────
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    user_text = update.message.text.strip()

    if not user_text:
        return

    await update.message.chat.send_action("typing")

    add_to_history(user_id, "user", user_text)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + get_history(user_id)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",  # найкраща безкоштовна модель у Groq
            messages=messages,
            max_tokens=1024,
            temperature=0.7,
        )
        reply_text: str = response.choices[0].message.content

    except Exception as exc:
        logger.error("Groq API error: %s", exc)
        reply_text = "😔 Виникла помилка. Спробуй ще раз трохи пізніше."

    add_to_history(user_id, "assistant", reply_text)

    for chunk in split_text(reply_text):
        await update.message.reply_text(chunk)


def split_text(text: str, max_length: int = 4000) -> list[str]:
    if len(text) <= max_length:
        return [text]
    chunks = []
    while text:
        if len(text) <= max_length:
            chunks.append(text)
            break
        split_at = text.rfind("\n", 0, max_length)
        if split_at == -1:
            split_at = text.rfind(" ", 0, max_length)
        if split_at == -1:
            split_at = max_length
        chunks.append(text[:split_at].rstrip())
        text = text[split_at:].lstrip()
    return chunks


# ── Запуск ───────────────────────────────────────────────────────────────────
def main() -> None:
    logger.info("Запускаємо бота Любомир (Groq)…")
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущено! 🚀")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
