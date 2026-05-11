"""
Todo Reminder Bot - Main Entry Point
"""
import logging
from config import config
from telegram_handler import TelegramHandler
# from scheduler import Scheduler  # TODO: Implement scheduler in future task

logging.basicConfig(
    level=config.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting Todo Reminder Bot...")

    # Initialize components
    bot = TelegramHandler(config.bot_token, config.chat_id)
    # scheduler = Scheduler(config)  # TODO: Implement scheduler in future task

    try:
        # Start bot
        bot.start()
        logger.info("Bot started successfully")
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        bot.stop()

if __name__ == '__main__':
    main()
