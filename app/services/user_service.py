"""Керування обліковими записами (адмін-панель)."""
from app.models import Role, User
from app.repositories import DriverRepository, UserRepository
from app.services import NotFoundError, ServiceError

ROLE_LABELS = {
    Role.ADMIN.value: "Адміністратор",
    Role.MANAGER.value: "Диспетчер",
    Role.DRIVER.value: "Водій",
}
MIN_PASSWORD = 6


class UserService:
    def __init__(self, repository: UserRepository | None = None,
                 drivers: DriverRepository | None = None):
        self.repo = repository or UserRepository()
        self.drivers = drivers or DriverRepository()

    def list(self) -> list[User]:
        return User.query.order_by(User.role, User.username).all()

    def get(self, user_id: int) -> User:
        user = self.repo.get(user_id)
        if user is None:
            raise NotFoundError(f"Користувача #{user_id} не знайдено")
        return user

    def create(self, data: dict) -> User:
        username = (data.get("username") or "").strip()
        if not username:
            raise ServiceError("Вкажіть логін")
        if self.repo.by_username(username):
            raise ServiceError(f"Логін «{username}» уже зайнятий")
        user = User(username=username)
        self._apply_role(user, data)
        self._set_password(user, data.get("password"), required=True)
        self.repo.add(user)
        self.repo.commit()
        return user

    def update(self, user_id: int, data: dict, acting_user: User | None = None) -> User:
        user = self.get(user_id)
        if acting_user and acting_user.id == user.id and data.get("role", user.role) != user.role:
            raise ServiceError("Не можна змінити роль власного облікового запису")
        if user.is_admin and data.get("role", user.role) != Role.ADMIN.value:
            self._ensure_other_admin(user)
        self._apply_role(user, data)
        self._set_password(user, data.get("password"), required=False)
        self.repo.commit()
        return user

    def delete(self, user_id: int, acting_user: User | None = None) -> None:
        user = self.get(user_id)
        if acting_user and acting_user.id == user.id:
            raise ServiceError("Не можна видалити власний обліковий запис")
        if user.is_admin:
            self._ensure_other_admin(user)
        self.repo.delete(user)
        self.repo.commit()

    # --- правила ---
    def _apply_role(self, user: User, data: dict) -> None:
        """Спершу перевіряє дані, і лише потім змінює користувача."""
        role = data.get("role") or user.role or Role.MANAGER.value
        if role not in ROLE_LABELS:
            raise ServiceError("Невідома роль")
        driver_id = None
        if role == Role.DRIVER.value:
            try:
                driver_id = int(data.get("driver_id") or user.driver_id or 0)
            except ValueError:
                driver_id = 0
            driver = self.drivers.get(driver_id) if driver_id else None
            if driver is None:
                raise ServiceError("Для ролі «Водій» оберіть картку водія")
            if driver.user is not None and driver.user is not user:
                raise ServiceError(f"Водій {driver.full_name} уже має обліковий запис "
                                   f"«{driver.user.username}»")
        user.role, user.driver_id = role, driver_id

    @staticmethod
    def _set_password(user: User, password: str | None, required: bool) -> None:
        if not password:
            if required:
                raise ServiceError("Вкажіть пароль")
            return
        if len(password) < MIN_PASSWORD:
            raise ServiceError(f"Пароль має містити щонайменше {MIN_PASSWORD} символів")
        user.set_password(password)

    @staticmethod
    def _ensure_other_admin(user: User) -> None:
        others = User.query.filter(User.role == Role.ADMIN.value, User.id != user.id).count()
        if not others:
            raise ServiceError("У системі має залишитися хоча б один адміністратор")
