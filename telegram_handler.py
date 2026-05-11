import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from database import Database
from todo_logic import TodoLogic

logger = logging.getLogger(__name__)

class TelegramHandler:
    """Manages all Telegram interactions."""

    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = int(chat_id)
        self.db = Database()
        self.logic = TodoLogic()
        self.app = None
        self.user_context = {}

    def start(self):
        """Start the bot."""
        self.app = Application.builder().token(self.bot_token).build()

        self.app.add_handler(CommandHandler("start", self.start_handler))
        self.app.add_handler(CallbackQueryHandler(self.button_handler))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.text_handler))

        self.app.run_polling(allowed_updates=Update.ALL_TYPES)

    def stop(self):
        """Stop the bot."""
        if self.app:
            self.app.stop()
        self.db.close()

    async def start_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command - show main menu."""
        await self.show_main_menu(update, context)

    async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Display main menu with buttons."""
        keyboard = [
            [InlineKeyboardButton("➕ 新增 TODO", callback_data="add_todo")],
            [InlineKeyboardButton("📋 查看列表", callback_data="list_todos")],
            [InlineKeyboardButton("🎯 今日推荐", callback_data="today_recommendation")],
            [InlineKeyboardButton("📊 統計信息", callback_data="stats")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        text = "📝 TODO 提醒系统\n\n选择一个操作："

        if update.callback_query:
            await update.callback_query.edit_message_text(text, reply_markup=reply_markup)
        else:
            await update.message.reply_text(text, reply_markup=reply_markup)

    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle all button clicks."""
        query = update.callback_query
        await query.answer()

        user_id = query.from_user.id
        data = query.data

        if data == "add_todo":
            await self.start_add_todo(update, context, user_id)
        elif data == "list_todos":
            await self.show_todo_list(update, context)
        elif data == "today_recommendation":
            await self.show_recommendations(update, context)
        elif data == "stats":
            await self.show_stats(update, context)
        elif data == "back_to_menu":
            await self.show_main_menu(update, context)

    async def text_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text input from user."""
        pass

    async def start_add_todo(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int):
        """Start the add todo flow."""
        self.user_context[user_id] = {'state': 'waiting_title'}
        await update.callback_query.edit_message_text("请输入标题：")

    async def show_todo_list(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Display list of pending todos."""
        pass

    async def show_recommendations(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Display 3 recommended todos."""
        pass

    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Display statistics."""
        pass
