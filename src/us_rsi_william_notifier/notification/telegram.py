"""Telegram messaging."""

from telegram import Bot

from ..core.config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
from ..core.logger import logger


def get_bot() -> Bot:
    """Get Telegram bot instance."""
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN not configured")
    return Bot(token=TELEGRAM_TOKEN)


async def send_message(message: str) -> bool:
    """Send a message via Telegram.

    Args:
        message: Message text to send

    Returns:
        True if successful, False otherwise
    """
    try:
        bot = get_bot()
        await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message)
        logger.info(f"Telegram message sent: {message[:50]}...")
        return True
    except Exception as e:
        logger.error(f"Telegram message failed: {e}")
        return False
