"""
Todo Reminder Bot - Main Entry Point
"""
import logging
import os
from datetime import datetime
from config import config
from telegram_handler import TelegramHandler
from scheduler import Scheduler

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

# Setup logging with file and console handlers
log_file = f"logs/todo_reminder_{datetime.now().strftime('%Y-%m-%d')}.log"

logging.basicConfig(
    level=getattr(logging, config.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def main():
    logger.info("Starting Todo Reminder Bot...")

    # Initialize components
    bot = TelegramHandler(config.bot_token, config.chat_id)
    scheduler = Scheduler(config)

    try:
        # Start scheduler for daily recommendations
        scheduler.start()
        logger.info("Scheduler started successfully")

        # Start bot
        bot.start()
        logger.info("Bot started successfully")
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.stop()
        bot.stop()
    except Exception as e:
        logger.error(f"Error: {e}")
        scheduler.stop()
        bot.stop()
        raise


if __name__ == '__main__':
    main()
