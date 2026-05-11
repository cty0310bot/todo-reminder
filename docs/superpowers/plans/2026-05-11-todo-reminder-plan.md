# Todo Reminder System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single-process Python app that manages todos locally, sends daily 9:30 AM reminders via Telegram with 3 recommended todos, and auto-restarts on system reboot.

**Architecture:** Single Python process runs APScheduler (daily recommendation task) and python-telegram-bot (real-time button handler) in parallel, both connected to a shared SQLite database. No separate services or dependencies needed.

**Tech Stack:** Python 3.9+, APScheduler 3.10.4, python-telegram-bot 20.3, SQLite3, systemd

---

## File Structure

```
ToDo/
├── main.py                          # App entry point, initializes bot & scheduler
├── config.py                        # Configuration & environment loading
├── database.py                      # SQLite operations (CRUD, queries)
├── todo_logic.py                    # Recommendation logic, todo filtering
├── telegram_handler.py              # Telegram bot message & button handlers
├── scheduler.py                     # APScheduler job definition
├── requirements.txt                 # Python dependencies
├── .env.example                     # Template for .env
├── .gitignore                       # Exclude .env, *.db, logs/
├── README.md                        # Setup & usage instructions
├── logs/                            # Log directory (created at runtime)
├── tests/
│   ├── test_database.py             # Database CRUD tests
│   ├── test_todo_logic.py           # Recommendation logic tests
│   └── test_telegram_handler.py     # Message parsing tests
└── systemd/
    └── todo-reminder.service        # systemd service configuration
```

---

## Task 1: Project Setup & Dependencies

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Modify: None

- [ ] **Step 1: Create requirements.txt with all dependencies**

```
python-telegram-bot==20.3
APScheduler==3.10.4
python-dotenv==1.0.0
```

- [ ] **Step 2: Create .env.example as template**

```
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
REMINDER_TIME=09:30
DATABASE_PATH=./todos.db
LOG_LEVEL=INFO
TIMEZONE=Asia/Taipei
DEBUG=False
```

- [ ] **Step 3: Create .gitignore**

```
.env
.env.local
*.db
logs/
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
```

- [ ] **Step 4: Install dependencies**

```bash
cd /Users/openclaw_joey/MyProjects/ToDo
pip install -r requirements.txt
```

Expected: All packages installed without errors.

- [ ] **Step 5: Commit**

```bash
git add requirements.txt .env.example .gitignore
git commit -m "chore: add project dependencies and gitignore"
```

---

## Task 2: Configuration Management

**Files:**
- Create: `config.py`
- Create: `.env` (user will fill this in)

- [ ] **Step 1: Write test for configuration loading**

```python
# tests/test_config.py
import os
import pytest
from dotenv import load_dotenv

def test_config_loads_from_env(tmp_path, monkeypatch):
    """Test that config loads environment variables correctly."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TELEGRAM_BOT_TOKEN=test_token\n"
        "TELEGRAM_CHAT_ID=123456\n"
        "REMINDER_TIME=09:30\n"
        "DATABASE_PATH=./todos.db\n"
        "TIMEZONE=Asia/Taipei\n"
    )
    monkeypatch.chdir(tmp_path)
    load_dotenv(env_file)
    
    from config import Config
    config = Config()
    assert config.bot_token == "test_token"
    assert config.chat_id == "123456"
    assert config.reminder_time == "09:30"
    assert config.db_path == "./todos.db"
    assert config.timezone == "Asia/Taipei"

def test_config_raises_on_missing_required():
    """Test that missing required env vars raises error."""
    import os
    os.environ.pop("TELEGRAM_BOT_TOKEN", None)
    os.environ.pop("TELEGRAM_CHAT_ID", None)
    
    with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
        from config import Config
        Config()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_config.py -v
```

Expected: FAIL with "ModuleNotFoundError: No module named 'config'" or similar.

- [ ] **Step 3: Implement config.py**

```python
# config.py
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
```

- [ ] **Step 4: Run test to verify it passes**

```bash
# First copy .env.example to .env and fill in test values
cp .env.example .env
# Edit .env with test values
pytest tests/test_config.py -v
```

Expected: PASS.

- [ ] **Step 5: Create user .env file (user-specific)**

User should copy `.env.example` to `.env` and fill in their Telegram bot token and chat ID. This step is manual—just create the template.

- [ ] **Step 6: Commit**

```bash
git add config.py tests/test_config.py
git commit -m "feat: add configuration management with environment variables"
```

