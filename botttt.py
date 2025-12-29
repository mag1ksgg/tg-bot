import asyncio
from pyrogram import Client, filters
from telethon import TelegramClient
from telethon.tl.functions.messages import ForwardMessagesRequest
from telethon.tl.types import PeerChannel

# === КОНФИГУРАЦИЯ ===
API_ID = 123456 # ← замени на свой api_id
API_HASH = "your_api_hash_here"
BOT_TOKEN = "your_bot_token_here"
SESSION_NAME = "sender_account" # ← имя .session-файла Telethon
ALLOWED_USERS = [123456789] # ← твой Telegram user_id (узнать через @userinfobot)
TARGET_CHAT = -1001234567890 # ← id группы, куда идёт рассылка

# === ИНИЦИАЛИЗАЦИЯ ===
bot = Client("bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
telethon = TelegramClient(SESSION_NAME, API_ID, API_HASH)
user_states = {}

# === ШАГ 1. Принимаем пересланное сообщение ===
@bot.on_message(filters.private & filters.forwarded & filters.user(ALLOWED_USERS))
async def handle_forwarded(client, message):
    user_id = message.from_user.id
    user_states[user_id] = {
        "from_chat_id": message.forward_from_chat.id if message.forward_from_chat else None,
        "message_id": message.forward_from_message_id if message.forward_from_message_id else None
    }

    if not user_states[user_id]["from_chat_id"] or not user_states[user_id]["message_id"]:
        await message.reply("❌ Не удалось определить источник сообщения.")
        user_states.pop(user_id, None)
        return

    await message.reply("✅ Принял сообщение.\n\n🔁 Введите количество повторений (1–100):")

# === ШАГ 2. Получаем количество и интервал ===
@bot.on_message(filters.private & filters.text & filters.user(ALLOWED_USERS))
async def handle_input(client, message):
    user_id = message.from_user.id
    text = message.text.strip()

    if user_id not in user_states:
        await message.reply("📩 Сначала перешлите сообщение, которое нужно разослать.")
        return

    state = user_states[user_id]

    if "count" not in state:
        if not text.isdigit() or not (1 <= int(text) <= 100):
            await message.reply("❗ Введите число от 1 до 100.")
            return
        state["count"] = int(text)
        await message.reply("⏱ Теперь введите интервал в минутах (от 5 до 60):")
        return

    if "interval" not in state:
        if not text.isdigit() or not (5 <= int(text) <= 60):
            await message.reply("❗ Интервал должен быть от 5 до 60 минут.")
            return
        state["interval"] = int(text)

        await message.reply(f"🚀 Рассылка запущена.\n\n📤 Будет отправлено {state['count']} раз с интервалом {state['interval']} минут.")
        asyncio.create_task(start_spam(user_id, state))
        user_states.pop(user_id, None)

# === ФУНКЦИЯ РАССЫЛКИ ===
async def start_spam(user_id, config):
    async with telethon:
        for i in range(config["count"]):
            try:
                await telethon(ForwardMessagesRequest(
                    from_peer=config["from_chat_id"],
                    id=[config["message_id"]],
                    to_peer=PeerChannel(TARGET_CHAT)
                ))
                print(f"[{i+1}/{config['count']}] отправлено")
            except Exception as e:
                print(f"❌ Ошибка при отправке: {e}")
            await asyncio.sleep(config["interval"] * 60)

# === ЗАПУСК ===
if __name__ == "__main__":
    telethon.start()
    bot.run()