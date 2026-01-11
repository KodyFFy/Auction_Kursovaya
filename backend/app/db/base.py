"""
Ре-экспорт Base для единообразных импортов.

В проекте модели импортируют:
    from app.db.base import Base

А реальная декларативная база лежит в base_class.py.
"""

from app.db.base_class import Base  # noqa: F401