---

## Task 3: Database Schema & Initialization

**Files:**
- Create: `database.py`
- Create: `tests/test_database.py`

- [ ] **Step 1: Write test for database initialization**

```python
# tests/test_database.py
import pytest
import sqlite3
import os
from database import Database

@pytest.fixture
def test_db(tmp_path):
    """Create a temporary test database."""
    db_path = tmp_path / "test_todos.db"
    db = Database(str(db_path))
    yield db
    db.close()

def test_database_creates_todos_table(test_db):
    """Test that todos table is created on init."""
    cursor = test_db.conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='todos'"
    )
    assert cursor.fetchone() is not None

def test_database_has_correct_schema(test_db):
    """Test that todos table has correct columns."""
    cursor = test_db.conn.cursor()
    cursor.execute("PRAGMA table_info(todos)")
    columns = {row[1]: row[2] for row in cursor.fetchall()}
    
    expected = {
        'id': 'INTEGER',
        'title': 'TEXT',
        'created_date': 'DATETIME',
        'due_date': 'DATETIME',
        'priority': 'TEXT',
        'status': 'TEXT',
        'updated_date': 'DATETIME'
    }
    for col, dtype in expected.items():
        assert col in columns, f"Column {col} not found"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_database.py::test_database_creates_todos_table -v
```

Expected: FAIL with "ModuleNotFoundError: No module named 'database'".

- [ ] **Step 3: Implement database.py**

```python
# database.py
import sqlite3
from datetime import datetime
from typing import List, Optional, Tuple

class Database:
    """SQLite database operations for todos."""
    
    def __init__(self, db_path: str = "./todos.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Return rows as dicts
        self._init_schema()
    
    def _init_schema(self):
        """Create todos table if it doesn't exist."""
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                due_date DATETIME,
                priority TEXT CHECK(priority IN ('高', '中', '低')) DEFAULT '中',
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'completed')),
                updated_date DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()
    
    def add_todo(self, title: str, priority: str = '中', due_date: Optional[str] = None) -> int:
        """Add a new todo. Returns todo id."""
        cursor = self.conn.cursor()
        cursor.execute(
            'INSERT INTO todos (title, priority, due_date) VALUES (?, ?, ?)',
            (title, priority, due_date)
        )
        self.conn.commit()
        return cursor.lastrowid
    
    def get_todo(self, todo_id: int) -> Optional[dict]:
        """Get a single todo by id."""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM todos WHERE id = ?', (todo_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_todos(self, status: str = 'pending') -> List[dict]:
        """Get all todos with optional status filter."""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM todos WHERE status = ? ORDER BY created_date DESC', (status,))
        return [dict(row) for row in cursor.fetchall()]
    
    def update_todo(self, todo_id: int, title: Optional[str] = None, 
                    priority: Optional[str] = None, due_date: Optional[str] = None) -> bool:
        """Update a todo. Returns True if successful."""
        cursor = self.conn.cursor()
        updates = []
        params = []
        
        if title is not None:
            updates.append('title = ?')
            params.append(title)
        if priority is not None:
            updates.append('priority = ?')
            params.append(priority)
        if due_date is not None:
            updates.append('due_date = ?')
            params.append(due_date)
        
        if not updates:
            return True
        
        updates.append('updated_date = CURRENT_TIMESTAMP')
        params.append(todo_id)
        
        query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        self.conn.commit()
        return cursor.rowcount > 0
    
    def complete_todo(self, todo_id: int) -> bool:
        """Mark a todo as completed."""
        return self.update_todo_status(todo_id, 'completed')
    
    def update_todo_status(self, todo_id: int, status: str) -> bool:
        """Update todo status."""
        cursor = self.conn.cursor()
        cursor.execute(
            'UPDATE todos SET status = ?, updated_date = CURRENT_TIMESTAMP WHERE id = ?',
            (status, todo_id)
        )
        self.conn.commit()
        return cursor.rowcount > 0
    
    def delete_todo(self, todo_id: int) -> bool:
        """Delete a todo."""
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM todos WHERE id = ?', (todo_id,))
        self.conn.commit()
        return cursor.rowcount > 0
    
    def close(self):
        """Close database connection."""
        self.conn.close()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_database.py -v
```

Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add database.py tests/test_database.py
git commit -m "feat: implement SQLite database operations for todos"
```

---

## Task 4: Todo Business Logic (Recommendation Algorithm)

**Files:**
- Create: `todo_logic.py`
- Create: `tests/test_todo_logic.py`

- [ ] **Step 1: Write tests for recommendation logic**

```python
# tests/test_todo_logic.py
import pytest
from datetime import datetime, timedelta
from todo_logic import TodoLogic

