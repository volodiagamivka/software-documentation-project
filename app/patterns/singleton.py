"""GoF Singleton: метаклас, що гарантує єдиний екземпляр класу."""
import threading


class SingletonMeta(type):
    _instances: dict = {}
    _lock = threading.Lock()

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

    def reset(cls):
        """Використовується в тестах для чистого стану."""
        cls._instances.pop(cls, None)
