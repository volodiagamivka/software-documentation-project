from sqlalchemy.exc import IntegrityError

from app.models import Driver
from app.repositories import DriverRepository
from app.services import NotFoundError, ServiceError
from app.services.utils import parse_date, parse_int

REQUIRED = ("full_name", "license_number", "license_expiry", "medical_check_expiry")
VALID_CATEGORIES = {"A", "B", "C", "D", "BE", "CE", "DE"}


class DriverService:
    def __init__(self, repository: DriverRepository | None = None):
        self.repo = repository or DriverRepository()

    def list(self, **filters) -> list[Driver]:
        return self.repo.search(**filters)

    def get(self, driver_id: int) -> Driver:
        driver = self.repo.get(driver_id)
        if driver is None:
            raise NotFoundError(f"Водія #{driver_id} не знайдено")
        return driver

    def create(self, data: dict) -> Driver:
        missing = [f for f in REQUIRED if not data.get(f)]
        if missing:
            raise ServiceError(f"Не заповнені обов'язкові поля: {', '.join(missing)}")
        driver = Driver()
        self._fill(driver, data)
        self.repo.add(driver)
        self._commit_unique()
        return driver

    def update(self, driver_id: int, data: dict) -> Driver:
        driver = self.get(driver_id)
        self._fill(driver, data)
        self._commit_unique()
        return driver

    def set_active(self, driver_id: int, active: bool) -> Driver:
        driver = self.get(driver_id)
        driver.is_active = active
        self.repo.commit()
        return driver

    def delete(self, driver_id: int) -> None:
        driver = self.get(driver_id)
        if driver.trips.count():
            raise ServiceError("Водій має історію поїздок — його можна лише деактивувати")
        self.repo.delete(driver)
        self.repo.commit()

    def _fill(self, driver: Driver, data: dict) -> None:
        try:
            if "full_name" in data:
                driver.full_name = data["full_name"].strip()
            if "phone" in data:
                driver.phone = (data["phone"] or "").strip() or None
            if "license_number" in data:
                driver.license_number = data["license_number"].strip().upper()
            if "license_categories" in data:
                cats = {c.strip().upper() for c in str(data["license_categories"]).split(",") if c.strip()}
                unknown = cats - VALID_CATEGORIES
                if not cats or unknown:
                    raise ValueError("Некоректні категорії посвідчення")
                driver.license_categories = ",".join(sorted(cats))
            if "license_expiry" in data:
                driver.license_expiry = parse_date(data["license_expiry"])
            if "medical_check_expiry" in data:
                driver.medical_check_expiry = parse_date(data["medical_check_expiry"])
            if "experience_years" in data:
                driver.experience_years = parse_int(data["experience_years"], "Стаж", minimum=0) or 0
            if "is_active" in data:
                driver.is_active = bool(data["is_active"])
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc

    def _commit_unique(self):
        try:
            self.repo.commit()
        except IntegrityError:
            self.repo.rollback()
            raise ServiceError("Водій з таким номером посвідчення вже існує") from None
