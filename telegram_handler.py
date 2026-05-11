import logging
from datetime import datetime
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
        elif data.startswith("priority_"):
            await self.process_priority_selection(update, context, user_id, data)
        elif data.startswith("date_yes_no_"):
            await self.process_date_choice(update, context, user_id, data)
        elif data.startswith("complete_"):
            await self.process_complete_todo(update, context, data)
        elif data.startswith("edit_"):
            await self.process_edit_todo(update, context, data)
        elif data.startswith("delete_"):
            await self.process_delete_todo(update, context, data)
        elif data.startswith("delete_confirm_"):
            await self.process_delete_confirmation(update, context, data)

    async def text_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text input from user."""
        user_id = update.message.from_user.id
        text = update.message.text

        if user_id not in self.user_context:
            await update.message.reply_text("请先通过菜单操作")
            return

        state = self.user_context[user_id].get('state')

        if state == 'waiting_title':
            await self.process_todo_title(update, context, user_id, text)
        elif state == 'waiting_date':
            await self.process_todo_date(update, context, user_id, text)

    async def start_add_todo(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int):
        """Start the add todo flow."""
        self.user_context[user_id] = {'state': 'waiting_title'}
        await update.callback_query.edit_message_text("请输入标题：")

    async def show_todo_list(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Display list of pending todos."""
        todos = self.db.get_all_todos(status='pending')

        if not todos:
            text = "📋 待处理 (0)\n\n暂无待处理的TODO"
            keyboard = [[InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")]]
        else:
            lines = [f"📋 待处理 ({len(todos)})\n─────────────────────"]
            for i, todo in enumerate(todos, 1):
                emoji = {'高': '🔴', '中': '🟡', '低': '🟢'}.get(todo['priority'], '⚪')
                date_str = f"  {todo['due_date'][:10]}" if todo['due_date'] else ""
                lines.append(f"{i}️⃣ {todo['title']} [{emoji}]{date_str}")

            lines.append("─────────────────────")
            lines.append("(点击下方按钮操作)")

            text = "\n".join(lines)
            keyboard = [
                [InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")]
            ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup)

    async def show_recommendations(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Display 3 recommended todos."""
        todos = self.db.get_all_todos(status='pending')

        if not todos:
            text = "🎯 今日推荐\n\n暂无待处理的TODO"
            keyboard = [[InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")]]
        else:
            recommendations = self.logic.get_recommendations(todos, count=3)

            lines = ["🎯 今日推荐（选一个开始吧！）", "─────────────────────"]
            for i, todo in enumerate(recommendations, 1):
                display = self.logic.format_todo_display(todo)
                lines.append(f"{i}️⃣ {display}")
                lines.append("")

            lines.append("─────────────────────")

            text = "\n".join(lines)
            keyboard = [
                [InlineKeyboardButton("🔄 換三個", callback_data="today_recommendation")],
                [InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")],
            ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup)

    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Display statistics."""
        all_todos = self.db.conn.cursor().execute('SELECT * FROM todos').fetchall()
        pending = self.db.get_all_todos(status='pending')
        completed = self.db.get_all_todos(status='completed')

        today = datetime.now().date()
        overdue = sum(
            1 for t in pending
            if t['due_date'] and datetime.fromisoformat(t['due_date']).date() < today
        )

        text = f"""📊 統計信息

总 TODO: {len(all_todos)}
已完成: {len(completed)}
未完成: {len(pending)}
逾期: {overdue}"""

        keyboard = [
            [InlineKeyboardButton("🔄 刷新", callback_data="stats")],
            [InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.callback_query.edit_message_text(text, reply_markup=reply_markup)

    async def process_priority_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, data: str):
        """Process priority selection during add todo flow."""
        priority_map = {'priority_high': '高', 'priority_medium': '中', 'priority_low': '低'}
        priority = priority_map.get(data, '中')

        self.user_context[user_id]['priority'] = priority
        self.user_context[user_id]['state'] = 'waiting_date_choice'

        keyboard = [
            [InlineKeyboardButton("✅ 設定日期", callback_data="date_yes_no_yes")],
            [InlineKeyboardButton("⏭️ 跳過", callback_data="date_yes_no_no")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.callback_query.edit_message_text("设置完成日期？", reply_markup=reply_markup)

    async def process_date_choice(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, data: str):
        """Process whether to set a due date."""
        if data == "date_yes_no_yes":
            self.user_context[user_id]['state'] = 'waiting_date'
            await update.callback_query.edit_message_text("请输入日期 (YYYY-MM-DD)：")
        else:
            # Skip date, save todo now
            title = self.user_context[user_id]['title']
            priority = self.user_context[user_id]['priority']

            self.db.add_todo(title, priority, None)
            del self.user_context[user_id]

            keyboard = [[InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.callback_query.edit_message_text("✅ 已添加！", reply_markup=reply_markup)

    async def process_complete_todo(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Mark a todo as completed."""
        todo_id = int(data.split("_")[1])
        self.db.complete_todo(todo_id)

        await update.callback_query.answer("✅ 已标记为完成！")
        await self.show_recommendations(update, context)

    async def process_edit_todo(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Show edit options for a todo."""
        todo_id = int(data.split("_")[1])

        keyboard = [
            [InlineKeyboardButton("📝 标题", callback_data=f"edit_field_title_{todo_id}")],
            [InlineKeyboardButton("⭐ 优先级", callback_data=f"edit_field_priority_{todo_id}")],
            [InlineKeyboardButton("📅 日期", callback_data=f"edit_field_date_{todo_id}")],
            [InlineKeyboardButton("↩️ 返回", callback_data="back_to_menu")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.callback_query.edit_message_text("选择要修改的项：", reply_markup=reply_markup)

    async def process_delete_todo(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Show delete confirmation."""
        todo_id = int(data.split("_")[1])

        keyboard = [
            [InlineKeyboardButton("✅ 确认", callback_data=f"delete_confirm_yes_{todo_id}")],
            [InlineKeyboardButton("❌ 取消", callback_data=f"delete_confirm_no_{todo_id}")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.callback_query.edit_message_text("确定删除？", reply_markup=reply_markup)

    async def process_delete_confirmation(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Process delete confirmation."""
        parts = data.split("_")
        confirm = parts[2]
        todo_id = int(parts[3])

        if confirm == "yes":
            self.db.delete_todo(todo_id)
            await update.callback_query.answer("🗑️ 已删除！")

        await self.show_main_menu(update, context)

    async def process_todo_title(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, title: str):
        """Process todo title input."""
        self.user_context[user_id]['title'] = title
        self.user_context[user_id]['state'] = 'waiting_priority'

        keyboard = [
            [InlineKeyboardButton("🔴 高", callback_data="priority_high")],
            [InlineKeyboardButton("🟡 中", callback_data="priority_medium")],
            [InlineKeyboardButton("🟢 低", callback_data="priority_low")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text("选择优先级：", reply_markup=reply_markup)

    async def process_todo_date(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, date_str: str):
        """Process todo date input."""
        try:
            datetime.fromisoformat(date_str)
            self.user_context[user_id]['due_date'] = date_str
        except ValueError:
            await update.message.reply_text("日期格式错误，请用 YYYY-MM-DD 格式重试：")
            return

        title = self.user_context[user_id]['title']
        priority = self.user_context[user_id]['priority']
        due_date = self.user_context[user_id].get('due_date')

        self.db.add_todo(title, priority, due_date)

        del self.user_context[user_id]

        keyboard = [[InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text("✅ 已添加！", reply_markup=reply_markup)
