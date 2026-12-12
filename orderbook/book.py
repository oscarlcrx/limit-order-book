from collections import deque
from dataclasses import dataclass, field

from orderbook.order import Order


@dataclass
class PriceLevel:
    """All resting orders at a single price, in FIFO order."""

    price: int
    orders: deque[Order] = field(default_factory=deque)
    total_quantity: int = 0

    def append(self, order: Order) -> None:
        """Add an order to the back of the queue."""
        if order.price != self.price:
            raise ValueError(f"order price {order.price} != level price {self.price}")
        self.orders.append(order)
        self.total_quantity += order.remaining

    def is_empty(self) -> bool:
        """Return True if no orders remain at this level."""
        return not self.orders
