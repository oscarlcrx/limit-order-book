import heapq
from collections import deque
from dataclasses import dataclass, field

from orderbook.order import Order, Side, Trade


@dataclass
class PriceLevel:
    """All resting orders at a single price, in FIFO order."""

    price: int
    orders: deque[Order] = field(default_factory=deque)
    total_quantity: int = 0

    def append(self, order: Order) -> None:
        """Add an order to the back of the queue."""
        if order.price != self.price:
            raise ValueError(
                f"order price {order.price} != level price {self.price}"
            )
        self.orders.append(order)
        self.total_quantity += order.remaining

    def is_empty(self) -> bool:
        """Return True if no live quantity remains at this level."""
        return self.total_quantity == 0              # CHANGED


class OrderBook:
    """A limit order book with price-time priority."""

    def __init__(self) -> None:
        self._bids: list[int] = []                # heap of negated prices
        self._asks: list[int] = []                # heap of prices
        self._bid_levels: dict[int, PriceLevel] = {}
        self._ask_levels: dict[int, PriceLevel] = {}
        self._orders: dict[int, Order] = {}       # order_id -> Order

    def add_order(self, order: Order) -> None:
        """Rest a limit order in the book (no matching)."""
        if order.order_id in self._orders:
            raise ValueError(f"duplicate order_id {order.order_id}")

        if order.side == Side.BUY:
            levels = self._bid_levels
            heap = self._bids
            key = -order.price
        else:
            levels = self._ask_levels
            heap = self._asks
            key = order.price

        if order.price not in levels:
            levels[order.price] = PriceLevel(order.price)
            heapq.heappush(heap, key)

        levels[order.price].append(order)
        self._orders[order.order_id] = order

    def best_bid(self) -> int | None:
        """Return the highest bid price, or None if there are no bids."""
        # CHANGED: drop stale heap tops whose level was cancelled away.
        while self._bids and -self._bids[0] not in self._bid_levels:
            heapq.heappop(self._bids)
        if not self._bids:
            return None
        return -self._bids[0]

    def best_ask(self) -> int | None:
        """Return the lowest ask price, or None if there are no asks."""
        # CHANGED: same lazy cleanup as best_bid.
        while self._asks and self._asks[0] not in self._ask_levels:
            heapq.heappop(self._asks)
        if not self._asks:
            return None
        return self._asks[0]

    def spread(self) -> int | None:
        """Return best ask minus best bid, or None if a side is empty."""
        bid = self.best_bid()
        ask = self.best_ask()
        if bid is None or ask is None:
            return None
        return ask - bid

    def _crosses(self, order: Order) -> bool:
        """Return True if order can trade against the opposite side."""
        if order.side == Side.BUY:
            best = self.best_ask()
            return best is not None and best <= order.price
        best = self.best_bid()
        return best is not None and best >= order.price

    def _match(self, order: Order) -> list[Trade]:
        """Fill order against the opposite side; return the trades."""
        trades = []
        while order.remaining > 0 and self._crosses(order):
            if order.side == Side.BUY:
                price = self.best_ask()
                level = self._ask_levels[price]
            else:
                price = self.best_bid()
                level = self._bid_levels[price]

            # CHANGED: skip cancelled (dead) orders at the front.
            while level.orders[0].remaining == 0:
                level.orders.popleft()
            resting = level.orders[0]

            qty = min(order.remaining, resting.remaining)
            order.remaining -= qty
            resting.remaining -= qty
            level.total_quantity -= qty

            if order.side == Side.BUY:
                buy_id, sell_id = order.order_id, resting.order_id
            else:
                buy_id, sell_id = resting.order_id, order.order_id
            trades.append(Trade(buy_id, sell_id, price, qty, order.timestamp))

            if resting.remaining == 0:
                level.orders.popleft()
                del self._orders[resting.order_id]

            if level.is_empty():
                if order.side == Side.BUY:
                    del self._ask_levels[price]
                    heapq.heappop(self._asks)
                else:
                    del self._bid_levels[price]
                    heapq.heappop(self._bids)
        return trades

    def submit_limit(self, order: Order) -> list[Trade]:
        """Match a limit order, then rest any remainder. Return the trades."""
        trades = self._match(order)
        if order.remaining > 0:
            self.add_order(order)
        return trades

    def submit_market(self, order_id: int, side: Side, quantity: int,
                      timestamp: int) -> list[Trade]:
        """Fill as much as possible at any price; never rest the leftover."""
        if side == Side.BUY:
            if not self._ask_levels:
                return []
            price = max(self._ask_levels)      # worst ask = highest
        else:
            if not self._bid_levels:
                return []
            price = min(self._bid_levels)      # worst bid = lowest
        order = Order(order_id, side, price, quantity, timestamp)
        return self._match(order)

    def cancel(self, order_id: int) -> bool:                # CHANGED (new)
        """Cancel a resting order. Return False if the id is unknown."""
        order = self._orders.pop(order_id, None)
        if order is None:
            return False
        levels = self._bid_levels if order.side == Side.BUY else self._ask_levels
        level = levels[order.price]
        level.total_quantity -= order.remaining
        order.remaining = 0
        if level.total_quantity == 0:
            del levels[order.price]
        return True