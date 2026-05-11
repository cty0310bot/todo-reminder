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
