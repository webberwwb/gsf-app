"""Case- and space-insensitive LIKE for admin list filters."""
from sqlalchemy import func


def compact_like(column, term):
    needle = ''.join(str(term or '').lower().split())
    if not needle:
        return None
    return func.replace(func.lower(func.coalesce(column, '')), ' ', '').like(f'%{needle}%')