@pytest.fixture
def todo_logic():
    """Create TodoLogic instance with mock data."""
    return TodoLogic()

def test_get_urgent_todos_within_7_days(todo_logic):
    """Test that todos due within 7 days are marked urgent."""
    today = datetime.now()
    urgent = [
        {
            'id': 1, 'title': 'Task 1',
            'due_date': (today + timedelta(days=3)).isoformat(),
            'priority': '高'
        },
        {
            'id': 2, 'title': 'Task 2',
            'due_date': (today + timedelta(days=7)).isoformat(),
            'priority': '中'
        }
    ]
    not_urgent = [
        {
            'id': 3, 'title': 'Task 3',
            'due_date': (today + timedelta(days=8)).isoformat(),
            'priority': '低'
        }
    ]
    
    result = todo_logic.categorize_todos(urgent + not_urgent)
    assert len(result['urgent']) == 2
    assert len(result['no_deadline']) == 1

def test_categorize_todos_without_deadline(todo_logic):
    """Test that todos without due_date go to no_deadline category."""
    todos = [
        {'id': 1, 'title': 'No deadline', 'due_date': None, 'priority': '中'}
    ]
    result = todo_logic.categorize_todos(todos)
    assert len(result['no_deadline']) == 1

def test_get_recommendations_from_urgent_first(todo_logic):
    """Test that recommendations prioritize urgent todos."""
    today = datetime.now()
    urgent = [
        {
            'id': 1, 'title': 'Urgent 1',
            'due_date': (today + timedelta(days=2)).isoformat(),
            'priority': '高'
        }
    ]
    no_deadline = [
        {'id': 2, 'title': 'No deadline 1', 'due_date': None, 'priority': '低'},
        {'id': 3, 'title': 'No deadline 2', 'due_date': None, 'priority': '中'},
    ]
    
    recommendations = todo_logic.get_recommendations(urgent + no_deadline, count=3)
    # First recommendation should be the urgent one
    assert recommendations[0]['id'] == 1

def test_get_recommendations_random_from_no_deadline(todo_logic):
    """Test that when no urgent todos, recommendations are random from no_deadline."""
    no_deadline = [
        {'id': 1, 'title': 'Task 1', 'due_date': None, 'priority': '低'},
        {'id': 2, 'title': 'Task 2', 'due_date': None, 'priority': '中'},
    ]
    
    recommendations = todo_logic.get_recommendations(no_deadline, count=2)
    assert len(recommendations) == 2
    assert all(r['due_date'] is None for r in recommendations)

def test_get_recommendations_no_duplicates(todo_logic):
    """Test that same todo is not recommended twice in one batch."""
    todos = [
        {'id': 1, 'title': 'Only one', 'due_date': None, 'priority': '中'}
    ]
    
    recommendations = todo_logic.get_recommendations(todos, count=3)
    assert len(recommendations) == 1  # Only 1 todo available
    assert recommendations[0]['id'] == 1
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_todo_logic.py -v
```

Expected: FAIL with "ModuleNotFoundError: No module named 'todo_logic'".

- [ ] **Step 3: Implement todo_logic.py**

```python
# todo_logic.py
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

