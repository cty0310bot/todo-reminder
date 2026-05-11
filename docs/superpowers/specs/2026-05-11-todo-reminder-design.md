# Todo Reminder System - Design Specification

**Date**: 2026-05-11  
**Project**: ToDo Reminder  
**Tech Stack**: Python + APScheduler + python-telegram-bot + SQLite

---

## 1. Overview

A personal todo reminder system that:
- Manages todos locally using SQLite
- Sends daily Telegram reminders at 9:30 AM
- Recommends 3 random/urgent todos each day
- Supports button-driven Telegram interface for CRUD operations
- Auto-restarts on system reboot via systemd

---

## 2. Architecture

### Single-Process Design
One Python application runs two parallel modules:
1. **APScheduler**: Triggers daily 9:30 AM recommendation task
2. **python-telegram-bot**: Real-time listener for user button interactions

Both modules share the same SQLite database connection.

```
┌─────────────────────────────────────┐
│        Main Application             │
├─────────────────────────────────────┤
│                                     │
│  ┌──────────────────────────────┐   │
│  │  APScheduler                 │   │
│  │  (9:30 AM daily trigger)     │   │
│  └──────────────────────────────┘   │
│                                     │
│  ┌──────────────────────────────┐   │
│  │  python-telegram-bot         │   │
│  │  (Real-time button handler)  │   │
│  └──────────────────────────────┘   │
│                                     │
│  ┌──────────────────────────────┐   │
│  │  SQLite Database             │   │
│  │  (todos.db)                  │   │
│  └──────────────────────────────┘   │
└─────────────────────────────────────┘
```

---

## 3. Project Structure

```
ToDo/
├── main.py                      # Application entry point
├── config.py                    # Configuration (Telegram token, chat ID, timezone)
├── database.py                  # SQLite operations layer
├── telegram_handler.py          # Telegram bot command & button handler
├── scheduler.py                 # APScheduler daily task
├── todo_logic.py               # Business logic (recommendations, priority)
├── todos.db                    # SQLite database (auto-created)
├── .env                        # Environment variables (not in git)
├── .env.example                # Example .env template
├── requirements.txt            # Python dependencies
├── README.md                   # Usage guide
├── docs/
│   └── superpowers/specs/      # Design documentation
└── systemd/
    └── todo-reminder.service   # systemd service config
```

---

## 4. Data Model

### Table: todos

```sql
CREATE TABLE todos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    due_date DATETIME,
    priority TEXT CHECK(priority IN ('高', '中', '低')),
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'completed')),
    updated_date DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**Fields**:
- `id`: Unique identifier
- `title`: Todo title (required)
- `created_date`: Auto-populated at creation
- `due_date`: Optional completion deadline
- `priority`: High (高) / Medium (中) / Low (低)
- `status`: pending or completed
- `updated_date`: Last modification timestamp

---

## 5. Telegram Interface - Button-Driven

### Main Menu
```
┌─────────────────────┐
│   📝 TODO 提醒系统   │
├─────────────────────┤
│ [➕ 新增 TODO]      │
│ [📋 查看列表]       │
│ [🎯 今日推荐]       │
│ [📊 統計信息]       │
└─────────────────────┘
```

### ➕ Add Todo Flow
```
Step 1: "请输入标题："
        (Wait for text input)

Step 2: "选择优先级:"
        [🔴 高] [🟡 中] [🟢 低]

Step 3: "设置完成日期？"
        [✅ 設定日期] [⏭️ 跳過]

Step 4 (if date selected): "请输入日期 (YYYY-MM-DD):"
                           (Wait for date input)

Step 5: "已添加！" → [返回菜单]
```

### 📋 View List
```
待处理 (N)
─────────────────────
1️⃣ Title [Priority] Date (if set)
2️⃣ Title [Priority] -
...

For each todo, show inline buttons:
[✅ 完成] [✏️ 修改] [🗑️ 删除] [↩️ 返回]
```

### 🎯 Daily Recommendation (9:30 AM + Manual)
```
今日推荐（选一个开始吧！）
─────────────────────

1️⃣ Title [🔴 高] 
   完成期限：2026-05-15
   [✅ 完成] [✏️ 修改] [🗑️ 删除]

2️⃣ Title [🟡 中]
   无期限
   [✅ 完成] [✏️ 修改] [🗑️ 删除]

3️⃣ Title [🟢 低]
   完成期限：2026-05-20
   [✅ 完成] [✏️ 修改] [🗑️ 删除]

─────────────────────
[🔄 換三個] [↩️ 返回菜单]
```

### 📊 Statistics
```
总 TODO: N
已完成: M
未完成: K
逾期: L

