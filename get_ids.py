import os
from pyrogram import Client
from dotenv import load_dotenv

load_dotenv()

raw_api_id = os.getenv("TELEGRAM_API_ID")
api_hash = os.getenv("TELEGRAM_API_HASH")
session_name = os.getenv("SESSION_NAME", "telegram_aggregator_session")

if not raw_api_id or not api_hash:
    raise ValueError("Missing TELEGRAM_API_ID or TELEGRAM_API_HASH in .env")

app = Client(
    session_name,
    api_id=int(raw_api_id),
    api_hash=api_hash
)


@app.on_message()
def print_ids(client, message):
    if message.forward_from_chat:
        chat = message.forward_from_chat
        print(f"CHANNEL FOUND: {chat.title} | ID: {chat.id}")
    else:
        chat_name = message.chat.title or message.chat.first_name or "Private Chat"
        print(f"Chat: {chat_name} | ID: {message.chat.id}")


if __name__ == "__main__":
    print("Listening for messages and forwarded channels...")
    app.run()
