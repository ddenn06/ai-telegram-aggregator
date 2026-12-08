import asyncio
import os
import logging
import g4f
from pyrogram import Client
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv()

raw_api_id = os.getenv("TELEGRAM_API_ID")
API_HASH = os.getenv("TELEGRAM_API_HASH")
raw_admin_id = os.getenv("ADMIN_ID")
raw_source_channel = os.getenv("SOURCE_CHANNEL")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "10"))
REWRITE_PROMPT = os.getenv(
    "REWRITE_PROMPT",
    "Rewrite the following Telegram post clearly in English while keeping its core meaning and facts:"
)

if not raw_api_id or not API_HASH or not raw_admin_id or not raw_source_channel:
    raise ValueError(
        "Missing required environment variables. Please check .env (TELEGRAM_API_ID, TELEGRAM_API_HASH, ADMIN_ID, SOURCE_CHANNEL)."
    )

API_ID = int(raw_api_id)
ADMIN_ID = int(raw_admin_id)


def parse_chat_target(value: str):
    cleaned = value.strip()
    if cleaned.lstrip("-").isdigit():
        return int(cleaned)
    return cleaned


SOURCE_CHANNEL = parse_chat_target(raw_source_channel)
SESSION_NAME = os.getenv("SESSION_NAME", "telegram_aggregator_session")

app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)


async def rewrite_text(text: str) -> str:
    """Rewrite post text using g4f AI provider with fallback to original text."""
    try:
        response = await g4f.ChatCompletion.create_async(
            model=g4f.models.default,
            messages=[
                {"role": "user", "content": f"{REWRITE_PROMPT}\n\n{text}"}
            ],
        )
        if isinstance(response, str) and response.strip():
            return response.strip()
        return text
    except Exception as e:
        logger.error(f"AI rewrite error: {e}")
        return text


async def main():
    logger.info("Starting AI Telegram Aggregator...")

    async with app:
        last_msg_id = 0

        async for message in app.get_chat_history(SOURCE_CHANNEL, limit=1):
            last_msg_id = message.id
            logger.info(f"Connected to {SOURCE_CHANNEL}. Latest message ID: {last_msg_id}")

        logger.info("Monitoring started...")

        while True:
            try:
                async for message in app.get_chat_history(SOURCE_CHANNEL, limit=1):
                    if message.id > last_msg_id and message.text:
                        logger.info(f"New post detected. ID: {message.id}")

                        rewritten_text = await rewrite_text(message.text)
                        await app.send_message(
                            ADMIN_ID,
                            f"🔔 **NEW REWRITTEN POST:**\n\n{rewritten_text}"
                        )

                        last_msg_id = message.id
                        logger.info("Post processed and forwarded to admin.")

                await asyncio.sleep(POLL_INTERVAL)
            except Exception as e:
                logger.error(f"Polling error: {e}")
                await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Aggregator stopped by user.")
