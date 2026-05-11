import pytest
from datetime import datetime, timedelta
from todo_logic import TodoLogic

@pytest.fixture
def todo_logic():
    return TodoLogic()

def test_get_urgent_todos_within_7_days(todo_logic):
    today = datetime.now()
    urgent = [
        {'id': 1, 'title': 'Task 1', 'due_date': (today + timedelta(days=3)).isoformat(), 'priority': '高'},
        {'id': 2, 'title': 'Task 2', 'due_date': (today + timedelta(days=7)).isoformat(), 'priority': '中'}
    ]
    not_urgent = [
        {'id': 3, 'title': 'Task 3', 'due_date': (today + timedelta(days=8)).isoformat(), 'priority': '低'}
    ]
    no_deadline = [
        {'id': 4, 'title': 'Task 4', 'due_date': None, 'priority': '低'}
    ]
    result = todo_logic.categorize_todos(urgent + not_urgent + no_deadline)
    assert len(result['urgent']) == 2
    assert len(result['no_deadline']) == 1

def test_categorize_todos_without_deadline(todo_logic):
    todos = [
        {'id': 1, 'title': 'No deadline', 'due_date': None, 'priority': '中'}
    ]
    result = todo_logic.categorize_todos(todos)
    assert len(result['no_deadline']) == 1

def test_get_recommendations_from_urgent_first(todo_logic):
    today = datetime.now()
    urgent = [
        {'id': 1, 'title': 'Urgent 1', 'due_date': (today + timedelta(days=2)).isoformat(), 'priority': '高'}
    ]
    no_deadline = [
        {'id': 2, 'title': 'No deadline 1', 'due_date': None, 'priority': '低'},
        {'id': 3, 'title': 'No deadline 2', 'due_date': None, 'priority': '中'},
    ]
    recommendations = todo_logic.get_recommendations(urgent + no_deadline, count=3)
    assert recommendations[0]['id'] == 1

def test_get_recommendations_random_from_no_deadline(todo_logic):
    no_deadline = [
        {'id': 1, 'title': 'Task 1', 'due_date': None, 'priority': '低'},
        {'id': 2, 'title': 'Task 2', 'due_date': None, 'priority': '中'},
    ]
    recommendations = todo_logic.get_recommendations(no_deadline, count=2)
    assert len(recommendations) == 2
    assert all(r['due_date'] is None for r in recommendations)

def test_get_recommendations_no_duplicates(todo_logic):
    todos = [
        {'id': 1, 'title': 'Only one', 'due_date': None, 'priority': '中'}
    ]
    recommendations = todo_logic.get_recommendations(todos, count=3)
    assert len(recommendations) == 1
    assert recommendations[0]['id'] == 1