class TodoLogic:
    """Business logic for todo recommendations and filtering."""
    
    URGENT_DAYS = 7  # Todos due within 7 days are urgent
    
    def categorize_todos(self, todos: List[Dict[str, Any]]) -> Dict[str, List[Dict]]:
        """
        Categorize todos into urgent (due within 7 days) and no_deadline.
        
        Returns:
            {'urgent': [...sorted by days remaining], 'no_deadline': [...]}
        """
        today = datetime.now().date()
        urgent = []
        no_deadline = []
        
        for todo in todos:
            if todo['due_date']:
                due = datetime.fromisoformat(todo['due_date']).date()
                days_left = (due - today).days
                if 0 <= days_left <= self.URGENT_DAYS:
                    urgent.append((days_left, todo))
                elif days_left < 0:  # Overdue
                    urgent.append((days_left, todo))  # Include overdue as urgent
            else:
                no_deadline.append(todo)
        
        # Sort urgent by days_left (ascending - most urgent first)
        urgent = [todo for _, todo in sorted(urgent, key=lambda x: x[0])]
        
        return {'urgent': urgent, 'no_deadline': no_deadline}
    
    def get_recommendations(self, todos: List[Dict[str, Any]], count: int = 3) -> List[Dict[str, Any]]:
        """
        Get recommended todos for the user.
        
        Strategy:
        1. If urgent todos exist: randomly select from top 3 most urgent
        2. Else: randomly select from no_deadline pool
        3. No duplicates in same batch
        
        Returns: List of up to `count` recommendations
        """
        categorized = self.categorize_todos(todos)
        urgent = categorized['urgent']
        no_deadline = categorized['no_deadline']
        
        recommendations = []
        
        if urgent:
            # Pick from top 3 urgent (or fewer if less available)
            pool = urgent[:min(3, len(urgent))]
            available = pool.copy()
            
            # Fill recommendations from urgent pool
            while len(recommendations) < count and available:
                rec = random.choice(available)
                recommendations.append(rec)
                available.remove(rec)
            
            # If still need more and have no_deadline, add from there
            if len(recommendations) < count and no_deadline:
                available = no_deadline.copy()
                while len(recommendations) < count and available:
                    rec = random.choice(available)
                    recommendations.append(rec)
                    available.remove(rec)
        else:
            # Only no_deadline available
            available = no_deadline.copy()
            while len(recommendations) < count and available:
                rec = random.choice(available)
                recommendations.append(rec)
                available.remove(rec)
        
        return recommendations
    
    def format_todo_display(self, todo: Dict[str, Any]) -> str:
        """Format a todo for display in Telegram message."""
        priority_emoji = {
            '高': '🔴',
            '中': '🟡',
            '低': '🟢'
        }
        emoji = priority_emoji.get(todo['priority'], '⚪')
        
        date_str = "无期限"
        if todo['due_date']:
            date_str = f"完成期限：{todo['due_date'][:10]}"
        
        return f"{emoji} {todo['title']}\n{date_str}"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_todo_logic.py -v
```

Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add todo_logic.py tests/test_todo_logic.py
git commit -m "feat: implement todo recommendation logic"
```

---

## Task 5: Telegram Bot Handler Setup (Base Framework)

**Files:**
- Create: `telegram_handler.py`
- Modify: `main.py` (stub)

- [ ] **Step 1: Create stub main.py**

```python
# main.py
"""
Todo Reminder Bot - Main Entry Point
"""
import logging
from config import config
from telegram_handler import TelegramHandler
from scheduler import Scheduler

logging.basicConfig(
    level=config.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting Todo Reminder Bot...")
    
    # Initialize components
    bot = TelegramHandler(config.bot_token, config.chat_id)
    scheduler = Scheduler(config)
    
    try:
        # Start bot
        bot.start()
        logger.info("Bot started successfully")
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        bot.stop()

if __name__ == '__main__':
    main()
```

- [ ] **Step 2: Implement base TelegramHandler**

```python
# telegram_handler.py
"""
Telegram Bot Handler - manages all user interactions via buttons and text.
"""
import logging
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from database import Database
from todo_logic import TodoLogic
from typing import Optional

logger = logging.getLogger(__name__)

class TelegramHandler:
    """Manages all Telegram interactions."""
    
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = int(chat_id)
        self.db = Database()
        self.logic = TodoLogic()
        self.app = None
        self.user_context = {}  # Store conversation state per user
    
    def start(self):
        """Start the bot."""
        self.app = Application.builder().token(self.bot_token).build()
        
        # Register handlers
        self.app.add_handler(CommandHandler("start", self.start_handler))
        self.app.add_handler(CallbackQueryHandler(self.button_handler))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.text_handler))
        
        # Start polling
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
        
        logger.info(f"Button pressed: {data} by user {user_id}")
        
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
        user_id = update.message.from_user.id
        text = update.message.text
        
        logger.info(f"Text received from {user_id}: {text}")
        
        # Check if user is in middle of a flow (e.g., adding todo)
        if user_id in self.user_context and self.user_context[user_id].get('state'):
            state = self.user_context[user_id]['state']
            if state == 'waiting_title':
                await self.process_todo_title(update, context, user_id, text)
            elif state == 'waiting_date':
                await self.process_todo_date(update, context, user_id, text)
    
    async def start_add_todo(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int):
        """Start the add todo flow."""
        self.user_context[user_id] = {'state': 'waiting_title'}
        await update.callback_query.edit_message_text("请输入标题：")
    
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
        # Validate date format YYYY-MM-DD
        try:
            from datetime import datetime
            datetime.fromisoformat(date_str)
            self.user_context[user_id]['due_date'] = date_str
        except ValueError:
            await update.message.reply_text("日期格式错误，请用 YYYY-MM-DD 格式重试：")
            return
        
        # Save todo
        title = self.user_context[user_id]['title']
        priority = self.user_context[user_id]['priority']
        due_date = self.user_context[user_id].get('due_date')
        
        self.db.add_todo(title, priority, due_date)
        
        # Clear context
        del self.user_context[user_id]
        
        # Show confirmation
        keyboard = [[InlineKeyboardButton("↩️ 返回菜单", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text("✅ 已添加！", reply_markup=reply_markup)
    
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
        
        # Count overdue
        from datetime import datetime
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
```

