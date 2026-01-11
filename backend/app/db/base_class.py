from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """
    Единая базовая декларативная модель SQLAlchemy.
    Все ORM-модели должны наследоваться от Base.
    """
    pass
