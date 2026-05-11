import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Load and validate configuration from environment variables."""

    def __init__(self):
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")
        self.reminder_time = os.getenv("REMINDER_TIME", "09:30")
        self.db_path = os.getenv("DATABASE_PATH", "./todos.db")
        self.timezone = os.getenv("TIMEZONE", "Asia/Taipei")
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        self.debug = os.getenv("DEBUG", "False").lower() == "true"

        # Validate required fields
        if not self.bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN not set in .env")
        if not self.chat_id:
            raise ValueError("TELEGRAM_CHAT_ID not set in .env")


# Global config instance
config = Config()
