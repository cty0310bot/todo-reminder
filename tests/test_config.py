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


def test_invalid_reminder_time(tmp_path, monkeypatch):
    """Test that invalid reminder_time format raises ValueError."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TELEGRAM_BOT_TOKEN=test_token\n"
        "TELEGRAM_CHAT_ID=123456\n"
        "REMINDER_TIME=25:00\n"  # Invalid: hour out of range
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456")
    monkeypatch.setenv("REMINDER_TIME", "25:00")

    from config import Config
    with pytest.raises(ValueError, match="REMINDER_TIME must be in HH:MM format"):
        Config()


def test_invalid_reminder_time_format(tmp_path, monkeypatch):
    """Test that reminder_time with incorrect format raises ValueError."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456")
    monkeypatch.setenv("REMINDER_TIME", "9:30")  # Missing leading zero

    from config import Config
    with pytest.raises(ValueError, match="REMINDER_TIME must be in HH:MM format"):
        Config()


def test_invalid_log_level(tmp_path, monkeypatch):
    """Test that invalid log_level raises ValueError."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456")
    monkeypatch.setenv("LOG_LEVEL", "INVALID")

    from config import Config
    with pytest.raises(ValueError, match="LOG_LEVEL must be one of"):
        Config()


def test_valid_log_levels(tmp_path, monkeypatch):
    """Test that all valid log levels are accepted."""
    valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

    for level in valid_levels:
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
        monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456")
        monkeypatch.setenv("LOG_LEVEL", level)

        from config import Config
        config = Config()
        assert config.log_level == level


def test_debug_variations(tmp_path, monkeypatch):
    """Test that DEBUG environment variable accepts different formats."""
    test_cases = [
        ("true", True),
        ("True", True),
        ("TRUE", True),
        ("1", True),
        ("yes", True),
        ("YES", True),
        ("false", False),
        ("False", False),
        ("0", False),
        ("no", False),
        ("", False),
    ]

    for debug_value, expected in test_cases:
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
        monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456")
        if debug_value == "":
            monkeypatch.delenv("DEBUG", raising=False)
        else:
            monkeypatch.setenv("DEBUG", debug_value)

        from config import Config
        config = Config()
        assert config.debug == expected, f"DEBUG={debug_value} should result in {expected}"


def test_config_defaults(monkeypatch):
    """Test that optional config fields have correct defaults."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456")
    monkeypatch.delenv("REMINDER_TIME", raising=False)
    monkeypatch.delenv("DATABASE_PATH", raising=False)
    monkeypatch.delenv("TIMEZONE", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.delenv("DEBUG", raising=False)

    from config import Config
    config = Config()
    assert config.reminder_time == "09:30"
    assert config.db_path == "./todos.db"
    assert config.timezone == "Asia/Taipei"
    assert config.log_level == "INFO"
    assert config.debug is False
