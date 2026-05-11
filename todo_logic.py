import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

class TodoLogic:
    """Business logic for todo recommendations and filtering."""

    URGENT_DAYS = 7

    def categorize_todos(self, todos: List[Dict[str, Any]]) -> Dict[str, List[Dict]]:
        today = datetime.now().date()
        urgent = []
        no_deadline = []

        for todo in todos:
            if todo['due_date']:
                due = datetime.fromisoformat(todo['due_date']).date()
                days_left = (due - today).days
                if 0 <= days_left <= self.URGENT_DAYS:
                    urgent.append((days_left, todo))
                elif days_left < 0:
                    urgent.append((days_left, todo))
            else:
                no_deadline.append(todo)

        urgent = [todo for _, todo in sorted(urgent, key=lambda x: x[0])]
        return {'urgent': urgent, 'no_deadline': no_deadline}

    def get_recommendations(self, todos: List[Dict[str, Any]], count: int = 3) -> List[Dict[str, Any]]:
        categorized = self.categorize_todos(todos)
        urgent = categorized['urgent']
        no_deadline = categorized['no_deadline']
        recommendations = []

        if urgent:
            pool = urgent[:min(3, len(urgent))]
            available = pool.copy()
            while len(recommendations) < count and available:
                rec = random.choice(available)
                recommendations.append(rec)
                available.remove(rec)
            if len(recommendations) < count and no_deadline:
                available = no_deadline.copy()
                while len(recommendations) < count and available:
                    rec = random.choice(available)
                    recommendations.append(rec)
                    available.remove(rec)
        else:
            available = no_deadline.copy()
            while len(recommendations) < count and available:
                rec = random.choice(available)
                recommendations.append(rec)
                available.remove(rec)

        return recommendations

    def format_todo_display(self, todo: Dict[str, Any]) -> str:
        priority_emoji = {'高': '🔴', '中': '🟡', '低': '🟢'}
        emoji = priority_emoji.get(todo['priority'], '⚪')
        date_str = "无期限"
        if todo['due_date']:
            date_str = f"完成期限：{todo['due_date'][:10]}"
        return f"{emoji} {todo['title']}\n{date_str}"
