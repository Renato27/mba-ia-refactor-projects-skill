from constants import PERCENT, PERCENT_DECIMALS


def format_date(date_obj):
    if date_obj:
        return str(date_obj)
    return None


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * PERCENT, PERCENT_DECIMALS)


def with_task_count(entity, counts):
    """`entity.to_dict()` plus its `task_count` from a map of id to task count."""
    return {**entity.to_dict(), 'task_count': counts.get(entity.id, 0)}