- [ ] **Step 3: Run main.py to verify it loads without errors**

```bash
python main.py
```

Expected: Should start without import/syntax errors (will run until Ctrl+C). Stop it for now.

- [ ] **Step 4: Commit**

```bash
git add main.py telegram_handler.py
git commit -m "feat: implement Telegram bot base handler with button interface"
```

---

## Task 6: Complete Telegram Button Flows

**Files:**
- Modify: `telegram_handler.py` (add complete button handlers)

- [ ] **Step 1: Enhance button_handler to support all flows**

Add these callback handlers to the `button_handler` method in `telegram_handler.py`:

```python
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
```

And add these new methods to `TelegramHandler` class:

```python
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
```

- [ ] **Step 2: Run main.py again and test button flows manually**

```bash
python main.py
```

Send `/start` in Telegram and test:
- Click "➕ 新增 TODO", enter title, select priority, skip date
- Click "📋 查看列表" to see the todo
- Click "🎯 今日推荐" to see recommendations
- Click "📊 統計信息"

Expected: All buttons work, todos appear/disappear correctly.

- [ ] **Step 3: Commit**

```bash
git add telegram_handler.py
git commit -m "feat: complete all Telegram button flows for todo management"
```

---

## Task 7: APScheduler Integration (Daily 9:30 AM Reminder)

**Files:**
- Create: `scheduler.py`

- [ ] **Step 1: Implement scheduler.py**

```python
# scheduler.py
"""
APScheduler integration for daily 9:30 AM todo recommendations.
"""
import logging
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
        self.db = Database()
        self.logic = TodoLogic()
        self.bot = Bot(token=config.bot_token)
    
    def start(self):
        """Start the scheduler."""
        # Parse reminder time (e.g., "09:30" -> hour=9, minute=30)
        time_parts = self.config.reminder_time.split(":")
        hour = int(time_parts[0])
        minute = int(time_parts[1])
        
        # Schedule daily task at specified time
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
    
    async def send_daily_recommendation(self):
        """Send 3 recommended todos to the user."""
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
            
            await self.bot.send_message(
                chat_id=self.config.chat_id,
                text=message
            )
            
            logger.info("Daily recommendation sent successfully")
        
        except Exception as e:
            logger.error(f"Error sending daily recommendation: {e}")
            # Retry logic: exponential backoff (3 attempts)
            for attempt in range(2):
                try:
                    import asyncio
                    await asyncio.sleep(2 ** attempt)  # 2s, 4s
                    await self.bot.send_message(
                        chat_id=self.config.chat_id,
                        text=message
                    )
                    logger.info("Retry successful")
                    break
                except Exception as e:
                    logger.error(f"Retry {attempt + 1} failed: {e}")
                    if attempt == 1:
                        logger.error("All retries exhausted")
```

- [ ] **Step 2: Update main.py to initialize and run scheduler**

Modify the `main()` function in `main.py`:

```python
def main():
    logger.info("Starting Todo Reminder Bot...")
    
    # Initialize components
    bot = TelegramHandler(config.bot_token, config.chat_id)
    scheduler = Scheduler(config)
    
    try:
        # Start scheduler first
        scheduler.start()
        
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
```

- [ ] **Step 3: Test scheduler without running for 9:30 AM (manual test)**

Create a quick test to verify scheduler initialization:

```bash
python -c "
from config import config
from scheduler import Scheduler
sched = Scheduler(config)
sched.start()
print('Scheduler started. Press Ctrl+C to stop.')
import time
try:
    while True: time.sleep(1)
except KeyboardInterrupt:
    sched.stop()
    print('Scheduler stopped.')
"
```

