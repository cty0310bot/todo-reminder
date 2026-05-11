# Todo Reminder Bot

A Telegram-based todo reminder bot that helps you manage your tasks with intelligent daily recommendations.

## Features

- **Interactive Telegram Bot**: Add, edit, delete, and complete todos through Telegram
- **Smart Recommendations**: Get personalized todo recommendations based on priority and deadline
- **Daily Reminders**: Automatic daily recommendations at a scheduled time
- **Priority Levels**: High, Medium, Low priority tasks
- **Due Date Tracking**: Set deadlines for your tasks
- **Statistics**: View your todo statistics (total, completed, pending, overdue)
- **Persistent Storage**: SQLite database for reliable data storage

## Architecture

The project is organized into modular components:

- **config.py**: Configuration management with environment variable validation
- **database.py**: SQLite operations for todo CRUD operations
- **todo_logic.py**: Business logic for recommendations and filtering
- **telegram_handler.py**: Telegram bot interactions and message handling
- **scheduler.py**: APScheduler integration for daily recommendations
- **main.py**: Application entry point

## Installation

### Prerequisites

- Python 3.8+
- pip

### Setup Steps

1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the project root:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
REMINDER_TIME=09:30
TIMEZONE=Asia/Taipei
LOG_LEVEL=INFO
DEBUG=False
DATABASE_PATH=./todos.db
```

### Getting Telegram Credentials

1. Create a bot with [@BotFather](https://t.me/botfather) on Telegram
2. Copy the bot token
3. Chat with your bot to get your chat ID (can be obtained from bot messages)

## Usage

### Running the Bot

```bash
python main.py
```

The bot will:
1. Start listening for Telegram messages
2. Initialize the scheduler for daily recommendations
3. Send daily recommendations at the configured time
4. Shutdown gracefully on Ctrl+C

### Telegram Commands

Send `/start` to the bot to see the main menu with options:

- **➕ 新增 TODO**: Add a new todo with title, priority, and optional due date
- **📋 查看列表**: View all pending todos
- **🎯 今日推荐**: Get 3 recommended todos based on priority and deadline
- **📊 統計信息**: View statistics about your todos

### Systemd Service Setup (Linux only)

For automatic startup on Linux systems:

1. Copy the service file:
```bash
sudo cp systemd/todo-reminder.service /etc/systemd/user/
```

2. Enable and start the service:
```bash
systemctl --user enable todo-reminder.service
systemctl --user start todo-reminder.service
```

3. Check status:
```bash
systemctl --user status todo-reminder.service
```

4. View logs:
```bash
journalctl --user -u todo-reminder.service -f
```

## Configuration

All configuration is done through environment variables in the `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | Required | Telegram bot authentication token |
| `TELEGRAM_CHAT_ID` | Required | Telegram chat ID for notifications |
| `REMINDER_TIME` | `09:30` | Daily reminder time in HH:MM format (24-hour) |
| `TIMEZONE` | `Asia/Taipei` | Timezone for scheduling (e.g., Asia/Shanghai, America/New_York) |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) |
| `DEBUG` | `False` | Enable debug mode (true/1/yes) |
| `DATABASE_PATH` | `./todos.db` | Path to SQLite database |

## Logging

Logs are written to the `logs/` directory with daily rotation. Log files are named as:
```
logs/todo_reminder_YYYY-MM-DD.log
```

Both file and console logging are enabled by default.

## Database Schema

### todos table

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| title | TEXT | Todo title |
| created_date | DATETIME | Creation timestamp |
| due_date | DATETIME | Optional due date |
| priority | TEXT | Priority level (高/中/低) |
| status | TEXT | Current status (pending/completed) |
| updated_date | DATETIME | Last update timestamp |

## Testing

Run the test suite:

```bash
pytest tests/
```

Run specific test file:

```bash
pytest tests/test_todo_logic.py -v
```

Run integration tests:

```bash
pytest tests/test_integration.py -v
```

## Development

### Project Structure

```
ToDo/
├── main.py                  # Application entry point
├── config.py               # Configuration management
├── database.py             # Database operations
├── todo_logic.py           # Business logic
├── telegram_handler.py     # Telegram bot handler
├── scheduler.py            # Task scheduling
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (not in repo)
├── .env.example           # Example environment file
├── logs/                  # Application logs directory
├── systemd/               # Systemd service files
├── tests/                 # Test suite
│   ├── test_config.py
│   ├── test_database.py
│   ├── test_todo_logic.py
│   └── test_integration.py
└── README.md             # This file
```

### Adding New Features

1. Update the relevant module (database, logic, handler)
2. Add corresponding tests
3. Run the full test suite to ensure no regressions
4. Update documentation if needed

## Error Handling

The bot includes automatic retry logic for Telegram message failures:
- Retries up to 2 times with exponential backoff (1s, 2s)
- Logs all errors for debugging
- Graceful shutdown on critical errors

## Troubleshooting

### Bot doesn't respond
1. Check if bot token is correct in `.env`
2. Verify chat ID matches your Telegram user ID
3. Check logs in `logs/` directory for errors

### Daily recommendations not sent
1. Verify `REMINDER_TIME` is in correct HH:MM format
2. Check `TIMEZONE` is valid
3. Ensure bot has network connectivity
4. Check logs for scheduler errors

### Database errors
1. Ensure `DATABASE_PATH` directory exists and is writable
2. Check file permissions on the SQLite database
3. Verify no other process is locking the database

## Dependencies

- **python-telegram-bot** (20.3): Telegram bot API
- **APScheduler** (3.10.4): Task scheduling
- **python-dotenv** (1.0.0): Environment variable management
- **pytest** (7.4.0): Testing framework
- **pytest-asyncio** (0.21.1): Async test support

## License

MIT License

## Contributing

Contributions are welcome. Please ensure:
1. Code follows the existing style
2. New features include tests
3. All tests pass before submitting
4. Documentation is updated accordingly
