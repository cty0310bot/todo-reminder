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
