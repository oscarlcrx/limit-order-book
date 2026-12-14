"""Order and trade data types for the order book."""

from dataclasses import dataclass, field
from enum import Enum


class Side(Enum):
    """Which side of the book an order sits on."""

    BUY = "buy"
    SELL = "sell"


@dataclass
class Order:
    """A limit order submitted to the order book.

    Attributes:
        order_id: Unique identifier of the order.
        side: BUY or SELL.
        price: Limit price in integer ticks (e.g. cents), never a float.
        quantity: Original quantity, never modified after creation.
        timestamp: Arrival sequence number, used for time priority.
        remaining: Quantity still unfilled, decreases on partial fills.
    """

    order_id: int
    side: Side
    price: int
    quantity: int
    timestamp: int
    remaining: int = field(init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.price, int) or not isinstance(
                self.quantity, int):
            raise TypeError("price and quantity must be int (ticks, lots)")
        if self.quantity <= 0:
            raise ValueError(f"quantity must be positive, got {self.quantity}")
        if self.price <= 0:
            raise ValueError(f"price must be positive, got {self.price}")
        self.remaining = self.quantity


@dataclass(frozen=True)
class Trade:
    """A fill between a buy order and a sell order."""

    buy_order_id: int
    sell_order_id: int
    price: int        # in ticks, the resting order's price
    quantity: int
    timestamp: int
