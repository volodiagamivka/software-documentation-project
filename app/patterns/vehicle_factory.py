"""GoF Factory Method: створення автомобілів різних типів.

Кожен тип транспорту (легковий, фургон, вантажівка, автобус) має свої
правила: необхідна категорія посвідчення, кількість місць, вантажопідйомність.
Конкретні фабрики перевизначають фабричний метод `_create_vehicle`, а спільний
алгоритм `create` (валідація + базові поля) лишається в базовому класі.

Новий тип транспорту додається новим класом-фабрикою без зміни існуючого
коду (SOLID: Open/Closed).
"""
from abc import ABC, abstractmethod

from app.models.vehicle import Vehicle, VehicleType


class VehicleFactory(ABC):
    vehicle_type: VehicleType
    required_license: str

    REQUIRED_FIELDS = ("make", "model", "year", "vin", "plate_number")

    def create(self, data: dict) -> Vehicle:
        missing = [f for f in self.REQUIRED_FIELDS if not data.get(f)]
        if missing:
            raise ValueError(f"Не заповнені обов'язкові поля: {', '.join(missing)}")
        if len(str(data["vin"])) != 17:
            raise ValueError("VIN має містити рівно 17 символів")

        vehicle = self._create_vehicle(data)
        vehicle.vehicle_type = self.vehicle_type.value
        vehicle.required_license = self.required_license
        vehicle.make = data["make"].strip()
        vehicle.model = data["model"].strip()
        vehicle.year = int(data["year"])
        vehicle.vin = str(data["vin"]).strip().upper()
        vehicle.plate_number = data["plate_number"].strip().upper()
        vehicle.fuel_type = data.get("fuel_type") or "petrol"
        vehicle.mileage = int(data.get("mileage") or 0)
        vehicle.last_service_mileage = int(data.get("last_service_mileage") or vehicle.mileage)
        vehicle.technical_condition = data.get("technical_condition") or "Справний"
        return vehicle

    @abstractmethod
    def _create_vehicle(self, data: dict) -> Vehicle:
        """Фабричний метод: створює автомобіль зі специфічними характеристиками."""


class CarFactory(VehicleFactory):
    vehicle_type = VehicleType.CAR
    required_license = "B"

    def _create_vehicle(self, data):
        return Vehicle(seats=int(data.get("seats") or 5), payload_kg=None)


class VanFactory(VehicleFactory):
    vehicle_type = VehicleType.VAN
    required_license = "B"

    def _create_vehicle(self, data):
        return Vehicle(seats=int(data.get("seats") or 3),
                       payload_kg=int(data.get("payload_kg") or 1500))


class TruckFactory(VehicleFactory):
    vehicle_type = VehicleType.TRUCK
    required_license = "C"

    def _create_vehicle(self, data):
        payload = int(data.get("payload_kg") or 0)
        if payload <= 0:
            raise ValueError("Для вантажівки потрібно вказати вантажопідйомність")
        return Vehicle(seats=int(data.get("seats") or 2), payload_kg=payload)


class BusFactory(VehicleFactory):
    vehicle_type = VehicleType.BUS
    required_license = "D"

    def _create_vehicle(self, data):
        seats = int(data.get("seats") or 0)
        if seats < 9:
            raise ValueError("Автобус повинен мати щонайменше 9 місць")
        return Vehicle(seats=seats, payload_kg=None)


_FACTORIES: dict[str, VehicleFactory] = {
    f.vehicle_type.value: f for f in (CarFactory(), VanFactory(), TruckFactory(), BusFactory())
}

VEHICLE_TYPE_LABELS = {
    VehicleType.CAR.value: "Легковий",
    VehicleType.VAN.value: "Фургон",
    VehicleType.TRUCK.value: "Вантажівка",
    VehicleType.BUS.value: "Автобус",
}


def get_vehicle_factory(vehicle_type: str) -> VehicleFactory:
    try:
        return _FACTORIES[vehicle_type]
    except KeyError:
        raise ValueError(f"Невідомий тип транспорту: {vehicle_type}") from None
