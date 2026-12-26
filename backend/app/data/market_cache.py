from datetime import datetime, timedelta
from collections import OrderedDict


class MarketCache:
    def __init__(self, max_items: int = 200):
        self._values: OrderedDict[str, tuple[datetime, object]] = OrderedDict()
        self._max_items = max_items

    def get(self, key: str, ttl_seconds: int):
        item = self._values.get(key)
        if not item:
            return None
        timestamp, value = item
        if datetime.utcnow() - timestamp > timedelta(seconds=ttl_seconds):
            self._values.pop(key, None)
            return None
        self._values.move_to_end(key)
        return value

    def set(self, key: str, value):
        self._values[key] = (datetime.utcnow(), value)
        if len(self._values) > self._max_items:
            self._values.popitem(last=False)
