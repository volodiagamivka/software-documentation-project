"""Базовий репозиторій: інкапсулює доступ до БД (GRASP: Pure Fabrication).

Сервіси працюють з репозиторіями, а не з сесією SQLAlchemy напряму, тому
бізнес-логіка не залежить від деталей зберігання (SOLID: DIP).
"""
from typing import Generic, Type, TypeVar

from app.extensions import db

T = TypeVar("T")


class BaseRepository(Generic[T]):
    model: Type[T]

    def get(self, entity_id: int) -> T | None:
        return db.session.get(self.model, entity_id)

    def get_or_404(self, entity_id: int) -> T:
        return db.get_or_404(self.model, entity_id)

    def list(self, **filters) -> list[T]:
        return self.model.query.filter_by(**filters).all()

    def add(self, entity: T) -> T:
        db.session.add(entity)
        return entity

    def delete(self, entity: T) -> None:
        db.session.delete(entity)

    @staticmethod
    def commit() -> None:
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        db.session.rollback()
