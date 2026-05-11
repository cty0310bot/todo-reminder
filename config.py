import os
import re
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Load and validate configuration from environment variables.

    This class manages all application configuration with validation.

    Required environment variables:
        - TELEGRAM_BOT_TOKEN: Telegram bot authentication token
        - TELEGRAM_CHAT_ID: Telegram chat ID for notifications

    Optional environment variables with defaults:
        - REMINDER_TIME: Daily reminder time in HH:MM format (default: "09:30")
        - DATABASE_PATH: Path to SQLite database (default: "./todos.db")
        - TIMEZONE: Timezone for scheduling (default: "Asia/Taipei")
        - LOG_LEVEL: Logging level - DEBUG/INFO/WARNING/ERROR/CRITICAL (default: "INFO")
        - DEBUG: Enable debug mode - accepts "true", "1", "yes" (default: "False")
    """

    # Valid log levels
    VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

    def __init__(self) -> None:
        """Initialize configuration from environment variables with validation."""
        self.bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")
        self.reminder_time: str = os.getenv("REMINDER_TIME", "09:30")
        self.db_path: str = os.getenv("DATABASE_PATH", "./todos.db")
        self.timezone: str = os.getenv("TIMEZONE", "Asia/Taipei")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")
        self.debug: bool = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")

        # Validate required fields
        if not self.bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN not set in .env")
        if not self.chat_id:
            raise ValueError("TELEGRAM_CHAT_ID not set in .env")

        # Validate optional fields
        self._validate_reminder_time()
        self._validate_log_level()

    def _validate_reminder_time(self) -> None:
        """Validate reminder_time is in HH:MM format.

        Raises:
            ValueError: If reminder_time is not in valid HH:MM format.
        """
        if not re.match(r"^([0-1][0-9]|2[0-3]):[0-5][0-9]$", self.reminder_time):
            raise ValueError(
                f"REMINDER_TIME must be in HH:MM format (24-hour), got: {self.reminder_time}"
            )

    def _validate_log_level(self) -> None:
        """Validate log_level is one of the accepted values.

        Raises:
            ValueError: If log_level is not a valid log level.
        """
        if self.log_level not in self.VALID_LOG_LEVELS:
            valid_levels = ", ".join(sorted(self.VALID_LOG_LEVELS))
            raise ValueError(
                f"LOG_LEVEL must be one of [{valid_levels}], got: {self.log_level}"
            )


# Global config instance
config = Config()