[🔄 刷新] [↩️ 返回]
```

### ✏️ Edit Todo
```
选择要修改的项：
[📝 标题] [⭐ 优先级] [📅 日期] [↩️ 返回]
```

### 🗑️ Delete Confirmation
```
确定删除？
[✅ 确认] [❌ 取消]
```

---

## 6. Recommendation Logic

### Triggered At
- **Daily**: 9:30 AM (via APScheduler)
- **On-demand**: User clicks "🎯 今日推荐" button

### Selection Algorithm

1. Query all todos with `status = 'pending'`
2. Categorize:
   - **Category A**: Due within 7 days → Sort by days remaining (ascending)
   - **Category B**: No due date → Unordered pool
3. Selection:
   - If Category A has items: Randomly select from top 3 (by urgency)
   - Else: Randomly select from Category B
4. Repeat to get 3 recommendations (with no duplicates in same batch)

---

## 7. User Workflows

### Create Todo
1. Click [➕ 新增 TODO]
2. Enter title
3. Choose priority
4. Choose whether to set due date
5. If yes, enter date (YYYY-MM-DD)
6. Confirmation message + return to menu

### Complete Todo
1. View list or get recommendation
2. Click [✅ 完成]
3. Todo marked as completed, removed from pending list

### Modify Todo
1. View list
2. Click [✏️ 修改]
3. Choose field to update (title/priority/due date)
4. Enter new value
5. Update confirmed, return to list

### Delete Todo
1. View list
2. Click [🗑️ 删除]
3. Confirmation required
4. Todo deleted from database

---

## 8. Error Handling

| Scenario | Action |
|----------|--------|
| Invalid date format | Reject, ask to re-enter |
| Database error | Log error, notify user via Telegram |
| Bot disconnected | APScheduler continues running; bot reconnects on next interaction |
| Missing .env | Graceful shutdown with error message |
| Telegram API rate limit | Implement exponential backoff (3 retries max) |

---

## 9. Logging

- Log file: `logs/todo_reminder.log`
- Log level: INFO (debug mode can be enabled via env var)
- Logged events:
  - Application startup/shutdown
  - Daily 9:30 recommendations sent
  - User actions (add, complete, delete, modify)
  - Database operations
  - Telegram API errors

---

## 10. Auto-Start Configuration

### systemd Service File
**Path**: `/etc/systemd/user/todo-reminder.service`

```ini
[Unit]
Description=Todo Reminder Service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=%i
WorkingDirectory=/Users/openclaw_joey/MyProjects/ToDo
Environment="PATH=/usr/local/bin:/usr/bin"
ExecStart=/usr/bin/python3 /Users/openclaw_joey/MyProjects/ToDo/main.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
```

**Installation**:
```bash
mkdir -p ~/.config/systemd/user/
cp systemd/todo-reminder.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable todo-reminder.service
systemctl --user start todo-reminder.service
```

---

## 11. Environment Variables (.env)

```
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
REMINDER_TIME=09:30
DATABASE_PATH=./todos.db
LOG_LEVEL=INFO
TIMEZONE=Asia/Taipei
```

---

## 12. Dependencies

```
python-telegram-bot==20.3
APScheduler==3.10.4
python-dotenv==1.0.0
```

---

## 13. Implementation Phases

### Phase 1: Core Setup (Day 1)
- Database schema & CRUD operations
- Basic Telegram bot skeleton
- APScheduler integration

### Phase 2: Main Features (Day 2-3)
- Todo management (add, edit, delete, complete)
- Recommendation logic
- All Telegram buttons and flows

### Phase 3: Polish & Deployment (Day 4)
- Error handling & logging
- systemd configuration
- README & documentation
- Testing

---

## 14. Testing Strategy

- **Unit tests**: Database operations, recommendation logic
- **Integration tests**: End-to-end Telegram flows
- **Manual tests**: Real Telegram bot interactions, daily reminder at 9:30 AM

---

## 15. Future Enhancements (Not in Scope)

- Recurring todos
- Todo categories/tags
- Webhook notifications
- Web dashboard
- Multi-user support
- SQLite → PostgreSQL migration

---

## 16. Success Criteria

✅ Todos created with required fields (title, priority, optional due date)  
✅ Daily 9:30 AM reminder recommends exactly 3 random/urgent todos  
✅ All CRUD operations work via Telegram buttons  
✅ Application auto-restarts after system reboot  
✅ No data loss on crashes (database transactions)  
✅ User can anytime modify due date for existing todos  
✅ Clear priority ordering: within 7 days > no deadline  