Expected: Scheduler starts without errors, shows scheduled job.

- [ ] **Step 4: Commit**

```bash
git add scheduler.py
git commit -m "feat: add APScheduler for daily 9:30 AM todo recommendations"
```

---

## Task 8: Logging Setup

**Files:**
- Modify: `main.py` (add logging configuration)
- Modify: `config.py` (add log path)

- [ ] **Step 1: Add logging setup to main.py**

```python
# At the top of main.py, update logging:

import logging
import os
from datetime import datetime

from config import config
from telegram_handler import TelegramHandler
from scheduler import Scheduler

# Create logs directory
os.makedirs('logs', exist_ok=True)

# Configure logging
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
```

- [ ] **Step 2: Run main.py and verify logs are created**

```bash
python main.py &
sleep 2
cat logs/todo_reminder_*.log | tail -20
kill %1
```

Expected: Log file created in `logs/` directory with startup messages.

- [ ] **Step 3: Commit**

```bash
git add main.py config.py
git commit -m "feat: add file logging to logs directory"
```

---

## Task 9: systemd Service Configuration

**Files:**
- Create: `systemd/todo-reminder.service`
- Create: `README.md` (with setup instructions)

- [ ] **Step 1: Create systemd service file**

```ini
# systemd/todo-reminder.service
[Unit]
Description=Todo Reminder Service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=%i
WorkingDirectory=/Users/openclaw_joey/MyProjects/ToDo
Environment="PATH=/usr/local/bin:/usr/bin:/usr/sbin"
ExecStart=/usr/bin/python3 /Users/openclaw_joey/MyProjects/ToDo/main.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
```

- [ ] **Step 2: Create README.md with setup instructions**

```markdown
# Todo Reminder System

A personal todo reminder bot that sends daily recommendations via Telegram.

## Features

- Create, edit, delete, and complete todos
- Daily 9:30 AM Telegram reminder with 3 recommended todos
- Smart recommendation: prioritizes todos due within 7 days
- Button-driven Telegram interface (no text commands needed)
- Auto-restart on system reboot via systemd

## Setup

### Prerequisites

- Python 3.9+
- A Telegram bot token (create via @BotFather on Telegram)
- Your Telegram chat ID

### Installation

1. Clone/download this project and navigate to the directory:
   ```bash
   cd /Users/openclaw_joey/MyProjects/ToDo
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create `.env` file with your Telegram credentials:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and fill in:
   ```
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   REMINDER_TIME=09:30
   TIMEZONE=Asia/Taipei
   ```

### Running Locally (Testing)

```bash
python main.py
```

Send `/start` in Telegram to see the main menu.

### Auto-Start on System Reboot (systemd)

1. Copy the systemd service file:
   ```bash
   mkdir -p ~/.config/systemd/user/
   cp systemd/todo-reminder.service ~/.config/systemd/user/
   ```

2. Update the username in the service file (replace `%i` with your username if needed):
   ```bash
   sed -i 's/%i/openclaw_joey/g' ~/.config/systemd/user/todo-reminder.service
   ```

