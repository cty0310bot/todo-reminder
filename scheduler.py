import logging
import asyncio
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Bot
from database import Database
from todo_logic import TodoLogic

logger = logging.getLogger(__name__)

class Scheduler:
    """Manages scheduled tasks."""

    def __init__(self, config):
        self.config = config
        self.scheduler = BackgroundScheduler()
        self.db = Database(config.db_path)
        self.logic = TodoLogic()
        self.bot = Bot(token=config.bot_token)

    def start(self):
        """Start the scheduler."""
        time_parts = self.config.reminder_time.split(":")
        hour = int(time_parts[0])
        minute = int(time_parts[1])

        self.scheduler.add_job(
            self.send_daily_recommendation,
            trigger=CronTrigger(hour=hour, minute=minute, timezone=self.config.timezone),
            id='daily_recommendation',
            name='Daily Todo Recommendation'
        )

        self.scheduler.start()
        logger.info(f"Scheduler started. Daily recommendation at {self.config.reminder_time}")

    def stop(self):
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")

    def send_daily_recommendation(self):
        """Send 3 recommended todos to the user."""
        try:
            asyncio.run(self._send_recommendation_async())
        except Exception as e:
            logger.error(f"Error sending daily recommendation: {e}")

    async def _send_recommendation_async(self):
        """Async implementation of sending recommendations."""
        try:
            logger.info("Sending daily recommendation...")
            todos = self.db.get_all_todos(status='pending')

            if not todos:
                message = "🎯 今日推荐\n\n暂无待处理的TODO"
            else:
                recommendations = self.logic.get_recommendations(todos, count=3)
                lines = ["🎯 今日推荐（选一个开始吧！）", "─────────────────────"]
                for i, todo in enumerate(recommendations, 1):
                    display = self.logic.format_todo_display(todo)
                    lines.append(f"{i}️⃣ {display}")
                    lines.append("")
                lines.append("─────────────────────")
                lines.append("在 Telegram 中点击按钮操作")
                message = "\n".join(lines)

            await self.bot.send_message(chat_id=self.config.chat_id, text=message)
            logger.info("Daily recommendation sent successfully")

        except Exception as e:
            logger.error(f"Error sending daily recommendation: {e}")
            # Retry logic with exponential backoff
            for attempt in range(2):
                try:
                    await asyncio.sleep(2 ** attempt)
                    todos = self.db.get_all_todos(status='pending')
                    if not todos:
                        message = "🎯 今日推荐\n\n暂无待处理的TODO"
                    else:
                        recommendations = self.logic.get_recommendations(todos, count=3)
                        lines = ["🎯 今日推荐（选一个开始吧！）", "─────────────────────"]
                        for i, todo in enumerate(recommendations, 1):
                            display = self.logic.format_todo_display(todo)
                            lines.append(f"{i}️⃣ {display}")
                            lines.append("")
                        lines.append("─────────────────────")
                        message = "\n".join(lines)

                    await self.bot.send_message(chat_id=self.config.chat_id, text=message)
                    logger.info("Retry successful")
                    break
                except Exception as retry_error:
                    logger.error(f"Retry {attempt + 1} failed: {retry_error}")
