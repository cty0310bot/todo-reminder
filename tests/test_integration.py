"""
Integration tests for the Todo Reminder Bot.

Tests the complete workflow including:
- Database operations
- Business logic
- Telegram handler
- Scheduler
"""

import pytest
import asyncio
import tempfile
import os
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock, MagicMock

from database import Database
from todo_logic import TodoLogic
from scheduler import Scheduler


class TestIntegration:
    """Integration tests for the entire system."""

    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing."""
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
            db_path = f.name
        yield db_path
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)

    @pytest.fixture
    def db(self, temp_db):
        """Initialize database with test data."""
        database = Database(temp_db)

        # Add test data
        database.add_todo("Task 1", "高", (datetime.now() + timedelta(days=2)).isoformat()[:10])
        database.add_todo("Task 2", "中", (datetime.now() + timedelta(days=10)).isoformat()[:10])
        database.add_todo("Task 3", "低", None)
        database.add_todo("Overdue Task", "高", (datetime.now() - timedelta(days=1)).isoformat()[:10])

        yield database
        database.close()

    @pytest.fixture
    def logic(self):
        """Initialize todo logic."""
        return TodoLogic()

    @pytest.fixture
    def mock_config(self):
        """Create a mock config."""
        config = Mock()
        config.bot_token = "test_token"
        config.chat_id = "123456"
        config.reminder_time = "09:30"
        config.timezone = "Asia/Taipei"
        config.db_path = "./test.db"
        config.log_level = "INFO"
        return config

    def test_end_to_end_todo_workflow(self, db, logic):
        """Test complete todo workflow from creation to completion."""
        # Verify todos are created
        todos = db.get_all_todos(status='pending')
        assert len(todos) == 4

        # Get recommendations
        recommendations = logic.get_recommendations(todos, count=3)
        assert len(recommendations) == 3

        # Verify recommendations prioritize urgent items
        urgent_ids = [t['id'] for t in recommendations if t['priority'] == '高']
        assert len(urgent_ids) >= 1, "Should recommend urgent tasks"

        # Complete a todo
        first_todo_id = recommendations[0]['id']
        db.complete_todo(first_todo_id)

        # Verify completion
        pending = db.get_all_todos(status='pending')
        assert len(pending) == 3

        completed = db.get_all_todos(status='completed')
        assert len(completed) == 1
        assert completed[0]['id'] == first_todo_id

    def test_todo_editing_workflow(self, db, logic):
        """Test todo editing functionality."""
        todos = db.get_all_todos(status='pending')
        original_todo = todos[0]

        # Edit todo
        new_title = "Updated Title"
        new_priority = "低"
        new_date = (datetime.now() + timedelta(days=5)).isoformat()[:10]

        db.update_todo(
            original_todo['id'],
            title=new_title,
            priority=new_priority,
            due_date=new_date
        )

        # Verify changes
        updated = db.get_todo(original_todo['id'])
        assert updated['title'] == new_title
        assert updated['priority'] == new_priority
        assert updated['due_date'] == new_date

    def test_recommendation_logic_with_mixed_todos(self, logic):
        """Test recommendation logic with various todo states."""
        today = datetime.now().date()

        todos = [
            {
                'id': 1,
                'title': 'Overdue High',
                'priority': '高',
                'due_date': (today - timedelta(days=2)).isoformat(),
                'status': 'pending'
            },
            {
                'id': 2,
                'title': 'Due Tomorrow High',
                'priority': '高',
                'due_date': (today + timedelta(days=1)).isoformat(),
                'status': 'pending'
            },
            {
                'id': 3,
                'title': 'Due Next Week Medium',
                'priority': '中',
                'due_date': (today + timedelta(days=7)).isoformat(),
                'status': 'pending'
            },
            {
                'id': 4,
                'title': 'No Deadline Low',
                'priority': '低',
                'due_date': None,
                'status': 'pending'
            }
        ]

        # Get recommendations
        recommendations = logic.get_recommendations(todos, count=3)

        # Verify we get 3 recommendations
        assert len(recommendations) == 3

        # Verify urgent items are prioritized (overdue and near deadline)
        urgent_in_recommendations = any(
            t['id'] in [1, 2] for t in recommendations
        )
        assert urgent_in_recommendations, "Should include urgent items in recommendations"

    def test_formatter_with_various_todos(self, logic):
        """Test todo formatting with different priority levels and dates."""
        today = datetime.now().date()

        todos = [
            {
                'id': 1,
                'title': 'High Priority Task',
                'priority': '高',
                'due_date': (today + timedelta(days=3)).isoformat(),
                'status': 'pending'
            },
            {
                'id': 2,
                'title': 'Medium Priority Task',
                'priority': '中',
                'due_date': None,
                'status': 'pending'
            },
            {
                'id': 3,
                'title': 'Low Priority Task',
                'priority': '低',
                'due_date': (today + timedelta(days=7)).isoformat(),
                'status': 'pending'
            }
        ]

        for todo in todos:
            formatted = logic.format_todo_display(todo)

            # Verify formatting includes emoji and date info
            if todo['priority'] == '高':
                assert '🔴' in formatted
            elif todo['priority'] == '中':
                assert '🟡' in formatted
            elif todo['priority'] == '低':
                assert '🟢' in formatted

            if todo['due_date']:
                assert todo['due_date'][:10] in formatted
            else:
                assert '无期限' in formatted

    def test_database_concurrent_operations(self, temp_db):
        """Test database handles multiple operations without corruption."""
        db = Database(temp_db)

        # Add multiple todos
        ids = []
        for i in range(10):
            todo_id = db.add_todo(f"Task {i}", "高", None)
            ids.append(todo_id)

        # Verify all were added
        todos = db.get_all_todos(status='pending')
        assert len(todos) == 10

        # Perform mixed operations
        db.complete_todo(ids[0])
        db.update_todo(ids[1], title="Updated Task 1")
        db.delete_todo(ids[2])

        # Verify database state
        pending = db.get_all_todos(status='pending')
        completed = db.get_all_todos(status='completed')

        # 10 - 1 completed - 1 deleted = 8 pending (update doesn't remove from pending)
        assert len(pending) == 8
        assert len(completed) == 1

        updated_todo = db.get_todo(ids[1])
        assert updated_todo['title'] == "Updated Task 1"

        deleted_todo = db.get_todo(ids[2])
        assert deleted_todo is None

        db.close()

    def test_scheduler_initialization(self, mock_config):
        """Test scheduler can be initialized without errors."""
        with patch('scheduler.Database'), \
             patch('scheduler.TodoLogic'), \
             patch('scheduler.Bot'):

            scheduler = Scheduler(mock_config)
            assert scheduler.config == mock_config
            assert scheduler.scheduler is not None

    def test_categorization_with_edge_cases(self, logic):
        """Test categorization of todos with edge cases."""
        today = datetime.now().date()

        todos = [
            {
                'id': 1,
                'title': 'Exactly today',
                'priority': '高',
                'due_date': today.isoformat(),
                'status': 'pending'
            },
            {
                'id': 2,
                'title': 'Exactly 7 days',
                'priority': '高',
                'due_date': (today + timedelta(days=7)).isoformat(),
                'status': 'pending'
            },
            {
                'id': 3,
                'title': 'Just over urgent',
                'priority': '中',
                'due_date': (today + timedelta(days=8)).isoformat(),
                'status': 'pending'
            },
            {
                'id': 4,
                'title': 'Far future',
                'priority': '低',
                'due_date': (today + timedelta(days=30)).isoformat(),
                'status': 'pending'
            },
        ]

        categorized = logic.categorize_todos(todos)

        # Verify categorization - items beyond 7 days are not urgent
        assert len(categorized['urgent']) == 2  # IDs 1 and 2 (within 7 days)
        assert len(categorized['no_deadline']) == 0  # All have deadlines

        # Verify IDs 3 and 4 are not in urgent (they're beyond 7 days)
        urgent_ids = [t['id'] for t in categorized['urgent']]
        assert 1 in urgent_ids
        assert 2 in urgent_ids
        assert 3 not in urgent_ids
        assert 4 not in urgent_ids

    def test_empty_database_behavior(self, temp_db, logic):
        """Test system behavior with empty database."""
        db = Database(temp_db)

        todos = db.get_all_todos(status='pending')
        assert len(todos) == 0

        recommendations = logic.get_recommendations(todos, count=3)
        assert len(recommendations) == 0

        categorized = logic.categorize_todos(todos)
        assert len(categorized['urgent']) == 0
        assert len(categorized['no_deadline']) == 0

        db.close()