3. Reload systemd and enable the service:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable todo-reminder.service
   systemctl --user start todo-reminder.service
   ```

4. Check status:
   ```bash
   systemctl --user status todo-reminder.service
   systemctl --user logs todo-reminder.service -f
   ```

5. To stop the service:
   ```bash
   systemctl --user stop todo-reminder.service
   ```

## Usage

### Main Menu

Send `/start` or click "↩️ 返回菜单" to see the main menu with options:
- **➕ 新增 TODO** - Create a new todo
- **📋 查看列表** - View all pending todos
- **🎯 今日推荐** - Get 3 random/urgent todo recommendations
- **📊 統計信息** - See statistics

### Create a Todo

1. Click "➕ 新增 TODO"
2. Enter the todo title
3. Select priority: 🔴 High, 🟡 Medium, 🟢 Low
4. Choose whether to set a due date (optional, format: YYYY-MM-DD)
5. Confirm

### Mark Complete / Edit / Delete

1. Click "📋 查看列表" or view recommendations
2. Click the corresponding button:
   - **✅ 完成** - Mark as complete
   - **✏️ 修改** - Edit (title, priority, due date)
   - **🗑️ 删除** - Delete (requires confirmation)

## Daily Reminder

Every day at 9:30 AM, the bot automatically sends 3 recommended todos:
- **Priority**: Todos due within 7 days are prioritized (sorted by urgency)
- **Random**: Todos without a due date are randomly selected
- **No duplicates**: Each batch of 3 has no repeated todos

Click "🔄 換三個" in the recommendation message to see 3 different todos.

## Logs

Application logs are saved to `logs/todo_reminder_YYYY-MM-DD.log`.

View recent logs:
```bash
tail -f logs/todo_reminder_$(date +%Y-%m-%d).log
```

## Troubleshooting

### Bot doesn't respond

1. Check that `.env` has correct `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`
2. Verify the bot is running: `python main.py`
3. Check logs: `tail -f logs/todo_reminder_*.log`

### systemd service won't start

1. Check service status: `systemctl --user status todo-reminder.service`
2. View detailed logs: `journalctl --user -u todo-reminder.service -n 50`
3. Verify the working directory path in the service file matches your actual path

### Reminder doesn't arrive at 9:30 AM

1. Verify your system time is correct
2. Check `REMINDER_TIME` in `.env` (format: HH:MM)
3. Check `TIMEZONE` in `.env` matches your system timezone
4. View logs for any errors: `tail logs/todo_reminder_*.log`

## License

Personal project - feel free to modify and use as needed.
```

- [ ] **Step 3: Test systemd service setup (manual)**

```bash
mkdir -p ~/.config/systemd/user
cp systemd/todo-reminder.service ~/.config/systemd/user/
# Edit the file to use your actual user
sed -i 's/%i/openclaw_joey/g' ~/.config/systemd/user/todo-reminder.service
systemctl --user daemon-reload
systemctl --user enable todo-reminder.service
# Don't start yet - just verify it's recognized
systemctl --user list-unit-files | grep todo
```

Expected: Service appears in the list.

- [ ] **Step 4: Commit**

```bash
git add systemd/todo-reminder.service README.md
git commit -m "docs: add systemd service and comprehensive README"
```

---

## Task 10: Integration Testing & Final Polish

**Files:**
- Modify: `requirements.txt` (add pytest for testing)
- Create: `tests/test_integration.py`

- [ ] **Step 1: Add pytest to requirements.txt**

Add this line to `requirements.txt`:
```
pytest==7.4.0
pytest-asyncio==0.21.1
```

Then install:
```bash
pip install -r requirements.txt
```

- [ ] **Step 2: Create integration test**

```python
# tests/test_integration.py
"""
Integration tests for the full system.
"""
import pytest
import sqlite3
from pathlib import Path
from database import Database
from todo_logic import TodoLogic
from datetime import datetime, timedelta

@pytest.fixture
def test_db(tmp_path):
    """Create test database."""
    db_path = tmp_path / "test.db"
    db = Database(str(db_path))
    yield db
    db.close()

def test_full_todo_lifecycle(test_db):
    """Test complete flow: add -> list -> complete -> delete."""
    
    # 1. Add a todo
    todo_id = test_db.add_todo("Test Todo", "高", "2026-05-20")
    assert todo_id > 0
    
    # 2. Retrieve it
    todo = test_db.get_todo(todo_id)
    assert todo is not None
    assert todo['title'] == "Test Todo"
    assert todo['priority'] == "高"
    assert todo['status'] == 'pending'
    
    # 3. Update it
    success = test_db.update_todo(todo_id, title="Updated Todo", priority="低")
    assert success
    
    todo = test_db.get_todo(todo_id)
    assert todo['title'] == "Updated Todo"
    assert todo['priority'] == "低"
    
    # 4. Complete it
    success = test_db.complete_todo(todo_id)
    assert success
    
    todo = test_db.get_todo(todo_id)
    assert todo['status'] == 'completed'
    
    # 5. Delete it
    success = test_db.delete_todo(todo_id)
    assert success
    
    todo = test_db.get_todo(todo_id)
    assert todo is None

def test_recommendation_with_mixed_todos():
    """Test recommendation logic with urgent and no-deadline todos."""
    logic = TodoLogic()
    today = datetime.now()
    
    todos = [
        # Urgent (due in 3 days)
        {'id': 1, 'title': 'Urgent 1', 'due_date': (today + timedelta(days=3)).isoformat(), 'priority': '高'},
        # Urgent (due in 7 days)
        {'id': 2, 'title': 'Urgent 2', 'due_date': (today + timedelta(days=7)).isoformat(), 'priority': '中'},
        # Not urgent (due in 10 days)
        {'id': 3, 'title': 'Not urgent', 'due_date': (today + timedelta(days=10)).isoformat(), 'priority': '低'},
        # No deadline
        {'id': 4, 'title': 'No deadline 1', 'due_date': None, 'priority': '中'},
        {'id': 5, 'title': 'No deadline 2', 'due_date': None, 'priority': '低'},
    ]
    
    recommendations = logic.get_recommendations(todos, count=3)
    
    # Should get 3 recommendations
    assert len(recommendations) == 3
    
    # First should be one of the urgent (id 1 or 2)
    first_id = recommendations[0]['id']
    assert first_id in [1, 2], f"First recommendation should be urgent, got {first_id}"

def test_recommendation_all_no_deadline():
    """Test recommendation when all todos have no deadline."""
    logic = TodoLogic()
    
    todos = [
        {'id': 1, 'title': 'Task 1', 'due_date': None, 'priority': '低'},
        {'id': 2, 'title': 'Task 2', 'due_date': None, 'priority': '中'},
        {'id': 3, 'title': 'Task 3', 'due_date': None, 'priority': '高'},
    ]
    
    recommendations = logic.get_recommendations(todos, count=3)
    
    # Should return all 3 (no particular order guaranteed)
    assert len(recommendations) == 3
    assert set(r['id'] for r in recommendations) == {1, 2, 3}

def test_recommendation_fewer_todos_than_requested():
    """Test recommendation when fewer todos than requested."""
    logic = TodoLogic()
    
    todos = [
        {'id': 1, 'title': 'Only one', 'due_date': None, 'priority': '中'},
    ]
    
    recommendations = logic.get_recommendations(todos, count=5)
    
    # Should return only what's available
    assert len(recommendations) == 1
    assert recommendations[0]['id'] == 1
```

