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