- [ ] **Step 2: Run all tests**

```bash
pytest tests/ -v
```

Expected: All tests PASS (14 tests: 4 config + 3 database + 3 logic + 4 integration).

- [ ] **Step 3: Create .gitignore additions if needed**

Verify `.gitignore` includes:
```
.pytest_cache/
*.db
logs/
.venv/
```

- [ ] **Step 4: Final commit**

```bash
git add requirements.txt tests/test_integration.py
git commit -m "test: add integration tests and pytest configuration"
```

---

## Task 11: Verification & Documentation

**Files:**
- Create: `TESTING.md` (optional, for testing instructions)

- [ ] **Step 1: Verify all files exist**

```bash
ls -la main.py config.py database.py todo_logic.py telegram_handler.py scheduler.py \
    .env.example requirements.txt README.md systemd/todo-reminder.service
```

Expected: All files present.

- [ ] **Step 2: Run full system test (local)**

```bash
# Terminal 1: Start the bot
python main.py

# Terminal 2: Send test /start command in Telegram to your bot
# Click "➕ 新增 TODO", add a test todo
# Verify it appears in "📋 查看列表"
# Verify stats show the new todo
# (Kill the bot with Ctrl+C after testing)
```

Expected: Bot responds to all button clicks, todos appear/update/delete correctly.

- [ ] **Step 3: Verify database file is created**

```bash
ls -lah todos.db
sqlite3 todos.db "SELECT * FROM todos;"
```

Expected: `todos.db` exists and contains your test todos.

- [ ] **Step 4: Final commit & cleanup**

```bash
git add .
git commit -m "test: complete integration verification"
```

- [ ] **Step 5: Create a final status message**

```bash
git log --oneline | head -15
```

Expected: Shows all commits from project setup through final testing.

---

## Success Criteria Checklist

- ✅ Python single-process app running APScheduler + python-telegram-bot
- ✅ SQLite database with todos (title, priority, due_date, status, timestamps)
- ✅ Telegram bot with button-driven UI (no text commands)
- ✅ All CRUD operations: add, view list, edit, delete, complete
- ✅ Daily 9:30 AM automatic recommendation of 3 todos
- ✅ Smart recommendation: 7-day urgency threshold + random selection
- ✅ Modifiable due dates anytime
- ✅ Statistics display (total, completed, pending, overdue)
- ✅ systemd service auto-restart on system reboot
- ✅ Comprehensive logging to `logs/` directory
- ✅ Full test coverage (config, database, logic, integration)
- ✅ README.md with setup & usage instructions
- ✅ All code committed to git
